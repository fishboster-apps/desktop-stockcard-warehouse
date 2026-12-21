<?php

namespace App\Console\Commands;

use App\Models\User;
use App\Models\Warehouse;
use App\Models\WebSession;
use Illuminate\Console\Command;

class RevokeTokensCommand extends Command
{
    protected $signature = 'stockcard:revoke-tokens
                            {warehouse : Kode gudang}
                            {username? : Username spesifik (jika kosong, cabut semua user di gudang)}';

    protected $description = 'Cabut token Sanctum desktop & sesi web PWA untuk user atau seluruh gudang';

    public function handle(): int
    {
        $warehouseCode = trim((string) $this->argument('warehouse'));
        $username = $this->argument('username') ? trim((string) $this->argument('username')) : null;

        $warehouse = Warehouse::where('code', $warehouseCode)->first();
        if (! $warehouse) {
            $this->error("Gudang '{$warehouseCode}' tidak ditemukan.");

            return self::FAILURE;
        }

        $query = User::where('warehouse_id', $warehouse->id);
        if ($username !== null && $username !== '') {
            $query->where('username', $username);
        }

        $users = $query->get();
        if ($users->isEmpty()) {
            $this->error('Pengguna tidak ditemukan.');

            return self::FAILURE;
        }

        $sanctumCount = 0;
        $webCount = 0;
        $userIds = $users->pluck('id')->all();

        foreach ($users as $user) {
            $sanctumCount += $user->tokens()->delete();
        }

        $webCount = WebSession::where('warehouse_id', $warehouse->id)
            ->whereIn('user_id', $userIds)
            ->whereNull('revoked_at')
            ->update(['revoked_at' => now()]);

        $scope = $username ? "user '{$username}'" : 'seluruh user';
        $this->info("Pencabutan selesai untuk {$scope} di '{$warehouseCode}': {$sanctumCount} token desktop, {$webCount} sesi web.");

        return self::SUCCESS;
    }
}
