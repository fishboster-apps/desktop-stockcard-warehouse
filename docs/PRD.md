# PRD Aplikasi Kartu Stok (Windows .exe, Python)

Tanggal: 18-11-2026

## 1. Overview

Aplikasi desktop Windows (.exe) berbasis Python untuk mencatat kartu stok **produk jadi** dan **bahan baku** di satu komputer, tanpa login, dengan keluaran kartu stok bulanan siap cetak.

**Latar belakang.** Kartu stok bulanan masih diminta dengan format tetap, sehingga pencatatan perlu sederhana, cepat diisi, dan sisa stok tidak boleh salah hitung.

**Tujuan**

- Mencatat transaksi Masuk dan Keluar per item dengan cepat
- Menghitung sisa stok otomatis (saldo berjalan)
- Menghasilkan kartu stok bulanan (satu item atau semua item) dalam Excel siap cetak, lengkap dengan total Masuk dan Keluar

**Di luar lingkup (versi 1)**

- Login dan multi-pengguna, jaringan, sinkronisasi
- Stok per batch (FEFO/FIFO) dan konversi satuan
- Ekspor PDF, kop surat, dan tanda tangan
- Jejak audit perubahan data
- Pemblokiran stok minus (hanya peringatan)

## 2. Requirements

**Persyaratan fungsional**

| Kode | Persyaratan |
| --- | --- |
| F1 | Master item dipisah dua tab: Produk Jadi dan Bahan Baku. Tambah, ubah, hapus item (kode, nama, satuan). |
| F2 | Satuan diketik bebas per item (produk jadi: kemasan; bahan baku: unit, kg, liter), tanpa konversi. |
| F3 | Tombol Masuk dan Keluar membuka form: tanggal, keterangan, distribusi (khusus Produk Jadi) / exp teks manual (khusus Bahan Baku), no. batch (catatan), jumlah. |
| F4 | Stok awal dicatat sebagai transaksi Masuk dengan keterangan "Saldo awal". |
| F5 | Sisa dihitung otomatis sebagai saldo berjalan; tidak disimpan di database. |
| F6 | Jika Keluar melebihi sisa, tampil peringatan, tetapi transaksi tetap dapat disimpan. |
| F7 | Riwayat transaksi terakhir item terpilih tampil di sebelah daftar master; edit dan hapus transaksi bebas. |
| F8 | Cetak dan ekspor Excel kartu stok bulanan: satu item, atau semua item (satu sheet per item; pilih Produk Jadi, Bahan Baku, atau keduanya). |
| F9 | Di bawah tabel kartu stok ada baris Total Masuk dan Total Keluar. |
| F10 | Backup database sekali klik. |

**Persyaratan non-fungsional**

- Berjalan offline di satu komputer Windows, tanpa login dan tanpa instalasi Python (cukup satu file .exe)
- Data tersimpan di satu file SQLite yang mudah dibackup
- Tampilan sederhana, dapat dipakai tanpa pelatihan
- Format tanggal dd-mm-yyyy di layar dan cetak
- Hasil Excel siap cetak pada kertas A4

**Asumsi yang disepakati**

- Kolom "No." pada kartu stok adalah nomor urut baris per bulan, bukan nomor dokumen
- Baris pertama kartu stok bulanan memuat saldo awal bulan (sisa akhir bulan sebelumnya)
- Distribusi berupa teks bebas khusus untuk Produk Jadi; Bahan Baku menggunakan kolom Exp (teks manual) sebagai gantinya
- Menghapus item ikut menghapus semua transaksinya, dengan konfirmasi (perlu dikonfirmasi)

## 3. Core Features

Lima fitur inti; semuanya bekerja di satu jendela utama kecuali form transaksi dan dialog cetak.

**3.1 Master item (dua tab)**

Tab **Produk Jadi** dan **Bahan Baku** menampilkan daftar item dengan kolom kode, nama, satuan, dan sisa saat ini. Item baru, perubahan, dan penghapusan dilakukan dari tombol di bawah daftar. Menghapus item yang sudah punya transaksi meminta konfirmasi dan ikut menghapus transaksinya.

**3.2 Transaksi Masuk dan Keluar**

