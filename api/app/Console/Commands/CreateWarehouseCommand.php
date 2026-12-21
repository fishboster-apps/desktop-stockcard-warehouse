<?php

namespace App\Console\Commands;

use App\Models\Warehouse;
use Illuminate\Console\Command;
use Illuminate\Support\Facades\Hash;

class CreateWarehouseCommand extends Command
{
    protected $signature = 'stockcard:create-warehouse
                            {code : Kode unik gudang (mis. WH-01)}
                            {name? : Nama tampilan gudang (opsional)}
                            {--key= : Warehouse key (jika kosong akan diminta secara tersembunyi)}';

    protected $description = 'Buat gudang baru dengan warehouse_key ter-hash';

    public function handle(): int
    {
        $code = trim((string) $this->argument('code'));
        if ($code === '') {
            $this->error('Kode gudang tidak boleh kosong.');

            return self::FAILURE;
        }

        if (Warehouse::where('code', $code)->exists()) {
            $this->error("Gudang dengan kode '{$code}' sudah ada.");

            return self::FAILURE;
        }

        $name = trim((string) ($this->argument('name') ?: $code));
        $key = (string) ($this->option('key') ?: $this->secret('Masukkan warehouse_key (min. 6 karakter)'));

        if (strlen($key) < 6) {
            $this->error('warehouse_key minimal 6 karakter.');

            return self::FAILURE;
        }

        $warehouse = Warehouse::create([
            'code' => $code,
            'name' => $name,
            'warehouse_key' => Hash::make($key),
        ]);

        $this->info("Gudang '{$warehouse->code}' ({$warehouse->name}) berhasil dibuat.");

        return self::SUCCESS;
    }
}
