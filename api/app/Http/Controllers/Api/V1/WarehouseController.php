<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Models\Item;
use App\Models\StockTransaction;
use App\Models\User;
use App\Models\WarehouseLog;
use App\Models\WebSession;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class WarehouseController extends Controller
{
    public function logs(Request $request): JsonResponse
    {
        $warehouseId = $request->user()->warehouse_id;
        $limit = min(100, max(1, (int) $request->query('limit', 50)));

        $logs = WarehouseLog::with('user:id,username')
            ->where('warehouse_id', $warehouseId)
            ->orderByDesc('id')
            ->limit($limit)
            ->get()
            ->map(fn (WarehouseLog $log) => [
                'id' => $log->id,
                'action' => $log->action,
                'target_uuid' => $log->target_uuid,
                'summary' => $log->summary,
                'username' => $log->user?->username ?? 'system',
                'created_at' => $log->created_at?->toIso8601String(),
            ]);

        return response()->json(['logs' => $logs]);
    }

    public function users(Request $request): JsonResponse
    {
        $warehouseId = $request->user()->warehouse_id;
        $cutoff = now()->subDays(30);

        $users = User::where('warehouse_id', $warehouseId)
            ->orderBy('username')
            ->get(['id', 'username', 'name', 'created_at'])
            ->map(function (User $u) use ($warehouseId, $cutoff) {
                $activeTokens = $u->tokens()->count();
                $activeWebSessions = WebSession::where('warehouse_id', $warehouseId)
                    ->where('user_id', $u->id)
                    ->whereNull('revoked_at')
                    ->where('last_active_at', '>=', $cutoff)
                    ->count();

                return [
                    'id' => $u->id,
                    'username' => $u->username,
                    'name' => $u->name,
                    'created_at' => $u->created_at?->toIso8601String(),
                    'active_tokens_count' => $activeTokens,
                    'active_web_sessions_count' => $activeWebSessions,
                ];
            });

        return response()->json(['users' => $users]);
    }

    public function trash(Request $request): JsonResponse
    {
        $warehouseId = $request->user()->warehouse_id;

        $items = Item::onlyTrashed()
            ->where('warehouse_id', $warehouseId)
            ->orderByDesc('deleted_at')
            ->limit(50)
            ->get(['uuid', 'type', 'code', 'name', 'unit', 'deleted_at']);

        $transactions = StockTransaction::onlyTrashed()
            ->where('warehouse_id', $warehouseId)
            ->orderByDesc('deleted_at')
            ->limit(50)
            ->get(['uuid', 'item_uuid', 'date', 'description', 'in_qty', 'out_qty', 'deleted_at']);

        return response()->json([
            'items' => $items,
            'transactions' => $transactions,
        ]);
    }

    public function restore(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'type' => ['required', 'in:item,transaction'],
            'uuid' => ['required', 'uuid'],
        ]);

        $user = $request->user();
        $warehouseId = $user->warehouse_id;
        $nowUtc = now()->utc();

        if ($validated['type'] === 'item') {
            $item = Item::onlyTrashed()
                ->where('warehouse_id', $warehouseId)
                ->where('uuid', $validated['uuid'])
                ->first();

            if (! $item) {
                return response()->json(['message' => 'Item not found in trash.'], Response::HTTP_NOT_FOUND);
            }

            $item->forceFill(['deleted_at' => null, 'updated_at' => $nowUtc])->save();
            WarehouseLog::create([
                'warehouse_id' => $warehouseId,
                'user_id' => $user->id,
                'action' => 'item_restored',
                'target_uuid' => $item->uuid,
                'summary' => "Pulihkan barang: {$item->name}",
                'created_at' => $nowUtc,
            ]);

            return response()->json(['message' => 'Item restored.', 'uuid' => $item->uuid]);
        }

        $trans = StockTransaction::onlyTrashed()
            ->where('warehouse_id', $warehouseId)
            ->where('uuid', $validated['uuid'])
            ->first();

        if (! $trans) {
            return response()->json(['message' => 'Transaction not found in trash.'], Response::HTTP_NOT_FOUND);
        }

        $trans->forceFill(['deleted_at' => null, 'updated_at' => $nowUtc])->save();
        WarehouseLog::create([
            'warehouse_id' => $warehouseId,
            'user_id' => $user->id,
            'action' => 'trans_restored',
            'target_uuid' => $trans->uuid,
            'summary' => "Pulihkan transaksi: {$trans->description} ({$trans->date})",
            'created_at' => $nowUtc,
        ]);

        return response()->json(['message' => 'Transaction restored.', 'uuid' => $trans->uuid]);
    }
}
