<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->foreignId('warehouse_id')->after('id')->constrained('warehouses')->cascadeOnDelete();
            $table->string('username', 100)->after('warehouse_id');
            $table->string('email')->nullable()->change();

            $table->unique(['warehouse_id', 'username']);
        });
    }

    public function down(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->dropUnique(['warehouse_id', 'username']);
            $table->dropConstrainedForeignId('warehouse_id');
            $table->dropColumn('username');
        });
    }
};
