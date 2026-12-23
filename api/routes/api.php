<?php

use App\Http\Controllers\Api\V1\AuthController;
use App\Http\Controllers\Api\V1\SyncController;
use App\Http\Controllers\Api\V1\WarehouseController;
use App\Http\Controllers\Api\V1\WebAuthController;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::get('/user', function (Request $request) {
    return $request->user();
})->middleware('auth:sanctum');

Route::prefix('v1')->middleware(['address.key', 'throttle:stockcard-api'])->group(function () {
    Route::prefix('auth')
        ->middleware(['warehouse.key', 'throttle:stockcard-auth'])
        ->withoutMiddleware('throttle:stockcard-api')
        ->group(function () {
            Route::post('/register', [AuthController::class, 'register']);
            Route::post('/login', [AuthController::class, 'login']);
        });

    Route::prefix('sync')
        ->middleware(['auth:sanctum', 'throttle:stockcard-sync'])
        ->withoutMiddleware('throttle:stockcard-api')
        ->group(function () {
            Route::post('/push', [SyncController::class, 'push']);
            Route::get('/pull', [SyncController::class, 'pull']);
        });

    Route::prefix('warehouse')
        ->middleware(['auth:sanctum', 'throttle:stockcard-sync'])
        ->withoutMiddleware('throttle:stockcard-api')
        ->group(function () {
            Route::get('/logs', [WarehouseController::class, 'logs']);
            Route::get('/users', [WarehouseController::class, 'users']);
            Route::get('/trash', [WarehouseController::class, 'trash']);
            Route::post('/restore', [WarehouseController::class, 'restore']);
        });

    Route::prefix('web-auth')
        ->middleware(['auth:sanctum'])
        ->group(function () {
            Route::post('/pairing-token', [WebAuthController::class, 'createPairingToken'])
                ->middleware('throttle:web-pairing-create')
                ->withoutMiddleware('throttle:stockcard-api');
            Route::get('/sessions', [WebAuthController::class, 'listSessions']);
            Route::delete('/sessions/{id}', [WebAuthController::class, 'revokeSession']);
            Route::delete('/sessions', [WebAuthController::class, 'revokeAllSessions']);
        });
});
