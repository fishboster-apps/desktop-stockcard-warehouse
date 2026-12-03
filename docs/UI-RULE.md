# UI-RULE: Pedoman Desain & Standarisasi Antarmuka (Design System)
**Aplikasi Desktop Kartu Stok Windows**

Dokumen ini memuat aturan baku dan spesifikasi desain antarmuka pengguna (*User Interface / User Experience*) untuk Aplikasi Kartu Stok Desktop. Pedoman ini menjamin seluruh komponen visual (Text Field, Tabel, Button, Layout, dan Tipografi) tampil harmonis, proporsional, bebas elemen "penyet", ramah keyboard (*keyboard-first ergonomics*), serta tetap sangat ringan untuk laptop/komputer dengan spesifikasi minimum.

---

## 📌 1. Prinsip Utama Desain

1. **Konsistensi Global (*Unified Design Tokens*):**
   - Seluruh aturan gaya dipusatkan pada `src/ui/helpers.py` melalui `apply_custom_styles()`.
   - Tidak ada hardcoded style acak pada komponen individual jika komponen tersebut merupakan bagian dari pola standar.
2. **Ketinggian Vertikal Seragam (*No More "Penyet"*):**
   - Seluruh elemen input interaktif dalam satu baris (Entry teks, Dropdown combobox, Date picker, dan Tombol baris) memiliki **ketinggian vertikal yang sama persis (31 px)**.
3. **Ergonomi Cepat (*Keyboard-First Data Entry*):**
   - Navigasi `Tab` mengalir logis dari kiri ke kanan.
   - Tombol hapus baris dinonaktifkan dari siklus tab (`takefocus=False`) agar kursor langsung melompat ke baris data berikutnya.
   - Tombol `Enter` pada kuantitas otomatis beralih atau menambah baris baru.
   - Shortcut universal: `Ctrl+S` untuk Simpan, `Esc` untuk Batal/Tutup form.
4. **Layout Anti-Terpotong (*Anti-Cutoff Layout Pattern*):**
   - Footer tombol aksi (`Simpan` dan `Batal`) wajib menempel di dasar jendela (`side="bottom"`) sebelum container tabel di-pack, menjamin tombol tidak pernah terdorong keluar layar pada monitor laptop dengan DPI scaling tinggi (125%–150%).
5. **Zero-Bloat Native Performance:**
   - Dilarang menambahkan library UI eksternal berat (Electron/Webview). Seluruh widget menggunakan native `tkinter.ttk` yang di-render langsung oleh Windows GDI/User32.

---

## 🔤 2. Tipografi (Typography Hierarchy)

Font sistem yang digunakan secara konsisten adalah **Segoe UI** (font resmi sistem operasi Windows).

| Token | Family | Ukuran | Bobot | Penggunaan |
| :--- | :--- | :--- | :--- | :--- |
| `FONT_TITLE` | Segoe UI | 16 pt | Bold | Judul utama jendela / judul dialog form |
| `FONT_SUBTITLE` | Segoe UI | 13 pt | Bold | Subjudul header, kartu informasi aktif, nama produk terpilih |
| `FONT_BODY` | Segoe UI | 10 pt | Regular | Isi tabel, input text field, dropdown combobox, tombol sekunder |
| `FONT_BODY_BOLD` | Segoe UI | 10 pt | Bold | Header kolom tabel, label field bertanda bintang (*), tombol primer |
| `FONT_MUTED` | Segoe UI | 9 pt | Regular | Teks bantuan (*tips*), status bar, placeholder abu-abu (`#777777`) |

---

## 📝 3. Text Fields & Input Elements

Seluruh field input diseragamkan ketebalannya agar nyaman dibaca dan mudah diklik (*click-friendly*).

```
┌────────────────────────────────────────────────────────┐
│  Field Input Standard (Tinggi: 31 px, Font: 10 pt)     │
└────────────────────────────────────────────────────────┘
```

### Spesifikasi Teknis:
1. **Text Entry (`TEntry` / `Modern.TEntry`):**
   - **Tinggi Komponen:** **31 px**
   - **Internal Padding:** `(8, 5)` (horizontal: 8px, vertikal: 5px)
   - **Font:** `FONT_BODY` (Segoe UI 10 pt)
   - **Rata Teks:**
     - Teks deskripsi, batch, nama: **Rata Kiri** (`anchor="w"`)
     - Angka / Kuantitas barang: **Rata Kanan** (`justify="right"`)
2. **Combobox (`TCombobox` / `Modern.TCombobox`):**
   - **Tinggi Komponen:** **31 px**
   - **Internal Padding:** `(8, 6)` (horizontal: 8px, vertikal: 6px)
   - **Font:** `FONT_BODY` (Segoe UI 10 pt)
   - **Pencarian Real-Time (`SearchableCombobox`):**
     - Opsi dropdown murni hanya memuat **Nama Barang** (tanpa kode sheet `[KODE]`).
     - Mendukung *type-to-filter* instan (case-insensitive substring match).
3. **Date Picker Widget (`DateEntryWidget`):**
   - Entry tanggal (lebar 12 char) + tombol kalender `[ 📅 ]`.
   - Menggunakan padding yang sama sehingga sejajar setinggi **31 px**.

