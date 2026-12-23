# StockCard — Aplikasi Kartu Stok (Offline-First & Multi-Warehouse Sync)

Aplikasi kartu stok barang berbasis desktop (**Python + SQLite**) yang berjalan secara **offline-first** sebagai mode utama, serta mendukung sinkronisasi **multi-warehouse** opsional melalui **Laravel API** dan pendamping **PWA Mobile** (autentikasi *QR Pairing* sekali pakai dari Desktop).

---

## Struktur Repositori

```text
stockCard/
├── desktop/   # Aplikasi desktop Python (.exe), SQLite lokal, dan unit tests
├── api/       # Backend Laravel API (Sanctum, sync multi-warehouse, PWA Mobile, feature tests)
└── docs/      # PRD, panduan desain (DESIGN-DESKTOP & DESIGN-MOBILE), dan todolist pengembangan
```

---

## Versi & Matriks Kompatibilitas

> **Versi Rilis Aktif:** `v4.2.0` (PRD v6 — Desktop `.exe` + Laravel API + PWA Mobile)

| Versi | Fokus Utama | Status | Dukungan Versi Sebelumnya |
| :--- | :--- | :--- | :--- |
| **`v1.x`** | Desktop offline-first (Python + SQLite), ekspor Excel A4 & backup | Selesai | — (rilis awal) |
| **`v2.x`** | Online-offline sync multi-warehouse (Laravel API + *Mumble-style*) | Selesai | **v1** (auto-migrasi SQLite lokal + backup `.db`) |
| **`v3.x`** | Harga snapshot Bahan Baku, pengeluaran bulanan & kategori opsional | Selesai | **v1 – v2** (auto-migrasi SQLite & kompatibel API v2) |
| **`v4.0.0`** | PWA Mobile (QR pairing, strict `15/13/10`, tanpa Arsip, hardening sync/auth) | Selesai | **v1 – v3** (DB Desktop v1–v3 & `.exe` v2–v4) |
| **`v4.1.0`** *(PRD v5)* | Conscious Auto-Sync (`Save → Push + Pull`), paginasi Detail PWA & fix soft-delete | Selesai | **v2 – v4.0** (0 migrasi MySQL, `.exe` v4.0 tetap aman) |
| **`v4.2.0`** *(PRD v6)* | Pelacakan input massal (`bulk_group_uuid`), read-only `username`, backfill & cache `VerifyAddressKey` | **Aktif (Uji E2E)** | **v2 – v4.1** (kolom `NULLABLE` + *preserve* utk `.exe` lama) |

---

## Menjalankan Aplikasi Desktop (`desktop/`)

1. Masuk ke folder `desktop/` dan aktifkan virtual environment:
   ```powershell
   cd desktop
   .venv\Scripts\Activate.ps1
   ```
2. Install dependensi (jika belum):
   ```powershell
   pip install -r requirements.txt
   ```
3. Jalankan aplikasi:
   ```powershell
   python main.py
   ```
4. Jalankan unit tests:
   ```powershell
   python -m pytest -q
   ```
5. Build file `.exe` (output di `desktop/dist/KartuStok.exe`):
   ```powershell
   python -m PyInstaller KartuStok.spec --clean --noconfirm
   ```

---

## Menjalankan Backend API & PWA (`api/`)

1. Masuk ke folder `api/` dan install dependensi:
   ```powershell
   cd api
   composer install
   npm install
   ```
2. Salin `.env.example` ke `.env`, atur koneksi database (MySQL / SQLite), lalu generate key:
   ```powershell
   php artisan key:generate
   ```
3. Atur konfigurasi keamanan di `.env`:
   - `STOCKCARD_ADDRESS_KEY_HASH`: hash bcrypt dari `X-Address-Key` (`php artisan tinker --execute="echo Hash::make('your-key');"`).
   - `STOCKCARD_ALLOW_AUTO_CREATE_WAREHOUSE=false` (direkomendasikan untuk produksi agar pembuatan gudang hanya melalui CLI).
4. Build aset PWA (hasil di `api/public/build/` ikut di-track agar `git pull` di Hostinger langsung sinkron):
   ```powershell
   npm run build
   ```
5. Jalankan migrasi dan feature tests:
   ```powershell
   php artisan migrate
   php artisan test
   ```

### Perintah Artisan Darurat / Admin
```powershell
php artisan stockcard:create-warehouse {code} {name?} --key=...
php artisan stockcard:reset-password {warehouse} {username} --password=... --revoke-tokens
php artisan stockcard:revoke-tokens {warehouse} {username?}
```

