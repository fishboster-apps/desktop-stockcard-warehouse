<?php

namespace App\Http\Middleware;

use App\Models\WebSession;
use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cookie;
use Symfony\Component\HttpFoundation\Response;

class EnsureActiveWebSession
{
    public const COOKIE_NAME = 'stockcard_web_session';

    public function handle(Request $request, Closure $next): Response
    {
        $rawToken = $request->cookie(self::COOKIE_NAME);

        if (! is_string($rawToken) || $rawToken === '') {
            return $this->reject($request, forgetCookie: false);
        }

        $tokenHash = hash('sha256', $rawToken);
        $session = WebSession::with(['user', 'warehouse'])
            ->where('session_token_hash', $tokenHash)
            ->first();

        if (! $session || ! $session->isActive(30) || ! $session->user || ! $session->warehouse) {
            return $this->reject($request, forgetCookie: true);
        }

        // Throttle last_active_at updates to reduce DB writes on rapid requests.
        if ($session->last_active_at->lessThanOrEqualTo(now()->subMinutes(5))) {
            $session->forceFill(['last_active_at' => now()])->save();
        }

        $request->attributes->set('web_session', $session);
        $request->attributes->set('warehouse', $session->warehouse);
        $request->setUserResolver(fn () => $session->user);

        return $next($request);
    }

    private function reject(Request $request, bool $forgetCookie): Response
    {
        if ($forgetCookie) {
            Cookie::queue(Cookie::forget(self::COOKIE_NAME));
        }

        if ($request->is('web-api/*') || $request->expectsJson()) {
            return response()->json(['message' => 'Unauthenticated.'], Response::HTTP_UNAUTHORIZED);
        }

        return response()->view('errors.stealth-404', [], Response::HTTP_NOT_FOUND);
    }
}
