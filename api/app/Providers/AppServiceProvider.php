<?php

namespace App\Providers;

use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        //
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        RateLimiter::for('stockcard-api', function (Request $request) {
            return Limit::perMinute(60)->by($request->ip());
        });

        RateLimiter::for('stockcard-auth', function (Request $request) {
            $warehouse = strtolower(trim((string) $request->input('warehouse', '')));
            $username = strtolower(trim((string) $request->input('username', '')));
            $accountKey = $request->ip().'|'.$warehouse.'|'.$username;

            return [
                Limit::perMinute(10)->by($accountKey),
                Limit::perMinute(30)->by($request->ip()),
            ];
        });

        RateLimiter::for('stockcard-sync', function (Request $request) {
            return Limit::perMinute(300)->by($request->user()?->id ?: $request->ip());
        });

        RateLimiter::for('web-pairing-create', function (Request $request) {
            return Limit::perMinute(10)->by($request->user()?->id ?: $request->ip());
        });

        RateLimiter::for('web-pairing-exchange', function (Request $request) {
            return Limit::perMinute(5)->by($request->ip());
        });

        RateLimiter::for('web-pwa-api', function (Request $request) {
            $sessionId = $request->attributes->get('web_session')?->id;

            return Limit::perMinute(120)->by($sessionId ? "ws:{$sessionId}" : $request->ip());
        });
    }
}
