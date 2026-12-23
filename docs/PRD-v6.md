# PRD v6: Pelacakan Input Massal (`bulk_group_uuid`), Audit Rombongan & Hardening Skala

> **Versi:** `v4.2.0` *(SemVer — dokumen `PRD-v6`)* · **Status:** Implemented — Menunggu verifikasi E2E & deploy Hostinger.  
> **Dukungan Versi Sebelumnya:** Mendukung **v2 – v5** (kolom `bulk_group_uuid` bersifat `NULLABLE` & server wajib *preserve* nilai lama jika `.exe` v4/v5 tidak mengirim field tersebut).  
> **Prasyarat:** **PRD v5** (Conscious Auto-Sync & Klausul Ketahanan Data) sudah selesai dan terverifikasi di lapangan.  
> **Prinsip Inti:** *Zero breaking change untuk `.exe` v4/v5, UI tetap 4 tab sederhana, data historis bulk mudah diaudit.*

---

## 1. Overview

Pada **v4–v5**, transaksi hasil input **Massal (`Bulk`)** disimpan sebagai baris-baris independen tanpa penanda pengelompokan selain `date` dan `description` yang diketik bebas. Akibatnya, saat ada satu nota pengiriman/penerimaan yang berisi banyak barang:
- Sulit memastikan baris mana saja yang berasal dari **satu kali input massal**.
- Jika satu nota salah input (mis. salah tanggal atau salah tujuan), pengguna harus menghapus satu per satu secara manual.

**PRD v6** memperkenalkan **`bulk_group_uuid`** untuk mengelompokkan & melacak transaksi hasil input massal lintas **Desktop, Server Laravel, dan PWA Mobile**, sekaligus menampung item penguatan skala & keamanan terarah yang sengaja ditunda dari v4/v5.

---

## 2. Requirements

### 2.1. Fungsional
- **Pengelompokan Input Massal (`bulk_group_uuid`):**
  - Setiap 1 kali klik **`Simpan Semua`** pada fitur `Massal` (Desktop maupun Mobile PWA) menghasilkan **1 UUIDv4** yang sama untuk seluruh baris dalam pengiriman tersebut.
  - Transaksi satuan (`+ Masuk` / `- Keluar`) tetap memiliki `bulk_group_uuid = NULL`.
- **Riwayat & Detail Rombongan Bulk:**
  - Pengguna dapat melihat daftar **Riwayat Input Massal** yang dikelompokkan berdasarkan `bulk_group_uuid`, memuat:
    - Tanggal, arah (`Masuk` / `Keluar`), tipe barang (`Produk Jadi` / `Bahan Baku`), keterangan umum, distribusi (jika `Produk Jadi`), **jumlah item/baris**, dan **total nilai** *(khusus `Bahan Baku`)*.
  - Pengguna dapat membuka detail sebuah rombongan untuk melihat seluruh baris barang di dalamnya.
  - Dari kartu transaksi di halaman Detail barang, transaksi yang berasal dari input massal menampilkan **badge kecil `Massal`** yang dapat di-tap untuk membuka rincian rombongan terkait.
- **Hapus 1 Rombongan Bulk (Soft-Delete Atomik):**
  - Pengguna dapat menghapus seluruh baris aktif dalam 1 `bulk_group_uuid` sekaligus (dengan dialog konfirmasi singkat).
  - Wajib berjalan dalam **1 transaksi atomik lokal** (dan ikut ter-sync sebagai `deleted_at` via Conscious Auto-Sync v5 / Manual Sync).
  - Audit log server (`warehouse_logs`) mencatat **1 ringkasan jelas** atau log terstruktur penghapusan rombongan bulk.
