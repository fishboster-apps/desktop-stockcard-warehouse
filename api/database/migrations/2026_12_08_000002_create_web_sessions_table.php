<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('web_sessions', function (Blueprint $table) {
            $table->id();
            $table->foreignId('warehouse_id')->constrained('warehouses')->cascadeOnDelete();
            $table->foreignId('user_id')->constrained('users')->cascadeOnDelete();
            $table->char('session_token_hash', 64)->unique();
            $table->string('device_label', 120);
            $table->string('ip_address', 45)->nullable();
            $table->timestamp('last_active_at');
            $table->timestamp('revoked_at')->nullable();
            $table->timestamps();

            $table->index(['warehouse_id', 'revoked_at']);
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('web_sessions');
    }
};
