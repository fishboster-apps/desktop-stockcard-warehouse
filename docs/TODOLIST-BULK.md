# TODOLIST: Fitur Bulk Input (Input Massal Transaksi Barang)

Dokumen ini memuat daftar tugas terstruktur dan kriteria selesai (*Definition of Done*) untuk implementasi **Fitur Bulk Input (Input Massal)** pada Aplikasi Kartu Stok Desktop Windows. Fitur ini dirancang untuk mempercepat pencatatan transaksi multi-item di lapangan (misal: saat menerima atau mengirim barang berdasarkan satu Surat Jalan / Bukti Pengeluaran Barang) dalam satu kali proses tanpa harus berpindah-pindah produk.

---

## 📌 Prinsip & Konvensi UX / Arsitektur

1. **Header Bersama (Shared Header):**
   - Tanggal dan Keterangan transaksi diisi **cukup satu kali** di bagian atas form, berlaku untuk seluruh item yang dimasukkan dalam sesi tersebut.
2. **Keseragaman Tipe Transaksi:**
   - Dalam satu batch input massal, tipe transaksi seragam: **Masuk** ATAU **Keluar** (dipilih melalui Radio Button, default: *Masuk*). Dokumen operasional logistik tidak mencampur tanda terima barang masuk dengan barang keluar.
3. **Kontekstual Kategori (Tab-Aware):**
   - Form otomatis menyesuaikan tab yang sedang aktif di `MainWindow`:
     - Tab **Produk Jadi**: dropdown hanya memuat Produk Jadi, kolom kontekstual adalah **Distribusi**.
     - Tab **Bahan Baku**: dropdown hanya memuat Bahan Baku, kolom kontekstual adalah **Exp** (tanggal kadaluarsa manual).
4. **Tabel Baris Dinamis & Aksesibilitas Keyboard:**
   - Form memuat baris item yang dapat ditambah (`+ Tambah Baris`) atau dihapus (`✕` di tiap baris).
   - Tombol shortcut: menekan `Enter` pada kolom *Jumlah / Qty* di baris terakhir otomatis menambah baris baru dan memindahkan fokus kursor ke dropdown item berikutnya.
   - Ringkasan live pada footer: menampilkan **Total Baris Item** dan **Total Kuantitas** barang secara real-time.
5. **Integritas Data Atomik & Peringatan Stok Minus Terpadu:**
   - Seluruh baris disimpan dalam satu transaksi database tunggal (`with conn:`). Jika terjadi kegagalan sistem pada satu baris, semua baris otomatis dibatalkan (*rollback*).
   - Khusus transaksi **Keluar**: evaluasi potensi stok minus dilakukan sekaligus untuk semua baris. Jika ada item yang stoknya kurang, sistem menampilkan **1 dialog konfirmasi rangkuman** yang mencantumkan daftar item dan sisa minusnya, bukan popup bertubi-tubi.
6. **Aksesibilitas Tombol di MainWindow:**
   - Tombol `[ 📋 Input Massal ]` ditempatkan di panel kanan atas area transaksi (bersebelahan dengan `+ Masuk` dan `- Keluar`).
   - Tombol aktif kapan saja selama terdapat item pada kategori aktif (tidak mewajibkan pengguna memilih salah satu item terlebih dahulu).

---

## 📋 Daftar Tugas Implementasi

### 1. Service Layer & Logika Bisnis Transaksi Massal (`src/services/trans_service.py`)
- [x] **Validasi Rangkuman Stok Minus (`check_bulk_potential_negative`):**
  - Menerima list data baris transaksi keluar `(item_id, qty)`.
  - Mengakumulasi kuantitas per item jika ada item yang diinput berulang di baris berbeda.
  - Memeriksa ketersediaan stok pada tanggal transaksi untuk setiap item.
  - Mengembalikan daftar peringatan: `[{"item_id": id, "item_name": name, "current_stock": x, "requested_qty": y, "projected_stock": x - y}]`.
- [x] **Penyimpanan Transaksi Atomik (`record_bulk`):**
  - Menerima `trans_type` ('IN' atau 'OUT'), `date`, `description`, dan `items_data` (list dict: `item_id`, `batch_no`, `distribution`/`exp`, `qty`).
  - Validasi field wajib (tanggal format ID/ISO, keterangan tidak kosong, minimal 1 baris item valid dengan qty > 0).
  - Eksekusi penyimpanan seluruh baris dalam satu blok transaksi database `with conn:` untuk menjamin konsistensi atomik (semua tersimpan atau tidak sama sekali jika error).
  - Mengembalikan daftar ID transaksi yang berhasil dibuat.

