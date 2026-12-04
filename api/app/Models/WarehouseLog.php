<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class WarehouseLog extends Model
{
    public const UPDATED_AT = null;

    protected $fillable = [
        'warehouse_id',
        'user_id',
        'action',
        'target_uuid',
        'summary',
        'created_at',
    ];

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }
}
