<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Models\Item;
use App\Models\StockTransaction;
use App\Models\WarehouseLog;
use Carbon\Carbon;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;

class SyncController extends Controller
{
    public function push(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'items' => ['sometimes', 'array', 'max:100'],
            'items.*.uuid' => ['required', 'uuid'],
            'items.*.type' => ['required', 'string', 'in:FINISHED_GOODS,RAW_MATERIAL'],
            'items.*.code' => ['nullable', 'string', 'max:100'],
            'items.*.name' => ['required', 'string', 'max:255'],
            'items.*.unit' => ['nullable', 'string', 'max:50'],
            'items.*.notes' => ['nullable', 'string'],
            'items.*.category' => ['nullable', 'string', 'max:100'],
            'items.*.latest_price' => ['nullable', 'numeric', 'min:0'],
            'items.*.updated_at' => ['required', 'date'],
            'items.*.deleted_at' => ['nullable', 'date'],

            'transactions' => ['sometimes', 'array', 'max:100'],
            'transactions.*.uuid' => ['required', 'uuid'],
            'transactions.*.item_uuid' => ['required', 'uuid'],
            'transactions.*.bulk_group_uuid' => ['nullable', 'uuid'],
            'transactions.*.date' => ['required', 'string', 'max:20'],
            'transactions.*.description' => ['required', 'string', 'max:255'],
            'transactions.*.distribution' => ['nullable', 'string', 'max:255'],
            'transactions.*.exp' => ['nullable', 'string', 'max:50'],
            'transactions.*.batch_no' => ['nullable', 'string', 'max:100'],
            'transactions.*.notes' => ['nullable', 'string'],
            'transactions.*.in_qty' => ['required', 'numeric', 'min:0'],
            'transactions.*.out_qty' => ['required', 'numeric', 'min:0'],
            'transactions.*.unit_price' => ['nullable', 'numeric', 'min:0'],
            'transactions.*.total_price' => ['nullable', 'numeric', 'min:0'],
            'transactions.*.updated_at' => ['required', 'date'],
            'transactions.*.deleted_at' => ['nullable', 'date'],
        ]);

        $user = $request->user();
        $warehouseId = $user->warehouse_id;

        $syncedItemUuids = [];
        $syncedTransUuids = [];

        DB::transaction(function () use ($validated, $warehouseId, $user, &$syncedItemUuids, &$syncedTransUuids) {
            foreach ($validated['items'] ?? [] as $itemData) {
                $incomingUpdatedAt = Carbon::parse($itemData['updated_at'])->utc();
                $incomingDeletedAt = ! empty($itemData['deleted_at']) ? Carbon::parse($itemData['deleted_at'])->utc() : null;
                $existing = Item::withTrashed()->where('uuid', $itemData['uuid'])->first();

                if (! $existing) {
                    $created = Item::create([
                        'uuid' => $itemData['uuid'],
                        'warehouse_id' => $warehouseId,
                        'type' => $itemData['type'],
                        'code' => $itemData['code'] ?? null,
                        'name' => $itemData['name'],
                        'unit' => $itemData['unit'] ?? null,
                        'notes' => $itemData['notes'] ?? null,
                        'category' => $itemData['category'] ?? null,
                        'latest_price' => $itemData['latest_price'] ?? 0,
                        'updated_at' => $incomingUpdatedAt,
                    ]);
                    if ($incomingDeletedAt) {
                        $created->forceFill(['deleted_at' => $incomingDeletedAt])->save();
                    }
                    $syncedItemUuids[] = $itemData['uuid'];
                } elseif ((int) $existing->warehouse_id === (int) $warehouseId) {
                    if ($incomingUpdatedAt->gt($existing->updated_at)) {
                        $wasDeleted = $existing->deleted_at !== null;
                        $existing->forceFill([
                            'type' => $itemData['type'],
                            'code' => $itemData['code'] ?? null,
                            'name' => $itemData['name'],
                            'unit' => $itemData['unit'] ?? null,
                            'notes' => $itemData['notes'] ?? null,
                            'category' => $itemData['category'] ?? $existing->category ?? null,
                            'latest_price' => $itemData['latest_price'] ?? $existing->latest_price ?? 0,
                            'updated_at' => $incomingUpdatedAt,
                            'deleted_at' => $incomingDeletedAt,
                        ])->save();

                        if (! $wasDeleted && $incomingDeletedAt !== null) {
                            WarehouseLog::create([
                                'warehouse_id' => $warehouseId,
                                'user_id' => $user->id,
                                'action' => 'item_deleted',
                                'target_uuid' => $existing->uuid,
                                'summary' => "Hapus barang: {$existing->name}",
                                'created_at' => $incomingUpdatedAt,
                            ]);
                        }
                    }
                    $syncedItemUuids[] = $itemData['uuid'];
                }
            }

            foreach ($validated['transactions'] ?? [] as $transData) {
                $ts = Carbon::parse($transData['updated_at'])->utc();
                $deletedAt = ! empty($transData['deleted_at']) ? Carbon::parse($transData['deleted_at'])->utc() : null;
                $existingTrans = StockTransaction::withTrashed()->where('uuid', $transData['uuid'])->first();

                if (! $existingTrans) {
                    DB::table('stock_transactions')->insertOrIgnore([
                        'uuid' => $transData['uuid'],
                        'warehouse_id' => $warehouseId,
                        'item_uuid' => $transData['item_uuid'],
                        'bulk_group_uuid' => $transData['bulk_group_uuid'] ?? null,
                        'date' => $transData['date'],
                        'description' => $transData['description'],
                        'distribution' => $transData['distribution'] ?? null,
                        'exp' => $transData['exp'] ?? null,
                        'batch_no' => $transData['batch_no'] ?? null,
                        'notes' => $transData['notes'] ?? null,
                        'in_qty' => $transData['in_qty'],
                        'out_qty' => $transData['out_qty'],
                        'unit_price' => $transData['unit_price'] ?? 0,
                        'total_price' => $transData['total_price'] ?? 0,
                        'user_id' => $user->id,
                        'created_at' => $ts,
                        'updated_at' => $ts,
                        'deleted_at' => $deletedAt,
                    ]);
                    $syncedTransUuids[] = $transData['uuid'];
                } elseif ((int) $existingTrans->warehouse_id === (int) $warehouseId) {
                    if ($ts->gt($existingTrans->updated_at)) {
                        $wasDeleted = $existingTrans->deleted_at !== null;
                        $bulkGroupUuid = array_key_exists('bulk_group_uuid', $transData)
                            ? $transData['bulk_group_uuid']
                            : $existingTrans->bulk_group_uuid;
                        $existingTrans->forceFill([
                            'bulk_group_uuid' => $bulkGroupUuid,
                            'date' => $transData['date'],
                            'description' => $transData['description'],
                            'distribution' => $transData['distribution'] ?? null,
                            'exp' => $transData['exp'] ?? null,
                            'batch_no' => $transData['batch_no'] ?? null,
                            'notes' => $transData['notes'] ?? null,
                            'in_qty' => $transData['in_qty'],
                            'out_qty' => $transData['out_qty'],
                            'unit_price' => $transData['unit_price'] ?? $existingTrans->unit_price ?? 0,
                            'total_price' => $transData['total_price'] ?? $existingTrans->total_price ?? 0,
                            'updated_at' => $ts,
                            'deleted_at' => $deletedAt,
                        ])->save();

                        WarehouseLog::create([
                            'warehouse_id' => $warehouseId,
                            'user_id' => $user->id,
                            'action' => (! $wasDeleted && $deletedAt !== null) ? 'trans_deleted' : 'trans_edited',
                            'target_uuid' => $existingTrans->uuid,
                            'summary' => ((! $wasDeleted && $deletedAt !== null) ? 'Hapus' : 'Edit')
                                ." transaksi: {$transData['description']} ({$transData['date']})",
                            'created_at' => $ts,
                        ]);
                    }
                    $syncedTransUuids[] = $transData['uuid'];
                }
            }
        });

        return response()->json([
            'synced_item_uuids' => $syncedItemUuids,
            'synced_transaction_uuids' => $syncedTransUuids,
            'server_time' => now()->utc()->toIso8601String(),
        ]);
    }

    public function pull(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'since' => ['nullable', 'date'],
            'per_page' => ['nullable', 'integer', 'min:1', 'max:100'],
        ]);

        $warehouseId = $request->user()->warehouse_id;
        $perPage = (int) ($validated['per_page'] ?? 50);
        $since = isset($validated['since']) ? Carbon::parse($validated['since'])->utc() : null;

        $itemsQuery = Item::withTrashed()
            ->where('warehouse_id', $warehouseId)
            ->orderBy('updated_at');

        $transQuery = StockTransaction::withTrashed()
            ->with('user:id,username')
            ->where('warehouse_id', $warehouseId)
            ->orderBy('updated_at');

        if ($since) {
            $itemsQuery->where('updated_at', '>', $since);
            $transQuery->where('updated_at', '>', $since);
        }

        $items = $itemsQuery->paginate($perPage, ['*'], 'items_page');
        $transactions = $transQuery->paginate($perPage, ['*'], 'transactions_page');

        $serializedTransactions = collect($transactions->items())->map(function (StockTransaction $tr) {
            $data = $tr->toArray();
            $data['username'] = $tr->user?->username;
            unset($data['user']);

            return $data;
        })->all();

        return response()->json([
            'items' => $items->items(),
            'transactions' => $serializedTransactions,
            'has_more' => $items->hasMorePages() || $transactions->hasMorePages(),
            'server_time' => now()->utc()->toIso8601String(),
        ]);
    }
}
