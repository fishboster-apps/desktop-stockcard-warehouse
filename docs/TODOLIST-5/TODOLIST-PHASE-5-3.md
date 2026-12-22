# TODOLIST Phase 5.3: Pengaturan, Engine Auto-Sync & Close Guard Desktop (`desktop/`)

Target fase ini adalah menambahkan opsi **`Auto-Sync saat simpan`** (`auto_sync_on_save`, default **`OFF`**) per profil server di Desktop (`.exe`), menyelaraskan ketahanan `SyncService` dengan **PRD v5**, serta menerapkan *single-flight*, indikator progres nyata, dan pengaman tutup jendela **`WM_DELETE_WINDOW`** di `MainWindow` — tanpa mengubah skema MySQL Server.

## 1. Migrasi SQLite Lokal & Repository Profil (`desktop/src/db/`)
- [x] Perbarui `desktop/src/db/schema.sql`: tambahkan kolom `auto_sync_on_save INTEGER NOT NULL DEFAULT 0` pada DDL tabel `server_profiles`.
- [x] Perbarui `desktop/src/db/connection.py`:
  - Di `_backup_db_before_migration()`: tambahkan backup satu kali `.db.v4.bak` bila tabel `server_profiles` sudah ada tetapi belum memiliki kolom `auto_sync_on_save`.
  - Di `_migrate_db()`: tambahkan helper idempotent `_ensure_v5_profile_columns(conn)` (`ALTER TABLE server_profiles ADD COLUMN auto_sync_on_save INTEGER NOT NULL DEFAULT 0`).
- [x] Perbarui `desktop/src/db/profile_repo.py`:
  - Tambahkan parameter opsional `auto_sync_on_save: bool = False` pada `create_profile(...)`.
  - Tambahkan parameter opsional `auto_sync_on_save: Optional[bool] = None` pada `update_profile(...)` (atau helper `update_profile_auto_sync(conn, profile_id, enabled: bool) -> bool` agar toggle dapat disimpan langsung tanpa wajib mengisi ulang password).

## 2. Fail-Fast Timeout, Ketahanan Pull & Log Lokal (`desktop/src/services/`)
- [x] Periksa `desktop/src/services/sync_client.py`:
  - Pastikan timeout dapat diatur per mode pemanggilan: **`10` detik** untuk auto-sync (fail-fast saat sinyal lemah) dan **`15` detik** untuk manual sync.
  - Bedakan status error `401`/`403` (auth), `422` (validasi permanen), `429`/timeout/network (*retryable*) pada `SyncClientError` agar koordinator `MainWindow` dapat bereaksi tepat tanpa *retry loop*.
