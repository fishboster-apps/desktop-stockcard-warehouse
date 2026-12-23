<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\SoftDeletes;

class StockTransaction extends Model
{
    use SoftDeletes;
    protected $primaryKey = 'uuid';

    public $incrementing = false;

    protected $keyType = 'string';

    protected $fillable = [
        'uuid',
        'warehouse_id',
        'item_uuid',
        'bulk_group_uuid',
        'date',
        'description',
        'distribution',
        'exp',
        'batch_no',
        'notes',
        'in_qty',
        'out_qty',
        'unit_price',
        'total_price',
        'user_id',
        'created_at',
        'updated_at',
    ];

    protected function casts(): array
    {
        return [
            'in_qty' => 'float',
            'out_qty' => 'float',
            'unit_price' => 'float',
            'total_price' => 'float',
        ];
    }

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class, 'user_id');
    }
}
