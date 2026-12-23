-- Schema DDL for Stock Card Application

CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK(type IN ('FINISHED_GOODS', 'RAW_MATERIAL')),
    code TEXT,
    name TEXT NOT NULL,
    unit TEXT,
    notes TEXT,
    category TEXT,
    latest_price REAL NOT NULL DEFAULT 0,
    uuid TEXT,
    sync_status TEXT NOT NULL DEFAULT 'pending',
    updated_at TEXT,
    deleted_at TEXT
);

-- Partial index for unique item code per type (allows multiple null/empty codes)
CREATE UNIQUE INDEX IF NOT EXISTS idx_items_type_code 
ON items (type, code) 
WHERE code IS NOT NULL AND code != '';

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL,
    bulk_group_uuid TEXT,
    created_by_username TEXT,
    date TEXT NOT NULL,
    description TEXT NOT NULL,
    distribution TEXT,
    exp TEXT,
    batch_no TEXT,
    notes TEXT,
    in_qty REAL NOT NULL DEFAULT 0,
    out_qty REAL NOT NULL DEFAULT 0,
    unit_price REAL NOT NULL DEFAULT 0,
    total_price REAL NOT NULL DEFAULT 0,
    uuid TEXT,
    sync_status TEXT NOT NULL DEFAULT 'pending',
    updated_at TEXT,
    deleted_at TEXT,
    FOREIGN KEY (item_id) REFERENCES items (id) ON DELETE CASCADE,
    CHECK (
        (in_qty > 0 AND out_qty = 0) OR 
        (out_qty > 0 AND in_qty = 0)
    )
);

-- Index for accelerating transaction queries and running balance calculations
CREATE INDEX IF NOT EXISTS idx_transactions_item_date_id 
ON transactions (item_id, date, id);

-- Indexes for accelerating dashboard aggregations, date filtering, and category lookups
CREATE INDEX IF NOT EXISTS idx_transactions_date 
ON transactions (date);

CREATE INDEX IF NOT EXISTS idx_items_type 
ON items (type);

CREATE TABLE IF NOT EXISTS server_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_name TEXT UNIQUE NOT NULL,
    address TEXT NOT NULL,
    address_key TEXT NOT NULL,
    warehouse TEXT NOT NULL,
    warehouse_key TEXT NOT NULL,
    username TEXT NOT NULL,
    password TEXT,
    access_token TEXT,
    is_active INTEGER NOT NULL DEFAULT 0,
    auto_sync_on_save INTEGER NOT NULL DEFAULT 0,
    username_backfilled INTEGER NOT NULL DEFAULT 0,
    last_sync_at TEXT,
    updated_at TEXT NOT NULL
);

