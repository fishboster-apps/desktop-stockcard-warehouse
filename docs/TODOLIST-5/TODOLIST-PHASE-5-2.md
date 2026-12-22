# TODOLIST Phase 5.2: Integrasi View PWA, Feedback UI & Build Vite (`api/`)

Target fase ini adalah menghubungkan fondasi **Conscious Auto-Sync** (`runSaveWithOptionalSync`, `syncNow`, `getSyncLogs` dari **Phase 5.1**) ke seluruh layar Mobile PWA agar setiap simpan/hapus online langsung menjalankan **`Push → Pull`** secara terlihat, bebas *double-submit*, jujur saat offline/gagal, dan tetap mematuhi skala tipografi **`15 / 13 / 10`** (Android) serta **`16px` input** (iOS WebKit) di [DESIGN-MOBILE.md](file:///d:/SandBox/Antigravity/stockCard/docs/DESIGN-MOBILE.md).

## 1. Layar `Stok` & `Form Master Item` (`api/resources/js/pwa/views/items.js`)
- [x] Ganti alur simpan langsung `saveItem(...)` (tambah & ubah item) menggunakan `runSaveWithOptionalSync(...)` dari `sync.js`.
- [x] Saat sinkronisasi otomatis berjalan (`onSyncStart` → `onSyncEnd`):
  - Ubah label tombol submit sheet menjadi **`Menyimpan & sinkron...`** dan set `disabled = true` untuk mencegah *double-submit*.
  - Putar ikon sync Top Bar (terkendali via `window.__pwaIsSyncing` di `sync.js`).
- [x] Tutup sheet normal baik saat **online sukses** maupun **offline/gagal** (jangan memblokir kerja gudang), lalu panggil `renderItemsView` ulang agar pembaruan dari perangkat lain hasil `Pull` langsung terlihat.
- [x] Pastikan blokir `window.__pwaSyncLocked` tetap aktif **hanya** bila ada sisa antrean offline saat kembali online (bukan setelah simpan online sukses).

## 2. Layar `Detail Kartu Stok` & `Form Transaksi` (`api/resources/js/pwa/views/detail.js`)
- [x] Hubungkan seluruh operasi tulis ke `runSaveWithOptionalSync(...)`:
  - `saveTransaction(...)` pada sheet **`Form Transaksi`** (`Masuk`, `Keluar`, `Ubah`).
  - `softDeleteItem(item.uuid)` pada tombol **`Hapus Item`** (`#btn-del-item`).
  - `softDeleteTransactions(Array.from(selectedUuids))` pada aksi **`Hapus Terpilih`**.
- [x] Tampilkan state **`Menyimpan & sinkron...`** (`disabled = true`) pada tombol submit / aksi hapus yang sedang berjalan, serta kunci sementara tombol `#btn-rec-in`, `#btn-rec-out`, `#btn-edit-item`, `#btn-del-item`, `#btn-toggle-select` selama `window.__pwaIsSyncing === true`.
- [x] Refresh tampilan Detail (dan kembalikan ke daftar jika item aktif dihapus) pasca-siklus `Push → Pull` selesai sehingga saldo berjalan & mutasi dari perangkat lain langsung terbaru.
- [x] Tangani kasus `401`/`403` bersih tanpa menutup error dengan toast sukses atau menghapus data offline.

## 3. Layar `Input Massal` (`api/resources/js/pwa/views/bulk.js`)
- [x] Hubungkan aksi `#btn-save-bulk` (`saveBulkTransactions(validRows)`) ke `runSaveWithOptionalSync(...)`.
- [x] Ubah teks tombol `#btn-save-bulk` menjadi **`Menyimpan & sinkron...`** (serta nonaktifkan `#btn-add-row` dan `#btn-save-bulk`) selama siklus `Push → Pull` berlangsung.
- [x] Tetap reset baris form massal setelah commit lokal sukses (baik saat sinkron sukses maupun offline/gagal) agar input yang sudah tersimpan tidak terkirim ganda saat pengguna kembali menekan Simpan.
- [x] Pertahankan toast spesifik jumlah baris bila offline/lokal atau konfirmasi ringkas `Tersimpan & tersinkron` saat online sukses.

## 4. Layar `Lainnya`, Top Bar & Styling (`more.js`, `app.js`, `pwa.css`)
- [x] Perbarui **`api/resources/js/pwa/views/more.js`**:
  - Sesuaikan judul/deskripsi kartu sinkronisasi agar jujur dengan perilaku v5 (*"Auto-sync aktif saat simpan ketika online. Gunakan tombol ini untuk menarik update tanpa input atau mengirim antrean offline."*).
  - Pastikan `#btn-manual-sync` memanggil `syncNow({ mode: 'manual' })` dan menonaktifkan tombol selama proses berjalan.
  - Tambahkan tampilan ringkas **Riwayat Sync Lokal (maks. 10 terakhir)** menggunakan `getSyncLogs()` (waktu, mode `auto`/`manual`, jumlah push/pull, status/kode error) tanpa menambah polusi visual.
  - Pada `#btn-logout-web`, cek `dirtyCount > 0` terlebih dulu dan tampilkan konfirmasi peringatan jelas sebelum memutus sesi / memanggil `clearAllData()`.
  - Selaraskan fallback `getAppVersion()` bila diperlukan (atau ikuti `meta[name="app-version"]` dari server).
- [x] Perbarui **`api/resources/js/pwa/app.js`**:
  - Pastikan `btn-banner-sync` dan `btn-topbar-sync` memanggil `syncNow({ mode: 'manual' })` lalu me-refresh tampilan aktif (`renderCurrentView()`) setelah selesai.
  - Pastikan transisi event `online`/`offline` memanggil `updateConnectionAndGate()` tanpa memicu *silent sync* diam-diam (sesuai prinsip *zero silent magic* PRD v5).
- [x] Tinjau & rapikan **`api/resources/css/pwa.css`**:
  - Pastikan animasi putar ikon sync Top Bar (`.is-syncing`), state `disabled` tombol **`Menyimpan & sinkron...`**, dan list ringkas `sync_logs` di tab `Lainnya` tetap bersih, responsif, dan sesuai batas warna & tipografi **`15 / 13 / 10`**.
  - Pastikan `font-size` semua input tetap `>= 16px` untuk mencegah auto-zoom di iOS WebKit.

## 5. Build Vite & Verifikasi Fase 5.2
- [x] Jalankan `npm.cmd run build` di direktori `api/` dan pastikan bundle `api/public/build/` ter-update bersih tanpa warning/error.
- [x] Jalankan `php artisan test` di `api/` untuk memastikan tidak ada regresi routing/session/view Laravel.
- [ ] Uji manual alur UI Mobile PWA:
  - Tambah/ubah/hapus item, transaksi tunggal (`Masuk`/`Keluar`/`Ubah`), hapus banyak, dan transaksi massal saat **Online** → tombol menunjukkan `Menyimpan & sinkron...`, ikon Top Bar berputar, toast `Tersimpan & tersinkron`, banner kuning `Wajib Sync` **tidak** muncul.
  - Ulangi saat **Offline** → toast `Tersimpan lokal (offline)`, sheet tetap tertutup normal, chip Top Bar amber `Offline • Belum sync: N`.
  - Nyalakan internet kembali → banner kuning `Wajib Sync` muncul eksklusif untuk antrean offline tersebut → tekan `Sync Sekarang` → bersih kembali (`Online`).
  - Periksa kartu `Riwayat Sync Lokal` di tab `Lainnya` mencatat entri `auto` dan `manual` dengan benar.