- [x] Perbarui `desktop/src/services/sync_service.py`:
  - **Overlap Window `since` 2 Detik (PRD v5 Bagian 2.3 #3):** mundurkan parameter `since` sebesar 2 detik dari `last_sync_at` sebelum memanggil `pull_page(...)` (aman karena `UPSERT` berbasis UUIDv4 idempotent).
  - **Normalisasi `first_server_time` (Bagian 2.3 #6):** gunakan `server_time` dari respons `pull` **pertama** (`if server_time is None and pull_resp.get("server_time"): server_time = pull_resp.get("server_time")`), bukan respons terakhir.
  - **Urutan `Items → Transactions` & Atomic Pull (Bagian 2.3 #1 & #4):** pastikan seluruh halaman `items` push tuntas sebelum `transactions`, dan `last_sync_at` baru diperbarui setelah seluruh halaman (`has_more == False`) berhasil di-apply.
  - **Mini Log Sync Lokal (opsional/ringan):** catat maksimal 10 riwayat sync terakhir (mis. file/tabel ringan lokal atau ringkasan in-memory/logger) bila dibutuhkan untuk diagnosa cepat tanpa menambah beban disk.
  - Pastikan akses SQLite di *background thread* aman (tidak memicu `sqlite3.ProgrammingError` / `database is locked` saat UI membaca status; pertahankan `threading.Lock` bila diperlukan atau koneksi terpisah yang konsisten).

## 3. Checkbox `Auto-Sync saat simpan` di `ServerDialog` (`desktop/src/ui/server_dialog.py`)
- [x] Tambahkan `self.var_auto_sync = tk.BooleanVar(value=False)` dan checkbox ringkas di form profil:
  - Label singkat: **`Auto-Sync saat simpan (Push + Pull)`** (tanpa paragraf panjang).
- [x] Muat nilainya di `_populate_form(p)` (`bool(p.get("auto_sync_on_save", 0))`) dan reset ke `False` di `_on_new_profile()`.
- [x] Di `_update_warehouse_tools_state()`: aktifkan checkbox hanya jika profil terpilih sudah memiliki `access_token` (sudah terhubung/login).
- [x] Simpan perubahan checkbox **secara persisten**:
  - Langsung ke SQLite via `update_profile_auto_sync(...)` ketika pengguna mengklik checkbox pada profil yang sudah tersimpan & login (lalu panggil `on_profile_changed` bila tersedia).
  - Ikut diteruskan saat `_authenticate(...)` memanggil `create_profile(...)` / `update_profile(...)`.

## 4. Koordinator Single-Flight, Indikator Progres & Close Guard (`desktop/src/ui/main_window.py`)
- [x] Tambahkan state koordinator di `MainWindow.__init__`:
  - `self._sync_running = False`
  - `self._sync_followup_needed = False`
  - `self._sync_mode = "manual"` (`"manual"` | `"auto"`)
- [x] Daftarkan **`WM_DELETE_WINDOW` Close Guard**:
  - `self.parent.protocol("WM_DELETE_WINDOW", self._on_window_close)`
  - Jika `self._sync_running` adalah `True`: tampilkan `messagebox.showwarning` singkat (*"Sinkronisasi sedang berjalan. Mohon tunggu hingga selesai."*) dan **jangan** tutup jendela.
  - Jika `self._sync_running` adalah `False`: jalankan `self.parent.destroy()`.
- [x] Satukan jalur manual sync dan auto-sync dalam satu helper `_start_sync(mode="manual")`:
  - Jika `self._sync_running` sudah `True`: set `self._sync_followup_needed = True` dan kembali (single-flight; tanpa 2 thread sync bersamaan).
  - Saat mulai: kunci tombol `btn_sync` serta tombol aksi simpan/ubah/hapus terkait (cegah *double-submit* saat auto-sync aktif), reset `self.sync_progress["value"] = 0`, dan tampilkan status bar `"Menyimpan & menyinkronkan..."` (mode `auto`) atau progres manual.
  - Pilih `SyncClient(..., timeout=10)` untuk mode `auto` dan `timeout=15` untuk mode `manual`.
  - **Saat selesai (`_on_sync_done`):**
    - Mode **`auto`**: **NOL popup `messagebox.showinfo`** (sesuai PRD v5 Bagian 8.2); cukup set progress `100`, refresh `_load_items()` + `_update_sync_status_label()`.
    - Mode **`manual`**: tetap tampilkan ringkasan hasil Push/Pull seperti v4.
    - Jika `self._sync_followup_needed` adalah `True` (dan tidak ada error auth/429/422): reset flag dan langsung jalankan **1 siklus susulan** `_start_sync(mode="auto")`.
  - **Saat gagal (`_on_sync_error`):**
    - Mode **`auto`**: jangan ganggu dengan popup modal memblokir saat offline/timeout; tampilkan pesan non-blokir di status bar (*"Tersimpan lokal (offline/gagal sync) • Pending: N"*), pertahankan `sync_status = 'pending'`.
    - Error `401`/`403`: hentikan siklus & bersihkan `followup`, arahkan login ulang melalui pesan ringkas di status bar / dialog ringan.
    - Error `429`/`422`: hentikan `followup`; data tetap aman `pending` untuk diulang / ditinjau.
- [x] Buat helper `_trigger_auto_sync_if_enabled()` yang mengecek profil aktif (`access_token` ada **dan** `auto_sync_on_save == 1`), lalu memanggil `_start_sync(mode="auto")`.
- [x] Hubungkan `_trigger_auto_sync_if_enabled()` ke seluruh 5 hook sukses simpan/hapus di `MainWindow`:
  - `_on_add_item` (`on_success`)
  - `_on_edit_item` (`on_success`)
  - `_on_delete_item` (`on_deleted`)
  - `_after_trans_change` (tambah/ubah/hapus transaksi tunggal & multi-pilih)
  - `_after_bulk_trans_change` (simpan transaksi massal)
- [x] Pastikan perilaku saat **`auto_sync_on_save = OFF`** identik 100% dengan v4 (tanpa request jaringan otomatis saat menyimpan).

## 5. Unit Test Desktop Fase 5.3 (`desktop/tests/`)
- [x] Tambahkan test migrasi v5 (`test_db_migration_v5.py`):
  - DB lama tanpa `auto_sync_on_save` ter-backup `.db.v4.bak` dan mendapat kolom default `0`.
  - Migrasi bersifat idempotent saat `init_db()` dipanggil ulang.
- [x] Perbarui / tambah test `test_server_profiles.py`: create, update, dan toggle `update_profile_auto_sync()` persisten.
- [x] Perbarui / tambah test `test_sync_service.py` & `test_sync_client.py`:
  - Parameter `since` mundur 2 detik.
  - `server_time` diambil dari respons pull pertama, bukan terakhir.
  - Timeout parameter `10`s vs `15`s diteruskan ke `requests`.
- [x] Perbarui / tambah test `test_main_window.py`:
  - Saat `auto_sync_on_save = 0`, simpan item/transaksi tidak memicu thread sync.
  - Saat `auto_sync_on_save = 1`, simpan memicu single-flight sync; panggilan kedua saat berjalan menyetel `_sync_followup_needed`.
  - `_on_window_close()` menolak tutup saat `_sync_running = True` dan mengizinkan saat `False`.
- [x] Jalankan seluruh test suite Desktop (`pytest` di `desktop/.venv`). *(144 passed; 12 gagal pre-existing di luar v5: `test_export.py`, `test_seeder.py`, `test_sync_crud_v2.py`, dan konflik `pyimage1` pada `test_web_pairing.py` saat dijalankan bersama test Tkinter lain).*
