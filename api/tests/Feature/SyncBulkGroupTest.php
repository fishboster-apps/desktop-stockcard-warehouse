<?php

namespace Tests\Feature;

use App\Http\Middleware\EnsureActiveWebSession;
use App\Models\StockTransaction;
use App\Models\User;
use App\Models\Warehouse;
use App\Models\WebSession;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;
use Tests\TestCase;

class SyncBulkGroupTest extends TestCase
{
    use RefreshDatabase;

    private string $addressKey = 'test-address-key';

    protected function setUp(): void
    {
        parent::setUp();
        config(['stockcard.address_key_hash' => Hash::make($this->addressKey)]);
    }

    private function createWarehouseAndUser(string $whCode = 'WH-01', string $username = 'budi'): array
    {
        $warehouse = Warehouse::create([
            'code' => $whCode,
            'name' => "Gudang {$whCode}",
            'warehouse_key' => Hash::make('wh-key'),
        ]);

        $user = User::create([
            'warehouse_id' => $warehouse->id,
            'username' => $username,
            'name' => $username,
            'email' => "{$username}@example.test",
            'password' => Hash::make('secret123'),
        ]);

        $token = $user->createToken('desktop-test')->plainTextToken;

        return [$warehouse, $user, $token];
    }

    public function test_push_stores_bulk_group_uuid_and_null_for_single_transaction(): void
    {
        [, , $token] = $this->createWarehouseAndUser('WH-01', 'budi');

        $itemUuid = (string) Str::uuid();
        $bulkGroupUuid = (string) Str::uuid();
        $tBulk1 = (string) Str::uuid();
        $tBulk2 = (string) Str::uuid();
        $tSingle = (string) Str::uuid();
        $ts = '2026-12-23T10:00:00Z';

        $res = $this->withHeaders([
            'X-Address-Key' => $this->addressKey,
            'Authorization' => "Bearer {$token}",
        ])->postJson('/api/v1/sync/push', [
            'items' => [[
                'uuid' => $itemUuid,
                'type' => 'FINISHED_GOODS',
                'code' => 'FG-01',
                'name' => 'Produk A',
                'unit' => 'pcs',
                'updated_at' => $ts,
            ]],
            'transactions' => [
                [
                    'uuid' => $tBulk1,
                    'item_uuid' => $itemUuid,
                    'bulk_group_uuid' => $bulkGroupUuid,
                    'date' => '2026-12-23',
                    'description' => 'Massal 1',
                    'in_qty' => 5,
                    'out_qty' => 0,
                    'updated_at' => $ts,
                ],
                [
                    'uuid' => $tBulk2,
                    'item_uuid' => $itemUuid,
                    'bulk_group_uuid' => $bulkGroupUuid,
                    'date' => '2026-12-23',
                    'description' => 'Massal 2',
                    'in_qty' => 10,
                    'out_qty' => 0,
                    'updated_at' => $ts,
                ],
                [
                    'uuid' => $tSingle,
                    'item_uuid' => $itemUuid,
                    'date' => '2026-12-23',
                    'description' => 'Satuan',
                    'in_qty' => 2,
                    'out_qty' => 0,
                    'updated_at' => $ts,
                ],
            ],
        ]);

        $res->assertOk();

        $this->assertSame($bulkGroupUuid, StockTransaction::find($tBulk1)->bulk_group_uuid);
        $this->assertSame($bulkGroupUuid, StockTransaction::find($tBulk2)->bulk_group_uuid);
        $this->assertNull(StockTransaction::find($tSingle)->bulk_group_uuid);
    }

