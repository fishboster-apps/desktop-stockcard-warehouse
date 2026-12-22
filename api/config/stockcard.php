<?php

return [
    /*
    |--------------------------------------------------------------------------
    | Application Version
    |--------------------------------------------------------------------------
    */
    'version' => '4.0.0',

    /*
    |--------------------------------------------------------------------------
    | Address Key Hash (Server/License Layer)
    |--------------------------------------------------------------------------
    |
    | Bcrypt/Argon2 hash of the X-Address-Key required to access this API.
    | Generate via: php artisan tinker --execute="echo Hash::make('your-key');"
    |
    */
    'address_key_hash' => env('STOCKCARD_ADDRESS_KEY_HASH', ''),

    /*
    |--------------------------------------------------------------------------
    | Auto-Create Warehouse on Register
    |--------------------------------------------------------------------------
    |
    | Disabled by default in production so a leaked X-Address-Key cannot
    | spawn arbitrary warehouses. Create warehouses via:
    | php artisan stockcard:create-warehouse
    |
    */
    'allow_auto_create_warehouse' => (bool) env('STOCKCARD_ALLOW_AUTO_CREATE_WAREHOUSE', false),
];
