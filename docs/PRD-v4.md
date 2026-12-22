# PRD v4: PWA Mobile Web App, Autentikasi QR Desktop & Mode Offline Terkendali

> **Versi:** `v4.x` (Rilis aktif saat ini: `v4.0.0`) · **Status:** Selesai *(catatan: fitur `Arsip / Pulihkan` di Mobile telah dihapus sesuai `DESIGN-MOBILE.md`)*  
> **Dukungan Versi Sebelumnya:** Mendukung **v1 – v3** (DB Desktop v1/v2/v3 & sinkronisasi penuh dengan `.exe` v2/v3/v4).

## 1. Overview
StockCard v4 memperluas ekosistem StockCard (v1 desktop offline SQLite, v2 Laravel API sync, dan v3 pelacakan harga snapshot & kategori) ke platform **PWA Mobile Web App** yang di-hosting langsung di dalam proyek Laravel (`api/`).

Rancangan v4 berpegang pada prinsip **MVP ketat, reuse penuh arsitektur Desktop/API yang sudah ada, aman terhadap akses publik/DoS, dan tampilan sederhana anti-polusi visual**:
- **QR-Only & Stealth Root Domain:** Tidak ada halaman login/register publik di web. Pengunjung yang membuka domain secara langsung tanpa sesi valid dan tanpa token QR akan menerima halaman **404 Not Found generik** agar isi aplikasi tidak terekspos.
- **1 Scan = 1 Session = 1 Gadget:** Autentikasi hanya bisa dipicu dari dialog **Pengaturan Koneksi Server** (`ServerDialog`) di aplikasi Desktop melalui tombol **Buka Web** (menampilkan QR Code + tombol **Salin Link URL**).
- **Masa Berlaku 30 Hari & Revoke Instan:** Sesi perangkat otomatis kedaluwarsa setelah **30 hari tidak dibuka/tidak aktif** (*sliding expiration*), dan dapat diputus kapan saja dari Desktop atau dari menu HP.
- **Offline-First Terkendali (Manual Sync):** Menggunakan **IndexedDB** di browser dengan struktur UUID yang identik dengan Desktop. Tidak ada auto-sync di balik layar—pengguna menekan tombol **Sync** secara manual, dan sistem **mewajibkan sync terlebih dahulu** saat koneksi kembali online apabila masih ada data lokal yang tertunda.
- **Parity Fitur Harian Desktop (Tanpa Ekspor Excel):** Menyediakan fitur inti harian Desktop (tab Produk Jadi/Bahan Baku, CRUD item, Detail Kartu Stok, transaksi tunggal & massal, Opsi Lanjutan harga & kategori, Ringkasan, Arsip/Pulihkan, Riwayat Aktivitas) dalam tampilan mobile-first yang ringan sesuai `docs/UI-RULE-MOBILE.md`.

---

## 2. Requirements
### 2.1. Fungsional
- **Pintu Masuk Desktop (`ServerDialog` — `desktop/src/ui/server_dialog.py`):**
  - Menambahkan tombol **`🌐 Buka Web`** pada `ServerDialog` (aktif hanya jika profil server terpilih memiliki token autentikasi aktif).
  - Mengklik **`Buka Web`** memanggil endpoint Laravel untuk membuat *one-time pairing token* (masa berlaku singkat, **5 menit**), lalu menampilkan popup berisi:
    - **QR Code** berisi URL aktivasi web.
    - Tombol **`Salin Link URL`** (menyalin URL aktivasi ke clipboard untuk kasus dibuka dari browser desktop/perangkat lain) dengan umpan balik singkat `"Tersalin!"`.
    - Hitung mundur / keterangan masa berlaku QR (`Berlaku 5 menit, 1x pakai`).
    - Daftar/ringkasan sesi web aktif beserta tombol **`Putuskan Sesi Web`** (cabut per sesi atau seluruh sesi gudang).