- **Tampilan Read-Only Penginput (`username`) per Transaksi:**
  - Server Laravel sudah menyimpan `user_id` pembuat awal pada tabel `stock_transactions`.
  - Di v6, `SyncController::pull()` menyertakan field opsional **`username`** (via eager-load/join tabel `users`, **nol perubahan skema MySQL Server**).
  - Client **Desktop** dan **Mobile PWA** menampilkan nama penginput secara *read-only* (teks kecil netral) pada kartu transaksi `Detail` dan ringkasan `Riwayat Massal` (data lama tanpa `username` cukup dikosongkan / `-`).
  - **Backfill Otomatis Saat Upgrade dari Desktop Lama (Mode Online Pertama):**
    - Selama **mode offline / non-server**, kolom `created_by_username` diabaikan saja (tetap `NULL`/kosong).
    - Saat **pertama kali online/sync di v6** dan terdeteksi ada transaksi lokal `synced` yang belum punya `created_by_username`, Desktop menjalankan **1 kali tarik ulang metadata (`pull` tanpa `since` / backfill satu kali)** untuk mengisi `created_by_username` dari server secara **read-only** (tidak mengubah `sync_status`, tidak menimpa data lokal `pending`), lalu menandai proses backfill sudah selesai agar sync berikutnya kembali memakai `since` normal.
- **Penguatan Skala & Keamanan Opsional (Bertahap, Sesuai Kebutuhan):**
  - **Revoke Token Desktop (Sanctum):** Menambahkan UI daftar & cabut token desktop di `ServerDialog` (melengkapi cabut sesi Web yang sudah ada sejak v4).
  - **Optimasi Middleware `VerifyAddressKey`:** Menghindari eksekusi bcrypt berulang pada setiap batch sync besar (menggunakan cache terkunci/aman) ketika beban Hostinger meningkat.
  - **Proteksi Kredensial Lokal Desktop:** Opsi enkripsi token/kunci lokal pada `server_profiles` menggunakan OS keychain (mis. Windows DPAPI).

### 2.2. Non-Fungsional, Kompatibilitas `.exe` Lama & Pembatasan Scope
- **100% Backward Compatible dengan `.exe` v4/v5 Lama:**
  - Kolom `bulk_group_uuid` di MySQL wajib bersifat **`NULLABLE`** dan terindeks.
  - Validasi API `POST /api/v1/sync/push` & `/web-api/sync/push`: `'bulk_group_uuid' => ['nullable', 'uuid']`.
  - **Aturan Preserve (Wajib):** Saat memperbarui transaksi eksisting, jika client lama **tidak mengirim key `bulk_group_uuid`** (`! array_key_exists('bulk_group_uuid', $transData)`), server **wajib mempertahankan nilai lama** `$existingTrans->bulk_group_uuid` — **dilarang menimpa menjadi `NULL`**.
  - `.exe` lama yang menarik data dari `/sync/pull` aman karena parser JSON hanya membaca field yang dikenalnya.
- **Perilaku Transaksi & Harga Tetap Konsisten:**
  - Jika 1 baris di dalam rombongan bulk diedit secara satuan (`Ubah`), baris tersebut tetap mempertahankan `bulk_group_uuid` asalnya (atau ditandai keterangan jika sudah diubah).
  - Penghapusan 1 baris dari rombongan tidak menghapus baris lain; penghapusan 1 rombongan hanya menandai `deleted_at` pada baris yang belum terhapus di grup tersebut.
- **Non-Goals (Eksplisit di Luar Scope v6):**
  - *Catatan pembaruan `Phase 6.5`:* `Riwayat Input Massal` & `Detail Rombongan` di Mobile PWA ditingkatkan menjadi **halaman penuh (*sub-view*)** dan mendukung **`Edit Rombongan`** (header + tambah/ubah/soft-delete baris secara atomik dengan **arah & tipe barang terkunci**, tanpa mengubah `items.latest_price` retroaktif).
  - Tidak ada fitur `Arsip / Pulihkan` di Mobile PWA.
  - Tidak ada penambahan tab Bottom Nav ke-5 di Mobile PWA (tetap 4 tab: `Stok`, `Massal`, `Ringkasan`, `Lainnya`).
  - Tidak ada reset password email/OTP maupun RBAC multi-role penuh (kandidat v7 bila tim membesar).
  - Tidak ada migrasi paksa untuk mengelompokkan transaksi lama (data pra-v6 tetap `bulk_group_uuid = NULL`).

