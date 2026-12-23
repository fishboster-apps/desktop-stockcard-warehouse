# TODOLIST Phase 6.1: Skema MySQL `bulk_group_uuid`, Preserve Rule & Read-Only `username` (`api/`)

Target fase ini adalah membangun fondasi backend **PRD v6 (`v4.2.0`)** yang **100% backward compatible** dengan `.exe` v4/v5 lama:
- Kolom `bulk_group_uuid` bersifat **`NULLABLE`** dan terindeks.
- Aturan **`preserve`** wajib saat client lama mengirim update tanpa key `bulk_group_uuid`.
- Respons `pull()` menyertakan field read-only **`username`** pembuat awal transaksi (via relasi `user` dari kolom `user_id` eksisting — tanpa kolom tambahan di MySQL).

> **Catatan Versioning (SemVer):** Rilis `PRD-v5` direkomendasikan sebagai **`v4.1.0`**, dan `PRD-v6` sebagai **`v4.2.0`**.

## 1. Migrasi Database Laravel (`api/database/migrations/`)
- [x] Perbarui langsung file create `2026_12_03_000004_create_stock_transactions_table.php` *(sesuai permintaan — tanpa membuat file migrasi baru)*:
  - Tambah kolom `bulk_group_uuid` bertipe `uuid('bulk_group_uuid')->nullable()` setelah `item_uuid`.
  - Tambah index gabungan `['warehouse_id', 'bulk_group_uuid']` (nama index: `idx_stock_trans_wh_bulk`).
  - *(Catatan produksi: bila DB Hostinger sudah pernah menjalankan migrasi create ini, jalankan `ALTER TABLE stock_transactions ADD COLUMN bulk_group_uuid CHAR(36) NULL AFTER item_uuid, ADD INDEX idx_stock_trans_wh_bulk (warehouse_id, bulk_group_uuid);` sekali di phpMyAdmin/MySQL).*

## 2. Model `StockTransaction` (`api/app/Models/StockTransaction.php`)
- [x] Tambahkan `'bulk_group_uuid'` ke array `$fillable`.
- [x] Tambahkan relasi `user()` (`belongsTo(User::class, 'user_id')`) agar `SyncController::pull()` dapat melakukan eager-load `with('user:id,username')` tanpa N+1 query.

## 3. Validasi, Preserve Rule & Pull `username` (`api/app/Http/Controllers/Api/V1/SyncController.php`)
- [x] **`push()` — Validasi:**
  - Tambahkan aturan validasi opsional: `'transactions.*.bulk_group_uuid' => ['nullable', 'uuid']`.
- [x] **`push()` — Insert Transaksi Baru:**
  - Sertakan `'bulk_group_uuid' => $transData['bulk_group_uuid'] ?? null` saat `DB::table('stock_transactions')->insertOrIgnore(...)`.
- [x] **`push()` — Update Transaksi Eksisting (Aturan Preserve Wajib):**
  - Gunakan `array_key_exists('bulk_group_uuid', $transData)`:
    - Jika **key tidak dikirim** (client `.exe` v4/v5 lama): **pertahankan** `$existingTrans->bulk_group_uuid` (jangan timpa jadi `NULL`).
    - Jika **key dikirim** (client v6): simpan `$transData['bulk_group_uuid']`.
- [x] **`pull()` — Eager-Load `username` (Read-Only):**
  - Ubah query transaksi menjadi:
    - `StockTransaction::withTrashed()->with('user:id,username')->where('warehouse_id', $warehouseId)->orderBy('updated_at')`.
  - Pada payload JSON `transactions`, sertakan field **`username`** (string atau `null` bila user tidak ditemukan / terhapus) tanpa membocorkan field sensitif lain (`password`, `remember_token`, dsb.).

## 4. Feature Test Fase 6.1 (`api/tests/Feature/`)
- [x] Tambahkan test (`SyncBulkGroupTest.php`):
  - Push transaksi **dengan** `bulk_group_uuid` (beberapa baris berbagi 1 UUIDv4) → tersimpan identik di DB dan kembali utuh saat `pull()`.
  - Push transaksi **tanpa** `bulk_group_uuid` (simulasi client lama / transaksi satuan) → tersimpan `NULL`.
  - **Preserve Rule:** Push transaksi dengan `bulk_group_uuid = X`, lalu kirim update (`updated_at` lebih baru) **tanpa key `bulk_group_uuid`** → pastikan di DB `bulk_group_uuid` tetap **`X`** (tidak tertimpa `NULL`).
  - **Read-Only `username`:** Pastikan `GET /api/v1/sync/pull` dan `GET /web-api/sync/pull` mengembalikan `username` pembuat awal transaksi tanpa menyertakan kolom sensitif user.
  - Uji validasi: `bulk_group_uuid` bukan format UUID ditolak HTTP **`422`**.
- [x] Jalankan `php artisan test` di `api/` — pastikan seluruh test lama & baru lulus. *(29/29 passed: 25 eksisting + 4 `SyncBulkGroupTest`).*
