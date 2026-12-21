<?php

namespace App\Console\Commands;

use App\Models\User;
use App\Models\Warehouse;
use App\Models\WebSession;
use Illuminate\Console\Command;

class ResetPasswordCommand extends Command
{
    protected $signature = 'stockcard:reset-password
                            {warehouse : Kode gudang}
                            {username : Username pengguna}
                            {--password= : Password baru (jika kosong akan diminta secara tersembunyi)}
                            {--revoke-tokens : Sekaligus cabut semua token desktop & sesi web user}';

    protected $description = 'Reset password pengguna StockCard secara aman dari CLI';

    public function handle(): int
    {
        $warehouseCode = trim((string) $this->argument('warehouse'));
        $username = trim((string) $this->argument('username'));

        $warehouse = Warehouse::where('code', $warehouseCode)->first();
        if (! $warehouse) {
            $this->error("Gudang '{$warehouseCode}' tidak ditemukan.");

            return self::FAILURE;
        }

        $user = User::where('warehouse_id', $warehouse->id)
            ->where('username', $username)
            ->first();

        if (! $user) {
            $this->error("Pengguna '{$username}' di gudang '{$warehouseCode}' tidak ditemukan.");

            return self::FAILURE;
        }

        $password = (string) ($this->option('password') ?: $this->secret('Masukkan password baru (min. 6 karakter)'));
        if (strlen($password) < 6) {
            $this->error('Password minimal 6 karakter.');

            return self::FAILURE;
        }

        $user->password = $password;
        $user->save();

        $this->info("Password untuk '{$username}' di gudang '{$warehouseCode}' berhasil diperbarui.");

        if ($this->option('revoke-tokens')) {
            $sanctumCount = $user->tokens()->delete();
            $webCount = WebSession::where('warehouse_id', $warehouse->id)
                ->where('user_id', $user->id)
                ->whereNull('revoked_at')
                ->update(['revoked_at' => now()]);

            $this->info("Token desktop dicabut: {$sanctumCount}. Sesi web dicabut: {$webCount}.");
        }

        return self::SUCCESS;
    }
}