- **Stealth Root & Aktivasi QR (`api/`):**
  - Route root (`/`) secara default mengembalikan HTTP `404 Not Found` generik (tanpa form login dan tanpa petunjuk API), **atau** dapat diganti dengan **Public Landing Page statis** (berisi profil proyek StockCard, tautan repositori GitHub/rilis `.exe`, dan kontak/nomor yang bisa dihubungi—**tanpa** form login, **tanpa** panggilan API gudang, dan **tanpa** tautan ke `/app`). Route `/app` tanpa sesi valid tetap wajib mengembalikan `404 Not Found` generik.
  - Route aktivasi khusus (misal `/auth/qr/{token}`) memvalidasi token satu kali pakai:
    - Jika valid & belum kedaluwarsa: token langsung ditandai terpakai (`used_at`), server membuat **1 Web Session** baru yang terikat pada perangkat tersebut (`1 scan = 1 session = 1 gadget`), menyimpan identitas sesi dalam **HttpOnly, Secure, SameSite Cookie**, lalu mengarahkan ke shell PWA (`/app`).
    - Jika token tidak valid, sudah dipakai, atau kedaluwarsa: kembalikan halaman `404 Not Found` generik (atau pesan penolakan minimal tanpa membocorkan detail server).
- **Aturan Sesi 30 Hari & Pemutusan Akses:**
  - Setiap aktivitas/pembukaan aplikasi memperbarui `last_active_at` pada sesi (*sliding window* 30 hari).
  - Jika sesi tidak aktif melebihi **30 hari**, backend menolak sesi dan client PWA otomatis membersihkan kredensial/cache lokal terkait sesi tersebut, lalu mengarahkan ke state terkunci (meminta scan QR ulang dari Desktop).
  - Jika admin memutus sesi dari Desktop (`Putuskan Sesi Web`), permintaan berikutnya dari perangkat terkait langsung ditolak (`401`) dan kredensial lokal dibersihkan.
- **Mode Offline & Wajib Sync Manual:**
  - Seluruh data kerja (`items` dan `stock_transactions`) disimpan lokal di **IndexedDB** agar aplikasi tetap responsif dan dapat membaca/mencatat stok saat tidak ada sinyal.
  - Header aplikasi selalu menampilkan status koneksi secara jelas: **`Online`** atau **`Offline`**, disertai indikator jumlah perubahan lokal belum di-sync (`Belum sync: N`).
  - **Tanpa Auto-Sync:** Perubahan lokal tidak pernah dikirim otomatis di latar belakang tanpa perintah pengguna.
  - **Wajib Sync Saat Koneksi Tersedia:** Jika status jaringan `Online` **dan** masih ada perubahan lokal tertunda (`is_dirty = true`) — atau saat aplikasi baru dibuka kembali dalam kondisi `Online` setelah bekerja offline — aplikasi menampilkan **Blokir/Banner Wajib Sync** yang menonaktifkan aksi input baru sementara hingga pengguna menekan **`Sync Sekarang`** dan proses `push` + `pull` selesai sukses.
- **Parity Fitur Harian (Mengikuti Desktop v1–v3):**
  - **Tab & Daftar Barang:** `Produk Jadi` (`FINISHED_GOODS`) dan `Bahan Baku` (`RAW_MATERIAL`), pencarian real-time (kode/nama), filter `Kategori`, serta indikator stok minus berwarna merah.
  - **CRUD Master Item:** Tambah, Ubah, dan Hapus (soft-delete) item beserta bagian **Opsi Lanjutan** (`Kategori`, `Harga Acuan Terakhir`, `Catatan`) yang tertutup secara default.
  - **Detail Kartu Stok:** Riwayat mutasi per item (`Tanggal`, `Keterangan`, `Distribusi/Exp`, `No. Batch`, `Masuk`, `Keluar`, `Sisa`), filter `Masuk`/`Keluar` (kolom/nilai `Sisa` otomatis disembunyikan jika hanya satu arah aktif), serta toggle tampilkan **`Harga Satuan`** & **`Total Harga`** (default `OFF`).
  - **Transaksi Tunggal & Edit/Hapus:** Catat `Masuk (1)`, `Keluar (1)`, `Ubah Transaksi`, `Hapus Transaksi` (termasuk pilih banyak). Form mewarisi aturan v3: `unit_price` otomatis terisi `latest_price` di dalam **Opsi Lanjutan** (tertutup secara default); transaksi `Masuk` baru yang mengubah harga memperbarui `latest_price`, sedangkan `Keluar` dan `Edit` hanya menyimpan snapshot transaksi.
  - **Input Massal (`Massal: Masuk` & `Massal: Keluar`):** Mengadopsi alur `BulkTransactionDialog` dalam tata letak daftar kartu vertikal agar nyaman di layar HP.
  - **Ringkasan, Arsip/Pulihkan & Riwayat Aktivitas:**
    - `Ringkasan`: Versi ringkas dari *Dashboard Analisis* Desktop (total item, stok menipis/minus, total mutasi, dan total pengeluaran bulanan Bahan Baku).
    - `Arsip / Pulihkan` & `Riwayat Aktivitas`: Memakai endpoint `/api/v1/warehouse/trash`, `/restore`, dan `/logs` yang sudah ada (tersedia saat `Online`).

