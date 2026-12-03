# TODOLIST Phase 2.2: Backend Laravel API (MVP)

Target fase ini adalah membangun backend **Laravel API** yang ringan, aman, dan siap dijalankan di **Shared Hosting Hostinger** (atau server lokal `IP:PORT`) untuk mendukung autentikasi Mumble-style serta sinkronisasi *multi-warehouse*.

## 1. Setup Proyek & Database MySQL
- [x] Inisialisasi proyek Laravel + Laravel Sanctum (untuk *Bearer Token* auth).
- [x] Konfigurasi `.env` untuk koneksi MySQL (Hostinger) dan `APP_KEY` serta `ADDRESS_KEY_HASH` (atau tabel lisensi).
- [x] Buat migrasi tabel utama:
  - `warehouses` (`id`, `code` UNIQUE, `warehouse_key` hashed, `name`, `created_at`, `updated_at`)
  - `users` (`id`, `warehouse_id` FK, `username`, `password` hashed, `created_at`, `updated_at`, UNIQUE `(warehouse_id, username)`)
  - `items` (`uuid` PK, `warehouse_id` FK, `type`, `code`, `name`, `unit`, `notes`, `updated_at`, `deleted_at`)
  - `stock_transactions` (`uuid` PK, `warehouse_id` FK, `item_uuid` FK, `date`, `description`, `distribution`, `exp`, `batch_no`, `notes`, `in_qty`, `out_qty`, `user_id` FK, `created_at`, `updated_at`)

## 2. Middleware Keamanan & Rate Limiting
- [x] Buat middleware `VerifyAddressKey` (lapis 1): cek header `X-Address-Key` menggunakan `hash_equals` / hash check; langsung tolak (`401/403`) sebelum menyentuh query DB.
- [x] Pasang *Rate Limiting* (`throttle:api`, misal 60 req/menit per IP / `address_key`) untuk mitigasi DoS.
  - [x] Pisahkan limiter `sync` (300 req/menit per `user_id` terautentikasi) agar *initial sync* ribuan data tidak terkena `429` tanpa membuka celah DoS pada endpoint auth.
- [x] Buat middleware/validasi `VerifyWarehouseKey` untuk endpoint auth (`register` & `login`).

## 3. Endpoint Autentikasi (Mumble-Style)
- [x] `POST /api/v1/auth/register`:
  - Validasi `warehouse`, `warehouse_key`, `username`, `password`.
  - Cek `warehouse_key` dengan `Hash::check`.
  - Buat user baru terikat ke `warehouse_id` dan kembalikan `access_token` (Sanctum).
  - [x] **Auto-Create Warehouse:** Jika `warehouse` belum ada saat register (dan `X-Address-Key` valid), buat warehouse baru otomatis dengan `warehouse_key` hashed.
- [x] `POST /api/v1/auth/login`:
  - Validasi `warehouse`, `warehouse_key`, `username`, `password`.
  - Kembalikan `access_token` (Sanctum) dan info `warehouse`.

## 4. Endpoint Sinkronisasi (Idempotent Push & Pull)
- [x] `POST /api/v1/sync/push` (dilindungi `auth:sanctum` + `VerifyAddressKey`):
  - Batasi ukuran payload (maks 100 item/transaksi per batch).
  - Bungkus proses dalam `DB::transaction(...)`.
  - **Items (Last-Write-Wins):** `upsert` berdasarkan `uuid` hanya jika `updated_at` dari client lebih baru dari server.
  - **Stock Transactions (Append-Only & Idempotent):** `insertOrIgnore` berdasarkan `uuid` sehingga aman terhadap *retry*.
- [x] `GET /api/v1/sync/pull` (dilindungi `auth:sanctum` + `VerifyAddressKey`):
  - Terima parameter `since` (ISO-8601 UTC, opsional untuk *initial pull*) dan `page` / `per_page`.
  - Kembalikan data `items` dan `stock_transactions` milik `warehouse_id` user yang berubah sejak `since`.

## 5. Testing & Persiapan Deploy Hostinger
- [x] Feature test Laravel untuk `register`, `login`, `push` (idempotency & LWW), dan `pull` (initial & incremental).
- [x] Uji limit ukuran batch & penolakan `X-Address-Key` / `warehouse_key` yang salah.
- [ ] Siapkan panduan singkat deploy ke Shared Hosting Hostinger (upload, `.htaccess` ke `public/`, `php artisan migrate`).
