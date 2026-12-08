# TODOLIST Phase 4.4: Implementasi Layar Inti & Parity Fitur PWA Mobile (`api/`)

Target fase ini adalah membangun seluruh layar dan logika bisnis PWA Mobile (parity fitur harian Desktop v1–v3) di atas fondasi `db.js` dan `sync.js` (Fase 4.3), dengan kepatuhan penuh terhadap [UI-RULE-MOBILE.md](file:///d:/SandBox/Antigravity/stockCard/docs/UI-RULE-MOBILE.md).

## 1. Store & Logika Bisnis Lokal (`api/resources/js/pwa/store.js`)
- [x] Buat helper query & mutasi IndexedDB mengikuti aturan Desktop v1–v3:
  - Hitung `sisa_stok` per item aktif (`SUM(in_qty) - SUM(out_qty)` dari transaksi yang `deleted_at === null`).
  - CRUD `Item` (`FINISHED_GOODS` / `RAW_MATERIAL`): generate UUID v4, set `updated_at` UTC ISO, tandai `is_dirty = 1`, dan soft-delete (`deleted_at`).
  - CRUD `StockTransaction`:
    - Mewarisi aturan harga v3: transaksi `Masuk` baru yang mengubah `unit_price` memperbarui `items.latest_price` (`is_dirty = 1`); transaksi `Keluar` dan `Ubah Transaksi` hanya menyimpan *snapshot* `unit_price` dan `total_price`.
    - Hitung saldo berjalan (`Sisa`) kronologis per item.
  - Simpan massal (*bulk*) beberapa transaksi sekaligus dalam satu aksi.
  - Agregasi `Ringkasan`: jumlah item per tipe, daftar item dengan stok `<= 0`, jumlah mutasi bulan terpilih, dan total pengeluaran Bahan Baku (`SUM(total_price)` dari transaksi `Keluar`).

## 2. Layar `Stok` & `Form Master Item` (`api/resources/js/pwa/views/items.js`)
- [x] Segmented tab **`Produk Jadi`** | **`Bahan Baku`** dan subheader jumlah item.
- [x] Kolom pencarian real-time (kode/nama barang), filter dropdown **`Kategori`**, serta tombol **`+ Tambah Item`** (`data-requires-sync-unlocked`).
- [x] Daftar item bergaya *Compact Flat Row* (Nama, Kode · Kategori, Sisa Stok + Satuan berwarna `--color-out` bila `< 0`); tap baris membuka **Detail Kartu Stok**.
- [x] Sheet **`Form Master Item`** (Tambah & Ubah): `Tipe`, `Kode`, `Nama`, `Satuan`, dan blok **`▶ Opsi Lanjutan`** tertutup default (`Kategori`, `Harga Acuan` khusus Bahan Baku, `Catatan`).

## 3. Layar `Detail Kartu Stok` & `Form Transaksi` (`api/resources/js/pwa/views/detail.js`)
- [x] Header ringkas item (Nama, Kode, Kategori, Sisa Stok) + tombol **`+ Masuk`** dan **`- Keluar`** (`data-requires-sync-unlocked`), serta aksi **`Ubah Item`** / **`Hapus Item`**.
- [x] Kontrol filter **`Masuk` / `Keluar`** (minimal 1 aktif; nilai `Sisa` otomatis disembunyikan jika hanya 1 arah aktif) dan toggle **`Harga Satuan` / `Total Harga`** (default `OFF`, khusus Bahan Baku).
- [x] Daftar riwayat mutasi *Compact Flat Row* dengan opsi **`Pilih Banyak` / `Hapus Terpilih`** serta tap/tombol **`Ubah`** transaksi.
- [x] Sheet **`Form Transaksi`** (`Masuk`, `Keluar`, `Ubah`): `Tanggal`, `Keterangan`, `Distribusi / Exp`, `No. Batch`, `Jumlah`, `Catatan`, dan **`▶ Opsi Lanjutan (Harga Satuan)`** tertutup default (otomatis terisi `latest_price`).

## 4. Layar `Input Massal` (`api/resources/js/pwa/views/bulk.js`)
- [x] Pilihan mode **`Massal: Masuk`** | **`Massal: Keluar`** + input umum (`Tanggal`, `Keterangan`).
- [x] Daftar kartu barang bertumpuk vertikal (pilih barang dengan filter ketik, `No. Batch`, `Distribusi/Exp`, `Jumlah`, `▶ Opsi Lanjutan` harga opsional, tombol hapus baris `✕`).
- [x] Tombol **`+ Tambah Barang`** dan footer sticky **`Simpan Semua`** (`data-requires-sync-unlocked`).

## 5. Layar `Ringkasan` & `Lainnya` (`api/resources/js/pwa/views/summary.js` & `more.js`)
- [x] **Layar `Ringkasan`:** Filter bulan/tahun, kartu angka datar (`Total Produk Jadi`, `Total Bahan Baku`, `Stok <= 0`, `Pengeluaran Bahan Baku`), dan daftar item stok minus/kosong (tap langsung ke Detail Kartu Stok).
- [x] **Layar `Lainnya`:**
  - **Pusat Sync Manual:** Status `Online`/`Offline`, jumlah perubahan belum sync, waktu sync terakhir, dan tombol **`Sync Sekarang`**.
  - **Info Gudang & Sesi:** Nama gudang, username, estimasi sisa masa aktif 30 hari, dan tombol **`Putuskan Sesi`** (`POST /web-api/logout` + bersihkan IndexedDB).
  - **`Arsip / Pulihkan Data`:** Ambil daftar terhapus dari `GET /web-api/warehouse/trash` & pulihkan via `POST /web-api/warehouse/restore` (aktif saat `Online`).
  - **`Riwayat Aktivitas`:** Ambil log aktivitas dari `GET /web-api/warehouse/logs` (aktif saat `Online`).

## 6. Styling Komponen (`pwa.css`), Integrasi `app.js` & Verifikasi Build
- [x] Lengkapi `api/resources/css/pwa.css` dengan gaya *segmented tabs*, *compact flat row*, *sheet modal*, *collapsible Opsi Lanjutan*, dan *metric card* sesuai batas warna & aturan *zero AI-slop* di `docs/UI-RULE-MOBILE.md`.
- [x] Hubungkan navigasi 4 tab (`Stok`, `Massal`, `Ringkasan`, `Lainnya`) dan refresh otomatis tampilan aktif setelah `syncNow()` di `api/resources/js/pwa/app.js`.
- [x] Jalankan `npm.cmd run build` di `api/` dan `php artisan test` untuk memastikan seluruh aset ter-compile bersih dan tidak ada regresi.
