<?php

namespace Tests\Feature;

use App\Models\Warehouse;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Route;
use Tests\TestCase;

class SecurityMiddlewareTest extends TestCase
{
    use RefreshDatabase;

    protected function setUp(): void
    {
        parent::setUp();

        config(['stockcard.address_key_hash' => Hash::make('secret-addr-key')]);

        Route::middleware(['address.key', 'throttle:stockcard-api'])
            ->get('/api/v1/_test-address', fn () => response()->json(['ok' => true]));

        Route::middleware(['address.key', 'warehouse.key'])
            ->post('/api/v1/_test-warehouse', fn () => response()->json(['ok' => true]));
    }

    public function test_missing_or_invalid_address_key_returns_401(): void
    {
        $this->getJson('/api/v1/_test-address')->assertStatus(401);

        $this->withHeader('X-Address-Key', 'wrong-key')
            ->getJson('/api/v1/_test-address')
            ->assertStatus(401);

        $this->withHeader('X-Address-Key', 'secret-addr-key')
            ->getJson('/api/v1/_test-address')
            ->assertOk()
            ->assertJson(['ok' => true]);
    }

    public function test_invalid_warehouse_key_returns_403(): void
    {
        Warehouse::create([
            'code' => 'WH-01',
            'warehouse_key' => Hash::make('wh-secret'),
            'name' => 'Gudang Utama',
        ]);

        $this->withHeader('X-Address-Key', 'secret-addr-key')
            ->postJson('/api/v1/_test-warehouse', [
                'warehouse' => 'WH-01',
                'warehouse_key' => 'wrong-wh-key',
            ])
            ->assertStatus(403);

        $this->withHeader('X-Address-Key', 'secret-addr-key')
            ->postJson('/api/v1/_test-warehouse', [
                'warehouse' => 'WH-01',
                'warehouse_key' => 'wh-secret',
            ])
            ->assertOk()
            ->assertJson(['ok' => true]);
    }
}
