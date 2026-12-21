<?php

namespace Tests\Feature;

use App\Models\Warehouse;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Hash;
use Tests\TestCase;

class AuthTest extends TestCase
{
    use RefreshDatabase;

    private string $addressKey = 'test-address-key';

    protected function setUp(): void
    {
        parent::setUp();
        config(['stockcard.address_key_hash' => Hash::make($this->addressKey)]);
    }

    public function test_user_can_register_and_login_in_warehouse(): void
    {
        Warehouse::create([
            'code' => 'WH-01',
            'warehouse_key' => Hash::make('wh-key-1'),
            'name' => 'Gudang Utama',
        ]);

        // Register
        $regResponse = $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/register', [
                'warehouse' => 'WH-01',
                'warehouse_key' => 'wh-key-1',
                'username' => 'budi',
                'password' => 'secret123',
            ]);

        $regResponse->assertCreated()
            ->assertJsonStructure(['access_token', 'token_type', 'user' => ['id', 'username'], 'warehouse' => ['id', 'code', 'name']])
            ->assertJsonPath('user.username', 'budi')
            ->assertJsonPath('warehouse.code', 'WH-01');

        // Duplicate username in same warehouse rejected (422)
        $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/register', [
                'warehouse' => 'WH-01',
                'warehouse_key' => 'wh-key-1',
                'username' => 'budi',
                'password' => 'secret123',
            ])
            ->assertStatus(422);

        // Login success
        $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/login', [
                'warehouse' => 'WH-01',
                'warehouse_key' => 'wh-key-1',
                'username' => 'budi',
                'password' => 'secret123',
            ])
            ->assertOk()
            ->assertJsonStructure(['access_token', 'token_type', 'user', 'warehouse']);

        // Login wrong password -> 401
        $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/login', [
                'warehouse' => 'WH-01',
                'warehouse_key' => 'wh-key-1',
                'username' => 'budi',
                'password' => 'wrong-pass',
            ])
            ->assertStatus(401);
    }

    public function test_same_username_allowed_in_different_warehouses(): void
    {
        Warehouse::create([
            'code' => 'WH-01',
            'warehouse_key' => Hash::make('wh-key-1'),
            'name' => 'Gudang 1',
        ]);
        Warehouse::create([
            'code' => 'WH-02',
            'warehouse_key' => Hash::make('wh-key-2'),
            'name' => 'Gudang 2',
        ]);

        $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/register', [
                'warehouse' => 'WH-01',
                'warehouse_key' => 'wh-key-1',
                'username' => 'admin',
                'password' => 'secret123',
            ])
            ->assertCreated();

        $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/register', [
                'warehouse' => 'WH-02',
                'warehouse_key' => 'wh-key-2',
                'username' => 'admin',
                'password' => 'secret123',
            ])
            ->assertCreated();
    }

    public function test_register_rejects_unknown_warehouse_when_auto_create_disabled(): void
    {
        config(['stockcard.allow_auto_create_warehouse' => false]);

        $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/register', [
                'warehouse' => 'WH-BLOCKED',
                'warehouse_key' => 'auto-secret',
                'username' => 'owner',
                'password' => 'secret123',
            ])
            ->assertStatus(403);

        $this->assertDatabaseMissing('warehouses', ['code' => 'WH-BLOCKED']);
    }

    public function test_register_auto_creates_new_warehouse_and_validates_key_for_subsequent_users(): void
    {
        config(['stockcard.allow_auto_create_warehouse' => true]);

        $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/register', [
                'warehouse' => 'WH-AUTO',
                'warehouse_key' => 'auto-secret',
                'username' => 'owner',
                'password' => 'secret123',
            ])
            ->assertCreated()
            ->assertJsonPath('warehouse.code', 'WH-AUTO');

        $this->assertDatabaseHas('warehouses', ['code' => 'WH-AUTO']);

        // Second user with wrong warehouse_key -> 403
        $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/register', [
                'warehouse' => 'WH-AUTO',
                'warehouse_key' => 'wrong-secret',
                'username' => 'staff',
                'password' => 'secret123',
            ])
            ->assertStatus(403);
    }

    public function test_auth_endpoints_are_rate_limited_strictly(): void
    {
        Warehouse::create([
            'code' => 'WH-RL',
            'warehouse_key' => Hash::make('wh-key-1'),
            'name' => 'Gudang RL',
        ]);

        for ($i = 0; $i < 10; $i++) {
            $this->withHeader('X-Address-Key', $this->addressKey)
                ->postJson('/api/v1/auth/login', [
                    'warehouse' => 'WH-RL',
                    'warehouse_key' => 'wh-key-1',
                    'username' => 'nonexistent',
                    'password' => 'wrong-pass',
                ])
                ->assertStatus(401);
        }

        $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/auth/login', [
                'warehouse' => 'WH-RL',
                'warehouse_key' => 'wh-key-1',
                'username' => 'nonexistent',
                'password' => 'wrong-pass',
            ])
            ->assertStatus(429);
    }
}