Dua tombol untuk item terpilih. Form berisi tanggal (default hari ini), keterangan, distribusi, no. batch, dan jumlah (angka positif). Jenis transaksi ditentukan tombol yang ditekan, bukan diketik. Jika Keluar melebihi sisa pada tanggal tersebut, muncul peringatan dengan pilihan Tetap Simpan atau Batal.

**3.3 Riwayat terakhir**

Di sebelah daftar master, tabel menampilkan beberapa transaksi terakhir item terpilih (tanggal, keterangan, distribusi, no. batch, masuk, keluar, sisa). Baris dapat dipilih untuk diedit atau dihapus.

**3.4 Kartu stok bulanan (cetak dan Excel)**

Pengguna memilih bulan dan tahun, lalu mode **satu item** atau **semua item** (Produk Jadi, Bahan Baku, atau keduanya). Hasilnya file Excel siap cetak A4, satu sheet per item, dengan susunan berikut:

- Judul **KARTU STOK** di tengah atas
- Di bawahnya: **Nama** item di kiri dan **bulan + tahun** di kanan (contoh: Des 2026)
- Tabel: No | Tanggal | Keterangan | Distribusi (Produk Jadi) / Exp (Bahan Baku) | No. Batch | Masuk | Keluar | Sisa
- Baris pertama: saldo awal bulan; "No." berupa nomor urut per bulan
- Baris akhir tabel: **Total Masuk** dan **Total Keluar** (penjumlahan kolom Masuk dan Keluar pada bulan itu)

Tanpa kop surat dan tanpa tanda tangan.

**3.5 Backup database**

Satu tombol menyalin file database ke folder pilihan pengguna dengan nama berstempel tanggal dan jam.

## 4. User Flow

Transaksi harian selalu berakhir di riwayat dan sisa yang diperbarui; peringatan stok minus hanya meminta konfirmasi.

```mermaid
flowchart LR
    subgraph Harian["Transaksi harian"]
        A[Buka aplikasi] --> B[Pilih tab dan item]
        B --> C[Tekan Masuk atau Keluar]
        C --> D[Isi form transaksi]
        D --> E{Keluar melebihi sisa?}
        E -- tidak --> F[Simpan transaksi]
        E -- ya --> G[Peringatan stok minus]
        G -- Tetap simpan --> F
        G -- Batal --> D
        F --> H[Riwayat dan sisa diperbarui]
    end
    subgraph Bulanan["Kartu stok bulanan"]
        I[Pilih bulan dan tahun] --> J[Satu item atau semua item]
        J --> K[Buat file Excel A4]
        K --> L[Kartu stok dengan total]
    end
```

Alur harian dipakai setiap hari. Alur bulanan dapat dijalankan kapan saja dari data yang sama, tanpa mengubah data.

## 5. Architecture

Aplikasi dibuat tiga lapis dalam satu proses: antarmuka, logika, dan data. Antarmuka hanya memanggil layanan, dan hanya Repository yang mengakses database.

```mermaid
flowchart TB
    subgraph UI["Antarmuka (Tkinter)"]
        U1[Jendela utama<br/>tab, daftar item, riwayat]
        U2[Form transaksi<br/>isian Masuk dan Keluar]
        U3[Dialog cetak<br/>bulan, satu atau semua item]
    end
    subgraph LOG["Logika"]
        L1[Layanan item<br/>tambah, ubah, hapus item]
        L2[Layanan transaksi<br/>simpan, sisa berjalan, peringatan minus]
        L3[Layanan laporan<br/>saldo awal bulan dan total]
    end
    subgraph DATA["Data"]
        R[Repository SQLite<br/>satu-satunya akses ke file database; juga backup]
        X[Pembuat Excel openpyxl<br/>sheet per item, A4, rumus SUM]
    end
    DB[(kartu_stok.db)]
    XLSX[/.xlsx siap cetak/]
    U1 --> L1 --> R
    U2 --> L2 --> R
    U3 --> L3 --> X
    L3 --> R
    R --> DB
    X --> XLSX
```

Dengan pemisahan ini aturan hitung sisa berada di satu tempat dan antarmuka tidak memuat SQL, sehingga perubahan format cetak atau tampilan tidak menyentuh perhitungan stok.

