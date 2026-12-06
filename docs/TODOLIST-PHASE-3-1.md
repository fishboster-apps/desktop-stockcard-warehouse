# TODOLIST Phase 3.1: Migrasi Skema SQLite Lokal (v1/v2 → v3) & Auto-Backup

Target fase ini adalah menyiapkan kolom harga acuan dan *snapshot* harga transaksi pada database SQLite lokal secara aman, *idempotent*, dan kompatibel penuh untuk pengguna database **v1** maupun **v2**.

## 1. Pembaruan Skema SQLite Lokal (`desktop/src/db/schema.sql`)
- [x] Tambahkan kolom `latest_price REAL NOT NULL DEFAULT 0` pada tabel `items`.
- [x] Tambahkan kolom `unit_price REAL NOT NULL DEFAULT 0` dan `total_price REAL NOT NULL DEFAULT 0` pada tabel `transactions`.

## 2. Auto-Backup & Rantai Migrasi Kompatibel v1/v2 (`desktop/src/db/connection.py`)
- [x] Perbarui `_backup_db_before_migration()` agar membuat salinan cadangan satu kali (misal `.db.v2.bak` atau `.db.v1.bak` jika belum ada) sebelum menambahkan kolom v3 pada file `.db` disk yang sudah ada.
- [x] Buat helper `_ensure_price_columns(conn)` yang bersifat *idempotent* (mengecek `PRAGMA table_info` sebelum `ALTER TABLE`) untuk menambahkan:
  - `items.latest_price REAL NOT NULL DEFAULT 0`
  - `transactions.unit_price REAL NOT NULL DEFAULT 0`
  - `transactions.total_price REAL NOT NULL DEFAULT 0`
- [x] Pastikan urutan eksekusi di `_migrate_db(conn)` berjalan berantai (`v1 -> v2 -> v3`) sehingga database v1 lama langsung memiliki kolom sync v2 sekaligus kolom harga v3 tanpa error.

## 3. Penyesuaian Repository Dasar (`item_repo.py` & `trans_repo.py`)
- [x] Perbarui query `SELECT`, `INSERT`, dan `UPDATE` di `item_repo.py` untuk menyertakan `latest_price` (default `0`).
- [x] Perbarui query `SELECT`, `INSERT`, dan `UPDATE` di `trans_repo.py` untuk menyertakan `unit_price` dan `total_price` (default `0`).

## 4. Unit Test Fase 3.1
- [x] Uji pembuatan database baru dari `schema.sql` memiliki kolom `latest_price`, `unit_price`, dan `total_price` dengan nilai default `0`.
- [x] Uji migrasi otomatis dari simulasi database **v1** (tanpa kolom sync & tanpa kolom harga) ke **v3** berjalan mulus tanpa kehilangan data lama.
- [x] Uji migrasi otomatis dari simulasi database **v2** (sudah ada kolom sync, belum ada kolom harga) ke **v3** serta verifikasi *auto-backup* `.bak` terbuat sebelum migrasi.
- [x] Uji CRUD dasar di `item_repo.py` dan `trans_repo.py` tetap kompatibel saat field harga tidak diisi (otomatis `0`).
