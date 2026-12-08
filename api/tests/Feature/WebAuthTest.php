<?php

namespace Tests\Feature;

use App\Http\Middleware\EnsureActiveWebSession;
use App\Models\User;
use App\Models\Warehouse;
use App\Models\WebPairingToken;
use App\Models\WebSession;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;
use Laravel\Sanctum\Sanctum;
use Tests\TestCase;

class WebAuthTest extends TestCase
{
    use RefreshDatabase;

    private string $addressKey = 'test-address-key';
    private Warehouse $warehouse;
    private User $user;

    protected function setUp(): void
    {
        parent::setUp();

        config(['stockcard.address_key_hash' => Hash::make($this->addressKey)]);

        $this->warehouse = Warehouse::create([
            'code' => 'WH-01',
            'warehouse_key' => Hash::make('wh-key-1'),
            'name' => 'Gudang Utama',
        ]);

        $this->user = User::create([
            'warehouse_id' => $this->warehouse->id,
            'username' => 'admin',
            'name' => 'Admin Gudang',
            'password' => 'secret123',
        ]);
    }

    public function test_root_shows_landing_page_and_app_without_session_returns_stealth_404(): void
    {
        $rootResponse = $this->get('/');
        $rootResponse->assertStatus(200);
        $rootResponse->assertSee('StockCard');
        $rootResponse->assertDontSee('/app');

        $appResponse = $this->get('/app');
        $appResponse->assertStatus(404);
        $appResponse->assertDontSee('Kartu Stok');
    }

    public function test_desktop_can_create_hashed_pairing_token_with_5_minute_expiry(): void
    {
        Sanctum::actingAs($this->user);

        $response = $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/web-auth/pairing-token');

        $response->assertCreated()
            ->assertJsonStructure(['pairing_url', 'expires_at']);

        $pairingUrl = $response->json('pairing_url');
        $plainToken = basename(parse_url($pairingUrl, PHP_URL_PATH));

        $this->assertDatabaseCount('web_pairing_tokens', 1);
        $record = WebPairingToken::first();

        $this->assertNotSame($plainToken, $record->token_hash);
        $this->assertSame(hash('sha256', $plainToken), $record->token_hash);
        $this->assertNull($record->used_at);
        $this->assertTrue($record->expires_at->greaterThan(now()->addMinutes(4)));
    }

    public function test_qr_exchange_is_one_time_only_and_binds_single_session_cookie(): void
    {
        Sanctum::actingAs($this->user);

        $createRes = $this->withHeader('X-Address-Key', $this->addressKey)
            ->postJson('/api/v1/web-auth/pairing-token');

        $pairingPath = parse_url($createRes->json('pairing_url'), PHP_URL_PATH);

        // First scan succeeds
        $firstScan = $this->get($pairingPath);
        $firstScan->assertRedirect('/app');
        $firstScan->assertCookie(EnsureActiveWebSession::COOKIE_NAME);

        $this->assertDatabaseCount('web_sessions', 1);
        $this->assertNotNull(WebPairingToken::first()->used_at);

        // Second scan with same token is rejected (404)
        $secondScan = $this->get($pairingPath);
        $secondScan->assertStatus(404);
        $this->assertDatabaseCount('web_sessions', 1);
    }

    public function test_expired_qr_token_is_rejected_with_404(): void
    {
        $plainToken = Str::random(48);

        WebPairingToken::create([
            'warehouse_id' => $this->warehouse->id,
            'user_id' => $this->user->id,
            'token_hash' => hash('sha256', $plainToken),
            'expires_at' => now()->subMinute(),
            'created_at' => now()->subMinutes(6),
        ]);

        $this->get("/auth/qr/{$plainToken}")->assertStatus(404);
        $this->assertDatabaseCount('web_sessions', 0);
    }

    public function test_web_session_inactive_over_30_days_is_rejected(): void
    {
        $rawCookie = Str::random(48);

        WebSession::create([
            'warehouse_id' => $this->warehouse->id,
            'user_id' => $this->user->id,
            'session_token_hash' => hash('sha256', $rawCookie),
            'device_label' => 'Android Chrome',
            'ip_address' => '127.0.0.1',
            'last_active_at' => now()->subDays(31),
        ]);

        $this->withCookie(EnsureActiveWebSession::COOKIE_NAME, $rawCookie)
            ->get('/app')
            ->assertStatus(404)
            ->assertCookieExpired(EnsureActiveWebSession::COOKIE_NAME);

        $this->withCookie(EnsureActiveWebSession::COOKIE_NAME, $rawCookie)
            ->postJson('/web-api/logout')
            ->assertStatus(401);
    }

    public function test_desktop_can_list_and_revoke_web_sessions(): void
    {
        Sanctum::actingAs($this->user);

        $rawCookie1 = Str::random(48);
        $rawCookie2 = Str::random(48);

        $session1 = WebSession::create([
            'warehouse_id' => $this->warehouse->id,
            'user_id' => $this->user->id,
            'session_token_hash' => hash('sha256', $rawCookie1),
            'device_label' => 'HP Gudang 1',
            'ip_address' => '127.0.0.1',
            'last_active_at' => now(),
        ]);

        WebSession::create([
            'warehouse_id' => $this->warehouse->id,
            'user_id' => $this->user->id,
            'session_token_hash' => hash('sha256', $rawCookie2),
            'device_label' => 'HP Gudang 2',
            'ip_address' => '127.0.0.1',
            'last_active_at' => now(),
        ]);

        // List active sessions
        $this->withHeader('X-Address-Key', $this->addressKey)
            ->getJson('/api/v1/web-auth/sessions')
            ->assertOk()
            ->assertJsonCount(2, 'sessions');

        // Revoke session 1
        $this->withHeader('X-Address-Key', $this->addressKey)
            ->deleteJson("/api/v1/web-auth/sessions/{$session1->id}")
            ->assertOk();

        $this->withCookie(EnsureActiveWebSession::COOKIE_NAME, $rawCookie1)
            ->get('/app')
            ->assertStatus(404);

        // Session 2 still works
        $this->withCookie(EnsureActiveWebSession::COOKIE_NAME, $rawCookie2)
            ->get('/app')
            ->assertOk();

        // Revoke all remaining sessions
        $this->withHeader('X-Address-Key', $this->addressKey)
            ->deleteJson('/api/v1/web-auth/sessions')
            ->assertOk()
            ->assertJsonPath('revoked_count', 1);

        $this->withCookie(EnsureActiveWebSession::COOKIE_NAME, $rawCookie2)
            ->get('/app')
            ->assertStatus(404);
    }

    public function test_qr_exchange_rate_limiter_returns_429_after_limit(): void
    {
        $invalidToken = Str::random(48);

        for ($i = 0; $i < 5; $i++) {
            $this->get("/auth/qr/{$invalidToken}")->assertStatus(404);
        }

        $this->get("/auth/qr/{$invalidToken}")->assertStatus(429);
    }
}