**Konvensi Bahasa & Nomenklatur:**
- **Technical & Codebase (Human English):** Kode sumber, nama class, fungsi, variabel, skema database (`items`, `transactions`), dan commit/dokumentasi internal menggunakan bahasa Inggris yang jelas dan standar.
- **Visual & UI (Human Indonesian):** Semua teks visual yang tampil ke pengguna (label antarmuka, tombol, dialog, pesan peringatan, judul kartu stok, dan ekspor Excel) menggunakan bahasa Indonesia alami.

**Susunan folder yang diusulkan**

```text
main.py          # titik masuk aplikasi (root)
src/
  ui/            # antarmuka Tkinter (jendela utama, form transaksi, dialog cetak)
  services/      # logika bisnis (item, transaksi, laporan stok)
  db/            # koneksi SQLite, migrasi skema, dan repository
  export/        # generator file Excel kartu stok
tests/           # pengujian otomatis (pytest)
```

## 6. Database Schema

Dua tabel SQLite: **`items`** (master item) dan **`transactions`** (mutasi stok). Kolom sisa (`balance`) tidak disimpan di database; sisa dihitung dinamis dari urutan transaksi.

**Tabel `items`**

| Kolom | Tipe | Keterangan |
| --- | --- | --- |
| id | INTEGER PK | Autoincrement |
| type | TEXT | `FINISHED_GOODS` atau `RAW_MATERIAL` (UI: Produk Jadi / Bahan Baku) |
| code | TEXT | Unik per type, boleh kosong |
| name | TEXT | Wajib diisi |
| unit | TEXT | Teks bebas (kemasan, unit, kg, liter) |

**Tabel `transactions`**

| Kolom | Tipe | Keterangan |
| --- | --- | --- |
| id | INTEGER PK | Autoincrement |
| item_id | INTEGER FK | Mengacu ke `items.id`, ON DELETE CASCADE |
| date | TEXT | Format ISO `YYYY-MM-DD` (UI tampil `dd-mm-yyyy`) |
| description | TEXT | Teks bebas |
| distribution | TEXT | Teks bebas, khusus Produk Jadi, boleh kosong |
| exp | TEXT | Teks manual kadaluarsa, khusus Bahan Baku, boleh kosong |
| batch_no | TEXT | Catatan nomor batch, boleh kosong |
| in_qty | REAL | Default 0 |
| out_qty | REAL | Default 0 |

Indeks pada `(item_id, date, id)` untuk mempercepat query riwayat dan kartu bulanan. Aturan bisnis: satu baris hanya berisi `in_qty` atau `out_qty` > 0, tidak keduanya.

**Perhitungan sisa (Running Balance)**

Transaksi per item diurutkan menurut tanggal (`date`), prioritas tipe transaksi (`in_qty` didahulukan sebelum `out_qty` jika tanggal sama), lalu `id`. 
- Sisa baris = sisa baris sebelumnya + `in_qty` − `out_qty`.
- Saldo awal bulan = total `in_qty` − total `out_qty` seluruh transaksi sebelum tanggal 1 bulan tersebut.
- Total Masuk dan Total Keluar pada kartu bulanan = SUM kolom `in_qty` dan `out_qty` untuk bulan itu.

```sql
SELECT date, description, distribution, batch_no, in_qty, out_qty,
       SUM(in_qty - out_qty) OVER (ORDER BY date, id) AS balance
FROM transactions
WHERE item_id = ?
ORDER BY date, id;
```

Catatan: fungsi jendela SUM di atas berlaku bila SQLite 3.25 atau lebih baru; Python 3.9+ sudah menyertakannya.

## 7. Tech Stack

Semua komponen gratis dan tidak butuh server; hasil akhirnya satu file .exe.

| Kebutuhan | Pilihan | Alasan |
| --- | --- | --- |
| Bahasa | Python 3.10+ | Sesuai permintaan; mudah dirawat |
| Antarmuka | Tkinter + ttk | Bawaan Python, ringan, hasil .exe kecil |
| Penyimpanan | SQLite (modul `sqlite3`) | Satu file, tanpa server, mudah dibackup |
| Ekspor Excel | openpyxl | Membuat .xlsx dengan format, rumus SUM, dan pengaturan halaman A4 |
| Pembungkus .exe | PyInstaller (`--onefile --windowed`) | Satu file .exe, tanpa konsol |
| Pemilih tanggal | tkcalendar (opsional) | DateEntry untuk form transaksi; alternatif: kolom teks dd-mm-yyyy |

