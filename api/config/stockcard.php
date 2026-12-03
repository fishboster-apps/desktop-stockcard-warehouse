<?php

return [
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
];
