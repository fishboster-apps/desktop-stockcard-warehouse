# Panduan Teknis Backup & Keamanan Data Aplikasi Kartu Stok

> Dokumen ini dirancang sebagai panduan praktis bagi pengguna (termasuk staf non-teknis) untuk memastikan seluruh data transaksi dan kartu stok tersimpan dengan aman, mudah dicadangkan, dan siap dipulihkan kapan pun dibutuhkan.

---

## Daftar Isi
1. [Mengenal File Data Aplikasi](#1-mengenal-file-data-aplikasi)
2. [Cara Melakukan Backup (1-Klik via Aplikasi)](#2-cara-melakukan-backup-1-klik-via-aplikasi)
3. [Cara Memulihkan Data (Restore Data Cadangan)](#3-cara-memulihkan-data-restore-data-cadangan)
4. [PERINGATAN KRITIS: Hal-Hal yang DILARANG Dilakukan](#4-peringatan-kritis-hal-hal-yang-dilarang-dilakukan)
5. [Aturan Emas & Rutinitas Pengamanan Data (Prinsip 3-2-1)](#5-aturan-emas--rutinitas-pengamanan-data-prinsip-3-2-1)
6. [Panduan Memindahkan Aplikasi ke Komputer/Laptop Baru](#6-panduan-memindahkan-aplikasi-ke-komputerlaptop-baru)
7. [Tanya Jawab Pengguna (FAQ)](#7-tanya-jawab-pengguna-faq)

---

## 1. Mengenal File Data Aplikasi

Seluruh data master barang dan riwayat mutasi stok disimpan dalam sistem database lokal **SQLite** yang berada di dalam folder yang sama dengan program `KartuStok.exe`.

```
Folder Aplikasi/
├── KartuStok.exe          <-- Aplikasi utama (bisa langsung dibuka)
├── kartu_stok.db          <-- [FILE UTAMA] Berisi seluruh barang & mutasi stok
├── kartu_stok.db-wal      <-- [FILE SEMENTARA] Catatan mutasi saat aplikasi aktif
└── kartu_stok.db-shm      <-- [FILE SEMENTARA] Pengindeks memori sementara
```

### Penjelasan File:
* **`kartu_stok.db` (Paling Penting):** Inilah file "brankas" data Anda. Semua transaksi yang pernah diinput berada di dalam file ini.
* **`kartu_stok.db-wal` & `kartu_stok.db-shm`:** File ini otomatis muncul ketika aplikasi sedang menyala. Ini adalah teknologi pengaman transaksi (*Write-Ahead Logging*) agar input data berjalan cepat dan tahan terhadap mati listrik tiba-tiba. Saat aplikasi ditutup secara normal, data di file sementara ini akan otomatis disatukan kembali ke dalam `kartu_stok.db`.

---

## 2. Cara Melakukan Backup (1-Klik via Aplikasi)

Aplikasi telah dilengkapi fitur pencadangan otomatis yang aman dan konsisten tanpa perlu menyalin file secara manual.

### Langkah-langkah:
1. Pada halaman utama aplikasi, perhatikan pojok kiri bawah.
2. Klik tombol **`💾 Backup Database`**.
3. Jendela pemilihan folder akan muncul:
   * Pilih folder penyimpanan yang aman (misalnya: **Flashdisk**, **Harddisk Eksternal**, atau folder **Google Drive / OneDrive / Dropbox** di komputer Anda).
   * Klik tombol **Select Folder / Pilih Folder**.
4. Aplikasi akan menyalin seluruh data dengan aman.
5. Muncul pesan konfirmasi:
   ```
   Backup database berhasil dibuat!
   • Nama File : kartu_stok_backup_20261120_134500.db
   • Lokasi    : D:\Folder_Backup_Saya\
   ```
6. Klik **Yes** jika ingin langsung membuka folder tempat file backup tersimpan, atau **No** untuk melanjutkan kerja.

> **Tips Penamaan File:**
> File backup otomatis diberi label tanggal dan jam lengkap:
> `kartu_stok_backup_YYYYMMDD_HHMMSS.db`
> *(Contoh: `kartu_stok_backup_20261120_134500.db` artinya backup dibuat pada tanggal 20 November 2026 pukul 13:45:00).*

---

## 3. Cara Memulihkan Data (Restore Data Cadangan)

Proses pemulihan (*restore*) dilakukan jika Anda ingin mengembalikan data ke tanggal tertentu (misalnya setelah salah menginput data dalam jumlah besar) atau saat memulihkan data di komputer baru.

### 3 Langkah Mudah Restore:
1. **Tutup Aplikasi:**
   Pastikan aplikasi `KartuStok.exe` sudah ditutup (tidak sedang menyala di layar atau di background).
2. **Siapkan File Backup:**
   * Cari file cadangan yang ingin Anda pulihkan (misal: `kartu_stok_backup_20261120_134500.db`).
   * Ubah nama file (*rename*) cadangan tersebut menjadi tepat: **`kartu_stok.db`**.
3. **Salin ke Folder Aplikasi:**
   * Masukkan file `kartu_stok.db` yang baru saja di-*rename* tersebut ke dalam folder tempat `KartuStok.exe` berada (pilih **Replace / Timpa** jika muncul pertanyaan).
   * Buka kembali `KartuStok.exe`. Seluruh data Anda telah kembali sesuai dengan kondisi saat file backup itu dibuat.

---

## 4. PERINGATAN KRITIS: Hal-Hal yang DILARANG Dilakukan

Agar terhindar dari kerusakan berkas (*database corruption*) atau kehilangan data permanen, perhatikan aturan penting berikut:

### ⛔ 1. DILARANG menghapus, memindahkan, atau mengubah nama file saat aplikasi sedang MENYALA
* Jangan sekali-kali menghapus `kartu_stok.db`, `kartu_stok.db-wal`, atau `kartu_stok.db-shm` saat jendela aplikasi `KartuStok.exe` masih terbuka.
* Tindakan ini dapat menyebabkan sistem operasi mengunci file (*file lock conflict*) dan berisiko merusak integritas database.

### ⛔ 2. DILARANG membuka file database dengan program lain (Notepad, Word, Excel, dll.)
* File `kartu_stok.db` adalah file biner terstruktur khusus SQLite.
* Jangan mencoba membuka atau mengedit file ini menggunakan Notepad, Word, atau Excel karena format biner di dalamnya akan rusak jika tersimpan secara tidak sengaja.

### ⛔ 3. DILARANG menjalankan aplikasi langsung di dalam folder Cloud-Sync aktif
* Jangan meletakkan folder kerja utama `KartuStok.exe` langsung di dalam folder yang memiliki sinkronisasi real-time otomatis agresif (seperti *live sync* Google Drive Desktop atau OneDrive sync folder).
* **Alasannya:** Mekanisme penguncian file sinkronisasi cloud dapat bentrok dengan proses penulisan SQLite harian (*error: database is locked*).
* **Cara yang Benar:** Letakkan aplikasi dan database di folder lokal biasa (misal: `D:\Aplikasi_Stok\`), lalu gunakan tombol **`💾 Backup Database`** untuk mengarahkan salinan cadangannya ke folder Cloud.

### ⛔ 4. DILARANG hanya menyimpan file backup di harddisk/komputer yang sama
* Menyimpan backup di folder yang sama dengan aplikasi **TIDAK MELINDUNGI** data jika laptop hilang, terkena virus/ransomware, atau harddisk komputer rusak fisik.
* Selalu salin berkala file cadangan ke **Flashdisk khusus** atau **Cloud Storage**.

### ⛔ 5. DILARANG mematikan komputer secara paksa saat sedang memproses data
* Jangan mencabut colokan listrik atau menekan tombol power lama saat aplikasi sedang melakukan **Input Massal**, **Ekspor Excel**, atau **Backup Database**.
* Tunggu hingga proses notifikasi selesai, lalu tutup aplikasi dengan normal melalui tanda silang `[X]` atau menu sebelum mematikan komputer.

---

## 5. Aturan Emas & Rutinitas Pengamanan Data (Prinsip 3-2-1)

Untuk menjamin operasional bisnis Anda bebas dari risiko kehilangan data, terapkan kebiasaan sederhana berikut:

| Waktu | Tindakan Rekomendasi | Media Simpan |
|:---|:---|:---|
| **Setiap Hari (Sore / Tutup Toko)** | Klik **`💾 Backup Database`** setelah seluruh transaksi hari ini selesai dicatat. | Folder Backup di Komputer / Cloud Drive |
| **Setiap Minggu (Jumat/Sabtu)** | Salin minimal 1 file backup mingguan ke media eksternal fisik. | Flashdisk / Harddisk Eksternal Toko |
| **Sebelum Aksi Besar** | Selalu lakukan backup tepat sebelum melakukan impor massal atau perubahan besar. | Folder Bebas |

### Mengapa Prinsip Ini Sangat Efektif?
Jika terjadi hal terburuk (misal laptop kerja tersiram air atau rusak total), Anda maksimal hanya kehilangan data beberapa jam kerja hari itu, bukan data berbulan-bulan yang bernilai tinggi.

---

## 6. Panduan Memindahkan Aplikasi ke Komputer/Laptop Baru

Jika kantor mengganti komputer baru atau staf administrasi berganti laptop, ikuti panduan migrasi cepat ini:

1. Di komputer **Lama**:
   * Tutup aplikasi `KartuStok.exe`.
   * Salin seluruh folder aplikasi (berisi `KartuStok.exe` dan `kartu_stok.db`) ke dalam Flashdisk.
2. Di komputer **Baru**:
   * Salin folder dari Flashdisk ke drive lokal komputer baru (disarankan di `D:\KartuStok` atau `C:\ProgramData\KartuStok`).
   * Buat shortcut `KartuStok.exe` ke Desktop agar mudah dibuka staf.
   * Langsung klik ganda `KartuStok.exe`. Seluruh daftar produk, stok terkini, dan riwayat mutasi akan langsung tampil lengkap seperti di komputer lama tanpa perlu instalasi rumit.

---

## 7. Tanya Jawab Pengguna (FAQ)

**Q: Komputer tiba-tiba mati lampu saat saya sedang mengetik transaksi, apakah data saya hilang?**
> **A:** Tidak. Berkat sistem SQLite WAL (*Write-Ahead Logging*), transaksi yang sudah berhasil disimpan sebelumnya tetap utuh dan aman (*crash-safe*). Anda hanya perlu mengulang penginputan baris transaksi terakhir yang belum sempat tersimpan saat listrik padam.

**Q: Saya melihat file `kartu_stok.db-wal` ukurannya bertambah besar, apakah ini virus?**
> **A:** Bukan. Itu adalah berkas jurnal transaksi sementara SQLite. File tersebut normal dan akan otomatis dirapikan serta disatukan kembali ke dalam file utama `kartu_stok.db` saat aplikasi ditutup dengan benar.

**Q: Apakah saya perlu menghapus file-file backup lama?**
> **A:** Boleh dirapikan berkala. Ukuran file database kartu stok sangat ringkas (kurang dari 1 MB untuk puluhan ribu transaksi). Anda cukup menyimpan:
> - 7 file backup harian terakhir (Senin–Minggu).
> - 4 file backup akhir pekan untuk bulan berjalan.
> - 1 file backup penutupan setiap akhir bulan. File backup harian yang sudah lewat 1 bulan boleh dihapus agar folder tetap rapi.

**Q: Bolehkah file backup dibuka untuk melihat isinya?**
> **A:** File cadangan `.db` adalah salinan utuh dari sistem. Cara terbaik untuk melihat isinya adalah dengan menduplikat folder aplikasi di komputer lain atau menggunakan fungsi ekspor Excel resmi dari aplikasi `KartuStok.exe`.
