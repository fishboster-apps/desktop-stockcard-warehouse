<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('stock_transactions', function (Blueprint $table) {
            $table->uuid('uuid')->primary();
            $table->foreignId('warehouse_id')->constrained('warehouses')->cascadeOnDelete();
            $table->uuid('item_uuid');
            $table->uuid('bulk_group_uuid')->nullable();
            $table->string('date', 20);
            $table->string('description');
            $table->string('distribution')->nullable();
            $table->string('exp', 50)->nullable();
            $table->string('batch_no', 100)->nullable();
            $table->text('notes')->nullable();
            $table->decimal('in_qty', 15, 4)->default(0);
            $table->decimal('out_qty', 15, 4)->default(0);
            $table->decimal('unit_price', 15, 2)->default(0);
            $table->decimal('total_price', 15, 2)->default(0);
            $table->foreignId('user_id')->nullable()->constrained('users')->nullOnDelete();
            $table->timestamps();
            $table->softDeletes();

            $table->foreign('item_uuid')->references('uuid')->on('items')->cascadeOnDelete();
            $table->index(['warehouse_id', 'updated_at']);
            $table->index(['warehouse_id', 'bulk_group_uuid'], 'idx_stock_trans_wh_bulk');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('stock_transactions');
    }
};
