<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('items', function (Blueprint $table) {
            $table->uuid('uuid')->primary();
            $table->foreignId('warehouse_id')->constrained('warehouses')->cascadeOnDelete();
            $table->string('type', 32);
            $table->string('code', 100)->nullable();
            $table->string('name');
            $table->string('unit', 50)->nullable();
            $table->text('notes')->nullable();
            $table->string('category', 100)->nullable();
            $table->decimal('latest_price', 15, 2)->default(0);
            $table->timestamp('updated_at')->useCurrent();
            $table->softDeletes();

            $table->index(['warehouse_id', 'updated_at']);
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('items');
    }
};