---

## 🔘 4. Tombol Aksi (Buttons Hierarchy)

Tombol dikelompokkan ke dalam 3 tingkatan hierarki visual:

```
┌─────────────────────────────────┐   ┌──────────────────────────┐   ┌─────────┐
│  💾 Simpan Semua (Ctrl+S)       │   │  Batal (Esc)             │   │   ✕     │
│  Primary Button (Tinggi: 34 px) │   │  Secondary (Tinggi: 34)  │   │ (31 px) │
└─────────────────────────────────┘   └──────────────────────────┘   └─────────┘
```

1. **Tombol Primer / Aksen (`AccentIn.TButton` & `AccentOut.TButton`):**
   - Penggunaan: Tombol aksi simpan, konfirmasi utama, barang masuk (`+ Masuk`), barang keluar (`- Keluar`).
   - Font: `FONT_BODY_BOLD` (10 pt bold).
   - Padding: `(12, 5)` &rarr; **Tinggi ~34 px**.
2. **Tombol Sekunder (`Action.TButton`):**
   - Penggunaan: Tombol navigasi umum, Batal, Tutup, Tambah Baris, Ekspor, Backup.
   - Font: `FONT_BODY` (10 pt regular).
   - Padding: `(10, 5)` &rarr; **Tinggi ~34 px**.
3. **Tombol Baris Tabel (`RowAction.TButton` / Tombol Hapus `✕`):**
   - Penggunaan: Tombol hapus per baris di dalam tabel input massal.
   - Font: `FONT_BODY` (10 pt).
   - Padding: `(4, 3)` &rarr; **Tinggi tepat 31 px** (sejajar horizontal dengan input field).
   - Aksesibilitas: Diberi properti `takefocus=False` agar tidak menyela alur navigasi tombol `Tab`.

---

## 📊 5. Tabel & Grid Data (Tables & Grids)

### A. Tabel Utama (`ttk.Treeview`)
- **Tinggi Baris Data (*Row Height*):** `26 px` s/d `28 px`.
- **Header Kolom:** Font `FONT_BODY_BOLD` (10 pt bold), padding 4 px.
- **Warna Seleksi Baris (*Selection Color*):**
  - Background: Soft blue Windows Modern (`#CCE8FF`).
  - Teks: Tetap Hitam Pekat (`#000000`) untuk kontras tinggi dan tidak silau.

### B. Tabel Baris Dinamis Form Input Massal (Canvas Grid)
- Menggunakan **Tkinter Grid terkoordinasi** (bukan pack acak):
  - `No`: 40 px (center)
  - `Nama Barang`: `weight=1`, `sticky="ew"` (menyerap seluruh sisa ruang kosong)
  - `No. Batch`: 120 px (`sticky="ew"`)
  - `Distribusi` / `Exp`: 140 px (`sticky="ew"`)
  - `Jumlah`: 90 px (`sticky="ew"`, rata kanan)
  - `Aksi`: 35 px (tombol `✕`)
- Kompensasi Scrollbar: Padding kanan header diberi 22 px agar batas kolom header dan baris data di bawahnya **sejajar 100% pixel-for-pixel**.

---

## 📐 6. Arsitektur Jendela & Layout (Window Geometry)

1. **Jendela Utama (`MainWindow`):**
   - Ukuran default: `1100 x 700 px`.
   - Batas minimum: `minsize(980, 600)`.
2. **Dialog Input Massal (`BulkTransactionDialog`):**
   - Ukuran default: `920 x 640 px`.
   - Batas minimum: `minsize(860, 560)`.
3. **Dialog Tambah / Ubah Item (`ItemDialog`):**
   - Ukuran default: `460 x 340 px` (centered modal).
4. **Pola Layout Anti-Terpotong (Wajib):**
   ```python
   # 1. Header atas
   header_frame.pack(side="top", fill="x")
   
   # 2. Footer bawah (WAJIB di-pack SEBELUM container tabel)
   footer_frame.pack(side="bottom", fill="x")
   
   # 3. Area konten tabel tengah (mengembang mengisi sisa ruang)
   table_container.pack(side="top", fill="both", expand=True)
   ```

---

## ♿ 7. Aksesibilitas & Keyboard Navigation Checklist

- [x] **Escape (`<Escape>`):** Menutup form/dialog modal yang sedang aktif tanpa menyimpan.
- [x] **Control + S (`<Control-s>`):** Menyimpan form transaksi massal secara instan dari input mana pun.
- [x] **Enter pada Kolom Qty:**
  - Baris tengah &rarr; kursor berpindah ke pilihan Nama Barang di baris berikutnya.
  - Baris terakhir &rarr; otomatis menambah baris baru dan meletakkan kursor di field Nama Barang baru tersebut.
- [x] **Pencarian Nama Barang:** Mengetik huruf langsung memfilter opsi tanpa perlu klik mouse.
- [x] **Kontras Warna:** Menggunakan rasio kontras teks minimum 4.5:1 (hitam `#000000` di atas abu-abu muda/putih) sesuai pedoman WCAG AA.
