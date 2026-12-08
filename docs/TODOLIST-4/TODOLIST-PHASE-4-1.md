# TODOLIST Phase 4.1: Database, Stealth Security Gate & QR Pairing API (`api/`)

Target fase ini adalah membangun fondasi keamanan, skema database sesi web, halaman root stealth `404`, serta API pairing QR sekali pakai (`1 scan = 1 session = 1 gadget`) dan manajemen sesi 30 hari pada proyek Laravel (`api/`).

## 1. Migrasi Database Laravel (`api/database/migrations/`)
- [ ] Buat migrasi tabel `web_pairing_tokens`:
  - `id` (`BIGINT UNSIGNED PK`)
  - `warehouse_id` (`foreignId` -> `warehouses.id`, cascade delete)
  - `user_id` (`foreignId` -> `users.id`, cascade delete)
  - `token_hash` (`CHAR(64)` unique — menyimpan SHA-256 hash dari token acak)
  - `expires_at` (`TIMESTAMP`)
  - `used_at` (`TIMESTAMP NULL`)
  - `created_at` (`TIMESTAMP`)
- [ ] Buat migrasi tabel `web_sessions`:
  - `id` (`BIGINT UNSIGNED PK`)
  - `warehouse_id` (`foreignId` -> `warehouses.id`, cascade delete)
  - `user_id` (`foreignId` -> `users.id`, cascade delete)
  - `session_token_hash` (`CHAR(64)` unique — menyimpan SHA-256 hash dari cookie sesi)
  - `device_label` (`VARCHAR(120)`)
  - `ip_address` (`VARCHAR(45) NULL`)
  - `last_active_at` (`TIMESTAMP`)
  - `revoked_at` (`TIMESTAMP NULL`)
  - `timestamps` (`created_at`, `updated_at`)

## 2. Model Eloquent (`api/app/Models/`)
- [ ] Buat model `WebPairingToken` dengan relasi `warehouse()` dan `user()`, `$casts` datetime (`expires_at`, `used_at`, `created_at`), serta helper `isUsable()`.
- [ ] Buat model `WebSession` dengan relasi `warehouse()` dan `user()`, `$casts` datetime (`last_active_at`, `revoked_at`), serta helper `isActive(int $ttlDays = 30)` dan `revoke()`.

## 3. Rate Limiter, Middleware Sesi & Header Keamanan
- [ ] Daftarkan rate limiter baru di `api/app/Providers/AppServiceProvider.php`:
  - `web-pairing-create`: batas `10` request/menit per user (anti-spam pembuatan token).
  - `web-pairing-exchange`: batas `5` request/menit per IP (anti-brute-force/enumerasi QR).
  - `web-pwa-api`: batas request terukur per `web_session` / IP untuk endpoint PWA.
- [ ] Buat middleware `EnsureActiveWebSession` (`api/app/Http/Middleware/EnsureActiveWebSession.php`) dan daftarkan alias `web.session` di `api/bootstrap/app.php`:
  - Membaca cookie `HttpOnly` (`stockcard_web_session`).
  - Mencocokkan hash SHA-256 ke `web_sessions` (`revoked_at IS NULL` dan `last_active_at >= now()->subDays(30)`).
  - Menyisipkan `web_session`, `user`, dan `warehouse` ke request context.
  - Memperbarui `last_active_at` (*sliding window* 30 hari, di-throttle update-nya misal per 5–15 menit agar tidak membebani DB di setiap request).
  - Jika tidak valid / kedaluwarsa / dicabut: hapus cookie; kembalikan JSON `401` untuk endpoint `/web-api/*` atau **stealth `404`** untuk halaman web.
