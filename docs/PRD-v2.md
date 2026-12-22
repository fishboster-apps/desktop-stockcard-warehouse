# PRD v2: StockCard Online-Offline First (MVP)

> **Versi:** `v2.x` · **Status:** Selesai  
> **Dukungan Versi Sebelumnya:** Mendukung **v1** (auto-migrasi SQLite lokal dengan auto-backup `.db`).

## 1. Overview
StockCard v2 adalah pengembangan lanjutan dari aplikasi desktop StockCard yang menambahkan kemampuan **online-offline first** berbasis **Laravel API** untuk kebutuhan *multi-warehouse*.

- **Mode Offline (Open-Source / Default):** Aplikasi `.exe` Python tetap berjalan 100% lokal menggunakan SQLite tanpa memerlukan koneksi internet atau server API.
- **Mode Online-Sync (Berlisensi API):** Pengguna yang memiliki akses ke endpoint Laravel API dapat menghubungkan aplikasinya untuk menyinkronkan data barang dan transaksi stok antar perangkat/gudang secara aman.
- **Konsistensi:** Pengguna lama tetap dapat menggunakan aplikasi dengan alur kerja yang sama tanpa perubahan UI yang mengganggu.

---

## 2. Requirements
### 2.1. Fungsional
- **Koneksi Mumble-Style:** Client mendukung 6 parameter koneksi (`address`, `address_key`, `warehouse`, `warehouse_key`, `username`, `password`) dan dapat menyimpan beberapa profil server.
- **Registrasi Mandiri:** Pengguna dapat mendaftarkan `username` & `password` baru langsung dari client selama `address`, `address_key`, `warehouse`, dan `warehouse_key` valid di server.
- **Offline-First:** Input master barang dan transaksi stok tetap berjalan penuh saat offline.
- **Manual Sync dengan Progress Bar:** Sinkronisasi dipicu secara manual oleh pengguna melalui tombol **Sync**, dengan progress bar deterministik (`0% - 100%`) per *batch*.

### 2.2. Non-Fungsional & Keamanan
- **Anti-Konflik ID:** Semua data yang disinkronkan wajib menggunakan **UUIDv4** (bukan `AUTO_INCREMENT` integer) agar tidak bentrok antar perangkat.
- **Zero Breaking Change:** Fitur sync bersifat opsional; aplikasi tetap berfungsi normal jika tidak dikonfigurasi ke API.
- **Keamanan Kredensial:** `password`, `warehouse_key`, dan `address_key` wajib di-hash di server; client hanya menyimpan *Bearer Token* setelah login.
- **Proteksi API & Mitigasi Error:**
  - *Rate Limiting* (`throttle`), *early reject* di middleware `X-Address-Key`, dan pembatasan ukuran *batch* payload.
  - Setiap *batch* penyimpanan lokal dibungkus **SQLite Transaction** (`COMMIT/ROLLBACK`) dan didahului **Auto-Backup `.db`** sebelum migrasi skema.
- **Idempotency:** Endpoint `push` di Laravel harus aman terhadap *retry* jika koneksi terputus di tengah proses.

---

## 3. Core Features
1. **Manajemen Profil Server (Mumble-Style):**
   - Tambah, edit, hapus, dan pilih profil koneksi (`address`, `address_key`, `warehouse`, `warehouse_key`, `username`, `password`).
   - Fitur *Test Connection* / *Login* / *Register* langsung dari dialog pengaturan.
2. **Sinkronisasi Multi-Warehouse (Push & Pull):**
   - **Push:** Mengirim data lokal berstatus `pending` ke Laravel API per *batch* (misal 50 record/request).
   - **Pull:** Mengambil pembaruan data dari server sejak `last_sync_at` untuk `warehouse` terkait.
3. **Resolusi Konflik & Fleksibilitas Edit/Hapus:**
   - **Transaksi Stok & Master Barang (Last-Write-Wins + Soft Delete):**
     - Transaksi yang sudah `synced` tetap dapat diedit/dihapus jika diperlukan (dengan popup konfirmasi khusus di UI), dan perubahannya ikut disinkronkan ke perangkat lain berdasarkan `updated_at` (UTC) dan `deleted_at`.
4. **Real Progress Indicator & Tampilan Minimalis:**
   - Tombol koneksi (`🌐`) dan sync (`🔄` / `🔄•` jika ada data pending) menggunakan ikon ringkas dengan *tooltip*.
   - Status bar menampilkan `Mode Offline` atau `Terhubung: [Warehouse] • Sync: [Waktu]` tanpa polusi visual.
   - Progress bar berjalan berdasarkan jumlah *batch* yang selesai diproses (`batch_selesai / total_batch`).
5. **Pemulihan Data & Audit Log Warehouse (di Pengaturan Server):**
   - Tombol **Arsip / Pulihkan Data** dan **Riwayat Aktivitas (`warehouse_logs`)** tersedia di dalam dialog Pengaturan Server saat sudah terhubung.

---

