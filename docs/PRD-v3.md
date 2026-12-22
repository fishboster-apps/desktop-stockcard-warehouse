# PRD v3: Pelacakan Harga Snapshot, Pengeluaran Bulanan & Penyesuaian Ekspor

> **Versi:** `v3.x` · **Status:** Selesai  
> **Dukungan Versi Sebelumnya:** Mendukung **v1 – v2** (auto-migrasi SQLite v1/v2 → v3 & kompatibel dengan API v2).

## 1. Overview
StockCard v3 adalah pengembangan lanjutan dari aplikasi StockCard v1 (desktop offline SQLite) dan v2 (online-offline sync berbasis Laravel API) yang menambahkan kemampuan **pencatatan harga satuan (`unit_price`) dan perhitungan pengeluaran bulanan** tanpa mengubah kesederhanaan, kecepatan, maupun kebiasaan kerja pengguna harian.

- **Prinsip Zero-Friction:** Tampilan utama kartu stok dan alur input harian tetap sama. Kolom harga ditempatkan di bagian **Opsi Lanjutan (*Advanced / Lainnya*)** yang tersembunyi (*collapsed*) secara default dan otomatis terisi dari `latest_price` (default `0`).
- **Pengeluaran Berbasis Pemakaian (Stok Keluar):** Total pengeluaran bulanan dihitung dari nilai **transaksi Keluar** menggunakan *snapshot* harga pada saat transaksi terjadi, sehingga perubahan harga di bulan berikutnya tidak mengubah laporan pengeluaran bulan-bulan sebelumnya.
- **Stok Opname Tanpa Alur Baru:** Pengecekan stok fisik mingguan (stok opname) tetap dicatat sebagai transaksi **Keluar** (atau **Masuk**) biasa tanpa membuat fitur, dialog, atau tipe transaksi baru.
- **Ekspor Fleksibel:** Dialog ekspor Excel dilengkapi opsi **Opsi Lanjutan** (default `OFF`) untuk memilih *Hanya sheet Ringkasan* maupun *Sertakan Data Harga & Pengeluaran* dengan aturan penguncian state agar tidak terjadi konflik antar-checkbox.
- **Kompatibilitas Penuh (v1 & v2):** Skema SQLite lokal melakukan auto-migrasi secara berurutan dan aman bagi database pengguna v1 maupun v2, serta tetap sinkron dengan Laravel API v2.

---

## 2. Requirements
### 2.1. Fungsional
- **Cakupan Item:** Pelacakan harga (`latest_price`, `unit_price`, `total_price`) dan opsi tampilan/ekspor harga dikhususkan untuk **Bahan Baku (`RAW_MATERIAL`)** guna menghitung pengeluaran produksi. **Produk Jadi (`FINISHED_GOODS`)** tetap murni mencatat persediaan tanpa input atau kolom harga (field DB tetap ada dengan default `0` untuk keseragaman skema).
- **Harga Acuan (`latest_price`) & Nilai Default:**
  - Setiap master item memiliki `latest_price` dengan nilai default `0`.
  - Transaksi tetap dapat disimpan meskipun harga masih `0` (agar tidak menghambat pencatatan kartu stok).
- **Transaksi Masuk (`IN`):**
  - Saat mencatat transaksi Masuk baru, kolom `unit_price` di bagian **Opsi Lanjutan** otomatis terisi dari `latest_price` item.
  - Jika pengguna mengubah/mengisi `unit_price` saat transaksi Masuk baru disimpan, sistem memperbarui `items.latest_price` ke nilai tersebut sekaligus menyimpan *snapshot* `unit_price` dan `total_price` (`in_qty * unit_price`) pada record transaksi.
- **Transaksi Keluar (`OUT`, termasuk Stok Opname Mingguan):**
  - Saat mencatat transaksi Keluar baru, kolom `unit_price` otomatis terisi dari `latest_price` item dan menghitung `total_price` (`out_qty * unit_price`).
  - Jika pengguna mengubah `unit_price` secara khusus di bagian **Opsi Lanjutan** pada transaksi Keluar, perubahan **hanya berlaku sebagai snapshot pada record transaksi tersebut** dan **tidak menimpa** `items.latest_price`.
  - Selisih stok opname mingguan tetap dicatat sebagai transaksi Keluar/Masuk biasa dan diperlakukan sama seperti transaksi reguler.
