# TODOLIST Phase 6.2: Desktop `bulk_group_uuid`, Riwayat Massal & Backfill `username` (`desktop/`)

Target fase ini adalah mengimplementasikan pelacakan input massal (**`bulk_group_uuid`**), tampilan read-only penginput (**`created_by_username`**), serta **backfill satu kali** saat pertama kali online pada aplikasi **Desktop (`v4.2.0`)**.

## 1. Migrasi SQLite Lokal (`desktop/src/db/`)
- [x] Perbarui `desktop/src/db/schema.sql`:
  - Tambah kolom `bulk_group_uuid TEXT` dan `created_by_username TEXT` pada tabel `transactions`.
  - Tambah index `CREATE INDEX IF NOT EXISTS idx_transactions_bulk_group ON transactions (bulk_group_uuid);`.
  - Tambah kolom penanda `username_backfilled INTEGER NOT NULL DEFAULT 0` pada tabel `server_profiles` *(untuk memastikan backfill satu kali tidak berulang setiap sync)*.
- [x] Perbarui `desktop/src/db/connection.py`:
  - Di `_backup_db_before_migration()`: tambahkan backup satu kali `.db.v4_1.bak` (bila tabel `transactions` sudah ada tetapi belum punya kolom `bulk_group_uuid`).
  - Di `_migrate_db()`: tambahkan helper idempotent `_ensure_v6_columns(conn)` untuk menambahkan `bulk_group_uuid`, `created_by_username`, index `idx_transactions_bulk_group`, serta `server_profiles.username_backfilled`.

## 2. Repository & Service Transaksi (`desktop/src/db/trans_repo.py` & `desktop/src/services/trans_service.py`)
- [x] Perbarui `create_transactions_bulk(...)` di `trans_repo.py`:
  - Terima parameter opsional `bulk_group_uuid: Optional[str] = None` dan `created_by_username: Optional[str] = None`.
  - Saat dipanggil dari fitur **Massal** (via `trans_service.py`), bangkitkan **1 `str(uuid.uuid4())`** yang sama untuk seluruh baris dalam 1 kali simpan.
  - Transaksi satuan (`create_transaction`) tetap menyimpan `bulk_group_uuid = None`.
- [x] Tambahkan helper query & mutasi grup massal (di `trans_repo.py` / `trans_service.py`):
  - `list_bulk_groups(conn, item_type=None, direction=None, date_from=None, date_to=None)` — ringkasan per `bulk_group_uuid` (tanggal, arah `Masuk`/`Keluar`, tipe barang, keterangan, distribusi, jumlah baris, total nilai khusus Bahan Baku, dan `created_by_username`).
  - `get_bulk_group_items(conn, bulk_group_uuid)` — seluruh baris aktif dalam grup terkait beserta nama/kode/satuan barang.
  - `soft_delete_bulk_group(conn, bulk_group_uuid)` — memanggil `delete_transactions(...)` dalam **1 transaksi atomik lokal** untuk seluruh baris aktif di grup tersebut.
- [x] Sertakan `created_by_username` pada query `get_transaction_by_id()` / daftar riwayat transaksi di `MainWindow` (bersifat *read-only*).

## 3. Sync Push/Pull & Backfill Satu Kali `username` (`desktop/src/services/sync_service.py`)
- [x] Di `_get_pending_transactions()`: ikut sertakan `t.bulk_group_uuid` pada payload `push`.
- [x] Di `_apply_pulled_batch()`:
  - Simpan `bulk_group_uuid` dari respons `pull` (pertahankan nilai lama jika key tidak ada).
  - Simpan `username` dari respons `pull` ke kolom `created_by_username` (hanya kolom *read-only*, **tidak mengubah `sync_status`** pada baris yang sudah `synced`).
- [x] **Backfill Satu Kali Saat Upgrade dari Desktop Lama:**
  - Selama **mode offline / non-server**, abaikan saja (`created_by_username` tetap `NULL`).
  - Saat `sync()` online pertama kali berjalan: cek apakah profil memiliki `username_backfilled == 0` **dan** ada baris `transactions` lokal dengan `sync_status = 'synced' AND (created_by_username IS NULL OR created_by_username = '')`.
  - Jika ya: jalankan **1 kali tarik ulang tanpa `since`** (`since=None`) khusus mengisi `created_by_username` (tanpa menimpa baris `pending` lokal), lalu set `username_backfilled = 1` pada `server_profiles` agar sync berikutnya kembali memakai `since` normal.
- [x] **Ketahanan *Initial Pull* Perangkat Baru (`since is None`):**
  - Bila `last_sync_at` masih kosong (tarik data awal ribuan baris), lakukan commit `_apply_pulled_batch(...)` **per halaman** (hemat RAM & aman karena `UPSERT` UUIDv4 *idempotent*), namun tetap **baru memajukan `last_sync_at`** setelah `has_more == False`.
  - Untuk *delta pull* (`last_sync_at` sudah ada), tetap buffer semua halaman lalu commit sekaligus seperti `v4.1.0`.

## 4. UI Desktop: `BulkTransactionDialog`, `Riwayat Massal` & Kolom Read-Only (`desktop/src/ui/`)
- [x] Perbarui `desktop/src/ui/bulk_trans_dialog.py`:
  - Pastikan 1 kali klik **`Simpan Semua`** menghasilkan 1 `bulk_group_uuid` yang dibagikan ke semua baris yang tersimpan.
  - Isi `created_by_username` dari profil aktif (jika sedang terhubung ke server); kosong/`None` bila offline.
- [x] Buat dialog **`Riwayat Massal`** (`desktop/src/ui/bulk_history_dialog.py`) sesuai `DESIGN-DESKTOP.md` (footer `side="bottom"`, `Esc` menutup):
  - Filter sederhana: `Semua / Masuk / Keluar`, `Semua / Produk Jadi / Bahan Baku`.
  - Daftar ringkasan nota (tanggal, arah, tipe, keterangan, distribusi, jumlah item, total nilai khusus Bahan Baku, penginput).
  - Drill-down daftar barang di dalam nota terpilih + tombol **`Hapus Rombongan (N)`** dengan konfirmasi singkat → panggil `_after_trans_change()` / `_trigger_auto_sync_if_enabled()`.
- [x] Tambahkan tombol akses **`Riwayat`** pada area tombol Massal di `MainWindow`.
- [x] Tampilkan penanda kecil `Massal` / info penginput (`Oleh: username`, *read-only*) pada `status_lbl` saat 1 transaksi dipilih di `MainWindow` (tanpa menambah lebar kolom utama).

## 5. Unit Test Desktop Fase 6.2 (`desktop/tests/`)
- [x] Tambah `test_db_migration_v6.py`: migrasi idempotent `bulk_group_uuid`, `created_by_username`, `username_backfilled` + backup `.db.v4_1.bak`.
- [x] Tambah/perbarui test `bulk_group_uuid` & `soft_delete_bulk_group` atomik (`test_bulk_trans.py`).
- [x] Perbarui `test_sync_service.py`: uji push/pull `bulk_group_uuid`, penyimpanan `created_by_username`, dan skenario backfill satu kali saat `username_backfilled == 0`.
- [x] Jalankan seluruh `pytest` di `desktop/.venv` — pastikan **100% lulus**. *(160 passed in 26.13s).*
