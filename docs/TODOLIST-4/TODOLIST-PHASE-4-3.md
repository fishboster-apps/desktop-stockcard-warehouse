# TODOLIST Phase 4.3: Fondasi PWA, IndexedDB & Mesin Sync Manual (`api/`)

Target fase ini adalah membangun jembatan `/web-api/*` berbasis cookie sesi web, konfigurasi PWA (`manifest.webmanifest` & `sw.js`), kerangka tampilan sesuai `docs/UI-RULE-MOBILE.md`, serta mesin penyimpanan lokal **IndexedDB** dan **Sync Manual + Gate Wajib Sync**.

## 1. Endpoint Web-API untuk PWA (`api/routes/web.php`)
- [x] Daftarkan grup route `/web-api/*` di bawah middleware `web.security`, `web.session`, dan `throttle:web-pwa-api`:
  - `GET /web-api/session`: mengembalikan info `warehouse`, `user`, `last_active_at`, dan sisa masa aktif sesi 30 hari.
  - `POST /web-api/sync/push` & `GET /web-api/sync/pull`: meneruskan langsung ke `SyncController` (`push` & `pull`) menggunakan konteks `user` dan `warehouse` dari `web.session`.
  - `GET /web-api/warehouse/logs`, `GET /web-api/warehouse/trash`, `POST /web-api/warehouse/restore`: meneruskan ke `WarehouseController` dengan konteks `web.session`.

## 2. Konfigurasi PWA & Aset Statis (`api/public/` & `.htaccess`)
- [x] Buat `api/public/manifest.webmanifest` (`name: "Kartu Stok"`, `start_url: "/app"`, `scope: "/app"`, `display: "standalone"`, `theme_color: "#FFFFFF"`, `background_color: "#F8F9FA"`, serta ikon PWA `192x192` dan `512x512`).
- [x] Buat `api/public/sw.js` (Service Worker ringan):
  - Cache-first khusus app shell (`/app` dan aset `/build/*`).
  - **Network-only** (tidak pernah di-cache) untuk `/web-api/*` dan `/auth/qr/*` agar status `Online`/`Offline` dan sync tetap akurat.
- [x] Pastikan `.htaccess` root tetap meneruskan request ke `api/public/` dengan benar sehingga file statis PWA (`manifest.webmanifest`, `sw.js`, `/build/*`, ikon) dapat diakses tanpa terblokir.

## 3. App Shell & Design Tokens CSS (`api/resources/views/pwa/` & `api/resources/css/pwa.css`)
- [x] Buat `api/resources/css/pwa.css` sesuai `docs/UI-RULE-MOBILE.md`:
  - Palet warna fungsional terkunci (`--bg-page: #F8F9FA`, `--bg-surface: #FFFFFF`, `--color-primary: #1D4ED8`, `--color-in: #15803D`, `--color-out: #B91C1C`, `--color-warn: #B45309`).
  - Tipografi sistem offline-ready, `font-size: 16px` pada semua input/select/textarea, tinggi elemen interaktif minimal `44px`, `max-width: 480px` rata tengah, dan **zero AI-slop** (tanpa gradien, glassmorphism, shadow tebal, atau animasi dekoratif).
- [x] Buat `api/resources/views/pwa/app.blade.php` dengan kerangka tetap:
  - `Sticky Top Bar` (judul gudang + chip status `Online` / `Offline` / `Belum sync: N`).
  - `Banner Wajib Sync` (tersembunyi secara default; muncul saat `Online` dan `dirtyCount > 0`).
  - `Area Konten Utama` (scrollable) + `Toast` datar 2 detik.
  - `Bottom Navigation Bar (56 px)` berisi 4 tab: `Stok`, `Massal`, `Ringkasan`, `Lainnya`.
- [x] Daftarkan `resources/css/pwa.css` dan `resources/js/pwa/app.js` pada `api/vite.config.js` dan perbarui route `GET /app` untuk merender `view('pwa.app')`.

## 4. Engine IndexedDB & Mesin Sync Manual (`api/resources/js/pwa/`)
- [x] Buat `db.js` (IndexedDB `stockcard_pwa_db`):
  - Object store `items` (`keyPath: "uuid"`, index `type`, `is_dirty`).
  - Object store `transactions` (`keyPath: "uuid"`, index `item_uuid`, `is_dirty`).
  - Object store `meta` (`last_sync_at`, `warehouse_info`).
- [x] Buat `sync.js`:
  - Fungsi `syncNow()`: kumpulkan record `is_dirty` dari IndexedDB, kirim bertahap (`max: 100` per batch) ke `POST /web-api/sync/push` dengan header `X-CSRF-TOKEN`, lalu panggil `GET /web-api/sync/pull?since=...`, simpan ke IndexedDB, dan reset `is_dirty`.
  - Listener `online` / `offline`: **tanpa auto-sync**; aktifkan **Gate Wajib Sync** saat `Online` dan `dirtyCount > 0` (menonaktifkan tombol input baru sampai `syncNow()` berhasil).
  - Penanganan `401 Unauthorized`: bersihkan IndexedDB lokal dan tampilkan layar terkunci meminta scan QR ulang dari Desktop.

## 5. Verifikasi & Feature Test Fase 4.3
- [x] Buat feature test di `api/tests/Feature/WebPwaSyncTest.php` untuk menguji `/web-api/session`, `/web-api/sync/push`, dan `/web-api/sync/pull` menggunakan cookie `web.session` (serta penolakan `401` jika sesi dicabut).
- [x] Jalankan `npm run build` di `api/` dan `php artisan test` untuk memastikan aset Vite ter-compile dan seluruh test lulus.

## 6. Public Landing Page (`GET /` — Opsional / Pasca-MVP Shell)
- [x] Buat halaman statis `api/resources/views/landing.blade.php` yang menampilkan profil proyek StockCard, tautan GitHub Repository, dan informasi kontak (tanpa form login, tanpa API call, dan tanpa tautan ke `/app`).
- [x] Ganti respons `GET /` (saat belum memiliki sesi) dari `errors.stealth-404` ke `landing.blade.php`, sambil memastikan `GET /app` tanpa sesi tetap mengembalikan `404`.