---

### 2. Form Dialog Input Massal (`src/ui/bulk_trans_dialog.py`)
- [x] **Komponen Header (Shared Inputs):**
  - Input Tanggal: Default hari ini (format `dd-mm-yyyy`), divalidasi ke format ISO `YYYY-MM-DD`.
  - Pilihan Tipe Transaksi: Radio Button `(•) Masuk` vs `( ) Keluar`.
  - Input Keterangan: Entry teks (misal: "Penerimaan Pabrik - SJ #10292" / "Pengiriman Toko Makmur").
- [x] **Komponen Tabel Baris Dinamis (Scrollable Frame):**
  - Canvas dengan scrollbar vertikal untuk menampung baris transaksi dinamis.
  - Header Kolom: `No` | `Nama Barang` | `No. Batch` | `Distribusi` (atau `Exp`) | `Jumlah` | `Hapus`.
  - Baris Item:
    - Label nomor urut otomatis (1, 2, 3, ...).
    - Combobox pilihan item (menampilkan `[Kode] Nama Barang`, disaring sesuai kategori aktif).
    - Entry `No. Batch`.
    - Entry kontekstual: `Distribusi` (untuk Produk Jadi) ATAU `Exp` (untuk Bahan Baku).
    - Entry `Jumlah / Qty` (hanya menerima angka positif).
    - Tombol `✕` kecil warna abu-abu/merah untuk menghapus baris bersangkutan.
  - Inisialisasi awal: membuka 3 baris kosong siap isi.
  - Tombol `[ + Tambah Baris ]` di bawah tabel.
- [x] **Shortcut & Live Feedback:**
  - Event binding `<Return>` pada entry Qty baris terakhir untuk menambah baris baru secara cepat.
  - Live calculation: event binding saat nilai Qty berubah untuk memperbarui label ringkasan footer: `"Total: X item | Total Qty: Y"`.
- [x] **Footer Form & Tombol Aksi:**
  - Label ringkasan di kiri bawah.
  - Tombol `[ Batal ]` dan `[ Simpan Semua ]` (style aksen primer) di kanan bawah.
- [x] **Penanganan Validasi & Dialog Peringatan:**
  - Memastikan baris kosong diabaikan jika tidak diisi, namun minimal ada 1 baris valid.
  - Jika transaksi Keluar dan ditemukan stok minus: panggil dialog konfirmasi ringkas dengan format:
    ```text
    Terdapat item yang melebihi sisa stok saat ini:
    • [KODE-01] Produk A: Stok 5, Keluar 10 (Sisa: -5)
    • [KODE-02] Produk B: Stok 0, Keluar 15 (Sisa: -15)

    Apakah Anda yakin ingin tetap melanjutkan penyimpanan?
    ```
  - Jika pengguna memilih "Ya", transaksi tetap disimpan; jika "Tidak", fokus kembali ke dialog untuk revisi.

---

### 3. Integrasi Jendela Utama (`src/ui/main_window.py`)
- [x] **Penambahan Tombol Akses di Toolbar Kanan Atas:**
  - Tambahkan tombol `[ 📋 Input Massal ]` (`Action.TButton`) di sebelah kiri tombol `[ + Masuk ]` dan `[ - Keluar ]`.
  - Tombol aktif selama ada item di tab yang sedang aktif (tidak tergantung pada seleksi item spesifik di tabel kiri).
- [x] **Event Handler `_on_bulk_input`:**
  - Mengambil kategori aktif (`FINISHED_GOODS` atau `RAW_MATERIAL`).
  - Mengambil daftar item sesuai kategori aktif untuk dioper ke `BulkTransactionDialog`.
  - Membuka dialog modal `BulkTransactionDialog`.
  - Callback selesai simpan:
    - Muat ulang daftar item (`reload_items`) agar kolom Sisa Stok di tabel kiri langsung terupdate.
    - Jika item yang sedang dipilih di tabel kiri termasuk salah satu item yang diinput massal, muat ulang tabel transaksi kanan (`reload_transactions`).
    - Tampilkan status bar `"Berhasil menyimpan N transaksi massal."`.

---