- [ ] Pastikan header keamanan dasar diterapkan pada route web/aktivasi (`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, dan `Referrer-Policy: no-referrer` pada `/auth/qr/{token}` agar token URL tidak bocor via header `Referer`).

## 4. Controller Pairing, Stealth Gate & Route (`api/routes/api.php` & `api/routes/web.php`)
- [ ] Buat `WebAuthController` untuk endpoint Desktop (di dalam grup `v1` + `address.key` + `auth:sanctum`):
  - `POST /api/v1/web-auth/pairing-token` (throttle `web-pairing-create`): generate token acak kriptografis (`Str::random(48)`), simpan SHA-256 hash dengan `expires_at = now()->addMinutes(5)`, kembalikan `pairing_url` dan `expires_at`.
  - `GET /api/v1/web-auth/sessions`: daftar sesi web yang masih aktif untuk `warehouse_id` / `user_id` terkait (menampilkan `id`, `device_label`, `last_active_at`, `created_at`).
  - `DELETE /api/v1/web-auth/sessions/{id}`: cabut 1 sesi web tertentu (`revoked_at = now()`).
  - `DELETE /api/v1/web-auth/sessions`: cabut seluruh sesi web aktif milik gudang/user tersebut.
- [ ] Ganti `api/resources/views/welcome.blade.php` dengan tampilan stealth polos `errors/stealth-404.blade.php` (HTTP `404 Not Found` generik, tanpa branding Kartu Stok, tanpa form login, tanpa aset aplikasi).
- [ ] Perbarui `api/routes/web.php`:
  - `GET /`: jika cookie sesi web valid, arahkan ke `/app`; jika tidak ada/tidak valid, kembalikan respons HTTP `404` stealth polos.
  - `GET /auth/qr/{token}` (throttle `web-pairing-exchange`):
    - Jalankan transaksi atomik (`UPDATE ... WHERE token_hash = ? AND used_at IS NULL AND expires_at > NOW()` atau `lockForUpdate`) agar 1 token mustahil dipakai bersamaan oleh 2 perangkat.
    - Buat 1 record `web_sessions`, set cookie `stockcard_web_session` (`HttpOnly`, `SameSite=Lax`, `Secure` mengikuti skema HTTPS, durasi 30 hari), lalu redirect ke `/app`.
    - Jika token invalid/sudah dipakai/kedaluwarsa, kembalikan HTTP `404` stealth polos.
  - `GET /app` (middleware `web.session`): sementara tampilkan placeholder terautentikasi untuk diverifikasi sebelum UI PWA dibangun di Fase 4.3–4.4.
  - `POST /web-api/logout` (middleware `web.session` + CSRF): tandai `revoked_at = now()` dan hapus cookie sesi.
- [ ] Verifikasi kompatibilitas `.htaccess` root terhadap routing `/auth/qr/*`, `/app`, dan `/web-api/*` menuju `api/public/index.php`.

## 5. Feature Test Fase 4.1 (`api/tests/Feature/WebAuthTest.php`)
- [ ] Uji `GET /` dan `GET /app` tanpa sesi valid mengembalikan status `404` polos tanpa teks/identitas Kartu Stok.
- [ ] Uji endpoint Desktop `POST /api/v1/web-auth/pairing-token` membuat token hash (bukan plain text) dengan masa berlaku 5 menit.
- [ ] Uji `GET /auth/qr/{token}` dengan token valid: menandai `used_at`, membuat `web_sessions`, memasang cookie `HttpOnly`, dan redirect ke `/app`.
- [ ] Uji `1 scan = 1 session = 1 gadget`: percobaan scan/akses ulang memakai token yang sama langsung ditolak (`404`).
- [ ] Uji token QR yang sudah lewat 5 menit ditolak (`404`).
- [ ] Uji sesi yang `last_active_at` melebihi 30 hari ditolak dan cookie dihapus.
- [ ] Uji pencabutan sesi dari Desktop (`DELETE /api/v1/web-auth/sessions/{id}` & cabut semua) langsung memblokir akses web session tersebut.
- [ ] Uji rate limiter pada `/auth/qr/{token}` mengembalikan HTTP `429` saat melebihi ambang percobaan.
