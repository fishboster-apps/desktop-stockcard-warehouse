<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Hash;
use Symfony\Component\HttpFoundation\Response;

class VerifyAddressKey
{
    public function handle(Request $request, Closure $next): Response
    {
        $providedKey = (string) $request->header('X-Address-Key', '');
        $expectedHash = (string) config('stockcard.address_key_hash', '');

        if ($providedKey === '' || $expectedHash === '') {
            return response()->json([
                'message' => 'Invalid or missing address key.',
            ], Response::HTTP_UNAUTHORIZED);
        }

        // Cache only positive verification; key includes expectedHash so .env rotation invalidates immediately
        $cacheKey = 'stockcard:addr_key_ok:'.hash('sha256', $expectedHash.'|'.$providedKey);
        if (! Cache::get($cacheKey, false)) {
            if (! Hash::check($providedKey, $expectedHash)) {
                return response()->json([
                    'message' => 'Invalid or missing address key.',
                ], Response::HTTP_UNAUTHORIZED);
            }
            Cache::put($cacheKey, true, now()->addMinutes(5));
        }

        return $next($request);
    }
}