- **Input Massal (*Bulk*) & Edit Transaksi:**
  - Form input massal (`bulk_trans_dialog.py`) dan form Edit Transaksi (`trans_dialog.py`) wajib mewarisi mekanisme *auto-fill* `latest_price` dan penyuntingan `unit_price` secara opsional tanpa mengganggu navigasi keyboard (*keyboard-first*).
  - Mengedit `unit_price` pada transaksi lama hanya memperbarui *snapshot* record tersebut (`unit_price` dan `total_price`) tanpa mengubah `items.latest_price` saat ini.
- **Perhitungan Pengeluaran Bulanan:**
  - Pengeluaran periode dihitung dari penjumlahan `total_price` transaksi **Keluar (`out_qty > 0`)** pada rentang tanggal/bulan terkait.
- **Kategori Opsional (`category`):** Master item (`FINISHED_GOODS` & `RAW_MATERIAL`) mendukung field opsional `category` (`nullable`) di bagian **Opsi Lanjutan** untuk kebutuhan pengelompokan dan persiapan filter/rekap Web App v4 tanpa mengubah kebiasaan input harian.
- **Tampilan Panel Riwayat Transaksi (`MainWindow`):**
  - Menyediakan tombol ikon **Filter & Kolom** ringkas di sebelah kanan teks petunjuk (`"Pilih item di sebelah kiri..."`), rata kanan tabel, dengan ukuran seimbang terhadap tinggi teks.
  - Mengklik ikon memunculkan *popup menu* native (`tk.Menu`) berisi dua bagian terpisah: Filter Transaksi (`Masuk`, `Keluar` — default keduanya `ON`, minimal 1 aktif) dan Kolom Tambahan (`Harga Satuan`, `Total Harga` — default `OFF`).
  - Jika filter hanya menampilkan `Masuk` saja atau `Keluar` saja, kolom **`Sisa` otomatis disembunyikan** agar saldo berjalan tidak terlihat rancu.
- **Opsi Ekspor Excel (`ExportDialog` & `excel_export.py`):**
  - Checkbox Primer (selalu tampil): `Lewati item tanpa mutasi transaksi & saldo awal 0` (default `ON`) dan `Sertakan sheet Ringkasan (Rekapitulasi)` (default `ON`).
  - Checkbox **Opsi Lanjutan** (*collapsed* secara default):
    - `Hanya cetak sheet Ringkasan (tanpa detail kartu stok)` — default `OFF`.
    - `Sertakan Data Harga & Pengeluaran` — default `OFF`.
    - `Pisahkan tabel per bulan` — default `ON` (aktif hanya untuk Tahunan/Rentang Lintas Bulan dan bukan mode *Hanya Ringkasan*).
  - Jika `Sertakan Data Harga & Pengeluaran` aktif dan terdapat transaksi Keluar dengan `unit_price = 0`, laporan Excel menampilkan catatan/indikator jumlah transaksi yang belum memiliki harga (`Rp 0`).

### 2.2. Non-Fungsional & Kompatibilitas (v1 & v2)
- **Zero Breaking Change (UI & Kebiasaan):** Tabel kartu stok di jendela utama tetap tidak menampilkan kolom harga agar tata letak ringkas dan kebiasaan pengguna lama tidak terganggu.
- **Auto-Migrasi Kompatibel v1 & v2:**
  - Sebelum melakukan migrasi penambahan kolom v3 pada database `.db` disk yang sudah ada, sistem membuat *auto-backup* satu kali (mengikuti pola `_backup_db_before_migration`).
  - Proses migrasi di `connection.py` bersifat *idempotent* dan berantai: database v1 langsung menyesuaikan ke struktur v2 lalu v3 secara otomatis saat aplikasi dijalankan.
- **Kompatibilitas Sync v2:**
  - Endpoint `push` dan `pull` di Laravel API mendukung field `latest_price`, `unit_price`, dan `total_price` secara *backward-compatible* (opsional/nullable dengan fallback `0` jika payload berasal dari client lama).
