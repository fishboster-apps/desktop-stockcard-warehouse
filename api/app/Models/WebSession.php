<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class WebSession extends Model
{
    protected $fillable = [
        'warehouse_id',
        'user_id',
        'session_token_hash',
        'device_label',
        'ip_address',
        'last_active_at',
        'revoked_at',
    ];

    protected function casts(): array
    {
        return [
            'last_active_at' => 'datetime',
            'revoked_at' => 'datetime',
        ];
    }

    public function warehouse(): BelongsTo
    {
        return $this->belongsTo(Warehouse::class);
    }

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }

    public function isActive(int $ttlDays = 30): bool
    {
        if ($this->revoked_at !== null || $this->last_active_at === null) {
            return false;
        }

        return $this->last_active_at->greaterThanOrEqualTo(now()->subDays($ttlDays));
    }

    public function revoke(): void
    {
        if ($this->revoked_at === null) {
            $this->forceFill(['revoked_at' => now()])->save();
        }
    }
}