---

## 3. Core Features

1. **Penanda `bulk_group_uuid` Otomatis:** Dibangkitkan di client (Desktop & PWA) saat menyimpan transaksi `Massal`.
2. **Daftar Riwayat Input Massal (Ringkas & Cepat):**
   - Filter sederhana: `Semua / Masuk / Keluar` + `Produk Jadi / Bahan Baku` + rentang tanggal/bulan.
   - Menampilkan ringkasan per nota (tanpa memuat seluruh baris ke DOM sekaligus).
3. **Drill-Down Detail Rombongan + Hapus 1 Rombongan (Atomik):**
   - Menampilkan seluruh barang, qty, batch, `Distribusi`/`Exp`, dan harga opsional (`Bahan Baku`).
   - Tombol **`Hapus Rombongan (N)`** dengan konfirmasi singkat (`"Hapus N transaksi dari rombongan ini?"`).
4. **Badge `Massal` pada Kartu Transaksi Satuan:**
   - Memudahkan navigasi langsung dari kartu stok satu barang ke nota rombongan asalnya.
5. **Hardening Skala Terarah (Opsional per Trigger):**
   - UI cabut token Desktop Sanctum, optimasi cache `VerifyAddressKey`, dan enkripsi `server_profiles` Windows DPAPI.

---

## 4. User Flow

### 4.1. Input Massal & Pembentukan Grup
1. User membuka tab/dialog **`Massal`**, memilih **`Masuk`/`Keluar`** dan **`Produk Jadi`/`Bahan Baku`**, mengisi header & baris barang, lalu menekan **`Simpan Semua`**.
2. Client membangkitkan **1 `bulk_group_uuid` (UUIDv4)**.
3. Seluruh baris di-commit dalam **1 transaksi atomik lokal** dengan `bulk_group_uuid` tersebut.
4. Siklus **Conscious Auto-Sync v5 (`Push → Pull`)** atau Manual Sync mengirimnya ke server dan menyinkronkannya ke perangkat lain.

### 4.2. Melacak Asal Transaksi dari Kartu Stok Barang
1. User membuka **Detail Kartu Stok** suatu barang (mis. `AMINO LIQUID (1 lt)`).
2. Pada riwayat mutasi, transaksi hasil input massal menampilkan **badge kecil `Massal`**.
3. User menekan badge **`Massal`** → terbuka **bottom sheet / dialog Detail Rombongan** menampilkan seluruh barang lain yang masuk/keluar bersamaan dalam nota tersebut.

### 4.3. Membatalkan / Menghapus 1 Rombongan Salah Input
1. User membuka **Riwayat Input Massal** (dari tombol ringkas di halaman `Massal` atau menu di Desktop).
2. Memilih nota yang salah → memeriksa daftar baris → menekan **`Hapus Rombongan (N)`** → konfirmasi singkat.
3. Seluruh baris dalam grup tersebut diberi `deleted_at` secara atomik lokal → ikut tersinkron ke server & perangkat lain.

### 4.4. Perangkat `.exe` Lama Berjalan Bersamaan
1. `.exe` v4/v5 lama tetap melakukan `push` & `pull` seperti biasa tanpa `bulk_group_uuid`.
2. Transaksi baru dari `.exe` lama disimpan dengan `bulk_group_uuid = NULL`.
3. Jika `.exe` lama mengedit transaksi yang berasal dari bulk v6, server **mempertahankan** `bulk_group_uuid` lama (tidak tertimpa `NULL`).

---

## 5. Architecture

