# TODOLIST Phase 6.4: Hardening Skala Opsional & Rilis `v4.2.0`

Target fase ini adalah mengeksekusi item penguatan skala/keamanan **opsional** (hanya bila *trigger operasional* pada **PRD v6 Bagian 5.2** sudah terpenuhi) dan menutup rilis **`v4.2.0`** secara bersih.

## 1. Hardening Skala & Keamanan Opsional *(Kerjakan Hanya Sesuai Trigger)*
- [x] **Optimasi Cache `VerifyAddressKey` (`api/`):**
  - *Trigger:* trafik sync di Hostinger mulai padat atau latency batch sync terasa lambat akibat bcrypt per request.
  - Cache hasil verifikasi positif `X-Address-Key` di Laravel Cache (TTL `5` menit, key menyertakan hash `.env` sehingga rotasi langsung membatalkan cache; hasil gagal tidak di-cache).
- [ ] **UI Revoke Token Desktop Sanctum (`desktop/` + `api/`):** *(ditunda hingga trigger ≥ 3 PC aktif/gudang terpenuhi)*
  - *Trigger:* 1 gudang mulai memiliki ≥ 3 PC aktif atau ada rotasi staf PC.
  - Tambahkan endpoint list/revoke token Sanctum desktop di `api/` dan dialog/tab ringkas di `ServerDialog` (`desktop/`).
- [ ] **Enkripsi Lokal `server_profiles` (Windows DPAPI) (`desktop/`):** *(ditunda hingga trigger audit keamanan/file `.db` berpindah terpenuhi)*
  - *Trigger:* file `.db` / backup lokal sering berpindah perangkat atau dibutuhkan audit keamanan lebih ketat.
  - Enkripsi `access_token` dan kunci rahasia di SQLite lokal dengan Windows DPAPI (fallback aman bila non-Windows saat unit test).

## 2. Build Artefak & Deploy `v4.2.0`
- [x] Jalankan seluruh test suite:
  - `php artisan test` di `api/` *(29/29 passed + `SecurityMiddlewareTest`)*
  - `npm.cmd run build` di `api/` *(built in `502ms`)*
  - `pytest` di `desktop/.venv` *(160/160 passed)*
- [x] Build ulang `desktop/dist/KartuStok.exe` via `PyInstaller KartuStok.spec --clean --noconfirm`. *(Build selesai bersih dalam `31s`).*
- [ ] Deploy ke Hostinger:
  - `git pull`
  - **Jalankan `ALTER TABLE` manual** *(karena migrasi `2026_12_03_000004_create_stock_transactions_table.php` diedit langsung)*:
    `ALTER TABLE stock_transactions ADD COLUMN bulk_group_uuid CHAR(36) NULL AFTER item_uuid, ADD INDEX idx_stock_trans_wh_bulk (warehouse_id, bulk_group_uuid);`
  - Pastikan aset `api/public/build/` dan `sw.js` `stockcard-pwa-v5` terlayani bersih.

## 3. Dokumentasi & Penutupan Rilis `v4.2.0`
- [x] Perbarui status di [PRD-v6.md](file:///d:/SandBox/Antigravity/stockCard/docs/PRD-v6.md) menjadi `Implemented — Menunggu verifikasi E2E & deploy Hostinger`.
- [x] Perbarui versi rilis aktif di [README.md](file:///d:/SandBox/Antigravity/stockCard/README.md) dari `v4.1.0` → **`v4.2.0`**.
- [x] Verifikasi `git status --short` bersih dari file `.db`, `.bak`, dan kredensial lokal.
