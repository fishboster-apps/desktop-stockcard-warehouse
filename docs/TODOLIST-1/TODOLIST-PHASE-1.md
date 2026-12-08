# TODOLIST Phase 1: Project Foundation, Database & Core Business Logic

Dokumen ini memuat daftar tugas dan kriteria selesai untuk **Phase 1** pengembangan Aplikasi Kartu Stok (Desktop Windows), yang mencakup Tahap 1 (Setup & Foundation) dan Tahap 2 (Database & Business Logic) sesuai acuan [PRD.md](file:///d:/SandBox/Antigravity/stockCard/docs/PRD.md).

---

## 📌 Prinsip & Konvensi
- **Technical Codebase (Human English):** Nama class, method, variabel, file, skema database (`items`, `transactions`), dan unit test ditulis menggunakan bahasa Inggris standar yang jelas dan konsisten.
- **Visual Text (Human Indonesian):** Semua teks yang terlihat oleh pengguna (label UI, tombol, pesan validasi/warning, dialog konfirmasi, header kartu stok Excel) menggunakan bahasa Indonesia alami.
- **Struktur Modular:** Kode inti aplikasi berada di bawah modul `src/`, dengan `main.py` di root proyek untuk mempermudah eksekusi saat development maupun build PyInstaller.

---

## 🎯 Target Phase 1
Membangun fondasi arsitektur modular, skema database SQLite, repositori CRUD data master dan transaksi, serta mesin kalkulasi saldo berjalan (*running balance*) dan saldo awal bulanan yang terverifikasi lulus pengujian otomatis (**100% pytest pass**) sebelum masuk ke antarmuka (UI Tkinter).

---

## 📋 Daftar Tugas

### 1. Inisialisasi & Struktur Proyek
- [x] Buat virtual environment Python (`.venv`)
- [x] Buat file `requirements.txt` (dependensi inti: `openpyxl`, `pytest`)
- [x] Setup struktur direktori modular:
  ```text
  stockCard/
  ├── docs/
  │   ├── PRD.md
  │   └── TODOLIST-PHASE-1.md
  ├── main.py                 # Root application entrypoint (dev & build target)
  ├── requirements.txt
  ├── src/
  │   ├── __init__.py
  │   ├── config.py           # App configuration & DB path (%APPDATA% / fallback)
  │   ├── db/
  │   │   ├── __init__.py
  │   │   ├── connection.py   # SQLite connection manager (WAL mode, FK enabled)
  │   │   ├── schema.sql      # DDL tables (items, transactions) & indexes
  │   │   ├── item_repo.py    # CRUD repository for items
  │   │   └── trans_repo.py   # CRUD repository for transactions
  │   ├── services/
  │   │   ├── __init__.py
  │   │   ├── item_service.py     # Item business logic & validation
  │   │   ├── trans_service.py    # Transaction logic & running balance engine
  │   │   └── report_service.py   # Monthly card & aggregation logic
  │   ├── ui/                 # (Tkinter UI - Phase 2)
  │   └── export/             # (Excel export - Phase 3)
  └── tests/
      ├── __init__.py
      ├── conftest.py         # In-memory DB fixture for pytest
      ├── test_items.py       # Unit tests for item operations
      ├── test_transactions.py# Unit tests for transaction operations
      └── test_calculations.py # Unit tests for running balance & monthly balances
  ```
- [x] Konfigurasi path database di `src/config.py` yang otomatis memastikan folder `%APPDATA%\KartuStok` dibuat jika belum ada.

---

### 2. Database & Repository Layer (`src/db/`)
- [x] **Koneksi SQLite (`connection.py`):**
  - Mengaktifkan `PRAGMA foreign_keys = ON;`
  - Mengaktifkan `PRAGMA journal_mode = WAL;` untuk performa andal
  - Dukungan koneksi fleksibel (file database disk atau in-memory `:memory:` untuk unit tests).
- [x] **Skema Database (`schema.sql`):**
  - Tabel `items`:
    - `id` (INTEGER PK AUTOINCREMENT)
    - `type` (TEXT: `'FINISHED_GOODS'` | `'RAW_MATERIAL'`)
    - `code` (TEXT, unique per type, nullable)
    - `name` (TEXT, NOT NULL)
    - `unit` (TEXT, nullable)
  - Tabel `transactions`:
    - `id` (INTEGER PK AUTOINCREMENT)
    - `item_id` (INTEGER FK references `items.id` ON DELETE CASCADE)
    - `date` (TEXT ISO `YYYY-MM-DD`)
    - `description` (TEXT)
    - `distribution` (TEXT, nullable)
    - `batch_no` (TEXT, nullable)
    - `in_qty` (REAL DEFAULT 0)
    - `out_qty` (REAL DEFAULT 0)
  - Indeks performa pada `transactions(item_id, date, id)`.
- [x] **Item Repository (`item_repo.py`):**
  - `create_item(type, code, name, unit) -> int`
  - `update_item(item_id, code, name, unit) -> bool`
  - `delete_item(item_id) -> bool`
  - `get_item_by_id(item_id) -> dict | None`
  - `get_items_by_type(type, search_query="") -> list[dict]`
  - `count_transactions(item_id) -> int` *(untuk konfirmasi safety sebelum hapus)*
- [x] **Transaction Repository (`trans_repo.py`):**
  - `create_transaction(item_id, date, description, distribution, batch_no, in_qty, out_qty) -> int`
  - `update_transaction(trans_id, date, description, distribution, batch_no, in_qty, out_qty) -> bool`
  - `delete_transaction(trans_id) -> bool`
  - `get_transaction_by_id(trans_id) -> dict | None`
  - `get_recent_transactions(item_id, limit=50) -> list[dict]`
  - `get_all_transactions_ordered(item_id) -> list[dict]`
    - Urutan: `date ASC`, transaksi masuk (`in_qty > 0`) diutamakan sebelum keluar, lalu `id ASC`.

---

### 3. Logika Bisnis & Service Layer (`src/services/`)
- [x] **Item Service (`item_service.py`):**
  - Validasi data item (nama wajib diisi, tipe harus valid).
  - Mengambil daftar item beserta saldo akhir saat ini (`current_balance`).
  - Fungsi pra-hapus item untuk mengecek jumlah transaksi terkait guna dialog konfirmasi pengguna.
- [x] **Transaction Service (`trans_service.py`):**
  - Validasi input transaksi:
    - Format tanggal ISO (`YYYY-MM-DD`).
    - Nilai mutasi harus > 0 (tidak boleh negatif atau 0).
    - Hanya salah satu dari `in_qty` atau `out_qty` yang boleh bernilai > 0.
  - **Kalkulasi Saldo Berjalan (Running Balance):**
    - Perhitungan sisa kumulatif per baris transaksi secara dinamis.
  - **Pengecekan Saldo Minus:**
    - Fungsi simulasi `check_potential_negative(item_id, date, out_qty)` untuk memberi sinyal peringatan ke antarmuka jika pengeluaran melebihi sisa.
- [x] **Report Service (`report_service.py`):**
  - `get_monthly_stock_card(item_id, month, year) -> dict`:
    - Menghitung **Saldo Awal Bulan** (total `in_qty - out_qty` seluruh transaksi sebelum tanggal 1 bulan terpilih).
    - Mengambil seluruh baris transaksi pada bulan terpilih dengan saldo berjalan berlanjut dari saldo awal.
    - Menghitung **Total Masuk** dan **Total Keluar** spesifik hanya untuk bulan tersebut.

---

### 4. Unit Testing Otomatis (`tests/`)
- [x] **Master Item (`test_items.py`):**
  - Tambah, edit, dan hapus item.
  - Validasi field wajib (nama kosong, invalid type).
  - Cascade delete: memastikan saat item dihapus, seluruh transaksinya ikut terhapus.
  - Verifikasi hitung transaksi sebelum penghapusan.
- [x] **Transaksi (`test_transactions.py`):**
  - Pencatatan transaksi Masuk dan Keluar.
  - Validasi angka $\le 0$ atau input invalid.
  - Update dan hapus transaksi.
- [x] **Kalkulasi & Saldo (`test_calculations.py`):**
  - Perhitungan saldo berjalan multi-transaksi.
  - Transaksi pada tanggal yang sama (memastikan `in_qty` diproses sebelum `out_qty`).
  - Transaksi tanggal lampau (*backdated entries*): memastikan saldo berjalan setelahnya terhitung ulang dengan tepat.
  - Saldo awal bulan dan pergantian tahun (misal: Desember ke Januari).
  - Deteksi potensi stok minus.

---

## 🏁 Kriteria Selesai (Definition of Done - DoD Phase 1)
1. [x] Direktori dan file konfigurasi terbentuk sesuai arsitektur `src/` dengan `main.py` di root.
2. [x] Inisialisasi skema database SQLite berjalan otomatis dan *idempotent* (aman dijalankan berulang).
3. [x] Modul `src/db/` dan `src/services/` sepenuhnya terisolasi dan tidak bergantung pada komponen UI.
4. [x] Seluruh unit test pada `tests/` berjalan dan **lulus 100% (green)** via perintah `pytest`.
5. [x] Kode siap dilanjutkan ke Phase 2 (Pembangunan Antarmuka Tkinter).