### 2.2. Non-Fungsional, Pembatasan MVP & Keamanan
- **Pembatasan Ekspor Excel (Tetap di Desktop):**
  - Ekspor `.xlsx` **tidak disertakan pada MVP Mobile** untuk menghindari duplikasi mesin generator multi-sheet yang kompleks (`excel_export.py`), mencegah pembengkakan bundle JS & crash memori di HP spesifikasi rendah, serta menghindari endpoint server-side berat yang berisiko DoS dan tidak berfungsi saat offline.
- **Pembatasan Utilitas Lokal OS:**
  - `Buka Folder Data` dan `Backup Database SQLite` tidak relevan untuk PWA dan tidak dihadirkan di mobile.
- **Proteksi Anti-DoS / DDoS & Keamanan Web/API:**
  - **Rate Limiting Ketat:**
    - Pembuatan QR token oleh Desktop: dibatasi per user/warehouse (misal `10 req/menit`).
    - Aktivasi/penukaran QR token (`/auth/qr/{token}`): dibatasi ketat per IP (misal `5 req/menit`) untuk mencegah enumerasi/tebakan token.
    - Endpoint API PWA & Sync: menggunakan rate limiter terukur (`stockcard-api` / `stockcard-sync`) dengan batas payload maksimal yang sudah ada (`max:100` items/transactions per request di `SyncController`).
  - **Token & Cookie Security:**
    - QR pairing token minimal 32 byte acak kriptografis (`Str::random(48)` / `random_bytes(32)`), disimpan sebagai **hash SHA-256** di database (bukan plain text).
    - Session PWA memakai **HttpOnly, Secure, SameSite=Lax Cookie** (tidak menyimpan Bearer token sensitif di `localStorage` yang rentan terhadap XSS).
    - Proteksi **CSRF** aktif untuk seluruh mutasi berbasis cookie web.
    - Wajib **HTTPS** di produksi dan **Security Headers** standar (`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` pada halaman aktivasi agar token URL tidak bocor via header `Referer`).
    - **CORS** hanya mengizinkan origin resmi domain sendiri.
- **Kepatuhan Desain (`docs/UI-RULE-MOBILE.md`):**
  - Wajib mengikuti aturan visual *Human Indonesia*, tanpa polusi warna, tanpa animasi dekoratif, dan target sentuh minimal `44 px`.

---

## 3. Core Features
1. **Desktop QR Pairing & Session Manager (`ServerDialog`):**
   - Generate QR token 1x pakai (5 menit), salin link URL, pantau & putuskan sesi web aktif langsung dari aplikasi Desktop.
2. **Stealth Domain Gate & 1-Device Session Binding:**
   - Root domain menampilkan 404 generik tanpa sesi; aktivasi QR langsung mengikat 1 sesi ke 1 perangkat dengan masa berlaku sliding 30 hari.
3. **PWA Installable & Offline Storage (IndexedDB):**
   - Dapat dipasang ke Home Screen HP (*Add to Home Screen*), Service Worker hanya men-cache app shell (HTML/CSS/JS/ikon) agar ringan dan cepat dibuka tanpa koneksi.
