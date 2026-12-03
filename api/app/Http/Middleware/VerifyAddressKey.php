<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;
use Symfony\Component\HttpFoundation\Response;

class VerifyAddressKey
{
    public function handle(Request $request, Closure $next): Response
    {
        $providedKey = (string) $request->header('X-Address-Key', '');
        $expectedHash = (string) config('stockcard.address_key_hash', '');

        if ($providedKey === '' || $expectedHash === '' || ! Hash::check($providedKey, $expectedHash)) {
            return response()->json([
                'message' => 'Invalid or missing address key.',
            ], Response::HTTP_UNAUTHORIZED);
        }

        return $next($request);
    }
}
