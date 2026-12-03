<?php

use App\Http\Controllers\Api\V1\AuthController;
use App\Http\Controllers\Api\V1\SyncController;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::get('/user', function (Request $request) {
    return $request->user();
})->middleware('auth:sanctum');

Route::prefix('v1')->middleware(['address.key', 'throttle:stockcard-api'])->group(function () {
    Route::prefix('auth')->middleware('warehouse.key')->group(function () {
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
});
