# TODOLIST Phase 2: Antarmuka Pengguna (Tkinter Desktop UI)

Dokumen ini memuat daftar tugas dan kriteria selesai untuk **Phase 2** pengembangan Aplikasi Kartu Stok Desktop, yang mencakup implementasi antarmuka pengguna Tkinter/ttk sesuai acuan [PRD.md](file:///d:/SandBox/Antigravity/stockCard/docs/PRD.md) dan fondasi [Phase 1](file:///d:/SandBox/Antigravity/stockCard/docs/TODOLIST-PHASE-1.md).

---

## 📌 Prinsip & Konvensi UI
- **Bahasa Tampilan (Human Indonesian):** Semua teks pada tombol, judul form, tabel, pesan validasi, dan dialog konfirmasi menggunakan bahasa Indonesia yang ramah dan jelas.
- **Bahasa Kode (Human English):** Nama class, method, variabel, dan file kode Python tetap menggunakan bahasa Inggris (`MainWindow`, `ItemDialog`, `TransactionDialog`, `format_number_id`, dll.).
- **Desain & Tipografi (Standar Ukuran 16, 13, 10):** Font Windows `Segoe UI` strictly dibatasi pada 3 tingkatan ukuran:
  - **16 pt (bold):** Judul jendela utama, header form/dialog modal.
  - **13 pt (bold):** Sub-header bagian, tombol navigasi Tab, tombol aksi utama `+ Masuk` & `- Keluar`.
  - **10 pt (normal/bold):** Teks isi (body), header & isi baris tabel (Treeview), label isian, input field, tombol sekunder.
  - Angka rata kanan dengan format Indonesia (titik ribuan, koma desimal), dan saldo minus ditandai warna merah.
- **Ramping & Bebas Dependensi Eksternal:** Menggunakan komponen bawaan Tkinter/ttk murni (tanpa dependensi berat seperti `babel`/`tkcalendar`) agar ukuran file `.exe` tetap kecil dan build stabil.

---

## 🎯 Target Phase 2
Mewujudkan seluruh **alur transaksi harian** berjalan penuh di antarmuka grafis (GUI):
1. Navigasi master item dua tab (**Produk Jadi** dan **Bahan Baku**).
2. Pencarian cepat master item.
3. Form CRUD master item beserta dialog konfirmasi safety hapus item.
4. Form transaksi **Masuk** dan **Keluar** dengan dialog peringatan stok minus (Tetap Simpan / Batal).
5. Tabel riwayat transaksi item terpilih lengkap dengan saldo berjalan, serta fitur ubah dan hapus transaksi.
6. Integrasi penuh jendela utama ke file `main.py`.

---

## 📋 Daftar Tugas

### 1. Komponen & Helper UI (`src/ui/common.py` atau `src/ui/helpers.py`)
- [x] **Formatters & Parsers Angka:**
  - `format_number_id(val: float) -> str`: Format ribuan dengan titik dan desimal dengan koma (contoh: `1.250`, `1.250,5`).
  - `parse_number_id(text: str) -> float`: Parsing string input angka berformat Indonesia menjadi float.
- [x] **Formatters & Parsers Tanggal:**
  - `format_date_id(iso_date: str) -> str`: Mengubah `YYYY-MM-DD` ke `dd-mm-yyyy`.
  - `parse_date_to_iso(date_text: str) -> str`: Validasi dan konversi `dd-mm-yyyy` ke `YYYY-MM-DD`.
- [x] **Widget Input Tanggal Ringan (`DateEntryWidget`):**
  - Input teks terstruktur dengan nilai default tanggal hari ini (`dd-mm-yyyy`).
  - Dilengkapi tombol mini kalender pop-up berbasis Tkinter standar (`calendar` bawaan Python).
- [x] **Styling & Theme (`apply_custom_styles`):**
  - Konfigurasi style ttk (font Segoe UI, padding, border halus).
  - Tag warna untuk baris/teks saldo minus (merah).

---

### 2. Dialog Form Master Item (`src/ui/item_dialog.py`)
- [x] Form pop-up modal untuk **Tambah Item** dan **Ubah Item**:
  - Kolom isian: Jenis (readonly/disabled sesuai tab aktif), Kode (opsional), Nama (wajib), Satuan (opsional, teks bebas).
  - Validasi isian: nama tidak boleh kosong, penanganan duplikasi kode item.
  - Shortcut keyboard: Enter untuk simpan, Esc untuk batal.
- [x] **Dialog Konfirmasi Hapus Item:**
  - Memanggil `ItemService.get_delete_info(item_id)`.
  - Menampilkan jumlah riwayat transaksi yang akan ikut terhapus permanen:
    *"Item ini memiliki X riwayat transaksi. Seluruh riwayat akan ikut terhapus permanen. Lanjutkan penghapusan?"*

---

### 3. Dialog Form Transaksi Masuk & Keluar (`src/ui/trans_dialog.py`)
- [x] Form pop-up modal untuk **Transaksi Masuk** dan **Transaksi Keluar**:
  - Judul form dinamis sesuai aksi: *"Transaksi Masuk - [Nama Item]"* atau *"Transaksi Keluar - [Nama Item]"*.
  - Kolom isian berurutan:
    1. Tanggal (default hari ini, `dd-mm-yyyy`)
    2. Keterangan (fokus awal cursor saat form dibuka)
    3. Distribusi (opsional)
    4. No. Batch (opsional)
    5. Jumlah (angka positif > 0)
  - Shortcut keyboard: Enter untuk simpan, Esc untuk batal.
- [x] **Alur Peringatan Stok Minus:**
  - Pada transaksi Keluar: panggil `TransactionService.check_potential_negative()`.
  - Jika stok akan menjadi minus, tampilkan dialog peringatan:
    *"Peringatan: Pengeluaran ini melebihi sisa stok pada tanggal tersebut.\n\nSisa saat ini: X\nJumlah keluar: Y\nProyeksi sisa: Z\n\nTetap simpan transaksi ini?"*
  - Opsi: **[Tetap Simpan]** (melanjutkan simpan) atau **[Batal]** (kembali ke form transaksi).
- [x] Form Ubah Transaksi (edit tanggal, keterangan, distribusi, no. batch, jumlah).

---

### 4. Jendela Utama (`src/ui/main_window.py`)
- [x] **Layout Jendela Utama (Satu Jendela Terpadu):**
  - Ukuran default responsif (misal: 1180x680 px, dapat di-resize).
  - Judul jendela: *"Aplikasi Kartu Stok"*
- [x] **Bagian Atas (Tab Master):**
  - Tombol Tab aktif: **Produk Jadi** dan **Bahan Baku** (gaya tombol segmented atau tab visual yang jelas).
- [x] **Panel Kiri (Daftar Master Item):**
  - Kolom pencarian real-time (mencari kode atau nama item saat diketik).
  - Tabel (Treeview) master item:
    - Kolom: Kode | Nama | Satuan | Sisa Stok
    - Kolom Sisa Stok rata kanan dengan warna merah jika nilai < 0.
  - Tombol aksi di bawah tabel:
    - `[+ Tambah Item]`
    - `[✏ Ubah Item]`
    - `[🗑 Hapus Item]`
- [x] **Panel Kanan (Riwayat Transaksi Item Terpilih):**
  - Header info item terpilih: *"Riwayat Transaksi: [Nama Item] ([Kode]) - Sisa: [X Satuan]"*.
  - Tombol aksi utama menonjol di atas tabel:
    - `[ + Masuk ]` (tombol aksen hijau / tebal)
    - `[ - Keluar ]` (tombol aksen biru / tebal)
  - Tabel (Treeview) riwayat transaksi:
    - Kolom: Tanggal | Keterangan | Distribusi | No. Batch | Masuk | Keluar | Sisa
    - Kolom Masuk, Keluar, dan Sisa rata kanan; sisa minus ditandai warna merah.
  - Tombol aksi di bawah tabel riwayat:
    - `[✏ Ubah Transaksi]`
    - `[🗑 Hapus Transaksi]` (dengan dialog konfirmasi)
- [x] **Panel Bawah (Aksi Sistem):**
  - Tombol `[📂 Buka Folder Data]` (membuka File Explorer langsung ke folder data SQLite `%APPDATA%\KartuStok`).
  - Tombol placeholder `[📊 Cetak / Ekspor Kartu Stok]` (menampilkan dialog info / siap dihubungkan di Phase 3).
  - Tombol placeholder `[💾 Backup Database]` (siap dihubungkan di Phase 3).

---

### 5. Integrasi Entrypoint & Inisialisasi (`main.py`)
- [x] Perbarui `main.py` untuk:
  - Menginisialisasi skema database via `init_db()` saat startup.
  - Menginisialisasi `ItemService` dan `TransactionService`.
  - Meluncurkan instance `MainWindow`.

---

## 🧪 Skenario Verifikasi Manual (UI Acceptance Checklist)
- [x] **Tab Switch:** Berpindah tab antara Produk Jadi dan Bahan Baku memperbarui daftar master secara akurat.
- [x] **Pencarian Master:** Mengetik di kolom pencarian langsung menyaring item sesuai nama atau kode.
- [x] **Input Transaksi:**
  - Menekan tombol `+ Masuk` membuka form dengan tanggal hari ini dan kursor langsung di Keterangan.
  - Menekan Enter berhasil menyimpan transaksi dan langsung memperbarui saldo di daftar master dan riwayat transaksi.
- [x] **Peringatan Stok Minus:**
  - Input transaksi Keluar yang melebihi saldo memicu dialog konfirmasi.
  - Memilih "Tetap Simpan" berhasil menyimpan transaksi dan saldo minus tampil berwarna merah.
  - Memilih "Batal" kembali ke form tanpa merusak data.
- [x] **Cascade Delete Safety:**
  - Menghapus item dengan transaksi memunculkan konfirmasi jumlah transaksi yang terdampak.
- [x] **Tombol Buka Folder Data:**
  - Berhasil membuka Windows Explorer langsung di folder data database.

---

## 🏁 Kriteria Selesai (Definition of Done - DoD Phase 2)
1. [x] Seluruh antarmuka Tkinter berjalan stabil tanpa crash atau error unhandled exception di console.
2. [x] Seluruh alur harian (tambah item, pencarian, catat Masuk/Keluar, edit/hapus transaksi, peringatan minus) berfungsi lancar dan responsif.
3. [x] Seluruh unit test Phase 1 (`pytest`) tetap lulus 100% tanpa regresi.
4. [x] UI siap diintegrasikan dengan modul Ekspor Excel A4 dan Backup Database pada Phase 3.