### 4. Pengujian Otomatis (`tests/test_bulk_trans.py`)
- [x] **Unit Test Service Layer:**
  - `test_record_bulk_masuk_success`: Memastikan seluruh item tersimpan dengan `in_qty > 0` dan `out_qty == 0`.
  - `test_record_bulk_keluar_success`: Memastikan seluruh item tersimpan dengan `out_qty > 0` dan `in_qty == 0`.
  - `test_record_bulk_atomic_rollback`: Simulasi kegagalan pada salah satu baris untuk memastikan tidak ada data yang masuk setengah-setengah.
  - `test_check_bulk_potential_negative`: Memastikan deteksi akumulasi stok minus akurat saat ada item yang sama diinput lebih dari satu baris.
  - `test_record_bulk_contextual_fields`: Memastikan kolom `distribution` hanya tersimpan untuk Produk Jadi dan `exp` hanya untuk Bahan Baku.
- [x] **Unit Test Form Dialog UI:**
  - `test_bulk_dialog_init`: Memastikan header, kolom kontekstual, dan 3 baris default ter-render dengan baik.
  - `test_bulk_dialog_add_delete_row`: Menambah dan menghapus baris dinamis serta verifikasi penomoran ulang.
  - `test_bulk_dialog_live_counter`: Verifikasi perhitungan live total item dan total quantity.
  - `test_bulk_dialog_confirm_negative_stock`: Verifikasi dialog ringkasan stok minus muncul saat transaksi keluar melebihi stok.
- [x] **Regresi Seluruh Test Suite:**
  - Jalankan `pytest` untuk memastikan seluruh 51 tests yang sudah ada + seluruh test baru **100% lulus** (Total: 61 tests passed).

---

### 5. Build Executable Standalone (`dist/KartuStok.exe`)
- [x] Clean build ulang menggunakan PyInstaller:
  ```powershell
  .\.venv\Scripts\pyinstaller --noconfirm --clean --onefile --windowed --name "KartuStok" --icon "docs/app_icon.ico" --add-data "src/db/schema.sql;src/db" --add-data "docs/app_icon.ico;docs" main.py
  ```
- [x] Uji fungsionalitas executable:
  - Buka aplikasi `KartuStok.exe`.
  - Klik `[ 📋 Input Massal ]` pada tab Produk Jadi (uji input 3 item masuk sekaligus).
  - Klik `[ 📋 Input Massal ]` pada tab Bahan Baku (uji input 2 item keluar dengan kolom Exp).
  - Pastikan ekspor Excel dan backup database tetap berjalan normal.

---

## 🧪 Skenario Verifikasi Manual (Acceptance Checklist)

1. [x] **Uji Akses Form:** Tombol `[ 📋 Input Massal ]` dapat diklik tanpa harus memilih salah satu item di tabel kiri terlebih dahulu.
2. [x] **Uji Input Massal Produk Jadi (Masuk):**
   - Tanggal: `19-11-2026`, Keterangan: `Penerimaan Pabrik SJ-991`.
   - Baris 1: Item A, Batch `B-01`, Distribusi `Toko A`, Qty `20`.
   - Baris 2: Item B, Batch `B-02`, Distribusi `Toko B`, Qty `35`.
   - Simpan: kedua item bertambah stoknya masing-masing 20 dan 35 dengan keterangan dan tanggal yang sama.
3. [x] **Uji Input Massal Bahan Baku (Keluar):**
   - Kolom yang muncul otomatis adalah `Exp`, bukan `Distribusi`.
   - Masukkan 2 bahan baku keluar untuk produksi.
   - Sisa stok kedua bahan baku berkurang secara akurat.
4. [x] **Uji Peringatan Stok Minus Rangkuman:**
   - Masukkan 3 item keluar di mana 2 di antaranya melebihi stok.
   - Muncul 1 dialog peringatan yang merangkum kedua item minus tersebut secara rapi.
   - Klik "Ya" $\rightarrow$ stok tersimpan (menjadi minus).
5. [x] **Uji Shortcut Keyboard:**
   - Tekan `Enter` pada kolom Qty baris terakhir $\rightarrow$ otomatis membuat baris baru dan kursor berpindah ke pilihan item berikutnya.
6. [x] **Uji Hapus Baris:**
   - Klik tombol `✕` pada baris ke-2 $\rightarrow$ baris ke-2 terhapus, nomor urut baris di bawahnya menyesuaikan otomatis, dan total kuantitas footer langsung berkurang.