4. **Manual Sync + Gate Wajib Sync:**
   - Sinkronisasi dua arah (`push` & `pull`) memanfaatkan kontrak `SyncController` yang sudah ada, dengan pemblokiran input baru saat kembali online hingga data tertunda disinkronkan.
5. **Pencatatan Kartu Stok Mobile Lengkap:**
   - Daftar barang + filter kategori, Detail Kartu Stok + toggle harga v3, Input Tunggal & Massal, Ringkasan, serta Arsip/Riwayat Aktivitas.

---

## 4. User Flow
### 4.1. Pairing Awal dari Desktop ke Mobile/Web
1. Admin membuka aplikasi Desktop &rarr; klik ikon **🌐 Pengaturan Koneksi Server** (`ServerDialog`) pada profil server yang sudah login.
2. Admin mengklik tombol **`🌐 Buka Web`**.
3. Desktop memanggil API Laravel untuk membuat token pairing 1x pakai, lalu menampilkan dialog berisi **QR Code** dan tombol **`Salin Link URL`**.
4. Pengguna memindai QR Code dengan kamera HP (atau menempelkan link yang disalin ke browser target).
5. Server memvalidasi token, langsung menghanguskan token tersebut, memasang **Session Cookie 30 hari**, dan membuka halaman utama PWA (`Stok`).

### 4.2. Membuka Domain Langsung Tanpa Sesi / Sesi Kedaluwarsa
1. Pengunjung membuka `https://domain-server.com` secara langsung tanpa cookie sesi valid.
2. Laravel mengembalikan respons **HTTP `404 Not Found` generik** tanpa form login maupun identitas aplikasi.
3. Jika pengguna sebelumnya sudah login namun tidak membuka aplikasi > 30 hari (atau sesi diputus dari Desktop), saat membuka PWA dan tersambung ke server, sesi ditolak &rarr; data kredensial lokal dibersihkan &rarr; pengguna diminta meminta QR baru dari Desktop.

### 4.3. Bekerja Offline & Aturan Wajib Sync Saat Online
1. Di area gudang tanpa sinyal, status di header berubah menjadi **`Offline`**.
2. Pengguna tetap dapat mencari barang, melihat riwayat kartu stok dari IndexedDB, dan mencatat transaksi Masuk/Keluar maupun Master Item; setiap perubahan ditandai `is_dirty` dan penghitung **`Belum sync: N`** bertambah.
3. Saat sinyal kembali (`Online`), aplikasi mendeteksi `Belum sync > 0` dan memunculkan **Banner Wajib Sync** yang menahan input transaksi baru.
4. Pengguna menekan **`Sync Sekarang`** &rarr; aplikasi mengirim perubahan lokal ke `/push`, menarik pembaruan terbaru dari server via `/pull`, menghapus flag `is_dirty`, dan membuka kembali akses input.

### 4.4. Input Transaksi Tunggal, Massal & Opsi Lanjutan Harga
1. Dari tab **`Stok`**, pengguna memilih barang untuk masuk ke **Detail Kartu Stok**, lalu menekan **`+ Masuk`** atau **`- Keluar`** (atau membuka tab **`Massal`** untuk banyak barang sekaligus).
2. Kolom **`▶ Opsi Lanjutan`** (berisi `Harga Satuan`) tertutup secara default; `unit_price` tetap otomatis mengambil `latest_price` di latar belakang (mengikuti aturan v3).
3. Setelah disimpan ke IndexedDB, saldo `Sisa` item langsung terhitung ulang di layar lokal dan siap dikirim pada saat pengguna menekan **Sync**.

---

## 5. Architecture
- **Desktop Client (`desktop/`):**
  - `src/services/sync_client.py`: Penambahan method `create_web_pairing_token()`, `list_web_sessions()`, dan `revoke_web_session()`.
  - `src/ui/server_dialog.py`: Penambahan tombol `Buka Web` dan dialog modal QR Code + Salin Link + Manajemen Sesi Web.
