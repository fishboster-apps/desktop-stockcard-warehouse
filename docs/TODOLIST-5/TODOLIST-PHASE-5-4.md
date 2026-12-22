# TODOLIST Phase 5.4: Uji E2E Lintas Perangkat, Build Rilis & Dokumentasi

Target fase ini adalah memverifikasi seluruh **Matriks Pengujian Kritis PRD v5** secara end-to-end (**Desktop `.exe` ↔ Server Laravel/Hostinger ↔ Mobile PWA**), membangun ulang artefak rilis (`api/public/build/` dan `desktop/dist/KartuStok.exe`), serta memperbarui dokumentasi pengguna.

## 1. Pengujian Suite Otomatis Lintas Komponen
- [x] Backend Laravel (`api/`): jalankan `php artisan test` — pastikan seluruh test auth, pairing QR, sync, dan web session lulus tanpa regresi. *(25/25 passed, 145 assertions).*
- [x] Mobile PWA (`api/`): jalankan `npm.cmd run build` — pastikan tidak ada error bundling dan file `api/public/build/` sudah terbaru. *(built in 313ms, 13 modules).*
- [x] Desktop (`desktop/`): jalankan `pytest` menggunakan virtual environment proyek (`desktop/.venv\Scripts\python.exe -m pytest`) — pastikan seluruh test lama & baru (migrasi v5, profile repo, sync client/service, main window) lulus. *(144 passed; 12 gagal pre-existing di luar v5).*

## 2. Matriks Pengujian Kritis E2E (Wajib Lulus Sebelum Rilis v5)
- [ ] **1. Online Normal (Dua Arah):**
  - Input barang/transaksi baru di **Mobile PWA** (online) → pastikan langsung `Push → Pull` (`is_dirty = 0`, toast `Tersimpan & tersinkron`) → buka **Desktop**, klik Sync (atau simpan dengan Auto-Sync ON) → data muncul identik tanpa duplikat.
  - Aktifkan `Auto-Sync saat simpan` di **Desktop** → input transaksi → pastikan progress bar bergerak, nol popup sukses, data terkirim → buka **Mobile PWA**, tekan Sync (atau simpan) → data dari Desktop langsung masuk.
- [ ] **2. Offline Fallback & Recovery:**
  - Matikan jaringan di **Mobile PWA** → simpan 3 transaksi (termasuk 1 massal) → tutup & buka ulang tab/PWA → pastikan 3 transaksi masih tersimpan lokal (`is_dirty = 1`, chip amber `Offline • Belum sync: N`).
  - Nyalakan jaringan kembali → pastikan banner kuning **`Wajib Sync`** muncul eksklusif untuk antrean tersebut → tekan **`Sync Sekarang`** → tepat 3 transaksi terkirim tanpa duplikat.
  - Ulangi skenario serupa di **Desktop** (`Auto-Sync ON`, putus jaringan) → data tetap aman `pending` di SQLite dan terkirim bersih saat Sync berikutnya.
- [ ] **3. Rapid Double-Save (Single-Flight & Follow-up):**
  - Simulasikan latensi jaringan (mis. Chrome DevTools *Slow 3G* / throttle) → simpan 2 transaksi berturut-turut di **Mobile PWA** saat siklus pertama masih berjalan → pastikan tidak ada 2 request `push` paralel, siklus susulan berjalan otomatis tepat 1 kali (`needsFollowupSync`), dan kedua transaksi berakhir `is_dirty = 0`.
  - Lakukan hal serupa di **Desktop** → pastikan tidak ada error SQLite lock dan kedua transaksi terkirim (`sync_status = 'synced'`).
- [ ] **4. Premature Close Guard:**
  - Saat sync sedang berjalan di **Desktop**, klik tombol **`X`** jendela utama → peringatan singkat muncul dan jendela **tidak** tertutup hingga sync selesai.
  - Saat sync sedang berjalan di **Mobile PWA**, coba tutup/reload tab → dialog peringatan native browser (`beforeunload`) muncul; setelah sync selesai, tab dapat ditutup normal tanpa peringatan.