### Catatan Deploy Hostinger (`storage/app`)
Folder `api/storage/app/private` dan `api/storage/app/public` di-ignore di Git agar dapat di-*symlink* secara aman di shared hosting Hostinger tanpa mengganggu status repositori.

---

## Highlights Pelacakan Massal & Hardening (`v4.2.0` / PRD v6)
- **`bulk_group_uuid` lintas Desktop & PWA:** setiap simpan `Massal` dikelompokkan dalam 1 UUIDv4, dilengkapi dialog **`Riwayat`** (`Desktop`) & bottom sheet **`Riwayat Input Massal`** (`PWA`, tetap 4 tab) plus badge **`Massal`** dan **`Hapus Rombongan (N)`** atomik.
- **Read-only penginput (`username`) + Backfill otomatis:** `SyncController::pull()` menyertakan `username` dari `user_id` eksisting; saat Desktop lama upgrade dan online pertama kali, transaksi `synced` lama otomatis di-backfill satu kali tanpa mengubah `sync_status`.
- **Ketahanan *initial pull* & Hostinger:** perangkat baru (`!last_sync_at`) commit per halaman + tampil progres halaman + banner `Perangkat baru — tekan Sync Sekarang`, jeda `180ms` antar batch push PWA, serta cache verifikasi positif `VerifyAddressKey` (`5` menit, auto-invalidasi saat hash `.env` berubah).
- **Backward compatible:** `.exe` v4.0/v4.1 lama tetap aman (*preserve rule* mencegah `bulk_group_uuid` tertimpa `NULL`).
- **Polish UI Desktop:** tombol icon **`🌐`** Server & **`🔄`** Sync di kiri label status, icon **`💾`** Backup Database & **`📜`** Riwayat Input Massal (dengan tooltip), tombol **`👥 Pengguna`** (`GET /api/v1/warehouse/users`), label **`Login Ulang`** / proteksi **`Register`**, serta penyimpanan `password` profil lokal.

---

## Highlights Conscious Auto-Sync (v5)
- **Mobile PWA (`api/resources/js/pwa/`):** auto-sync **`Save → Push → Pull`** aktif default saat online (`Menyimpan & sinkron...`, ikon sync Top Bar berputar, `beforeunload` guard selama sync, riwayat 10 sync lokal di tab `Lainnya`, serta proteksi data offline saat `401`/`403`).
- **Desktop (`desktop/`):** checkbox opsional **`Auto-Sync saat simpan (Push + Pull)`** per profil di **`Pengaturan Koneksi Server`** (default **`OFF`**), *single-flight* dengan progress bar, nol popup sukses pada auto-sync, serta **`WM_DELETE_WINDOW` close guard**.
- **Aman & Hemat Hosting:** nol polling otomatis saat idle, timeout *fail-fast* (`10` detik auto / `15` detik manual), **0 migrasi MySQL Server**, dan `.exe` v4 lama tetap 100% kompatibel.
- **Offline tetap utama:** saat offline atau koneksi gagal, data tersimpan aman secara lokal dan dikirim ulang lewat tombol **`Sync`**.

---

## Highlights PWA Mobile (v4)
- **Offline-first** dengan IndexedDB + *manual sync* (pagination `has_more`, `network-first` app shell di Service Worker `v3`).
- **Tanpa Arsip / Trash (`Arsip / Pulihkan`)** dan **tanpa form login** di web (akses hanya via QR sekali pakai dari Desktop).
- **Tipografi strict `15 / 13 / 10`** pada Android/default (dan otomatis `16px` khusus `<input>/<select>/<textarea>` di iOS WebKit anti auto-zoom).
- **Warna stok tegas & tenang:** `< 0` merah (`#B91C1C`), `= 0` amber (`#B45309`), `> 0` hitam.
- **Alur `Massal` & `Ringkasan` terpisah per tipe:** pemilih `Produk Jadi | Bahan Baku` di `Massal` (`Distribusi` di header utk Produk Jadi, 1 toggle global `Opsi Lanjutan` dengan simpan draft & konfirmasi singkat), serta filter chip `Semua / Produk Jadi / Bahan Baku` di `Ringkasan`.

---