## 4. User Flow
### 4.1. Setup Koneksi Pertama Kali
1. Pengguna membuka menu **Pengaturan Koneksi Server**.
2. Pengguna mengisi/memilih profil: `address`, `address_key`, `warehouse`, `warehouse_key`, `username`, `password`.
3. Jika belum punya akun di gudang tersebut, pengguna klik **Register**; jika sudah, klik **Login / Simpan Profil**.
4. Sistem memvalidasi ke Laravel API dan menyimpan *Bearer Token* serta profil ke config lokal.

### 4.2. Penggunaan Harian & Sync
1. Pengguna bekerja seperti biasa (tambah barang, catat stok masuk/keluar) baik saat online maupun offline; data tersimpan di SQLite lokal dengan `sync_status = 'pending'`.
2. Saat ingin menyinkronkan data, pengguna menekan tombol **Sync**.
3. Sistem menjalankan proses *Push* -> *Pull* secara bertahap dan menggerakkan **Progress Bar** hingga `100%`.
4. Status data berubah menjadi `synced` dan `last_sync_at` diperbarui.

---

## 5. Architecture
- **Client (Python `.exe`):**
  - Bertindak sebagai *Offline-First Desktop Client* dengan SQLite sebagai *Single Source of Truth* lokal.
  - Modul `SyncService` menjalankan *Push* dan *Pull* di *background thread* (agar UI tidak *freeze*) dan mengirimkan sinyal progres ke Progress Bar.
- **Server (Laravel API):**
  - **Middleware Lapis 1 (Lisensi/Server):** Memvalidasi header `X-Address-Key`.
  - **Middleware Lapis 2 (Gudang & User):** Memvalidasi `warehouse`, `warehouse_key`, dan `Bearer Token` (Laravel Sanctum).
  - **Endpoint MVP:**
    - `POST /api/v1/auth/register`
    - `POST /api/v1/auth/login`
    - `POST /api/v1/sync/push`
    - `GET /api/v1/sync/pull?since={timestamp}&page={n}`

---

## 6. Database Schema
### 6.1. Penambahan pada SQLite Lokal
Tabel yang disinkronkan (Master Barang & Transaksi Stok) ditambahkan kolom:
- `uuid` (`TEXT UNIQUE NOT NULL`) — di-generate di client saat insert.
- `sync_status` (`TEXT NOT NULL DEFAULT 'pending'`) — nilai: `'pending'` | `'synced'`.
- `updated_at` (`TEXT NOT NULL`) — format ISO-8601 UTC.

### 6.2. Tabel Utama di Laravel (Server)
- `warehouses`: `id`, `code` (unik), `warehouse_key` (hashed), `name`, `created_at`, `updated_at`.
- `users`: `id`, `warehouse_id`, `username`, `password`, `created_at`, `updated_at`.
- `items`: `uuid` (PK), `warehouse_id`, `code`, `name`, `unit`, `updated_at`, `deleted_at`.
- `stock_transactions`: `uuid` (PK), `warehouse_id`, `item_uuid`, `type` (`in`/`out`), `qty`, `note`, `user_id`, `created_at`, `updated_at`.

---

## 7. Tech Stack & Hosting
- **Client:** Python 3.x (`.exe` via PyInstaller), SQLite3, GUI Framework eksisting (PyQt/PySide/Tkinter), `requests` / `httpx` untuk komunikasi HTTP. Mendukung `address` berupa domain HTTPS maupun `IP:PORT`.
- **Backend:** Laravel (PHP 8.2+), Laravel Sanctum (Bearer Token Auth), MySQL (kompatibel dengan Shared Hosting Hostinger, opsional di belakang Cloudflare untuk proteksi DDoS & SSL).
- **Format Pertukaran Data:** JSON over HTTPS/HTTP.

---

## 8. Design Guidelines
- **Konsistensi UI:** Tidak mengubah tata letak utama pencarian barang, dialog transaksi, dan export laporan.
- **Penempatan Fitur Baru:**
  - Tombol **Pengaturan Server** diletakkan di menu bar / toolbar sekunder.
  - Indikator status (**Offline** / **Terhubung: [Warehouse]**) dan tombol **Sync** + **Progress Bar** diletakkan di *status bar* atau *header* secara ringkas.
- **Feedback Visual:** Progress bar wajib menampilkan progres nyata per *batch* dan pesan error yang jelas jika `address_key` / `warehouse_key` salah atau koneksi terputus.

---

## 9. Development Process Flow
1. **Fase 1 — Persiapan Skema Lokal (Python):**
   - Migrasi SQLite untuk menambahkan `uuid`, `sync_status`, dan `updated_at` pada tabel eksisting.
2. **Fase 2 — Backend Laravel API (MVP):**
   - Setup tabel `warehouses`, `users`, `items`, `stock_transactions`, middleware `address_key` & `warehouse_key`, serta 4 endpoint utama (`register`, `login`, `push`, `pull`).
3. **Fase 3 — Client Sync Engine & Config:**
   - Implementasi penyimpanan profil Mumble-style, `SyncService` (*batch push/pull*), dan *thread-safe progress callback*.
4. **Fase 4 — Integrasi UI & Testing:**
   - Tambah dialog Pengaturan Koneksi, tombol Sync + Progress Bar, serta uji skenario offline-to-online dan anti-konflik multi-device.
