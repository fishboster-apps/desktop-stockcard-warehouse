<?php

namespace Tests\Feature;

use App\Models\Item;
use App\Models\Warehouse;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;
use Tests\TestCase;

class WarehouseAuditAndRestoreTest extends TestCase
{
    use RefreshDatabase;

    private string $addressKey = 'test-address-key';

    protected function setUp(): void
    {
        parent::setUp();
        config(['stockcard.address_key_hash' => Hash::make($this->addressKey)]);
    }

    public function test_soft_delete_logs_audit_and_restore_recovers_item(): void
    {
        Warehouse::create([
            'code' => 'WH-01',
            'warehouse_key' => Hash::make('wh-key'),
            'name' => 'Gudang 1',
        ]);

        $token = $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/register', [
                'warehouse' => 'WH-01',
                'warehouse_key' => 'wh-key',
                'username' => 'admin1',
                'password' => 'secret123',
            ])->json('access_token');

        $headers = [
            'X-Address-Key' => $this->addressKey,
            'Authorization' => "Bearer {$token}",
        ];

        $itemUuid = (string) Str::uuid();
        $this->withHeaders($headers)->postJson('/api/v1/sync/push', [
            'items' => [[
                'uuid' => $itemUuid,
                'type' => 'FINISHED_GOODS',
                'code' => 'FG-01',
                'name' => 'Barang Test',
                'unit' => 'pcs',
                'updated_at' => '2026-12-04T01:00:00Z',
            ]],
        ])->assertOk();

        // Soft delete item via push
        $this->withHeaders($headers)->postJson('/api/v1/sync/push', [
            'items' => [[
                'uuid' => $itemUuid,
                'type' => 'FINISHED_GOODS',
                'code' => 'FG-01',
                'name' => 'Barang Test',
                'unit' => 'pcs',
                'updated_at' => '2026-12-04T02:00:00Z',
                'deleted_at' => '2026-12-04T02:00:00Z',
            ]],
        ])->assertOk();

        $this->assertSoftDeleted('items', ['uuid' => $itemUuid]);

        // Trash lists the deleted item
        $this->withHeaders($headers)->getJson('/api/v1/warehouse/trash')
            ->assertOk()
            ->assertJsonCount(1, 'items');

        // Restore item
        $this->withHeaders($headers)->postJson('/api/v1/warehouse/restore', [
            'type' => 'item',
            'uuid' => $itemUuid,
        ])->assertOk();

        $this->assertNotSoftDeleted('items', ['uuid' => $itemUuid]);

        // Logs contain item_deleted and item_restored
        $this->withHeaders($headers)->getJson('/api/v1/warehouse/logs')
            ->assertOk()
            ->assertJsonCount(2, 'logs')
            ->assertJsonPath('logs.0.action', 'item_restored')
            ->assertJsonPath('logs.1.action', 'item_deleted');
    }
}