- **Kepatuhan Standar UI (`docs/UI-RULE.md`):**
  - Tinggi input field harga tetap seragam `31 px`, rata kanan untuk angka, mendukung shortcut `Ctrl+S` / `Enter` / `Esc`, serta menjaga footer tombol tetap menempel di dasar dialog (`side="bottom"`) agar tidak terpotong di layar kecil.

---

## 3. Core Features
1. **Master Harga Acuan (`latest_price`) & Snapshot Transaksi:**
   - Penyimpanan harga terbaru di master item (`items.latest_price`) dan pencatatan harga tetap per transaksi (`unit_price`, `total_price`) agar histori pengeluaran bulanan tidak berubah meski harga beli naik/turun.
2. **Input Harga Tersembunyi (*Progressive Disclosure*):**
   - Bagian **Opsi Lanjutan (Harga Satuan)** dalam keadaan tertutup (*collapsed*) secara default pada dialog Transaksi Masuk/Keluar, Edit Transaksi, Input Massal (*Bulk*), dan dialog Master Item.
3. **Pencatatan Opname Mingguan Tanpa Fitur Tambahan:**
   - Pengguna tetap memakai tombol **Keluar** (atau **Masuk**) yang sudah ada untuk mencatat penyesuaian stok opname mingguan (misal keterangan `"Stok Opname Mingguan"`), sehingga pengeluaran maupun sisa stok langsung konsisten.
4. **Dialog Ekspor dengan Opsi Lanjutan & Anti-Tabrakan:**
   - Memisahkan opsi primer dan opsi lanjutan agar daftar checkbox tetap ringkas, sekaligus mengunci/menonaktifkan opsi yang saling bertentangan secara otomatis.
5. **Laporan Pengeluaran di Excel:**
   - Ketika opsi `Sertakan Data Harga & Pengeluaran` dicentang, file Excel menampilkan kolom `Harga Satuan` dan `Total Harga` pada kartu stok serta rekap `Total Pengeluaran (Keluar)` pada sheet Ringkasan beserta informasi transaksi keluar bernilai `Rp 0`.
6. **Auto-Migrasi v1/v2 & Sync Multi-Warehouse:**
   - Database lokal v1 maupun v2 otomatis ter-upgrade saat startup, dan perubahan harga ikut tersinkronisasi antar perangkat melalui Laravel API.

---

## 4. User Flow
### 4.1. Input Stok Masuk (Perbarui Harga Opsional)
1. Pengguna membuka dialog **Transaksi Masuk** (`TransactionDialog`), lalu mengisi Tanggal, Keterangan, Exp/Distribusi, No. Batch, dan Jumlah seperti biasa.
2. Secara default, bagian **Opsi Lanjutan** tertutup dan `unit_price` sudah terisi otomatis dari `latest_price` (atau `0`).
3. Jika harga tidak berubah (atau pengguna tidak peduli harga), pengguna langsung menekan **Simpan** tanpa membuka Opsi Lanjutan.
4. Jika ada harga baru, pengguna mengklik toggle **▶ Opsi Lanjutan**, mengubah `Harga Satuan (Rp)`, lalu menekan **Simpan**; sistem menyimpan snapshot pada transaksi dan memperbarui `latest_price` item.

### 4.2. Input Stok Keluar & Stok Opname Mingguan
1. Pengguna membuka dialog **Transaksi Keluar** untuk pemakaian harian maupun penyesuaian stok opname mingguan (misal mencatat selisih kurang dengan keterangan `"Opname Mingguan"`).
2. Pengguna cukup mengisi Keterangan dan Jumlah, lalu menekan **Simpan** (tanpa perlu menyentuh bagian harga).
3. Sistem otomatis mengambil `latest_price` sebagai snapshot `unit_price` dan menghitung `total_price = qty * unit_price`.
4. *(Opsional)* Jika ada penyesuaian harga khusus untuk transaksi Keluar tertentu, pengguna dapat membukanya di **Opsi Lanjutan** dan mengubahnya tanpa memengaruhi `latest_price` master.

