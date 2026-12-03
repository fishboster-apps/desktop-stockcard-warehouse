# TODOLIST Phase 2.3: Client Sync Engine & UI Integration (Desktop Python)

Target fase ini adalah menghubungkan aplikasi desktop Python (`desktop/`) dengan Laravel API (`api/`) secara **opsional**, aman (*thread-safe*), dan konsisten dengan UI yang sudah ada.

## 1. HTTP Client & Auth Service (`desktop/src/services/sync_client.py`)
- [x] Tambahkan `requests` (atau `httpx`) ke `desktop/requirements.txt`.
- [x] Buat modul `SyncClient` untuk komunikasi ke Laravel API:
  - Header wajib `X-Address-Key` dan `Authorization: Bearer <token>`.
  - `register(profile, password)` -> `POST /api/v1/auth/register` (simpan `access_token` ke `server_profiles`).
  - `login(profile, password)` -> `POST /api/v1/auth/login` (simpan `access_token` ke `server_profiles`).
  - `push_batch(items, transactions)` -> `POST /api/v1/sync/push`.
  - `pull_page(since, page, per_page)` -> `GET /api/v1/sync/pull`.
- [x] Tangani error jaringan/HTTP secara bersih (timeout, `401`, `403`, `422`, `429`) menjadi pesan yang mudah dipahami pengguna.

## 2. Sync Engine & Progress Callback (`desktop/src/services/sync_service.py`)
- [x] Buat `SyncService` dengan alur:
  1. **Push (Lokal -> Server):** Ambil record `pending` (items & transactions) per *batch* (maks 50 record/batch), kirim ke server, lalu tandai `sync_status = 'synced'` dalam transaksi SQLite.
  2. **Pull (Server -> Lokal):** Ambil data dari server sejak `last_sync_at` per halaman (`has_more`), lakukan *upsert* items (LWW) dan *insert-or-ignore* transactions berdasarkan `uuid` dalam transaksi SQLite.
  3. **Update `last_sync_at`:** Simpan `server_time` ke profil aktif.
- [x] Sediakan `progress_callback(percent, status_text)` agar UI bisa menampilkan progres nyata (`0% - 100%`) per *batch*.

## 3. UI Pengaturan Server (Mumble-Style)
- [x] Buat dialog **Pengaturan Koneksi Server** (`desktop/src/ui/server_dialog.py`):
  - Daftar profil tersimpan (Tambah, Edit, Hapus, Pilih Aktif).
  - Input 6 parameter: `address`, `address_key`, `warehouse`, `warehouse_key`, `username`, `password`.
  - Tombol **Login / Simpan** dan **Register Akun Baru**.
- [x] Tambahkan tombol/menu **Koneksi Server** di `main_window.py` tanpa mengubah alur kerja utama.

## 4. Tombol Sync & Real Progress Bar di Main Window
- [x] Tambahkan indikator status koneksi (**Offline** / **Terhubung: [Warehouse]**) di `main_window.py`.
- [x] Tambahkan tombol **Sync** dan **Progress Bar deterministik** (`0% - 100%`) yang berjalan di *background thread* (UI tetap responsif).
- [x] Refresh tampilan tabel barang/transaksi secara otomatis setelah sync selesai.

## 5. Testing Fase 2.3
- [x] Unit test `SyncService` dengan mock HTTP response (uji *Push* batch, *Pull* initial & incremental, *progress callback*, dan rollback jika gagal di tengah).
- [x] Uji integrasi lokal antara `desktop/` dan `api/` (`php artisan serve`).
