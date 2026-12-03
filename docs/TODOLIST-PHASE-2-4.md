# TODOLIST Phase 2.4: Build `.exe` & Deploy Hostinger (Release MVP)

Target fase ini adalah menyiapkan rilis produksi untuk kedua sisi: **Laravel API** di Shared Hosting Hostinger dan **aplikasi desktop `.exe`** untuk pengguna akhir.

## 1. Persiapan Deploy Laravel API (`api/`) ke Hostinger
- [ ] Buat database MySQL dan user di hPanel Hostinger.
- [ ] Upload isi folder `api/` (kecuali `tests/`, `node_modules/`, dan `.env` lokal) ke server Hostinger.
- [ ] Atur `.env` produksi di Hostinger:
  - `APP_ENV=production`, `APP_DEBUG=false`, `APP_URL=https://domain-anda.com`
  - Kredensial `DB_HOST`, `DB_DATABASE`, `DB_USERNAME`, `DB_PASSWORD`
  - `STOCKCARD_ADDRESS_KEY_HASH` (generate via `Hash::make`)
- [ ] Arahkan document root domain/subdomain ke folder `api/public/` (atau atur `.htaccess` redirect ke `public/`).
- [ ] Jalankan `php artisan migrate --force` dan `php artisan config:cache` + `php artisan route:cache`.
- [ ] Buat data awal `warehouses` (kode gudang & `warehouse_key` hashed).
- [ ] (Opsional) Aktifkan Cloudflare untuk proteksi DDoS dan SSL/HTTPS.

## 2. Build Aplikasi Desktop `.exe` (`desktop/`)
- [ ] Pastikan seluruh unit test di `desktop/` lulus (`python -m pytest -q`).
- [ ] Perbarui `KartuStok.spec` jika diperlukan (pastikan `requests` dan `docs/app_icon.ico` ikut ter-bundle).
- [ ] Build `.exe` dengan PyInstaller dari dalam `desktop/`:
  ```powershell
  pyinstaller KartuStok.spec --clean
  ```
- [ ] Uji file `.exe` hasil build di `desktop/dist/` pada mode **Offline** dan mode **Sync** ke API produksi.

## 3. Verifikasi Akhir (End-to-End)
- [ ] Uji registrasi & login Mumble-style dari `.exe` ke API Hostinger.
- [ ] Uji skenario PC baru join (*initial pull*) dan sinkronisasi dua perangkat tanpa konflik ID/stok.
