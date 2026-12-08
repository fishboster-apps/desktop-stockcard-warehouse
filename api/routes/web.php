<?php

use App\Http\Controllers\Api\V1\SyncController;
use App\Http\Controllers\Api\V1\WarehouseController;
use App\Http\Controllers\Api\V1\WebAuthController;
use App\Http\Middleware\EnsureActiveWebSession;
use App\Models\WebSession;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;
use Symfony\Component\HttpFoundation\Response;

Route::middleware('web.security')->group(function () {
    Route::get('/', function (Request $request) {
        $rawToken = $request->cookie(EnsureActiveWebSession::COOKIE_NAME);
        if (is_string($rawToken) && $rawToken !== '') {
            $session = WebSession::where('session_token_hash', hash('sha256', $rawToken))->first();
            if ($session && $session->isActive(30)) {
                return redirect('/app');
            }
        }

        return response()->view('landing', [], Response::HTTP_OK);
    });

    Route::get('/auth/qr/{token}', [WebAuthController::class, 'exchangeQr'])
        ->middleware(['web.security:no-referrer', 'throttle:web-pairing-exchange']);

    Route::get('/app', function () {
        return view('pwa.app');
    })->middleware('web.session');

    Route::prefix('web-api')
        ->middleware(['web.session', 'throttle:web-pwa-api'])
        ->group(function () {
            Route::get('/session', function (Request $request) {
                $session = $request->attributes->get('web_session');
                $warehouse = $request->attributes->get('warehouse');
                $user = $request->user();

                return response()->json([
                    'user' => [
                        'id' => $user->id,
                        'username' => $user->username,
                    ],
                    'warehouse' => [
                        'id' => $warehouse->id,
                        'code' => $warehouse->code,
                        'name' => $warehouse->name,
                    ],
                    'device_label' => $session->device_label,
                    'last_active_at' => $session->last_active_at?->toIso8601String(),
                    'expires_at' => $session->last_active_at?->copy()->addDays(30)->toIso8601String(),
                ]);
            });

            Route::post('/sync/push', [SyncController::class, 'push']);
            Route::get('/sync/pull', [SyncController::class, 'pull']);

            Route::get('/warehouse/logs', [WarehouseController::class, 'logs']);
            Route::get('/warehouse/trash', [WarehouseController::class, 'trash']);
            Route::post('/warehouse/restore', [WarehouseController::class, 'restore']);

            Route::post('/logout', [WebAuthController::class, 'logoutWeb']);
        });
});
