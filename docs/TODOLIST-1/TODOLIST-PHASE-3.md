# TODOLIST Phase 3: Ekspor Excel Siap Cetak (A4) & Backup Database

Dokumen ini memuat daftar tugas terstruktur dan kriteria selesai (*Definition of Done*) untuk **Phase 3** pengembangan Aplikasi Kartu Stok Desktop Windows. Phase 3 berfokus pada implementasi mesin ekspor kartu stok Excel A4 siap cetak menggunakan `openpyxl`, dialog pemilihan periode/lingkup cetak, serta fitur backup database sekali klik sesuai acuan [PRD.md](file:///d:/SandBox/Antigravity/stockCard/docs/PRD.md).

---

## 📌 Prinsip & Konvensi
- **Desain Excel Siap Cetak (A4 Portrait):**
  - Kertas A4 potret dengan margin sempit (*narrow margin*: kiri/kanan 0,6 cm, atas/bawah 1,2 cm).
  - Skala cetak otomatis pas 1 halaman lebar (*Fit to 1 page wide*).
  - Baris header tabel berulang otomatis pada setiap halaman (*Repeat rows at top*).
  - Standar font Segoe UI / Calibri yang bersih dan terbaca jelas.
- **Kontekstual Produk Jadi vs Bahan Baku:**
  - Sheet **Produk Jadi**: memuat kolom **Distribusi**.
  - Sheet **Bahan Baku**: memuat kolom **Exp** (teks manual kadaluarsa).
- **Rumus Akuntansi Dinamis:**
  - Baris Total Masuk dan Total Keluar dihitung menggunakan rumus formula Excel murni (`=SUM(...)`), bukan nilai statis, dengan garis atas tipis (*top thin border*) dan garis bawah ganda (*double bottom border*).
- **Penyimpanan Portabel & Backup Andal:**
  - Backup database menggunakan SQLite Online Backup API (`sqlite3.Connection.backup`) untuk menjamin konsistensi data walau transaksi WAL mode sedang aktif.

---

## 🎯 Target Phase 3
1. Mesin generator file Excel (`openpyxl`) yang menghasilkan kartu stok bulanan siap cetak A4 per item (satu sheet per item).
2. Format tabel kartu stok lengkap: judul tebal di tengah, info item di kiri, periode bulan & tahun di kanan, baris saldo awal bulan, daftar mutasi harian berurutan, dan baris total Masuk & Keluar berumus SUM.
3. Form dialog ekspor di antarmuka (UI): pemilihan bulan & tahun, pilihan lingkup (satu item terpilih, semua produk jadi, semua bahan baku, atau seluruh item), opsi lewati item tanpa mutasi, dan tombol langsung buka file Excel setelah selesai.
4. Fitur backup database sekali klik dengan penamaan berstempel waktu (`kartu_stok_backup_YYYYMMDD_HHMMSS.db`).
5. Teruji otomatis melalui unit tests (`pytest` 100% pass) dan terverifikasi pada file executable standalone [dist/KartuStok.exe](file:///d:/SandBox/Antigravity/stockCard/dist/KartuStok.exe).

---

## 📋 Daftar Tugas

### 1. Mesin Generator Kartu Stok Excel (`src/export/excel_export.py`)
- [x] **Konfigurasi Layout Halaman A4 & Print Setup:**
  - Ukuran kertas: `paperSize = openpyxl.worksheet.worksheet.Worksheet.PAPERSIZE_A4`.
  - Orientasi: `orientation = 'portrait'`.
  - Margin sempit: `left=0.25, right=0.25, top=0.5, bottom=0.5` inci.
  - Page setup: `fitToPage = True`, `fitToWidth = 1`, `fitToHeight = 0` (hanya pas lebar, panjang halaman mengalir).
  - Header berulang: `print_title_rows = '5:5'` (baris header kolom tabel diulang di halaman 2 dst).
- [x] **Header Dokumen & Identitas Kartu:**
  - Baris 1: Judul `"KARTU STOK"` (Font 14 pt bold, rata tengah / merge sel A1..H1).
  - Baris 3:
    - Kiri (Kolom A–D): `"Nama Barang : [Nama Item] ([Kode])"` dan `"Satuan : [Satuan]"`.
    - Kanan (Kolom G–H): `"Periode : [Bulan Singkat] [Tahun]"` (contoh: `"Nov 2026"`).
- [x] **Tabel Mutasi Kartu Stok:**
  - Baris 5 (Header Kolom Tabel):
    - **Produk Jadi:** `No | Tanggal | Keterangan | Distribusi | No. Batch | Masuk | Keluar | Sisa`
    - **Bahan Baku:** `No | Tanggal | Keterangan | Exp | No. Batch | Masuk | Keluar | Sisa`
    - Styling header: background abu-abu muda halus (`#F0F0F0`), font bold 10 pt, border tipis sekeliling sel, alignment center.
  - Baris 6 (Saldo Awal Bulan):
    - Kolom No: `-`
    - Kolom Tanggal: `01-[mm]-[yyyy]`
    - Kolom Keterangan: `"Saldo awal bulan"`
    - Kolom Distribusi/Exp & No. Batch: `-`
    - Kolom Masuk & Keluar: `-`
    - Kolom Sisa: Nilai saldo awal bulan.
  - Baris Transaksi Harian (Baris 7 s/d N):
    - No urut 1..k
    - Tanggal (format tampilan `dd-mm-yyyy`)
    - Keterangan (wrap text jika panjang)
    - Distribusi / Exp (wrap text jika panjang)
    - No. Batch
    - Masuk (angka rata kanan, pemisah ribuan)
    - Keluar (angka rata kanan, pemisah ribuan)
    - Sisa (angka rata kanan, pemisah ribuan; formula atau running balance)
- [x] **Baris Total & Garis Akuntansi:**
  - Baris N+1: Label `"Total Masuk & Keluar"` pada kolom keterangan.
  - Rumus Masuk: `=SUM(F7:FN)` (kolom Masuk).
  - Rumus Keluar: `=SUM(G7:GN)` (kolom Keluar).
  - Styling: Font bold, border atas tipis (*thin top*), border bawah ganda (*double bottom*).
- [x] **Pemberian Nama & Sanitasi Worksheet (Sheet per Item):**
  - Nama sheet: kombinasi nama item atau kode (maksimal 31 karakter standar Excel).
  - Sanitasi karakter ilegal Excel: hapus atau ganti karakter `\ / ? * [ ] :`.
  - Penanganan nama sheet duplikat: tambahkan suffix angka jika ada item bernama identik.

---

### 2. Dialog Form Ekspor / Cetak (`src/ui/export_dialog.py`)
- [x] **Komponen Input Form Pop-up Modal:**
  - Pilihan Periode:
    - Radio button: **Bulanan** (Bulan Jan–Des & Tahun) vs **Tahunan** (Tahun saja, 1 tahun penuh berkesinambungan).
    - Dropdown Bulan (Januari s/d Desember, default bulan saat ini, otomatis disabled jika opsi Tahunan aktif).
    - Spinbox / Input Tahun (2020 s/d 2050, default tahun saat ini).
  - Pilihan Lingkup Ekspor (Radio Buttons):
    1. `"Item Terpilih Saat Ini ([Nama Item])"` (hanya 1 sheet).
    2. `"Semua Produk Jadi"` (1 file Excel Produk Jadi).
    3. `"Semua Bahan Baku"` (1 file Excel Bahan Baku).
    4. `"Seluruh Item (Produk Jadi & Bahan Baku - 2 File Terpisah)"`.
  - Opsi Tambahan:
    - Checkbox: `☑ Lewati item tanpa transaksi & saldo awal 0` (default tercentang agar sheet rapi).
- [x] **Alur Simpan & Notifikasi dengan Loading Visual (Threading):**
  - Format nama file standar kapital: `[TAHUN]-[BULAN]-[KATEGORI].xlsx` / `[TAHUN]-[KATEGORI].xlsx`.
  - Save Dialog: `filedialog.asksaveasfilename` (atau `askdirectory` jika mode 2 file terpisah).
  - Background worker thread dengan dialog pop-up modal progress bar animasi (`ExportLoadingDialog`) agar UI tetap responsif.
  - Dialog sukses: konfirmasi buka file/folder langsung dengan `os.startfile`.

---

### 3. Layanan & Fitur Backup Database (`src/services/backup_service.py`)
- [x] **Layanan Backup Konsisten (`backup_database`):**
  - Menggunakan API bawaan `sqlite3.Connection.backup` untuk menyalin database aktif ke database target secara aman dan bebas *lock conflict*.
  - Format penamaan otomatis: `kartu_stok_backup_YYYYMMDD_HHMMSS.db`.
- [x] **Interaksi UI Tombol Backup:**
  - Dialog pemilih folder tujuan (`filedialog.askdirectory`).
  - Menyalin file database ke direktori yang dipilih pengguna.
  - Notifikasi sukses: menampilkan nama file, lokasi lengkap, dan ukuran file backup, serta opsi langsung membuka folder tujuan.

---

### 4. Integrasi Jendela Utama (`src/ui/main_window.py`)
- [x] Hubungkan event handler tombol `[📊 Cetak / Ekspor Kartu Stok]` ke `ExportDialog`.
- [x] Hubungkan event handler tombol `[💾 Backup Database]` ke alur `BackupService`.

---

### 5. Pengujian Otomatis (`tests/`)
- [x] **`tests/test_export.py` & `tests/test_export_dialog.py`:**
  - Verifikasi file `.xlsx` terbentuk dengan benar dan valid dibaca `openpyxl`.
  - Verifikasi baris saldo awal bulan & saldo awal tahun terisi dengan tepat.
  - Verifikasi rumus `=SUM(...)` pada baris total Masuk dan Keluar.
  - Verifikasi kolom `Distribusi` muncul pada sheet Produk Jadi dan kolom `Exp` muncul pada sheet Bahan Baku.
  - Verifikasi penamaan sheet murni berbasis kode item (dengan fallback ke nama item jika kode kosong).
  - Verifikasi pemisahan file Excel Produk Jadi vs Bahan Baku.
  - Verifikasi opsi periode tahunan (1 tahun berkesinambungan).
  - Verifikasi generator nama file standar huruf kapital.
  - Verifikasi interaksi dialog ekspor (perubahan mode periode bulanan/tahunan dan lingkup).
- [x] **`tests/test_backup.py`:**
  - Verifikasi eksekusi backup database menghasilkan file SQLite valid.
  - Verifikasi integritas tabel dan baris transaksi pada database hasil backup.

---

### 6. Build & Packaging Akhir (`dist/KartuStok.exe`)
- [x] Re-run PyInstaller build dengan seluruh modul baru terintegrasi (openpyxl, export_dialog, backup_service).
- [x] Uji coba executable `dist/KartuStok.exe`:
  - Ekspor Excel kartu stok satu item dan semua item.
  - Buka file Excel hasil ekspor di Microsoft Excel / spreadsheet viewer: pastikan layout A4 portrait, margin sempit, dan rumus SUM aktif.
  - Lakukan backup database ke folder eksternal.

---

## 🧪 Skenario Verifikasi Manual (Acceptance Checklist)
- [x] **Uji Ekspor Satu Item:**
  - Pilih item "Kripik Balado", klik Cetak/Ekspor, pilih bulan berjalan. File Excel berisi 1 sheet dengan layout rapi dan kolom Distribusi.
- [x] **Uji Ekspor Bahan Baku:**
  - Pilih item Bahan Baku, klik Cetak/Ekspor. Header kolom ke-3 adalah "Exp" dan memuat tanggal kadaluarsa manual.
- [x] **Uji Multi-Sheet Semua Item:**
  - Ekspor seluruh item: setiap item memiliki sheet tersendiri dengan nama sheet menggunakan kode item.
- [x] **Uji Rumus Excel:**
  - Nilai Total Masuk dan Total Keluar di Excel adalah formula aktif `=SUM(...)`, bukan angka mati.
- [x] **Uji Backup Database:**
  - Klik "Backup Database", pilih folder. File `kartu_stok_backup_*.db` tercipta dan ukurannya valid (> 0 byte).

---

## 🏁 Kriteria Selesai (Definition of Done - DoD Phase 3)
1. [x] Modul ekspor Excel `openpyxl` menghasilkan file `.xlsx` yang siap cetak pada kertas A4 tanpa perlu penyesuaian margin/skala manual oleh pengguna.
2. [x] Kolom Distribusi (Produk Jadi) dan Exp (Bahan Baku) terpetakan tepat pada sheet masing-masing dengan nama sheet berbasis kode item.
3. [x] Fitur Backup Database sekali klik berfungsi aman dan konsisten menggunakan SQLite Online Backup API.
4. [x] Seluruh pengujian otomatis unit test (`pytest`) lulus 100% tanpa regresi (51 tests passed).
5. [x] File executable tunggal `dist/KartuStok.exe` berhasil di-build ulang dan dapat mengekspor Excel serta melakukan backup secara mandiri.
