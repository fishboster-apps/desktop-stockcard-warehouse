# TODOLIST Phase 6.5: Sub-View `Riwayat Massal`, `Detail Rombongan` & `Edit Rombongan` PWA (`api/`)

Target fase ini adalah meningkatkan UX **Riwayat Input Massal** di Mobile PWA dari *bottom sheet* bertumpuk menjadi **halaman penuh (*sub-view*)** di dalam tab `Massal` (tetap **4 tab Bottom Nav**), sekaligus menambahkan fitur **`Edit Rombongan`** secara atomik dan aman sesuai aturan harga `v3` & sync `v4.1.0`.

## 1. Dokumentasi & Store Atomik (`api/resources/js/pwa/store.js`)
- [x] Selaraskan catatan scope di [PRD-v6.md](file:///d:/SandBox/Antigravity/stockCard/docs/PRD-v6.md) (sub-view halaman penuh & edit rombongan dengan arah/tipe terkunci).
- [x] Tambahkan helper `updateBulkGroup(bulkGroupUuid, { date, description, distribution, rows, removedUuids })`:
  - Simpan perubahan header + baris existing (mempertahankan `uuid`, `bulk_group_uuid`, `created_by_username`).
  - Tambahkan baris baru (UUIDv4 baru, `bulk_group_uuid` sama, `created_by_username` dari `session_info`).
  - Soft-delete baris yang dihapus (`deleted_at`, `updated_at`, `is_dirty = 1`).
  - **Aturan harga `v3`:** tidak mengubah `items.latest_price` secara retroaktif.
  - Seluruh operasi dalam **1 transaksi `commitAtomic(...)`**.
  - Tolak jika tidak ada baris aktif tersisa (arahkan user ke `Hapus Rombongan`).

## 2. Halaman Penuh `Riwayat Input Massal` & `Detail Rombongan` (`api/resources/js/pwa/views/bulk_history.js`)
- [x] Buat `renderBulkHistoryView(container, { state, onBack, onOpenGroup })`:
  - Header `← Kembali` + judul **`Riwayat Input Massal`**.
  - Pencarian real-time (keterangan / distribusi / penginput) + filter `Arah` & `Tipe`.
  - Paginasi **`30` rombongan per muat** + submeta jumlah + tombol `Muat X lagi (sisa Y)`.
- [x] Buat `renderBulkGroupDetailView(container, { bulkGroupUuid, state, onBack, onEdit, onDeleted })`:
  - Header `← Kembali` + tombol **`Ubah`** & **`Hapus`** (`data-requires-sync-unlocked`).
  - Kartu ringkasan nota (tanggal, arah, tipe, keterangan, distribusi, penginput, total nilai khusus Bahan Baku).
  - Daftar lengkap baris barang aktif + footer **`Hapus Rombongan (N)`** via `runSaveWithOptionalSync(...)`.

## 3. Reuse Form `Massal` untuk `Edit Rombongan` (`bulk.js`, `detail.js`, `app.js`, `sw.js`)
- [x] Perbarui `api/resources/js/pwa/views/bulk.js`:
  - Icon button **`🕘`** di header `Massal` membuka halaman penuh `Riwayat Input Massal` (`onOpenHistory`).
  - Tambahkan mode **Edit Rombongan** (saat `state.editBulkGroupUuid` aktif): arah (`Masuk`/`Keluar`) & tipe barang terkunci, header & baris pre-filled, dukung `+ Tambah Barang` & `✕ Hapus Baris` (tracked di `removedUuids`), footer **`Simpan Perubahan (N)`** via `runSaveWithOptionalSync(() => updateBulkGroup(...))`.
- [x] Perbarui `api/resources/js/pwa/views/detail.js`: badge **`Massal`** langsung membuka halaman penuh `Detail Rombongan` (`onOpenBulkGroup`).
- [x] Perbarui `api/resources/js/pwa/app.js`: kelola navigasi sub-view (`Massal` ↔ `Riwayat` ↔ `Detail Rombongan` ↔ `Edit Rombongan`, dan `Detail Kartu Stok` ↔ `Detail Rombongan`).
- [x] Naikkan `CACHE_NAME` di `api/public/sw.js` ke **`stockcard-pwa-v6`**.

## 4. Build & Verifikasi
- [x] Jalankan `node --check` pada seluruh file JS yang disentuh.
- [x] Jalankan `npm.cmd run build` di `api/`. *(14 modules, `426ms`).*
- [x] Jangan push dulu (menunggu review user).