### 5.1. Aliran Data & Penempatan UI
- **Desktop (`desktop/`):**
  - `src/db/connection.py` & `schema.sql`: migrasi `ALTER TABLE transactions ADD COLUMN bulk_group_uuid TEXT` + index.
  - `src/services/trans_service.py`: fungsi `save_bulk_transactions()` membangkitkan 1 UUIDv4; tambah helper `list_bulk_groups(...)`, `get_bulk_group_items(group_uuid)`, dan `soft_delete_bulk_group(group_uuid)`.
  - `src/services/sync_service.py`: simpan `created_by_username` dari respons `pull`, dan lakukan **1 kali backfill** (tarik ulang tanpa `since` untuk mengisi `created_by_username` baris `synced` yang masih kosong) pada sync online pertama setelah upgrade dari versi lama.
  - `src/ui/`: tambah tombol/dialog ringan **`Riwayat Massal`** (dibuka dari toolbar `BulkTransactionDialog` atau menu sekunder `MainWindow`).
- **Mobile PWA (`api/resources/js/pwa/`):**
  - `db.js`: naikkan versi IndexedDB secara aman (tambah index opsional `bulk_group_uuid` pada object store `transactions` tanpa menghapus data eksisting).
  - `store.js`: `saveBulkTransactions()` membangkitkan 1 UUIDv4; tambah helper `getBulkGroups()`, `getBulkGroupTransactions()`, dan `softDeleteBulkGroup()`.
  - `views/bulk.js`: tambah tombol ringkas **`Riwayat`** di header/area aksi untuk membuka sheet Riwayat Input Massal (**tanpa menambah tab Bottom Nav ke-5**).
  - `views/detail.js`: tampilkan badge kecil `Massal` pada kartu transaksi yang memiliki `bulk_group_uuid` (tap → buka sheet Detail Rombongan).
- **Backend Laravel (`api/`):**
  - 1 migrasi baru `add_bulk_group_uuid_to_stock_transactions_table.php` (`uuid('bulk_group_uuid')->nullable()->after('item_uuid')` + index `['warehouse_id', 'bulk_group_uuid']`).
  - `SyncController.php`: validasi opsional `nullable|uuid`, **preserve** nilai lama saat key tidak dikirim pada update, sertakan `bulk_group_uuid` pada respons `pull`, serta tambahkan field opsional **`username`** (eager-load/join `users` dari kolom `user_id` eksisting) untuk tampilan read-only penginput per transaksi.

### 5.2. Skalabilitas & Trigger Eksekusi Item Opsional
| Item Hardening Opsional | Trigger Kapan Dikerjakan |
| :--- | :--- |
| **Cache Verifikasi `X-Address-Key`** | Ketika trafik sync di Hostinger mulai padat atau latency batch sync terasa lambat akibat bcrypt per request. |
| **UI Revoke Token Desktop (Sanctum)** | Ketika 1 gudang mulai memiliki ≥ 3 PC aktif atau ada rotasi staf PC. |
| **Enkripsi Lokal `server_profiles` (DPAPI)** | Ketika file `.db` / backup lokal mulai sering berpindah perangkat atau dibutuhkan audit keamanan lebih ketat. |

---

## 6. Database Schema

### 6.1. Laravel MySQL (Server)
```sql
ALTER TABLE stock_transactions
ADD COLUMN bulk_group_uuid CHAR(36) NULL AFTER item_uuid,
ADD INDEX idx_stock_trans_wh_bulk (warehouse_id, bulk_group_uuid);
```

### 6.2. SQLite Lokal Desktop
```sql
ALTER TABLE transactions
ADD COLUMN bulk_group_uuid TEXT;

ALTER TABLE transactions
ADD COLUMN created_by_username TEXT;

CREATE INDEX IF NOT EXISTS idx_transactions_bulk_group
ON transactions (bulk_group_uuid);
```

### 6.3. IndexedDB Mobile PWA
- Tambah field opsional `bulk_group_uuid` (`string | null`) dan `created_by_username` / `username` (`string | null`, *read-only*) pada object store `transactions`.
- Tambah non-unique index `bulk_group_uuid` saat upgrade versi DB (**tanpa** menghapus object store/data eksisting).

---

## 7. Tech Stack & Constraints

