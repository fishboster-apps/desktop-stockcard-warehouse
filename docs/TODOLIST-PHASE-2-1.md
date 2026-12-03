# TODOLIST Phase 2.1: Persiapan Skema Lokal & Pondasi Sync (Client Python)

Target fase ini adalah menyiapkan database SQLite lokal dan konfigurasi profil agar siap mendukung sinkronisasi **online-offline first** tanpa mengganggu fitur offline yang sudah berjalan.

## 1. Migrasi Skema Database SQLite Lokal
- [x] Tambahkan kolom berikut pada tabel **Master Barang** dan **Transaksi Stok** (jika belum ada):
  - `uuid` (`TEXT`) — unik per record.
  - `sync_status` (`TEXT NOT NULL DEFAULT 'pending'`) — nilai: `'pending'` atau `'synced'`.
  - `updated_at` (`TEXT NOT NULL`) — format ISO-8601 UTC.
- [x] Buat *backfill* otomatis saat startup/migrasi untuk mengisi `uuid` (UUIDv4) dan `updated_at` pada data lama yang belum memilikinya.
- [x] Buat index pada kolom `uuid` (UNIQUE) dan `sync_status` untuk mempercepat query saat proses *Push*.

## 2. Pembaruan Operasi CRUD Lokal
- [x] Pastikan setiap **Insert** barang atau transaksi baru otomatis men-generate `uuid` (UUIDv4) dan menyetel `sync_status = 'pending'`.
- [x] Pastikan setiap **Update** master barang otomatis memperbarui `updated_at` (UTC) dan menyetel `sync_status = 'pending'`.
- [x] Pastikan transaksi stok tetap bersifat *append-only* (tidak mengubah/menimpa histori yang sudah `synced`).

## 3. Penyimpanan Profil Koneksi (Mumble-Style)
- [x] Buat struktur penyimpanan profil koneksi lokal (JSON/tabel `server_profiles`) dengan field:
  - `profile_name`
  - `address`
  - `address_key`
  - `warehouse`
  - `warehouse_key`
  - `username`
  - `password` / `access_token` (disimpan aman)
  - `last_sync_at`
- [x] Implementasikan fungsi CRUD profil koneksi (Tambah, Edit, Hapus, Pilih Profil Aktif).

## 4. Unit Test Fase 2.1
- [x] Uji migrasi database dari versi lama ke skema v2 (pastikan data lama tidak hilang dan terisi `uuid`).
- [x] Uji insert/update lokal menghasilkan `uuid` valid dan `sync_status = 'pending'`.
- [x] Uji penyimpanan dan pembacaan beberapa profil koneksi Mumble-style.