### 4.3. Input Massal (*Bulk*) & Edit Transaksi
1. Pada dialog **Transaksi Massal** (`bulk_trans_dialog.py`), setiap baris item otomatis mengikat `latest_price` sebagai harga default di balik layar; kolom/toggle harga opsional hanya dibuka jika pengguna ingin menyesuaikan harga per baris.
2. Pada dialog **Edit Transaksi**, pengguna dapat melihat dan memperbaiki `unit_price` di bagian **Opsi Lanjutan** jika terdapat kekeliruan input sebelumnya.

### 4.4. Ekspor Laporan (Kartu Stok Reguler vs Ringkasan Pengeluaran)
1. Pengguna membuka dialog **Cetak / Ekspor Kartu Stok** (`ExportDialog`).
2. Untuk kebutuhan gudang harian (tanpa harga), pengguna langsung memilih Periode & Lingkup lalu klik **Mulai Ekspor Excel** (semua kebiasaan & hasil format lama tetap identik).
3. Untuk kebutuhan rekap keuangan/admin bulanan:
   - Pengguna membuka **▶ Opsi Lanjutan**.
   - Pengguna mencentang **`Sertakan Data Harga & Pengeluaran`** (dan dapat mencentang **`Hanya cetak sheet Ringkasan`** jika hanya butuh rekap tanpa lembar detail kartu stok).
   - Sistem menghasilkan file Excel berisi rekap pemakaian beserta total pengeluaran per item dan total keseluruhan.

---

## 5. Architecture
- **Desktop Client (Python `.exe`):**
  - **Database Layer (`src/db/connection.py`, `item_repo.py`, `trans_repo.py`):**
    - Menjalankan rantai migrasi otomatis `v1 -> v2 -> v3` (menambahkan kolom harga jika belum ada, setelah melakukan backup otomatis).
    - Menyediakan query agregasi `total_price` keluar per item/bulan untuk laporan.
  - **Service Layer (`ItemService`, `TransactionService`, `ReportService`, `SyncService`):**
    - `TransactionService` menangani pengambilan `latest_price`, kalkulasi `total_price`, dan aturan pembaruan `latest_price` (khusus `IN` baru).
    - `ReportService` menghitung ringkasan pengeluaran (`total_expense`) pada periode terpilih dan mendeteksi jumlah record keluar berharga `0`.
    - `SyncService` menyertakan `latest_price`, `unit_price`, dan `total_price` dalam payload JSON `push` dan menyimpan nilai dari `pull`.
  - **Export & UI Layer (`excel_export.py`, `export_dialog.py`, `trans_dialog.py`, `bulk_trans_dialog.py`, `item_dialog.py`):**
    - Mengimplementasikan komponen collapsible **Opsi Lanjutan** dan state machine penguncian checkbox ekspor.
- **Server (Laravel API):**
  - **Migrations:** Menambahkan kolom `latest_price` pada tabel `items` serta `unit_price` dan `total_price` pada tabel `stock_transactions`.
  - **Sync Endpoints (`POST /api/v1/sync/push` & `GET /api/v1/sync/pull`):**
    - Memvalidasi field harga sebagai `nullable|numeric|min:0` (default `0`) agar aman menerima sinkronisasi dari client v2 maupun v3.

---

## 6. Database Schema
### 6.1. Penambahan pada SQLite Lokal (`desktop/src/db/schema.sql` & Migrasi v1/v2 → v3)
1. **Tabel `items`** — penambahan kolom:
   - `latest_price REAL NOT NULL DEFAULT 0` — harga satuan acuan terbaru (dalam Rupiah).
   - `category TEXT` — sub-kategori opsional (`NULL` secara default).
2. **Tabel `transactions`** — penambahan kolom:
   - `unit_price REAL NOT NULL DEFAULT 0` — snapshot harga satuan pada saat transaksi terjadi.
   - `total_price REAL NOT NULL DEFAULT 0` — nilai total transaksi (`(in_qty + out_qty) * unit_price`).
3. **Aturan Auto-Migrasi v1 & v2:**
   - Pemeriksaan `PRAGMA table_info` menambahkan kolom `uuid`, `sync_status`, `updated_at`, `deleted_at` (jika berasal dari v1) diikuti `latest_price`, `unit_price`, dan `total_price` dengan nilai default `0` agar seluruh data historis v1/v2 langsung valid tanpa kehilangan data.

