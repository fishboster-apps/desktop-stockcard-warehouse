<?php

namespace Tests\Feature;

use App\Models\Item;
use App\Models\Warehouse;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;
use Tests\TestCase;

class SyncTest extends TestCase
{
    use RefreshDatabase;

    private string $addressKey = 'test-address-key';

    protected function setUp(): void
    {
        parent::setUp();
        config(['stockcard.address_key_hash' => Hash::make($this->addressKey)]);
    }

    private function registerAndGetToken(string $whCode, string $whKey, string $username): string
    {
        Warehouse::firstOrCreate(
            ['code' => $whCode],
            ['warehouse_key' => Hash::make($whKey), 'name' => $whCode]
        );

        $res = $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/register', [
                'warehouse' => $whCode,
                'warehouse_key' => $whKey,
                'username' => $username,
                'password' => 'secret123',
            ]);

        return $res->json('access_token');
    }

    public function test_push_is_idempotent_and_pull_returns_warehouse_data(): void
    {
        $token = $this->registerAndGetToken('WH-01', 'wh-key-1', 'staff1');

        $itemUuid = (string) Str::uuid();
        $transUuid = (string) Str::uuid();
        $ts = '2026-12-03T10:00:00Z';

        $payload = [
            'items' => [[
                'uuid' => $itemUuid,
                'type' => 'FINISHED_GOODS',
                'code' => 'FG-01',
                'name' => 'Produk A',
                'unit' => 'pcs',
                'updated_at' => $ts,
            ]],
            'transactions' => [[
                'uuid' => $transUuid,
                'item_uuid' => $itemUuid,
                'date' => '2026-12-03',
                'description' => 'Stok awal',
                'in_qty' => 25,
                'out_qty' => 0,
                'updated_at' => $ts,
            ]],
        ];

        // First push
        $this->withHeaders([
            'X-Address-Key' => $this->addressKey,
            'Authorization' => "Bearer {$token}",
        ])->postJson('/api/v1/sync/push', $payload)
            ->assertOk()
            ->assertJsonPath('synced_item_uuids.0', $itemUuid)
            ->assertJsonPath('synced_transaction_uuids.0', $transUuid);

        // Retry same push -> idempotent, no duplicate
        $this->withHeaders([
            'X-Address-Key' => $this->addressKey,
            'Authorization' => "Bearer {$token}",
        ])->postJson('/api/v1/sync/push', $payload)
            ->assertOk();

        $this->assertDatabaseCount('items', 1);
        $this->assertDatabaseCount('stock_transactions', 1);

        // Last-Write-Wins: older timestamp does not overwrite newer name
        $this->withHeaders([
            'X-Address-Key' => $this->addressKey,
            'Authorization' => "Bearer {$token}",
        ])->postJson('/api/v1/sync/push', [
            'items' => [[
                'uuid' => $itemUuid,
                'type' => 'FINISHED_GOODS',
                'code' => 'FG-01',
                'name' => 'Produk A (Old)',
                'unit' => 'pcs',
                'updated_at' => '2026-12-03T09:00:00Z',
            ]],
        ])->assertOk();

        $this->assertSame('Produk A', Item::find($itemUuid)->name);

        // Initial pull (no since)
        $pullRes = $this->withHeaders([
            'X-Address-Key' => $this->addressKey,
            'Authorization' => "Bearer {$token}",
        ])->getJson('/api/v1/sync/pull');

        $pullRes->assertOk()
            ->assertJsonCount(1, 'items')
            ->assertJsonCount(1, 'transactions')
            ->assertJsonPath('has_more', false);
    }
}
