<?php

namespace Tests\Feature;

use App\Models\User;
use App\Models\Warehouse;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;
use Laravel\Sanctum\Sanctum;
use Tests\TestCase;

class SyncPriceTest extends TestCase
{
    use RefreshDatabase;

    private function actingAsWarehouseUser(): User
    {
        config(['stockcard.address_key_hash' => Hash::make('test-addr-key')]);

        $warehouse = Warehouse::create([
            'code' => 'WH-TEST',
            'name' => 'Warehouse Test',
            'warehouse_key' => Hash::make('wh-key'),
        ]);

        $user = User::create([
            'name' => 'Tester',
            'email' => 'tester@example.com',
            'username' => 'tester',
            'password' => Hash::make('secret'),
            'warehouse_id' => $warehouse->id,
        ]);

        Sanctum::actingAs($user);

        return $user;
    }

    public function test_v3_push_and_pull_preserves_price_fields(): void
    {
        $this->actingAsWarehouseUser();

        $itemUuid = (string) Str::uuid();
        $transUuid = (string) Str::uuid();
        $now = now()->utc()->toIso8601String();

        $pushRes = $this->withHeaders(['X-Address-Key' => 'test-addr-key'])
            ->postJson('/api/v1/sync/push', [
                'items' => [[
                    'uuid' => $itemUuid,
                    'type' => 'RAW_MATERIAL',
                    'code' => 'RM-10',
                    'name' => 'Gula',
                    'unit' => 'kg',
                    'latest_price' => 15000,
                    'updated_at' => $now,
                ]],
                'transactions' => [[
                    'uuid' => $transUuid,
                    'item_uuid' => $itemUuid,
                    'date' => '2026-12-05',
                    'description' => 'Keluar Produksi',
                    'in_qty' => 0,
                    'out_qty' => 2,
                    'unit_price' => 15000,
                    'total_price' => 30000,
                    'updated_at' => $now,
                ]],
            ]);

        $pushRes->assertOk()
            ->assertJsonPath('synced_item_uuids.0', $itemUuid)
            ->assertJsonPath('synced_transaction_uuids.0', $transUuid);

        $pullRes = $this->withHeaders(['X-Address-Key' => 'test-addr-key'])
            ->getJson('/api/v1/sync/pull');

        $pullRes->assertOk()
            ->assertJsonPath('items.0.latest_price', 15000)
            ->assertJsonPath('transactions.0.unit_price', 15000)
            ->assertJsonPath('transactions.0.total_price', 30000);
    }

    public function test_v2_push_without_price_fields_defaults_to_zero(): void
    {
        $this->actingAsWarehouseUser();

        $itemUuid = (string) Str::uuid();
        $transUuid = (string) Str::uuid();
        $now = now()->utc()->toIso8601String();

        $pushRes = $this->withHeaders(['X-Address-Key' => 'test-addr-key'])
            ->postJson('/api/v1/sync/push', [
                'items' => [[
                    'uuid' => $itemUuid,
                    'type' => 'FINISHED_GOODS',
                    'name' => 'Produk Lama',
                    'updated_at' => $now,
                ]],
                'transactions' => [[
                    'uuid' => $transUuid,
                    'item_uuid' => $itemUuid,
                    'date' => '2026-12-05',
                    'description' => 'Masuk Lama',
                    'in_qty' => 5,
                    'out_qty' => 0,
                    'updated_at' => $now,
                ]],
            ]);

        $pushRes->assertOk();

        $pullRes = $this->withHeaders(['X-Address-Key' => 'test-addr-key'])
            ->getJson('/api/v1/sync/pull');

        $pullRes->assertOk()
            ->assertJsonPath('items.0.latest_price', 0)
            ->assertJsonPath('transactions.0.unit_price', 0)
            ->assertJsonPath('transactions.0.total_price', 0);
    }
}