### 6.2. Penambahan pada Laravel MySQL (Server)
1. **Tabel `items`** — penambahan kolom:
   - `latest_price` (`DECIMAL(15, 2) NOT NULL DEFAULT 0`) setelah `notes`.
   - `category` (`VARCHAR(100) NULL`) setelah `notes`.
2. **Tabel `stock_transactions`** — penambahan kolom:
   - `unit_price` (`DECIMAL(15, 2) NOT NULL DEFAULT 0`) setelah `out_qty`.
   - `total_price` (`DECIMAL(15, 2) NOT NULL DEFAULT 0`) setelah `unit_price`.

---

## 7. Tech Stack
- **Client:** Python 3.x (`.exe` via PyInstaller), SQLite3, `tkinter` / `ttk` (mengikuti token gaya di `src/ui/helpers.py` & `docs/UI-RULE.md`), `openpyxl` untuk generasi Excel, `requests` / `httpx` untuk komunikasi API.
- **Backend:** Laravel (PHP 8.2+), Laravel Sanctum, MySQL (kompatibel dengan environment hosting v2).
- **Format Pertukaran Data:** JSON over HTTPS/HTTP.

---

## 8. Design Guidelines
### 8.1. Pola *Progressive Disclosure* pada Form Input
- **Transaksi Masuk/Keluar & Edit (`trans_dialog.py`):**
  - Letakkan tombol/label toggle **`▶ Opsi Lanjutan (Harga Satuan)`** di bawah field Catatan sebelum area error & footer tombol.
  - Saat tertutup (*collapsed* default), tinggi dialog tidak berubah dari standar saat ini; saat dibuka (*expanded*), jendela menyesuaikan tinggi secara dinamis agar tombol `Simpan` / `Batal` di dasar dialog (`side="bottom"`) tetap terlihat penuh.
- **Bulk Transaksi (`bulk_trans_dialog.py`):**
  - Tambahkan toggle **`Opsi Lanjutan: Tampilkan Kolom Harga`** (default `OFF`) di header/toolbar form bulk sehingga tampilan tabel cepat harian tidak menyempit.
- **Master Item (`item_dialog.py`):**
  - Bagian **Opsi Lanjutan** (default tertutup) memuat field opsional `Kategori` (untuk Produk Jadi & Bahan Baku) serta `Harga Acuan Terakhir (Rp)` (khusus Bahan Baku).

