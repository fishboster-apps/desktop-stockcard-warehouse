# Catatan Pembaruan (Update Log)

## Penyesuaian Fitur Ekspor Kartu Stok (Excel)

### 1. Filter Rentang Tanggal Khusus (`start_date` dan `end_date`)
- Menambahkan opsi pilihan periode baru pada UI **Cetak / Ekspor Kartu Stok** (`ExportDialog`):
  - **Rentang Tanggal** (berdampingan dengan *Bulanan* dan *Tahunan*).
  - Kolom input tanggal mulai (`Dari: YYYY-MM-DD`) dan tanggal akhir (`Sampai: YYYY-MM-DD`).
  - Dilengkapi validasi format tanggal dan validasi rentang tanggal (`Dari Tanggal <= Sampai Tanggal`).
- Saldo awal dihitung otomatis dari akumulasi seluruh transaksi sebelum `start_date`.
- Header periode pada file Excel otomatis menampilkan rentang tanggal (misal: `15-10-2026 s/d 15-11-2026`).

### 2. Opsi Pemisahan Tabel Per Bulan pada Rentang Tanggal Lintas Bulan
- Checkbox **"Pisahkan tabel per bulan (khusus Tahunan atau Rentang Lintas Bulan)"** kini selalu **AKTIF (bisa dicentang)** baik untuk periode **Tahunan** maupun **Rentang Tanggal** (termasuk saat filter keterangan dicentang).
- Jika rentang tanggal mencakup lebih dari satu bulan (misal `01-08-2026` s/d `24-11-2026`):
  - Tabel Excel dipartisi rapi per bulan secara kronologis (`Agustus 2026`, `September 2026`, `Oktober 2026`, `November 2026`) dengan banner penanda bulan.
  - Bulan pertama memuat saldo awal riil tanggal mulai (`01-08-2026`).
  - Bulan berikutnya melanjutkan saldo awal bergulir dari saldo akhir bulan sebelumnya.
  - Setiap bulan memiliki baris Subtotal (Total Masuk, Total Keluar, Saldo Akhir).
  - Baris paling bawah menjumlahkan total keseluruhan periode dengan formula Excel `=SUM(...)`.
- **Dukungan Penuh saat Filter Keterangan Aktif**:
  - Jika filter kata kunci aktif dan opsi pemisahan per bulan dicentang, tabel tetap menggunakan format 7 kolom (tanpa kolom Sisa & tanpa saldo awal), dengan banner pemisah bulan dan baris Subtotal Masuk/Keluar per bulan.

### 3. Checkbox Filter Keterangan & Multi-Keyword (Logika OR dengan pemisah `;`)
- **Checkbox Eksplisit di UI**:
  - Kolom input kata kunci didahului oleh `Checkbutton` (`[ ] Filter berdasarkan keterangan:`).
  - Default: Tidak dicentang, input teks terkunci (`disabled`), dan ekspor kartu stok berjalan normal (8 kolom lengkap dengan kolom Sisa dan baris Saldo Awal).
  - Saat dicentang: Input teks aktif (`normal`) dan otomatis menerima fokus kursor.
  - Validasi: Peringatan otomatis muncul jika checkbox dicentang namun kolom kata kunci masih kosong saat tombol ekspor diklik.
- **Dukungan Multi-Keyword dengan Pemisah Titik Koma (`;`)**:
  - Pengguna dapat memasukkan lebih dari satu kata kunci menggunakan pemisah `;` (contoh: `Galih; Toko Makmur`).
  - Sistem memproses pencarian dengan logika **OR** di database (`AND (description LIKE ? OR description LIKE ?)`).
  - Header Excel menampilkan daftar kata kunci: `Filter Keterangan : "Galih; Toko Makmur"`.
  - Nama file Excel disanitasi secara aman (contoh: `2026-10-01_SD_2026-11-15-PRODUK JADI-GALIH_TOKO_MAKMUR.xlsx`).

