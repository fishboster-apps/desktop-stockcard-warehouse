<?php

namespace Tests\Feature;

use App\Http\Middleware\EnsureActiveWebSession;
use App\Models\User;
use App\Models\Warehouse;
use App\Models\WebSession;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;
use Tests\TestCase;

class WebPwaSyncTest extends TestCase
{
    use RefreshDatabase;

    private Warehouse $warehouse;
    private User $user;
    private string $rawCookie;
    private WebSession $session;

    protected function setUp(): void
    {
        parent::setUp();

        $this->warehouse = Warehouse::create([
            'code' => 'WH-PWA',
            'warehouse_key' => Hash::make('wh-key'),
            'name' => 'Gudang PWA',
        ]);

        $this->user = User::create([
            'warehouse_id' => $this->warehouse->id,
            'username' => 'staff',
            'name' => 'Staff Gudang',
            'password' => 'secret123',
        ]);

        $this->rawCookie = Str::random(48);

        $this->session = WebSession::create([
            'warehouse_id' => $this->warehouse->id,
            'user_id' => $this->user->id,
            'session_token_hash' => hash('sha256', $this->rawCookie),
            'device_label' => 'Chrome Android',
            'ip_address' => '127.0.0.1',
            'last_active_at' => now(),
        ]);

        $this->withCredentials();
    }

    public function test_web_api_session_returns_warehouse_and_user_info(): void
    {
        $this->withCookie(EnsureActiveWebSession::COOKIE_NAME, $this->rawCookie)
            ->getJson('/web-api/session')
            ->assertOk()
            ->assertJsonPath('warehouse.code', 'WH-PWA')
            ->assertJsonPath('user.username', 'staff')
            ->assertJsonStructure(['device_label', 'last_active_at', 'expires_at']);
    }

    public function test_web_api_sync_push_and_pull_work_with_web_session_cookie(): void
    {
        $itemUuid = (string) Str::uuid();
        $transUuid = (string) Str::uuid();
        $now = now()->toIso8601String();

        $this->withCookie(EnsureActiveWebSession::COOKIE_NAME, $this->rawCookie)
            ->postJson('/web-api/sync/push', [
                'items' => [[
                    'uuid' => $itemUuid,
                    'type' => 'RAW_MATERIAL',
                    'code' => 'BB-01',
                    'name' => 'Gula Pasir',
                    'unit' => 'kg',
                    'latest_price' => 15000,
                    'updated_at' => $now,
                ]],
                'transactions' => [[
                    'uuid' => $transUuid,
                    'item_uuid' => $itemUuid,
                    'date' => '2026-12-08',
                    'description' => 'Stok Awal',
                    'in_qty' => 10,
                    'out_qty' => 0,
                    'unit_price' => 15000,
                    'total_price' => 150000,
                    'updated_at' => $now,
                ]],
            ])
            ->assertOk();

        $this->withCookie(EnsureActiveWebSession::COOKIE_NAME, $this->rawCookie)
            ->getJson('/web-api/sync/pull')
            ->assertOk()
            ->assertJsonPath('items.0.uuid', $itemUuid)
            ->assertJsonPath('transactions.0.uuid', $transUuid);
    }

    public function test_revoked_web_session_returns_401_on_web_api(): void
    {
        $this->session->revoke();

        $this->withCookie(EnsureActiveWebSession::COOKIE_NAME, $this->rawCookie)
            ->getJson('/web-api/session')
            ->assertStatus(401);

        $this->withCookie(EnsureActiveWebSession::COOKIE_NAME, $this->rawCookie)
            ->postJson('/web-api/sync/push', ['items' => [], 'transactions' => []])
            ->assertStatus(401);
    }
}