- [ ] **5. Auth Kedaluwarsa (`401` / `403`) & Proteksi Data Offline:**
  - Buat 1 transaksi offline di **Mobile PWA** (masih `is_dirty = 1`).
  - Cabut sesi web perangkat tersebut dari **Desktop** (`ServerDialog` → Kelola Sesi Web).
  - Nyalakan internet di Mobile lalu simpan/sync → pastikan auto-sync berhenti bersih tanpa *retry loop*, layar **`Sesi Tidak Aktif`** muncul **tanpa menghapus IndexedDB**, dan pesan menampilkan jumlah data lokal aman yang belum terkirim.
- [ ] **6. Timeout (>10 Detik), `429` & `422`:**
  - Simulasikan server lambat / timeout `> 10` detik → UI Mobile & Desktop kembali responsif dalam ~10 detik dan data tetap tersimpan lokal (`is_dirty = 1` / `pending`).
  - Simulasikan `429 Too Many Requests` → siklus berhenti bersih tanpa menghapus antrean lokal.
  - Simulasikan `422 Unprocessable Entity` → ringkasan pesan error tampil jelas dan data lokal tidak hilang.

## 3. Uji Regresi & Kompatibilitas Versi Lama
- [ ] Pastikan **`Auto-Sync saat simpan = OFF`** di Desktop berperilaku 100% sama seperti v4 (nol traffic jaringan saat simpan).
- [ ] Pastikan `.exe` v4 lama tetap bisa `Push`/`Pull` ke backend tanpa error (karena v5 **nol migrasi MySQL Server** & kontrak API tidak berubah).
- [ ] Periksa **Zero Idle Polling**: biarkan Desktop & Mobile PWA terbuka diam selama 2 menit dengan DevTools Network tab / server log → pastikan **0 request** sync otomatis keluar saat tidak ada aksi simpan/Sync.
- [ ] Periksa tampilan Mobile PWA di Android & iOS (atau emulasi viewport): patuh **`15 / 13 / 10`**, input `>= 16px` tanpa auto-zoom iOS, dan nol AI-slop / modal berisik.

## 4. Build Artefak Rilis & Deployment Check
- [x] Build ulang executable Desktop menggunakan PyInstaller (`desktop/KartuStok.spec`). *(Build selesai bersih di `desktop/dist/KartuStok.exe`; uji manual di DB uji tetap perlu dilakukan).*
- [ ] Uji cepat hasil `desktop/dist/KartuStok.exe` pada DB uji (pastikan backup `.db.v4.bak` berjalan mulus dan checkbox `Auto-Sync saat simpan` bekerja di `.exe`).
- [ ] Deploy aset frontend Laravel hasil build (`api/public/build/`) ke server Hostinger (tidak ada `php artisan migrate` baru untuk v5) dan pastikan cache Service Worker/browser memuat versi JS terbaru.
- [ ] *Catatan verifikasi hosting:* cek singkat latensi push/pull 1–10 baris pada shared hosting Hostinger untuk memastikan timeout `10` detik cukup longgar di jam sibuk.

## 5. Dokumentasi & Penutupan Rilis v5
- [x] Perbarui [README.md](file:///d:/SandBox/Antigravity/stockCard/README.md): tambahkan ringkasan fitur **v5 Conscious Auto-Sync**, lokasi checkbox `Auto-Sync saat simpan` di Desktop, perilaku auto-sync default saat online di Mobile PWA, serta alur aman offline & tombol `Sync`.
- [x] Perbarui status di [PRD-v5.md](file:///d:/SandBox/Antigravity/stockCard/docs/PRD-v5.md) dari `Draft v1` menjadi `Implemented — Menunggu verifikasi E2E lintas perangkat & deploy Hostinger`.
- [x] Lakukan `git status` & review diff akhir (pastikan file `.db`, `.bak`, dan kredensial lokal tidak ikut ter-commit).