- **Backend & Web Host (`api/`):**
  - **Web Auth & Stealth Gate:**
    - `routes/web.php`: Route `/` mengembalikan `404` jika tidak memiliki cookie web session valid; route `/auth/qr/{token}` untuk pertukaran token; route `/app/{any?}` dilindungi middleware sesi web + batas 30 hari sliding.
    - Controller khusus `WebAuthController` (membuat pairing token dari API desktop yang terautentikasi Sanctum, menukar token menjadi web session cookie, melihat/mencabut sesi, dan logout perangkat).
  - **API Endpoints untuk PWA:**
    - Memanfaatkan logika `SyncController` (`push` & `pull`) serta `WarehouseController` (`logs`, `trash`, `restore`) melalui autentikasi **Web Session Cookie** (atau guard Sanctum SPA/cookie) + middleware pengecekan sesi web aktif (`EnsureActiveWebSession`) agar tetap mematuhi batas 1 perangkat & 30 hari sliding tanpa mengekspos `address.key` / `warehouse.key` ke browser publik.
- **PWA Frontend (`api/resources/views/pwa/` & `api/resources/js/pwa/`):**
  - **App Shell:** Laravel Blade + CSS murni (design tokens dari `docs/UI-RULE-MOBILE.md`) + Vanilla JS modular (atau `Alpine.js` ringan) yang di-bundle Vite.
  - **Local Storage Engine:** IndexedDB (`items`, `transactions`, `meta` sync timestamp & `warehouse_info`).
  - **Service Worker (`public/sw.js` & `public/manifest.webmanifest`):** Cache-first khusus aset statis app shell (CSS/JS/ikon); permintaan API tidak pernah di-cache oleh Service Worker agar status `Online`/`Offline` dan sync tetap akurat.

---

## 6. Database Schema (Penambahan Laravel MySQL)
Tidak ada perubahan pada tabel `items` maupun `stock_transactions`. Penambahan hanya untuk manajemen pairing QR dan sesi web:

1. **Tabel `web_pairing_tokens`:**
   - `id` (`BIGINT UNSIGNED PK`)
   - `warehouse_id` (`FK -> warehouses.id`)
   - `user_id` (`FK -> users.id`)
   - `token_hash` (`CHAR(64) UNIQUE`) — hash SHA-256 dari token acak.
   - `expires_at` (`TIMESTAMP`) — `created_at + 5 menit`.
   - `used_at` (`TIMESTAMP NULL`) — diisi saat berhasil ditukar (1x pakai).
   - `created_at` (`TIMESTAMP`)

2. **Tabel `web_sessions`:**
   - `id` (`BIGINT UNSIGNED PK`)
   - `warehouse_id` (`FK -> warehouses.id`)
   - `user_id` (`FK -> users.id`)
   - `session_token_hash` (`CHAR(64) UNIQUE`) — hash SHA-256 dari nilai cookie HttpOnly.
   - `device_label` (`VARCHAR(120)`) — ringkasan User-Agent/perangkat untuk ditampilkan di Desktop.
   - `ip_address` (`VARCHAR(45) NULL`)
   - `last_active_at` (`TIMESTAMP`) — diperbarui berkala; kedaluwarsa jika `now() - last_active_at > 30 hari`.
   - `revoked_at` (`TIMESTAMP NULL`) — diisi jika diputus dari Desktop atau logout dari HP.
   - `created_at`, `updated_at` (`TIMESTAMP`)

---

## 7. Tech Stack
- **Backend & Web App:** Laravel (PHP 8.2+, `api/`), Laravel Sanctum, MySQL.
- **Frontend PWA:** Laravel Blade, Vanilla CSS (Design Tokens sesuai `docs/UI-RULE-MOBILE.md`), Vanilla JS ES Modules (opsional `Alpine.js` ringan) + IndexedDB, di-compile dengan Vite (`api/vite.config.js`).
- **Desktop Pairing UI:** Python 3.x (`tkinter` / `ttk`), pustaka `qrcode` ringan (atau generator QR SVG/PNG lokal) di `desktop/`.
- **Protokol:** HTTPS, JSON REST, HttpOnly Cookie Auth + CSRF.

---

