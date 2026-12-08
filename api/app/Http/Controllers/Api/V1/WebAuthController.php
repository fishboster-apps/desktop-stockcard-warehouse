<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Http\Middleware\EnsureActiveWebSession;
use App\Models\WebPairingToken;
use App\Models\WebSession;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cookie;
use Illuminate\Support\Str;
use Symfony\Component\HttpFoundation\Response;

class WebAuthController extends Controller
{
    public function createPairingToken(Request $request): JsonResponse
    {
        $user = $request->user();
        $plainToken = Str::random(48);
        $expiresAt = now()->addMinutes(5);

        WebPairingToken::create([
            'warehouse_id' => $user->warehouse_id,
            'user_id' => $user->id,
            'token_hash' => hash('sha256', $plainToken),
            'expires_at' => $expiresAt,
            'created_at' => now(),
        ]);

        return response()->json([
            'pairing_url' => url("/auth/qr/{$plainToken}"),
            'expires_at' => $expiresAt->toIso8601String(),
        ], Response::HTTP_CREATED);
    }

    public function listSessions(Request $request): JsonResponse
    {
        $user = $request->user();

        $sessions = WebSession::where('warehouse_id', $user->warehouse_id)
            ->where('user_id', $user->id)
            ->whereNull('revoked_at')
            ->where('last_active_at', '>=', now()->subDays(30))
            ->orderByDesc('last_active_at')
            ->get(['id', 'device_label', 'last_active_at', 'created_at']);

        return response()->json([
            'sessions' => $sessions,
        ]);
    }

    public function revokeSession(Request $request, int $id): JsonResponse
    {
        $user = $request->user();

        $session = WebSession::where('id', $id)
            ->where('warehouse_id', $user->warehouse_id)
            ->where('user_id', $user->id)
            ->first();

        if (! $session) {
            return response()->json(['message' => 'Session not found.'], Response::HTTP_NOT_FOUND);
        }

        $session->revoke();

        return response()->json(['message' => 'Session revoked.']);
    }

    public function revokeAllSessions(Request $request): JsonResponse
    {
        $user = $request->user();

        $count = WebSession::where('warehouse_id', $user->warehouse_id)
            ->where('user_id', $user->id)
            ->whereNull('revoked_at')
            ->update(['revoked_at' => now()]);

        return response()->json([
            'message' => 'All web sessions revoked.',
            'revoked_count' => $count,
        ]);
    }

    public function exchangeQr(Request $request, string $token): Response|RedirectResponse
    {
        if (! preg_match('/^[A-Za-z0-9]{32,64}$/', $token)) {
            return response()->view('errors.stealth-404', [], Response::HTTP_NOT_FOUND);
        }

        $tokenHash = hash('sha256', $token);
        $now = now();

        $updated = WebPairingToken::where('token_hash', $tokenHash)
            ->whereNull('used_at')
            ->where('expires_at', '>', $now)
            ->update(['used_at' => $now]);

        if ($updated !== 1) {
            return response()->view('errors.stealth-404', [], Response::HTTP_NOT_FOUND);
        }

        $pairingToken = WebPairingToken::where('token_hash', $tokenHash)->first();
        if (! $pairingToken) {
            return response()->view('errors.stealth-404', [], Response::HTTP_NOT_FOUND);
        }

        $rawSessionToken = Str::random(48);
        $deviceLabel = Str::limit((string) ($request->userAgent() ?: 'Perangkat Web'), 120, '');

        WebSession::create([
            'warehouse_id' => $pairingToken->warehouse_id,
            'user_id' => $pairingToken->user_id,
            'session_token_hash' => hash('sha256', $rawSessionToken),
            'device_label' => $deviceLabel,
            'ip_address' => $request->ip(),
            'last_active_at' => $now,
        ]);

        $cookie = Cookie::make(
            name: EnsureActiveWebSession::COOKIE_NAME,
            value: $rawSessionToken,
            minutes: 60 * 24 * 30,
            path: '/',
            domain: null,
            secure: $request->isSecure(),
            httpOnly: true,
            raw: false,
            sameSite: 'lax',
        );

        return redirect('/app')->withCookie($cookie);
    }

    public function logoutWeb(Request $request): JsonResponse
    {
        /** @var WebSession|null $session */
        $session = $request->attributes->get('web_session');
        $session?->revoke();

        Cookie::queue(Cookie::forget(EnsureActiveWebSession::COOKIE_NAME));

        return response()->json(['message' => 'Logged out.']);
    }
}
