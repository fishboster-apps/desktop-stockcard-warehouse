<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\SoftDeletes;

class Item extends Model
{
    use SoftDeletes;

    protected $primaryKey = 'uuid';

    public $incrementing = false;

    protected $keyType = 'string';

    public const CREATED_AT = null;

    protected $fillable = [
        'uuid',
        'warehouse_id',
        'type',
        'code',
        'name',
        'unit',
        'notes',
        'category',
        'latest_price',
        'updated_at',
    ];

    protected function casts(): array
    {
        return [
            'latest_price' => 'float',
            'updated_at' => 'datetime',
        ];
    }
}