## Dokumentasi
- [Desain Desktop](docs/DESIGN-DESKTOP.md)
- [Desain Mobile (PWA)](docs/DESIGN-MOBILE.md)
- [PRD v2 (Online-Offline First)](docs/PRD-v2.md)
- [Phase 2.1 — Skema Lokal & Profil Koneksi](docs/TODOLIST-2/TODOLIST-PHASE-2-1.md)
- [Phase 2.2 — Backend Laravel API](docs/TODOLIST-2/TODOLIST-PHASE-2-2.md)
- [Phase 2.3 — Client Sync Engine & UI](docs/TODOLIST-2/TODOLIST-PHASE-2-3.md)
- [Phase 2.4 — Build `.exe` & Deploy Hostinger](docs/TODOLIST-2/TODOLIST-PHASE-2-4.md)
- [Phase 2.5 — UX Polish, Soft-Delete Sync & Audit Log](docs/TODOLIST-2/TODOLIST-PHASE-2-5.md)
- [PRD v3 (Harga Snapshot Bahan Baku & Penyesuaian Ekspor)](docs/PRD-v3.md)
- [Phase 3.1 — Migrasi Skema SQLite Lokal (v1/v2 → v3)](docs/TODOLIST-3/TODOLIST-PHASE-3-1.md)
- [Phase 3.2 — Backend Laravel API (Kompatibilitas Sync v2/v3)](docs/TODOLIST-3/TODOLIST-PHASE-3-2.md)
- [Phase 3.3 — Logika Bisnis & Sync Desktop](docs/TODOLIST-3/TODOLIST-PHASE-3-3.md)
- [Phase 3.4 — Pembaruan UI Progressive Disclosure & Filter](docs/TODOLIST-3/TODOLIST-PHASE-3-4.md)
- [Phase 3.5 — Ekspor Excel Harga & Pengujian](docs/TODOLIST-3/TODOLIST-PHASE-3-5.md)
- [Phase 3.6 — Penguncian Harga Bahan Baku & Penyempurnaan Excel](docs/TODOLIST-3/TODOLIST-PHASE-3-6.md)
- [PRD v4 (PWA Mobile Web App, QR Auth & Mode Offline)](docs/PRD-v4.md)
- [Phase 4.1 — Database, Stealth Security Gate & QR Pairing API](docs/TODOLIST-4/TODOLIST-PHASE-4-1.md)
- [Phase 4.2 — Desktop Buka Web (QR Pairing & Manajemen Sesi Web)](docs/TODOLIST-4/TODOLIST-PHASE-4-2.md)
- [Phase 4.3 — Fondasi PWA, IndexedDB, Mesin Sync Manual & Landing Page](docs/TODOLIST-4/TODOLIST-PHASE-4-3.md)
- [Phase 4.4 — Implementasi Layar Inti & Parity Fitur PWA Mobile](docs/TODOLIST-4/TODOLIST-PHASE-4-4.md)
- [PRD v5 (Conscious Auto-Sync: Save → Push + Pull)](docs/PRD-v5.md)
- [Phase 5.1 — Fondasi Conscious Auto-Sync & Ketahanan Data PWA](docs/TODOLIST-5/TODOLIST-PHASE-5-1.md)
- [Phase 5.2 — Integrasi View PWA, Feedback UI & Build Vite](docs/TODOLIST-5/TODOLIST-PHASE-5-2.md)
- [Phase 5.3 — Pengaturan, Engine Auto-Sync & Close Guard Desktop](docs/TODOLIST-5/TODOLIST-PHASE-5-3.md)
- [Phase 5.4 — Uji E2E Lintas Perangkat, Build Rilis & Dokumentasi](docs/TODOLIST-5/TODOLIST-PHASE-5-4.md)
- [PRD v6 — `v4.2.0` (Pelacakan Input Massal `bulk_group_uuid` & Hardening Skala)](docs/PRD-v6.md)
- [Phase 6.1 — Skema MySQL `bulk_group_uuid`, Preserve Rule & Read-Only `username`](docs/TODOLIST-6/TODOLIST-PHASE-6-1.md)
- [Phase 6.2 — Desktop `bulk_group_uuid`, Riwayat Massal & Backfill `username`](docs/TODOLIST-6/TODOLIST-PHASE-6-2.md)
- [Phase 6.3 — Mobile PWA `bulk_group_uuid`, Sheet Riwayat & Badge `Massal`](docs/TODOLIST-6/TODOLIST-PHASE-6-3.md)
- [Phase 6.4 — Hardening Skala Opsional & Rilis `v4.2.0`](docs/TODOLIST-6/TODOLIST-PHASE-6-4.md)