### 4. File yang Disesuaikan
- `src/db/trans_repo.py`: Query `get_transactions_in_period` mendukung multi-keyword dengan logika `OR`.
- `src/services/report_service.py`: Normalisasi multi-keyword dan integrasi `hide_balance_column`.
- `src/export/excel_export.py`: Dukungan `split_monthly` untuk periode `CUSTOM` lintas bulan baik mode normal (8 kolom) maupun mode filter keyword (7 kolom), serta sanitasi nama file.
- `src/ui/export_dialog.py`: Checkbox filter keterangan, state binding, aktivasi `split_monthly` untuk rentang tanggal dan tahunan tanpa batasan filter, serta validasi input.
- `tests/test_export.py` & `tests/test_export_dialog.py`: Penambahan unit test baru (117/117 passing tests).

---

## Fitur Multi-Select & Bulk Hapus Transaksi Mutasi

### 1. Seleksi Baris Fleksibel (Drag Mouse & Keyboard Shortcut)
- Tabel transaksi mutasi kini mendukung multi-seleksi natif (`ttk.Treeview(selectmode="extended")`):
  - **Klik & Drag Mouse**: Sorot dan blok rentang baris mutasi berurutan secara cepat.
  - **Shift + Klik**: Pilih rentang transaksi dari baris awal ke baris akhir.
  - **Ctrl + Klik**: Memilih atau membatalkan pilihan beberapa transaksi non-berurutan.
  - **Ctrl + A**: Memilih seluruh transaksi yang tampil di halaman tabel yang aktif.
  - **Tombol Delete**: Menekan tombol `Delete` pada keyboard saat ada transaksi terseleksi langsung memicu dialog konfirmasi hapus.

### 2. Tombol Pembantu "Pilih Semua" / "Batal Pilih"
- Tombol pembantu ditambahkan di samping tombol hapus transaksi pada toolbar mutasi:
  - Berubah status menjadi `Pilih Semua` saat ada baris yang belum terseleksi.
  - Berubah status menjadi `Batal Pilih` saat seluruh baris pada halaman telah terpilih.
  - Otomatis `disabled` jika tidak ada data transaksi.

### 3. Feedback Dinamis & Pengamanan Aksi
- **Dinamika Tombol**:
  - Jika 1 transaksi dipilih: Tombol `✏ Ubah Transaksi` aktif, tombol `🗑 Hapus Transaksi` aktif.
  - Jika > 1 transaksi dipilih: Tombol `✏ Ubah Transaksi` otomatis dinonaktifkan (karena edit dilakukan per transaksi), dan tombol hapus berubah dinamis menjadi `🗑 Hapus (N Transaksi)`.
- **Konfirmasi Aman**:
  - Menampilkan modal konfirmasi dengan icon peringatan dan rincian jumlah transaksi yang akan dihapus:
    > *"Apakah Anda yakin ingin menghapus N transaksi yang dipilih? Tindakan ini tidak dapat dibatalkan."*
- **Penghapusan Bersifat Atomik**:
  - Dijalankan dalam 1 transaksi SQL batch (`DELETE FROM transactions WHERE id IN (...)`) di database, sehingga seluruh transaksi terhapus secara instan dan saldo akhir (*running balance*) otomatis terhitung ulang secara konsisten.

### 4. File yang Disesuaikan
- `src/db/trans_repo.py`: Fungsi `delete_transactions(conn, trans_ids)` untuk batch delete dalam 1 transaksi atomic dengan chunking aman.
- `src/services/trans_service.py`: Method `delete_transactions(trans_ids)`.
- `src/ui/trans_dialog.py`: Fungsi `confirm_delete_transactions(parent, trans_service, trans_ids, on_deleted)`.
- `src/ui/main_window.py`: Integrasi `selectmode="extended"`, tombol `btn_select_all`, binding `<Control-a>`, `<Delete>`, dynamic label `🗑 Hapus (N Transaksi)`, dan pemanggilan bulk delete.
- `tests/test_transactions.py`, `tests/test_trans_dialog.py`, `tests/test_main_window.py`: Unit test komprehensif untuk pengujian multi-select, bulk delete, shortcut, dan pembatalan dialog (124/124 passing tests).
