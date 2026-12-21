<?php

namespace Tests\Feature;

use App\Models\User;
use App\Models\Warehouse;
use App\Models\WebSession;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;
use Tests\TestCase;

class StockcardCommandsTest extends TestCase
{
    use RefreshDatabase;

    public function test_create_warehouse_command(): void
    {
        $this->artisan('stockcard:create-warehouse', [
            'code' => 'WH-CLI',
            'name' => 'Gudang CLI',
            '--key' => 'secret-wh-key',
        ])->assertSuccessful();

        $warehouse = Warehouse::where('code', 'WH-CLI')->first();
        $this->assertNotNull($warehouse);
        $this->assertSame('Gudang CLI', $warehouse->name);
        $this->assertTrue(Hash::check('secret-wh-key', $warehouse->warehouse_key));

        // Duplicate code fails
        $this->artisan('stockcard:create-warehouse', [
            'code' => 'WH-CLI',
            '--key' => 'another-key',
        ])->assertFailed();
    }

    public function test_reset_password_and_revoke_tokens_commands(): void
    {
        $warehouse = Warehouse::create([
            'code' => 'WH-01',
            'name' => 'Gudang 1',
            'warehouse_key' => Hash::make('wh-key'),
        ]);

        $user = User::create([
            'warehouse_id' => $warehouse->id,
            'username' => 'budi',
            'name' => 'budi',
            'password' => 'old-password',
        ]);

        $user->createToken('desktop-1');

        WebSession::create([
            'warehouse_id' => $warehouse->id,
            'user_id' => $user->id,
            'session_token_hash' => hash('sha256', Str::random(48)),
            'device_label' => 'HP Budi',
            'ip_address' => '127.0.0.1',
            'last_active_at' => now(),
        ]);

        $this->artisan('stockcard:reset-password', [
            'warehouse' => 'WH-01',
            'username' => 'budi',
            '--password' => 'new-secret-99',
            '--revoke-tokens' => true,
        ])->assertSuccessful();

        $user->refresh();
        $this->assertTrue(Hash::check('new-secret-99', $user->password));
        $this->assertSame(0, $user->tokens()->count());
        $this->assertSame(
            0,
            WebSession::where('user_id', $user->id)->whereNull('revoked_at')->count()
        );

        // Revoke command works standalone for a user
        $user->createToken('desktop-2');
        $this->artisan('stockcard:revoke-tokens', [
            'warehouse' => 'WH-01',
            'username' => 'budi',
        ])->assertSuccessful();

        $this->assertSame(0, $user->tokens()->count());
    }
}