### 8.2. Matriks Konsistensi Checkbox `ExportDialog`
Pengelompokan opsi pada [export_dialog.py](file:///d:/SandBox/Antigravity/stockCard/desktop/src/ui/export_dialog.py) dirancang agar tidak tumpang tindih:

| Bagian UI | Opsi / Checkbox | Default | Aturan State & Anti-Tabrakan |
| :--- | :--- | :---: | :--- |
| **Primer** | `Lewati item tanpa mutasi transaksi & saldo awal 0` | **ON** | Selalu aktif. |
| **Primer** | `Sertakan sheet Ringkasan (Rekapitulasi)` | **ON** | Terkunci **ON (`disabled`)** jika *Hanya cetak sheet Ringkasan* = **ON**. |
| **Opsi Lanjutan** *(Collapsed)* | `Hanya cetak sheet Ringkasan (tanpa detail kartu stok)` | **OFF** | Jika **ON**: kunci *Sertakan sheet Ringkasan* = **ON (`disabled`)** & **disable** *Pisahkan tabel per bulan*. Jika Scope = `SELECTED` (1 item): **OFF & `disabled`**. |
| **Opsi Lanjutan** *(Collapsed)* | `Sertakan Data Harga & Pengeluaran` | **OFF** | Aktif untuk `RAW_MATERIAL`, `BOTH`, atau `SELECTED` (Bahan Baku); otomatis **OFF & `disabled`** jika Scope = `FINISHED_GOODS` atau `SELECTED` (Produk Jadi). |
| **Opsi Lanjutan** *(Collapsed)* | `Pisahkan tabel per bulan` | **ON** | **`disabled`** jika Periode = `MONTHLY` atau jika *Hanya cetak sheet Ringkasan* = **ON**. |

### 8.3. Format Tampilan Harga & Rumus di Excel
- Gunakan format **Accounting Rp** (`_-"Rp"* #,##0_-;-"Rp"* #,##0_-;_-"Rp"* "-"_-;_-@_-`) serta warna header/kolom pembeda yang lembut pada kolom harga.
- Pada sheet detail kartu stok:
  - Kolom `Sisa` menggunakan rumus dinamis Excel (`=H6+F7-G7`, dst., dengan sel kosong `Masuk`/`Keluar` bernilai `0` berformat `"-"`) serta baris total `Sisa` menggunakan `=H6+F_total-G_total`.
  - Jika `include_price = ON` (Bahan Baku): tambahkan kolom `Harga Satuan (Rp)` dan `Total Harga (Rp)` di sisi kanan tabel mutasi, serta letakkan total pengeluaran di baris `Total Masuk & Keluar` tepat di bawah kolom `Total Harga (Rp)` menggunakan formula `=SUMIF(..., ">0", ...)`.
- Pada sheet Ringkasan (jika `include_price = ON`): tambahkan kolom `Harga Satuan (Rp)` (formula rata-rata tertimbang `=IF(Keluar>0, TotalHarga/Keluar, 0)`) dan `Total Harga (Rp)` per item, serta baris `TOTAL KESELURUHAN` dengan formula `=SUM(...)` pada kolom `Total Harga (Rp)` disertai catatan kaki apabila terdapat transaksi Keluar berharga `Rp 0`.

### 8.4. Popup Filter & Kolom Opsional Panel Riwayat Transaksi (`MainWindow`)
- **Penempatan:** Tombol ikon ringkas di sebelah kanan teks petunjuk di atas tabel kanan (sejajar rata kanan dengan tepi tabel, tinggi seimbang dengan teks) tanpa menambah baris baru.
- **Popup Menu (`tk.Menu`):**
  - Bagian 1 — **Filter Transaksi:** `[✓] Masuk`, `[✓] Keluar` (minimal 1 harus aktif; tampilkan indikator halus pada ikon jika salah satu dimatikan).
  - *Separator*
  - Bagian 2 — **Kolom Tambahan:** `[ ] Harga Satuan`, `[ ] Total Harga` (default `OFF`).
- **Aturan Kolom `Sisa`:** Saat hanya `Masuk` atau hanya `Keluar` yang aktif, kolom `Sisa` otomatis disembunyikan dari tabel kanan.

---

## 9. Development Process Flow
1. **Fase 1 — Migrasi Skema SQLite Lokal (v1/v2 → v3) & Auto-Backup:**
   - Perbarui `schema.sql` dan `connection.py` (`_migrate_db`, `_backup_db_before_migration`) untuk menambahkan `latest_price`, `unit_price`, dan `total_price` dengan default `0`, serta pastikan pengujian migrasi langsung dari DB v1 dan DB v2 berjalan mulus.
2. **Fase 2 — Backend Laravel API (Kompatibilitas Sync v2/v3):**
   - Buat migrasi kolom harga pada `items` dan `stock_transactions`, lalu perbarui validasi dan serializer pada `SyncController` (`push` & `pull`) dengan default `0` untuk menjaga kompatibilitas mundur.
3. **Fase 3 — Logika Bisnis & Sync Desktop:**
   - Perbarui `ItemRepository`/`ItemService`, `TransactionRepository`/`TransactionService`, `ReportService`, dan `SyncService` untuk mengelola snapshot harga, pembaruan `latest_price` saat Masuk, agregasi pengeluaran Keluar, dan deteksi item keluar berharga `0`.
4. **Fase 4 — Pembaruan UI *Progressive Disclosure*:**
   - Implementasikan bagian **Opsi Lanjutan** yang dapat dibuka/tutup pada `TransactionDialog`, `EditTransactionDialog`, `BulkTransactionDialog`, `ItemDialog`, dan `ExportDialog` lengkap dengan matriks state anti-tabrakan sesuai `UI-RULE.md`, serta tombol popup **Filter & Kolom** pada panel kanan `MainWindow`.
5. **Fase 5 — Ekspor Excel & Pengujian Menyeluruh:**
   - Perbarui `excel_export.py` untuk mendukung mode `only_summary` dan `include_price`, lalu jalankan *unit test*, *UI test*, serta simulasi migrasi database v1 → v3 dan sinkronisasi v2 → v3.