- **Desktop:** Python 3.10+, `tkinter.ttk`, SQLite3, `requests`, PyInstaller (`.exe`).
- **Mobile PWA:** Vanilla ES Modules + Vanilla CSS (strict **`15 / 13 / 10`** Android, **`16px` input** iOS WebKit), IndexedDB, Vite build (`api/public/build/` ter-track).
- **Backend:** Laravel API, MySQL/SQLite, Shared Hosting Hostinger.

---

## 8. Design Guidelines

- **Mobile PWA tetap strict `15 / 13 / 10` & 4 tab Bottom Nav:**
  - Daftar **Riwayat Input Massal** dan **Detail Rombongan** ditampilkan sebagai **Bottom Sheet** (pola yang sama dengan Layer 2 & Layer 4).
  - Badge `Massal` di kartu transaksi `Detail` menggunakan gaya netral subtle (`#EEF1F5` / `#475569`) agar tidak menyaingi warna hijau/merah badge `Masuk`/`Keluar`.
- **Desktop:** Mengikuti `DESIGN-DESKTOP.md` (tinggi input seragam 31 px, footer `side="bottom"` anti-terpotong, `Esc` menutup dialog).
- **Minim polusi visual:** Tidak menambah ikon/menu berlebihan pada layar utama `Stok`.

---

## 9. Development Process Flow

| Fase | Lingkup | Kriteria Selesai (*Acceptance Criteria*) |
| :--- | :--- | :--- |
| **Phase 6.1 — Skema & API Backward Compatible** | Migrasi `bulk_group_uuid` MySQL, update `StockTransaction` model & `SyncController` (preserve rule), feature tests | Test lulus untuk: push dengan UUID, push tanpa UUID (tersimpan `NULL`), dan update dari client lama tidak menimpa `bulk_group_uuid` menjadi `NULL`. |
| **Phase 6.2 — Desktop `bulk_group_uuid` & Riwayat Massal** | Migrasi SQLite, `trans_service.py`, `BulkTransactionDialog` (generate UUID), dialog `Riwayat Massal` + `Hapus Rombongan` | Transaksi massal Desktop terkelompok rapi; hapus rombongan bersifat atomik dan ter-sync ke server. |
| **Phase 6.3 — Mobile PWA `bulk_group_uuid` & Sheet Riwayat** | Upgrade IndexedDB non-destruktif, `store.js`, `bulk.js` (generate UUID + tombol `Riwayat`), badge `Massal` di `detail.js` + rebuild Vite | Data lama tetap aman saat upgrade IndexedDB; nota dari Desktop maupun Mobile tampil seragam & dapat dihapus 1 rombongan. |
| **Phase 6.4 — Hardening Skala Terarah *(Opsional)*** | UI revoke token Desktop Sanctum, cache `VerifyAddressKey`, DPAPI `server_profiles` | Dikerjakan hanya sesuai trigger operasional pada tabel `5.2`. |

### Matriks Pengujian Kritis (Wajib Lulus Sebelum Rilis v6)
1. **Cross-Platform Grouping:** Input massal 5 barang di Mobile → sync → di Desktop muncul sebagai **1 rombongan (5 item)** dengan `bulk_group_uuid` yang sama (begitu pula sebaliknya).
2. **Transaksi Satuan Tetap `NULL`:** Input `+ Masuk` satuan tidak muncul di Riwayat Input Massal dan tidak menampilkan badge `Massal`.
3. **Preserve Rule `.exe` Lama:** Buat bulk di v6 → edit salah satu baris via payload tanpa key `bulk_group_uuid` → pastikan `bulk_group_uuid` di server **tidak hilang / tidak menjadi `NULL`**.
4. **Atomic Delete Rombongan:** Hapus 1 rombongan berisi 4 barang → ke-4 baris ter-soft-delete bersama dan saldo ke-4 barang langsung kembali benar di seluruh perangkat pasca-sync.
5. **Upgrade IndexedDB Aman:** Data transaksi offline pra-v6 di HP tidak hilang saat aplikasi membuka versi IndexedDB baru.