## 8. Screen Map & Struktur Menu PWA
Navigasi utama memakai **4 Tab Bawah (*Bottom Navigation Bar*)**:
1. **`Stok`** — Tab `Produk Jadi` / `Bahan Baku`, cari barang, filter kategori, tombol `+ Tambah Item`, daftar kartu item.
2. **`Massal`** — Form input cepat banyak item sekaligus (`Massal: Masuk` / `Massal: Keluar`).
3. **`Ringkasan`** — Metrik ringkas stok & pengeluaran bulanan Bahan Baku.
4. **`Lainnya`** — Pusat **Sync Manual**, status `Online`/`Offline`, `Arsip / Pulihkan`, `Riwayat Aktivitas`, info gudang & sisa masa sesi (30 hari), dan tombol `Putuskan Sesi`.

**Daftar Tampilan (*Screens & Sheets*):**
1. **Stealth 404 Page:** Halaman `404 Not Found` polos untuk domain tanpa sesi/QR valid.
2. **Aktivasi QR Gate:** Transisi validasi token ke sesi aktif.
3. **Banner / Gate Wajib Sync:** Blokir halus di atas workspace saat online + ada antrean lokal tertunda.
4. **Layar `Stok`:** Daftar item mobile-friendly.
5. **Layar `Detail Kartu Stok`:** Header ringkas item + tombol `+ Masuk` / `- Keluar`, filter `Masuk`/`Keluar`, toggle `Harga Satuan`/`Total Harga`, dan daftar mutasi.
6. **Sheet `Form Transaksi`:** Untuk `Masuk`, `Keluar`, dan `Ubah Transaksi` (dengan `▶ Opsi Lanjutan` harga tertutup default).
7. **Sheet `Form Master Item`:** Untuk `Tambah` dan `Ubah Item` (dengan `▶ Opsi Lanjutan` kategori, harga acuan, catatan).
8. **Layar `Input Massal`:** Daftar kartu item bertumpuk vertikal dengan tombol `Simpan Semua` di dasar layar.
9. **Layar `Ringkasan`:** Kartu angka ringkas tanpa grafik berat.
10. **Layar `Lainnya`, `Arsip / Pulihkan`, & `Riwayat Aktivitas`:** Daftar datar bergaris tipis.
11. **Dialog `Buka Web` (Desktop):** QR Code, Salin Link URL, dan Putuskan Sesi Web.

---

## 9. Development Process Flow
1. **Fase 1 — Database, Security Gate & Pairing API (`api/`):**
   - Buat migrasi `web_pairing_tokens` & `web_sessions`, middleware `EnsureActiveWebSession` (cek `revoked_at` & 30 hari sliding), stealth `404` pada root `/`, `WebAuthController` (create token, exchange QR, list/revoke session), serta rate limiter ketat per IP & user.
2. **Fase 2 — Desktop `Buka Web` (`desktop/`):**
   - Tambahkan endpoint client di `sync_client.py` dan modal QR Code + Salin Link + Manajemen Sesi Web pada `server_dialog.py`.
3. **Fase 3 — Fondasi PWA, IndexedDB & Mesin Sync (`api/`):**
   - Konfigurasi `manifest.webmanifest`, `sw.js` (app shell only), CSS design tokens (`docs/UI-RULE-MOBILE.md`), wrapper IndexedDB, dan mesin Sync Manual (`push` + `pull`) lengkap dengan **Gate Wajib Sync** saat kembali online.
4. **Fase 4 — Implementasi Layar Inti & Parity Fitur:**
   - Bangun layar `Stok`, `Detail Kartu Stok`, `Form Transaksi`, `Form Master Item`, `Input Massal`, `Ringkasan`, serta menu `Lainnya` (`Arsip / Pulihkan` & `Riwayat Aktivitas`).
5. **Fase 5 — Pengujian Keamanan, Offline & Mobile UI Audit:**
   - Uji akses root tanpa sesi (`404`), uji 1x pakai QR & penolakan perangkat ke-2, uji kadaluarsa 30 hari & revoke dari Desktop, uji rate limit anti-brute-force, uji alur offline -> online wajib sync, serta audit kesesuaian dengan `docs/UI-RULE-MOBILE.md`.
