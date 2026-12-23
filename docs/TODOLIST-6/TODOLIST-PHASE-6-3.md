# TODOLIST Phase 6.3: Mobile PWA `bulk_group_uuid`, Sheet Riwayat & Badge `Massal` (`api/`)

Target fase ini adalah menghadirkan pelacakan rombongan input massal (**`bulk_group_uuid`**) dan tampilan *read-only* **`username`** pada **Mobile PWA (`v4.2.0`)** dengan tetap mempertahankan **4 tab Bottom Nav** (`Stok`, `Massal`, `Ringkasan`, `Lainnya`) dan skala tipografi **`15 / 13 / 10`** (Android) / **`16px` input** (iOS WebKit).

## 1. Upgrade IndexedDB Non-Destruktif (`api/resources/js/pwa/db.js`)
- [x] Naikkan `DB_VERSION` dari `1` ke `2`.
- [x] Di `req.onupgradeneeded`:
  - Jika `transactions` store sudah ada (upgrade dari `v1`), ambil via `event.target.transaction.objectStore('transactions')`.
  - Buat non-unique index **`bulk_group_uuid`** jika belum ada (`if (!transStore.indexNames.contains('bulk_group_uuid'))`).
  - **Wajib non-destruktif:** jangan pernah menghapus/recreate object store agar data transaksi offline pra-v4.2 tetap aman.

## 2. Store & Logika Grup Massal (`api/resources/js/pwa/store.js`)
- [x] Perbarui `saveBulkTransactions(rows)`:
  - Bangkitkan **1 `bulk_group_uuid = newUuid()`** yang sama untuk seluruh baris dalam 1 kali klik **`Simpan Semua`**.
  - Simpan `created_by_username` opsional dari `getMeta('session_info')?.username || null`.
- [x] Pastikan `saveTransaction()` (transaksi satuan) tetap menyimpan `bulk_group_uuid: null`.
- [x] Tambahkan helper grup massal:
  - `getBulkGroups({ direction = 'ALL', type = 'ALL' } = {})` — mengelompokkan transaksi aktif yang memiliki `bulk_group_uuid` (tanggal, arah, tipe, keterangan, distribusi, jumlah baris, total nilai khusus Bahan Baku, penginput).
  - `getBulkGroupTransactions(bulkGroupUuid)` — mengambil seluruh baris aktif via `getByIndex('transactions', 'bulk_group_uuid', bulkGroupUuid)` beserta info nama/kode/satuan barang.
  - `softDeleteBulkGroup(bulkGroupUuid)` — menandai `deleted_at` & `is_dirty = 1` pada seluruh baris aktif grup dalam **1 transaksi `commitAtomic(...)`**.

## 3. Sinkronisasi Field Baru & Ketahanan *Initial Pull* (`api/resources/js/pwa/sync.js`)
- [x] Saat `pull` menyimpan transaksi ke IndexedDB:
  - Pertahankan field `bulk_group_uuid` (`tr.bulk_group_uuid || null`) dan `created_by_username` (`tr.username || tr.created_by_username || null`).
- [x] Pastikan `push` mengirim `bulk_group_uuid` pada payload `transactions` (dan tetap aman jika bernilai `null`).
- [x] **Bedakan *Initial Pull* vs *Delta Pull* (untuk perangkat baru dengan ribuan data):**
  - Saat `last_sync_at === null` (*initial pull*): commit **per halaman** langsung ke IndexedDB (hemat RAM & tidak mengulang dari hal. 1 jika hal. terakhir timeout; aman karena `UPSERT` UUIDv4 *idempotent*), namun **`last_sync_at` tetap baru dimajukan setelah `has_more === false`**.
  - Saat `last_sync_at` sudah ada (*delta pull*): tetap *buffer* lalu `commitAtomic(...)` sekaligus seperti `v4.1.0`.
- [x] **Indikator Progres & Pacing:**
  - Tampilkan progres halaman ringkas di status/chip saat pull multi-halaman berjalan (mis. `Memuat data... hal. 12`) agar user tidak mengira aplikasi macet.
  - Tambahkan jeda tipis `150–200ms` antar batch push besar (menyamakan dengan Desktop `0.2s`) agar lebih lembut ke shared hosting Hostinger.
- [x] **UX Perangkat Baru (`last_sync_at === null`):**
  - Tampilkan ajakan/banner singkat **`Perangkat baru — tekan Sync Sekarang untuk memuat data gudang`** bila user baru scan QR dan belum pernah sync, untuk mencegah input barang duplikat sebelum data awal ditarik.

## 4. Layar `Massal` & Bottom Sheet `Riwayat Input Massal` (`api/resources/js/pwa/views/bulk.js`)
- [x] Tambahkan tombol ringkas **`Riwayat`** di header tab `Massal` (**tanpa menambah tab Bottom Nav ke-5**).
- [x] Buat helper export `openBulkHistorySheet({ onChanged })` & `openBulkGroupDetailSheet({ bulkGroupUuid, onChanged })` bergaya *Bottom Sheet* (`DESIGN-MOBILE.md`):
  - Filter ringkas: `Semua / Masuk / Keluar` dan `Semua / Produk Jadi / Bahan Baku`.
  - Baris nota menampilkan tanggal, arah, tipe, keterangan, jumlah item, total nilai *(khusus Bahan Baku)*, dan penginput (`username`) read-only.
  - Tap 1 nota membuka **Detail Rombongan** menampilkan seluruh barang, qty, batch, distribusi/exp, dan tombol **`Hapus Rombongan (N)`** dengan konfirmasi singkat → jalankan via `runSaveWithOptionalSync(() => softDeleteBulkGroup(bulkGroupUuid), ...)`.

## 5. Badge `Massal` & Read-Only `username` (`api/resources/js/pwa/views/detail.js` & `pwa.css`)
- [x] Pada kartu transaksi `Detail`:
  - Jika `tr.bulk_group_uuid` ada, tampilkan badge kecil netral **`Massal`** (`#EEF1F5` / `#475569`) yang dapat di-tap untuk langsung membuka `openBulkGroupDetailSheet(...)`.
  - Jika `tr.created_by_username` ada, tampilkan teks kecil netral *read-only* (mis. `Oleh: budi`) di baris meta transaksi.
- [x] Tambahkan gaya tipis untuk badge `Massal` di `api/resources/css/pwa.css` (tetap patuh skala **`15 / 13 / 10`**, nol *AI-slop*).
- [x] Naikkan `CACHE_NAME` di `api/public/sw.js` (`stockcard-pwa-v4` → **`stockcard-pwa-v5`**).

## 6. Build Vite & Verifikasi Fase 6.3
- [x] Jalankan `node --check` pada file JS yang berubah, `npm.cmd run build` di `api/`, dan `php artisan test`. *(Vite built in `502ms`; PHPUnit `29/29 passed`, `166` assertions).*
- [ ] Verifikasi matriks uji **PRD v6**:
  - Upgrade IndexedDB dari `v1` → `v2` tidak menghapus data offline yang ada.
  - Input massal 5 barang di Mobile → muncul sebagai 1 rombongan (5 item) di Desktop & sebaliknya.
  - Transaksi satuan tetap `bulk_group_uuid = NULL` dan tanpa badge `Massal`.
  - Hapus 1 rombongan menghapus seluruh baris aktif secara atomik dan saldo langsung kembali benar.
  - Badge `Massal` dan penginput `username` (*read-only*) tampil rapi di HP.
