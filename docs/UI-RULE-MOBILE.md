# UI-RULE-MOBILE: Pedoman Desain & Standarisasi Antarmuka PWA Mobile
**Aplikasi Web Mobile (PWA) Kartu Stok**

Dokumen ini merupakan pasangan resmi dari [UI-RULE-DESKTOP.md](file:///d:/SandBox/Antigravity/stockCard/docs/UI-RULE-DESKTOP.md) untuk membangun antarmuka **PWA Mobile Web App** di dalam `api/`. Seluruh aturan di sini bersifat mengikat guna menjamin tampilan **sederhana, konsisten, ramah pengguna Indonesia (*Human Indonesia*), cepat di HP kelas menengah ke bawah, dan bebas *AI-slop***.

---

## 📌 1. Prinsip Utama Desain

1. **Zero AI-Slop & Anti-Polusi Visual:**
   - **Dilarang keras** menggunakan gradien warna, efek kaca (*glassmorphism* / `backdrop-filter: blur`), bayangan tebal (*heavy drop-shadow*), border neon, sudut terlalu bulat berlebihan (`> 12px` pada kartu/input), atau ikon dekoratif yang tidak memiliki fungsi klik.
   - **Dilarang** menggunakan animasi dekoratif (*bounce*, *slide-in* lambat, *floating cards*, *skeleton shimmer* berlebihan). Transisi halaman/modal cukup instan atau maksimal `100ms` *opacity* bila diperlukan.
2. **Bahasa "Human Indonesia" & Konsistensi Istilah Desktop:**
   - Seluruh label wajib memakai istilah lapangan yang identik dengan Aplikasi Desktop:
     - `Produk Jadi`, `Bahan Baku`, `Masuk`, `Keluar`, `Sisa`, `No. Batch`, `Distribusi`, `Catatan`, `Opsi Lanjutan`, `Arsip / Pulihkan`, `Riwayat Aktivitas`.
   - Hindari teks basa-basi ala AI (misal: *"Selamat datang kembali di pusat kendali stok cerdas Anda!"*). Gunakan kalimat lugas dan pendek (misal: *"Belum ada transaksi untuk barang ini."*).
3. **Touch-First Ergonomics (Ramah Jari):**
   - Setiap elemen interaktif (tombol, baris item yang bisa diklik, tab, input field, checkbox/toggle) wajib memiliki tinggi/area sentuh minimal **`44 px`**.
   - Jarak antar tombol aksi yang berdekatan minimal **`8 px`** agar tidak salah tekan (*mis-tap*).
4. **Mobile-First Frame (Termasuk Jika Dibuka via Link Desktop):**
   - Kontainer utama aplikasi dibatasi maksimal **`480 px`** dan diletakkan rata tengah pada layar lebar (`margin: 0 auto`) dengan garis tepi tipis `1px` di desktop agar tata letak mobile tetap utuh dan tidak pecah saat diakses lewat tombol *"Salin Link URL"*.
5. **Progressive Disclosure (Mengikuti v3):**
   - Kolom/opsi lanjutan (`Harga Satuan`, `Kategori`, `Harga Acuan`, `Catatan` item) disembunyikan di dalam blok **`▶ Opsi Lanjutan`** yang tertutup (*collapsed*) secara default.

---

## 🎨 2. Palet Warna Fungsional (Strict Color Budget)

Tidak boleh menambah warna di luar daftar token berikut tanpa alasan fungsional yang jelas. Latar utama menggunakan warna terang bersih agar mudah dibaca di gudang dengan pencahayaan minim maupun terang.

| Token CSS | Nilai Hex | Penggunaan |
| :--- | :--- | :--- |
| `--bg-page` | `#F8F9FA` | Latar belakang halaman utama |
| `--bg-surface` | `#FFFFFF` | Latar kartu, modal/sheet, header, bottom bar, input |
| `--bg-subtle` | `#F1F3F5` | Latar tab tidak aktif, header grup, badge netral |
| `--border-default` | `#D9DFE6` | Garis pemisah 1px antar baris, kartu, dan panel |
| `--border-input` | `#CBD5E1` | Garis tepi input field & tombol sekunder |
| `--text-primary` | `#111827` | Teks utama, judul, angka saldo, isi tabel/kartu |
| `--text-secondary` | `#4B5563` | Label field, keterangan pendukung |
| `--text-muted` | `#6B7280` | Teks bantuan, placeholder, timestamp |
| `--color-primary` | `#1D4ED8` | Tombol aksi utama (`Simpan`, `Sync Sekarang`), tab aktif |
| `--color-in` | `#15803D` | Aksen transaksi `Masuk`, status `Online` |
| `--bg-in-soft` | `#DCFCE7` | Latar badge status `Masuk` / `Online` |
| `--color-out` | `#B91C1C` | Aksen transaksi `Keluar`, stok minus (`< 0`), aksi `Hapus` |
| `--bg-out-soft` | `#FEE2E2` | Latar badge/peringatan `Keluar` / `Hapus` / `Error` |
| `--color-warn` | `#B45309` | Indikator `Offline`, `Belum Sync`, dan `Wajib Sync` |
| `--bg-warn-soft` | `#FEF3C7` | Latar banner `Offline` / `Wajib Sync` |

> **Aturan Kontras:** Teks di atas `--bg-surface` dan `--bg-page` wajib memenuhi kontras minimum WCAG AA (`>= 4.5:1`). Angka stok minus (`< 0`) wajib berwarna `--color-out` (`#B91C1C`) dan tebal.

---

## 🔤 3. Tipografi (System Font Stack — Offline Ready)

Menggunakan font bawaan sistem operasi agar zero-download, instan saat offline, dan tetap tajam di Android/iOS:

```css
font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
```

| Token | Ukuran | Bobot | Penggunaan |
| :--- | :--- | :--- | :--- |
| `--font-title` | `18 px` | `700` (Bold) | Judul layar / nama item pada halaman Detail Kartu Stok |
| `--font-subtitle` | `15 px` | `600` (SemiBold) | Nama item pada daftar, judul section, judul form sheet |
| `--font-body` | `14 px` | `400` (Regular) | Teks konten umum, keterangan transaksi, isi daftar |
| `--font-body-bold` | `14 px` | `600` (SemiBold) | Tombol aksi, tab aktif, nilai kuantitas & saldo |
| `--font-input` | `16 px` | `400` (Regular) | **Wajib `16 px` pada semua `<input>`, `<select>`, `<textarea>`** agar iOS Safari tidak melakukan auto-zoom |
| `--font-caption` | `12 px` | `400`–`500` | Kode barang, satuan, tanggal, status sync, label bantuan |

> **Angka Sejajar (`tabular-nums`):** Seluruh kolom/tampilan angka stok dan Rupiah wajib memakai `font-variant-numeric: tabular-nums;` agar deretan angka rata kanan tampil rapi.

---

## 📝 4. Text Fields, Select & Input Elements

Seluruh elemen input disamakan tingginya agar rapi secara vertikal dan nyaman disentuh jari:

- **Tinggi Standar Input (`<input>`, `<select>`):** **`44 px`**
- **Padding Internal:** `0 12px` (vertikal terpusat)
- **Border & Radius:** `1px solid var(--border-input)`, `border-radius: 6px`, latar `#FFFFFF`
- **Focus State:** `outline: 2px solid var(--color-primary); outline-offset: -1px;` (jelas tanpa efek glow kabur)
- **Rata Teks:**
  - Teks deskripsi, nama, no. batch, kategori: **Rata Kiri**
  - Angka kuantitas & harga (`Rp`): **Rata Kanan** (`text-align: right; inputmode="decimal"` atau `inputmode="numeric"`)
- **Date Picker:** Menggunakan `<input type="date">` native OS agar ringan tanpa library kalender tambahan.

---

## 🔘 5. Tombol Aksi (Buttons Hierarchy)

Seluruh tombol menggunakan bentuk datar (*flat*) dengan `border-radius: 6px`, tanpa shadow:

| Jenis Tombol | Tinggi | Latar & Teks | Penggunaan |
| :--- | :--- | :--- | :--- |
| **Primer (`btn-primary`)** | `44 px` (`48 px` di footer form) | Latar `--color-primary`, teks `#FFFFFF` | `Simpan`, `Simpan Semua`, `Sync Sekarang` |
| **Masuk (`btn-in`)** | `44 px` | Latar `--color-in`, teks `#FFFFFF` (atau outline `--color-in`) | `+ Masuk` |
| **Keluar (`btn-out`)** | `44 px` | Latar `--color-out`, teks `#FFFFFF` (atau outline `--color-out`) | `- Keluar` |
| **Sekunder (`btn-secondary`)** | `44 px` | Latar `#FFFFFF`, border `1px solid var(--border-input)`, teks `--text-primary` | `Batal`, `Ubah`, `Filter`, `Tutup` |
| **Bahaya (`btn-danger`)** | `44 px` | Latar `#FFFFFF`, border `1px solid var(--color-out)`, teks `--color-out` | `Hapus Item`, `Putuskan Sesi` |
| **Tombol Baris (`btn-icon`)** | `44 x 44 px` | Transparan / border tipis | Hapus baris di `Input Massal` (`✕`), filter (`▽`) |

---

## 📱 6. Arsitektur Layar, Navigasi & Pengganti Tabel Lebar

### A. Kerangka Layar Utama (Anti-Terpotong)
```text
┌────────────────────────────────────┐
│ Sticky Top Bar + Status Koneksi    │  (Status: Online / Offline / Belum Sync)
│ [ Banner Wajib Sync jika Online ]  │  (Muncul hanya jika ada dirty data)
├────────────────────────────────────┤
│                                    │
│ Area Konten Utama (Scrollable)     │  (Padding horizontal: 12px–16px)
│                                    │
├────────────────────────────────────┤
│ Bottom Navigation Bar (56 px)      │  [ Stok ] [ Massal ] [ Ringkasan ] [ Lainnya ]
└────────────────────────────────────┘
```
- **Bottom Navigation Bar:** Tetap `4` item dengan tinggi `56 px` (`padding-bottom: env(safe-area-inset-bottom)` untuk HP modern ber-notch/gesture bar). Tab aktif ditandai warna `--color-primary` + teks tebal + garis atas tipis `2px` (tanpa pill melayang atau animasi membesar).

### B. Pola Daftar Item & Kartu Stok (Tanpa Scroll Horizontal)
Alih-alih memaksakan tabel 6–10 kolom seperti Desktop (`Treeview`), layar mobile menyajikan setiap baris sebagai **Compact Flat Row** dengan garis pemisah `1px solid var(--border-default)`:

1. **Baris Daftar Barang (Tab `Stok`):**
   - Baris atas: **Nama Barang** (`15px` SemiBold, kiri) + **Sisa Stok & Satuan** (`15px` Bold rata kanan, merah jika `< 0`).
   - Baris bawah: `Kode` · `Kategori` (jika ada) di kiri (`12px` muted).
2. **Baris Mutasi Kartu Stok (Layar `Detail Kartu Stok`):**
   - Baris atas: **Tanggal** (`12px` muted) + **Badge `Masuk` / `Keluar` + Qty** (kiri/kanan) + **Sisa: X** (rata kanan; disembunyikan otomatis jika filter hanya `Masuk` atau hanya `Keluar`).
   - Baris tengah: **Keterangan** (`14px`) + info opsional `Batch` / `Distribusi` (`12px` muted).
   - Baris opsional (hanya jika toggle harga `ON`): `Harga Satuan: Rp ...` · `Total: Rp ...`.
3. **Form `Input Massal`:**
   - Setiap item yang ditambahkan tampil sebagai **1 blok kartu vertikal** berisi pilihan Barang (searchable select), Jumlah, Batch/Distribusi (ringkas), tombol hapus baris `✕`, dan toggle `▶ Opsi Lanjutan` harga jika diperlukan.
   - Footer **`Simpan Semua`** menempel (*sticky*) di dasar layar (`position: sticky; bottom: 0`).

---

## 🔌 7. Indikator Status Offline, Sync & Stealth 404

1. **Chip Status di Top Bar (Selalu Terlihat):**
   - `Online & Sinkron`: titik hijau + teks `Online` (`12px`).
   - `Online + Ada Perubahan Tertunda`: latar `--bg-warn-soft`, teks `--color-warn` (`Belum sync: N`).
   - `Offline`: latar `--bg-warn-soft`, teks `--color-warn` (`Offline • Belum sync: N`).
2. **Banner / Gate `Wajib Sync` (Saat Koneksi Kembali Online):**
   - Tampil tepat di bawah Top Bar dengan latar `--bg-warn-soft`, border bawah `1px solid var(--color-warn)`, teks lugas:
     > *"Koneksi internet tersedia dan ada N perubahan lokal belum dikirim. Tekan Sync Sekarang untuk melanjutkan."*
   - Tombol **`Sync Sekarang`** (`btn-primary`) diletakkan langsung di banner tersebut. Selama belum disinkronkan, tombol `+ Masuk`, `- Keluar`, `+ Tambah Item`, dan `Simpan` dinonaktifkan (`disabled`).
3. **Umpan Balik (*Toast*):**
   - Pesan konfirmasi singkat (`"Transaksi disimpan"`, `"Sinkronisasi selesai"`, `"Tersalin!"`) muncul sebagai bar datar di atas Bottom Nav selama `2 detik` lalu hilang tanpa menghalangi tombol utama.
4. **Halaman Stealth `404 Not Found`:**
   - Polos penuh, latar putih `#FFFFFF`, teks gelap standar browser (`404 | Not Found`), **tanpa** CSS aplikasi Kartu Stok, **tanpa** manifest PWA, dan **tanpa** menyebut nama aplikasi.

---

## ✅ 8. Checklist Audit Sebelum Merge UI Mobile

- [ ] Tidak ada gradien, `backdrop-filter`, animasi dekoratif, atau shadow tebal.
- [ ] Seluruh warna berasal dari token Section 2 (tidak ada warna acak).
- [ ] Seluruh teks & label memakai bahasa Indonesia lugas yang sama persis dengan Desktop.
- [ ] Semua input form memakai `font-size: 16px` dan tinggi `44px`.
- [ ] Semua tombol/baris klik memiliki tinggi minimal `44px`.
- [ ] Opsi Lanjutan harga/kategori tertutup secara default (*collapsed*).
- [ ] Kontainer utama dibatasi `max-width: 480px` agar tetap rapi bila dibuka lewat link desktop.
- [ ] Halaman root `/` tanpa sesi mengembalikan `404` polos tanpa referensi aset Kartu Stok.
