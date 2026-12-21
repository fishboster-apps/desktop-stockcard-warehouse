# DESIGN-DESKTOP: Pedoman Desain & Standarisasi Antarmuka Desktop
**Aplikasi Desktop Kartu Stok Windows (`desktop/`)**

Dokumen ini memuat aturan baku dan spesifikasi desain antarmuka (*UI/UX*) untuk Aplikasi Kartu Stok Desktop berbasis `tkinter.ttk`. Pedoman ini menggantikan `UI-RULE-DESKTOP.md` dan menjamin seluruh komponen tampil harmonis, proporsional, ramah keyboard (*keyboard-first ergonomics*), serta ringan pada komputer spesifikasi minimum.

---

## 1. Prinsip Utama Desain

1. **Konsistensi Global (*Unified Design Tokens*):**
   - Seluruh aturan gaya dipusatkan pada `desktop/src/ui/helpers.py` melalui `apply_custom_styles()`.
   - Tidak ada *hardcoded style* acak pada komponen standar.
2. **Ketinggian Vertikal Seragam (*No More "Penyet"*):**
   - Seluruh elemen input interaktif dalam satu baris (Entry, Combobox, Date picker, dan tombol baris) memiliki **tinggi seragam 31 px**.
3. **Ergonomi Cepat (*Keyboard-First Data Entry*):**
   - Navigasi `Tab` mengalir logis dari kiri ke kanan.
   - Tombol hapus baris memakai `takefocus=False` agar kursor langsung melompat ke baris data berikutnya.
   - `Enter` pada kolom kuantitas otomatis berpindah atau menambah baris baru.
   - Shortcut universal: `Ctrl+S` untuk Simpan, `Esc` untuk Batal/Tutup form.
4. **Layout Anti-Terpotong (*Anti-Cutoff Pattern*):**
   - Footer tombol aksi (`Simpan` dan `Batal`) wajib di-pack `side="bottom"` **sebelum** container tabel agar tidak terdorong keluar layar pada DPI scaling tinggi (125%–150%).
5. **Zero-Bloat Native Performance:**
   - Menggunakan native `tkinter.ttk` (Windows GDI/User32) tanpa Electron/Webview.

---

## 2. Tipografi (Typography Hierarchy)

Font sistem: **Segoe UI** (Windows native).

| Token | Family | Ukuran | Bobot | Penggunaan |
| :--- | :--- | :--- | :--- | :--- |
| `FONT_TITLE` | Segoe UI | 16 pt | Bold | Judul utama jendela / dialog form |
| `FONT_SUBTITLE` | Segoe UI | 13 pt | Bold | Subjudul header, kartu informasi aktif, nama produk terpilih |
| `FONT_BODY` | Segoe UI | 10 pt | Regular | Isi tabel, input text field, combobox, tombol sekunder |
| `FONT_BODY_BOLD` | Segoe UI | 10 pt | Bold | Header kolom tabel, label wajib (*), tombol primer |
| `FONT_MUTED` | Segoe UI | 9 pt | Regular | Teks bantuan, status bar, placeholder (`#777777`) |

---

## 3. Text Fields & Input Elements

- **Text Entry (`TEntry` / `Modern.TEntry`):** Tinggi **31 px**, padding `(8, 5)`, font `FONT_BODY`. Teks rata kiri; angka/qty rata kanan (`justify="right"`).
- **Combobox (`TCombobox` / `Modern.TCombobox`):** Tinggi **31 px**, padding `(8, 6)`, font `FONT_BODY`.
  - `SearchableCombobox`: opsi menampilkan **Nama Barang** dan mendukung *type-to-filter* case-insensitive instan.
- **Date Picker (`DateEntryWidget`):** Entry tanggal (lebar 12 char) + tombol kalender `[ 📅 ]`, sejajar **31 px**.

---

## 4. Tombol Aksi (Buttons Hierarchy)

1. **Primer / Aksen (`AccentIn.TButton` & `AccentOut.TButton`):** Simpan, konfirmasi utama, `+ Masuk`, `- Keluar`. Font `FONT_BODY_BOLD`, padding `(12, 5)` (~34 px).
2. **Sekunder (`Action.TButton`):** Navigasi umum, Batal, Tutup, Tambah Baris, Ekspor, Backup. Font `FONT_BODY`, padding `(10, 5)` (~34 px).
3. **Baris Tabel (`RowAction.TButton` / `✕`):** Hapus baris di input massal. Padding `(4, 3)` (**31 px** sejajar input), `takefocus=False`.

---

## 5. Tabel & Grid Data

### A. Tabel Utama (`ttk.Treeview`)
- Tinggi baris: `26–28 px`, header `FONT_BODY_BOLD` padding `4 px`.
- Seleksi baris: background `#CCE8FF`, teks `#000000` (kontras tinggi).

### B. Tabel Baris Dinamis Form Input Massal (Canvas Grid)
- Menggunakan Tkinter Grid terkoordinasi: `No` (40 px), `Nama Barang` (`weight=1`), `No. Batch` (120 px), `Distribusi` / `Exp` (140 px), `Jumlah` (90 px, rata kanan), `Aksi` (35 px).
- Kompensasi scrollbar: padding kanan header `22 px` agar garis kolom header dan baris sejajar presisi.

---

## 6. Arsitektur Jendela & Dialog Utama

- **`MainWindow`:** Default `1100 × 700 px`, `minsize(980, 600)`.
- **`BulkTransactionDialog`:** Default `920 × 640 px`, `minsize(860, 560)`.
- **`ItemDialog`:** Default `460 × 340 px` (centered modal).
- **`ServerDialog` & `WebPairingDialog` (`desktop/src/ui/server_dialog.py`):**
  - Profil koneksi *Mumble-style*, tombol **Arsip / Pulihkan**, **Riwayat Aktivitas**, dan **`Buka Web` (QR Pairing)**.
  - `WebPairingDialog`: menampilkan QR Code `200×200` (sekali pakai, TTL 5 menit), countdown, salin link URL, serta daftar & revoke sesi web aktif.
- **Pola Layout Anti-Terpotong:**
  ```python
  header_frame.pack(side="top", fill="x")
  footer_frame.pack(side="bottom", fill="x")  # Wajib sebelum area tabel
  table_container.pack(side="top", fill="both", expand=True)
  ```

---

## 7. Aksesibilitas & Keyboard Navigation Checklist

- [x] `Esc` menutup dialog modal aktif tanpa menyimpan.
- [x] `Ctrl+S` menyimpan form transaksi massal dari input mana pun.
- [x] `Enter` pada kolom Qty berpindah ke baris berikutnya / menambah baris baru.
- [x] Pencarian barang mendukung ketik langsung untuk memfilter.
- [x] Kontras teks minimum 4.5:1 (WCAG AA).