---

## 🏁 Kriteria Selesai (Definition of Done - DoD Bulk Input)

1. [x] Form Bulk Input terintegrasi penuh pada UI antarmuka utama dengan tombol `[ 📋 Input Massal ]`.
2. [x] Mendukung transaksi multi-baris Masuk & Keluar secara kontekstual (Distribusi untuk Produk Jadi, Exp untuk Bahan Baku).
3. [x] Transaksi database terjamin atomik (*all-or-nothing*).
4. [x] Dialog peringatan stok minus merangkum seluruh item yang terdampak dalam 1 dialog.
5. [x] Seluruh unit test (`pytest`) lulus 100% tanpa regresi (61 passed).
6. [x] File executable `dist/KartuStok.exe` berhasil di-build ulang dan terverifikasi berjalan lancar.

---

## 🚀 Tahap Penyempurnaan UI/UX & Ergonomi Form Input Massal

Bagian ini memuat daftar tugas penyempurnaan UI/UX, tata letak proporsional, integrasi pencarian item (*searchable*), dan kenyamanan alur input pengguna berdasarkan evaluasi profesional.

### 📌 Daftar Tugas Penyempurnaan:

#### 1. Tugas 1: Jaminan Footer Permanen Terlihat (Anti-Cutoff) & Dimensi Jendela
- [x] **Struktur Layout Anti-Terpotong:**
  - Pack `footer_frame` dengan `side="bottom", fill="x"` terlebih dahulu sebelum container tabel, menjamin tombol `[ Batal ]` dan `[ 💾 Simpan Semua ]` selalu terlihat dan tidak pernah terdorong keluar layar (*off-screen*).
- [x] **Penyesuaian Dimensi Jendela:**
  - Naikkan ukuran default jendela dari `820x560` menjadi `920x640` px dengan `minsize(860, 560)`.
  - Beri margin/padding yang cukup untuk mengakomodasi skala DPI Windows (125% - 150%).

#### 2. Tugas 2: Restrukturisasi Layout Grid (Presisi, Proporsional & Mengisi Ruang Kosong)
- [x] **Sinkronisasi Grid Header dan Baris Data:**
  - Terapkan bobot kolom grid terkoordinasi:
    - Col 0 (`No`): 40px (center)
    - Col 1 (`Nama Barang`): `weight=1`, `sticky="ew"` (menyerap seluruh ruang kosong yang sebelumnya bolong)
    - Col 2 (`No. Batch`): 130px
    - Col 3 (`Distribusi` / `Exp`): 150px
    - Col 4 (`Jumlah`): 100px (right)
    - Col 5 (`Aksi`): 40px (tombol ✕)
  - Kompensasi scrollbar canvas (18px padding kanan pada header) agar header dan baris isi sejajar 100% pixel-for-pixel.

#### 3. Tugas 3: Komponen SearchableCombobox (Hanya Nama Barang, Tanpa Kode)
- [x] **Pembersihan Tampilan Dropdown:**
  - Dropdown hanya memuat nama barang murni (contoh: `AERO2 (100 gr)`), tanpa prefix kode `[AERO2-100GR]`.
- [x] **Fitur Live Filter / Type-to-Search:**
  - Implementasi komponen `SearchableCombobox(ttk.Combobox)`.
  - Saring opsi dropdown secara *real-time* saat pengguna mengetik huruf (*case-insensitive substring match*).
  - Tampilkan kembali semua opsi saat input dikosongkan.
- [x] **Backward Compatibility:**
  - Dukung pencocokan nama maupun format lama `[code] name` pada `_extract_rows()` agar kompatibel dengan data & unit test.

#### 4. Tugas 4: Penyempurnaan Ergonomi Keyboard & Aksesibilitas
- [x] Tambahkan shortcut `Ctrl+S` untuk langsung menyimpan dari mana saja di dalam dialog form.
- [x] Pastikan alur `Tab` dan tombol `Enter` pada kolom *Jumlah* baris terakhir otomatis menambah baris baru dan fokus ke input pencarian barang berikutnya.

#### 5. Tugas 5: Pengujian Otomatis & Regresi
- [x] Perbarui unit test pada `tests/test_bulk_trans.py` untuk menguji fungsionalitas nama murni dan searchable.
- [x] Jalankan seluruh test suite (`pytest`) untuk menjamin 100% lulus tanpa regresi (70 passed).

