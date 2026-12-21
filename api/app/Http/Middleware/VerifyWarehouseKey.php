<?php

namespace App\Http\Middleware;

use App\Models\Warehouse;
use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;
use Symfony\Component\HttpFoundation\Response;

class VerifyWarehouseKey
{
    public function handle(Request $request, Closure $next): Response
    {
        $warehouseCode = trim((string) $request->input('warehouse', ''));
        $warehouseKey = (string) $request->input('warehouse_key', '');

        if ($warehouseCode === '' || $warehouseKey === '') {
            return response()->json([
                'message' => 'Warehouse and warehouse_key are required.',
            ], Response::HTTP_FORBIDDEN);
        }

        $warehouse = Warehouse::where('code', $warehouseCode)->first();
        if (! $warehouse) {
            if ($request->is('api/v1/auth/register') && config('stockcard.allow_auto_create_warehouse', false)) {
                $warehouse = Warehouse::create([
                    'code' => $warehouseCode,
                    'warehouse_key' => Hash::make($warehouseKey),
                    'name' => $warehouseCode,
                ]);
            } else {
                return response()->json([
                    'message' => 'Invalid warehouse or warehouse key.',
                ], Response::HTTP_FORBIDDEN);
            }
        } elseif (! Hash::check($warehouseKey, $warehouse->warehouse_key)) {
            return response()->json([
                'message' => 'Invalid warehouse or warehouse key.',
            ], Response::HTTP_FORBIDDEN);
        }

        $request->attributes->set('warehouse', $warehouse);

        return $next($request);
    }
}