    public function test_update_without_bulk_group_uuid_preserves_existing_value(): void
    {
        [, , $token] = $this->createWarehouseAndUser('WH-01', 'budi');

        $itemUuid = (string) Str::uuid();
        $bulkGroupUuid = (string) Str::uuid();
        $transUuid = (string) Str::uuid();

        $this->withHeaders([
            'X-Address-Key' => $this->addressKey,
            'Authorization' => "Bearer {$token}",
        ])->postJson('/api/v1/sync/push', [
            'items' => [[
                'uuid' => $itemUuid,
                'type' => 'FINISHED_GOODS',
                'code' => 'FG-01',
                'name' => 'Produk A',
                'updated_at' => '2026-12-23T10:00:00Z',
            ]],
            'transactions' => [[
                'uuid' => $transUuid,
                'item_uuid' => $itemUuid,
                'bulk_group_uuid' => $bulkGroupUuid,
                'date' => '2026-12-23',
                'description' => 'Awal',
                'in_qty' => 5,
                'out_qty' => 0,
                'updated_at' => '2026-12-23T10:00:00Z',
            ]],
        ])->assertOk();

        // Older desktop client sends update WITHOUT bulk_group_uuid key
        $this->withHeaders([
            'X-Address-Key' => $this->addressKey,
            'Authorization' => "Bearer {$token}",
        ])->postJson('/api/v1/sync/push', [
            'transactions' => [[
                'uuid' => $transUuid,
                'item_uuid' => $itemUuid,
                'date' => '2026-12-23',
                'description' => 'Diubah client lama',
                'in_qty' => 8,
                'out_qty' => 0,
                'updated_at' => '2026-12-23T10:05:00Z',
            ]],
        ])->assertOk();

        $row = StockTransaction::find($transUuid);
        $this->assertSame('Diubah client lama', $row->description);
        $this->assertSame($bulkGroupUuid, $row->bulk_group_uuid);
    }

    public function test_pull_returns_bulk_group_uuid_and_read_only_username_on_api_and_web(): void
    {
        [$warehouse, $user, $token] = $this->createWarehouseAndUser('WH-01', 'sari');

        $itemUuid = (string) Str::uuid();
        $bulkGroupUuid = (string) Str::uuid();
        $transUuid = (string) Str::uuid();

        $this->withHeaders([
            'X-Address-Key' => $this->addressKey,
            'Authorization' => "Bearer {$token}",
        ])->postJson('/api/v1/sync/push', [
            'items' => [[
                'uuid' => $itemUuid,
                'type' => 'RAW_MATERIAL',
                'code' => 'RM-01',
                'name' => 'Gula',
                'updated_at' => '2026-12-23T10:00:00Z',
            ]],
            'transactions' => [[
                'uuid' => $transUuid,
                'item_uuid' => $itemUuid,
                'bulk_group_uuid' => $bulkGroupUuid,
                'date' => '2026-12-23',
                'description' => 'Masuk Bulk',
                'in_qty' => 25,
                'out_qty' => 0,
                'updated_at' => '2026-12-23T10:00:00Z',
            ]],
        ])->assertOk();

        // 1. Desktop API pull
        $apiRes = $this->withHeaders([
            'X-Address-Key' => $this->addressKey,
            'Authorization' => "Bearer {$token}",
        ])->getJson('/api/v1/sync/pull');

        $apiRes->assertOk();
        $apiTrans = $apiRes->json('transactions.0');
        $this->assertSame($bulkGroupUuid, $apiTrans['bulk_group_uuid']);
        $this->assertSame('sari', $apiTrans['username']);
        $this->assertArrayNotHasKey('user', $apiTrans);
        $this->assertArrayNotHasKey('password', $apiTrans);

        // 2. Mobile Web PWA pull
        $rawSessionToken = Str::random(48);
        WebSession::create([
            'warehouse_id' => $warehouse->id,
            'user_id' => $user->id,
            'session_token_hash' => hash('sha256', $rawSessionToken),
            'device_label' => 'Test Phone',
            'last_active_at' => now(),
        ]);

        $webRes = $this->withCredentials()
            ->withCookie(EnsureActiveWebSession::COOKIE_NAME, $rawSessionToken)
            ->getJson('/web-api/sync/pull');

        $webRes->assertOk();
        $webTrans = $webRes->json('transactions.0');
        $this->assertSame($bulkGroupUuid, $webTrans['bulk_group_uuid']);
        $this->assertSame('sari', $webTrans['username']);
        $this->assertArrayNotHasKey('user', $webTrans);
    }

    public function test_invalid_bulk_group_uuid_returns_422(): void
    {
        [, , $token] = $this->createWarehouseAndUser('WH-01', 'budi');

        $res = $this->withHeaders([
            'X-Address-Key' => $this->addressKey,
            'Authorization' => "Bearer {$token}",
        ])->postJson('/api/v1/sync/push', [
            'transactions' => [[
                'uuid' => (string) Str::uuid(),
                'item_uuid' => (string) Str::uuid(),
                'bulk_group_uuid' => 'bukan-uuid-valid',
                'date' => '2026-12-23',
                'description' => 'Invalid',
                'in_qty' => 1,
                'out_qty' => 0,
                'updated_at' => '2026-12-23T10:00:00Z',
            ]],
        ]);

        $res->assertStatus(422)
            ->assertJsonValidationErrors(['transactions.0.bulk_group_uuid']);
    }
}