**Lokasi data.** File database `kartu_stok.db` disimpan di folder data pengguna (misalnya `%APPDATA%\KartuStok`), bukan di dalam .exe, supaya data tidak hilang saat aplikasi diperbarui.

## 8. Design Guidelines

Prinsipnya: satu jendela, sedikit tombol, istilah sama dengan yang dipakai di kartu stok kertas.

**Jendela utama**

- Bagian atas: dua tombol tab, **Produk Jadi** dan **Bahan Baku**
- Kiri: daftar master (kode, nama, satuan, sisa) dengan kolom pencarian di atasnya, serta tombol Tambah, Ubah, Hapus item
- Kanan: riwayat beberapa transaksi terakhir item terpilih, dengan tombol **Masuk** dan **Keluar** yang menonjol di atasnya
- Bagian bawah: tombol Cetak / Ekspor Kartu Stok dan Backup

**Form transaksi**

- Satu form untuk Masuk dan Keluar; judul form menyebut jenisnya
- Urutan isian: tanggal, keterangan, distribusi, no. batch, jumlah; fokus awal di keterangan
- Enter menyimpan, Esc membatalkan
- Peringatan stok minus berupa dialog konfirmasi, bukan pesan yang menghalangi

**Format dan tampilan**

- Tanggal dd-mm-yyyy; bulan di judul kartu ditulis singkat (Jan, Feb, Mar, Apr, Mei, Jun, Jul, Agu, Sep, Okt, Nov, Des) diikuti tahun
- Angka rata kanan, pemisah ribuan titik dan desimal koma mengikuti kebiasaan Indonesia
- Kolom Sisa bernilai minus ditandai warna merah
- Standar tipografi Windows (Segoe UI) dibatasi 3 ukuran: 16 pt (Judul utama/dialog), 13 pt (Subjudul/Tab/Tombol utama), 10 pt (Label/Input/Tabel/Tombol standar)

**Kartu stok (Excel)**

- A4 potret, margin sempit, judul baris tabel diulang bila lebih dari satu halaman
- Judul KARTU STOK tebal dan di tengah; Nama di kiri, bulan + tahun di kanan
- Kolom Masuk, Keluar, Sisa rata kanan; Keterangan dan Distribusi dibungkus (wrap) bila panjang
- Total Masuk dan Total Keluar memakai rumus SUM, dicetak tebal dengan garis atas

## 9. Development Process Flow

Pengembangan dibagi enam tahap berurutan; tiap tahap selesai bila kriteria selesainya terpenuhi.

1. **Persiapan.** Buat struktur proyek (modul database, logika, UI, ekspor), lingkungan virtual, dan dependensi. Selesai bila aplikasi kosong bisa dijalankan.
2. **Database dan logika.** Buat skema SQLite, fungsi CRUD item dan transaksi, serta perhitungan sisa dan saldo awal bulan. Selesai bila pengujian otomatis (pytest) untuk perhitungan sisa lulus.
3. **Antarmuka utama.** Dua tab, daftar master, riwayat terakhir, form Masuk dan Keluar, peringatan stok minus. Selesai bila seluruh alur harian dapat dipakai.
4. **Kartu stok dan ekspor.** Ekspor Excel satu item dan semua item, baris saldo awal, Total Masuk dan Keluar, pengaturan A4. Selesai bila hasil cetak sesuai format yang disepakati.
5. **Backup dan penyempurnaan.** Tombol backup, validasi isian, pesan kesalahan yang jelas, penanganan database yang tidak ditemukan atau rusak.
6. **Build dan serah terima.** Bungkus dengan PyInstaller, uji di Windows bersih tanpa Python, siapkan data contoh, dan tulis panduan singkat pemakaian.

**Pengujian.** Fokus pada angka: saldo berjalan setelah tambah, ubah, hapus transaksi; saldo awal antar bulan; total Masuk dan Keluar; peralihan tahun; transaksi pada tanggal yang sama; keluar melebihi sisa. Uji manual: input cepat lewat keyboard dan hasil cetak di printer sungguhan.

**Pengendalian versi.** Kode disimpan di Git; tiap tahap menjadi satu rilis kecil (v0.1, v0.2, dan seterusnya) agar mudah dikembalikan.