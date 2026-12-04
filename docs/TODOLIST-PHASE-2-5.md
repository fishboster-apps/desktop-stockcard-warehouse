# TODOLIST Phase 2.5: UX Polish, Soft-Delete Sync & Audit Log

Target fase ini adalah menyempurnakan pengalaman pengguna agar tetap simpel, bebas polusi visual di layar utama, fleksibel saat edit/hapus data, serta memiliki jejak audit di server.

## 1. Tampilan Utama Minimalis (`desktop/src/ui/main_window.py`)
- [x] Ubah tombol **Koneksi Server** dan **Sync** menjadi ikon ringkas (`🌐` dan `🔄` / `🔄•` jika ada data `pending`) dengan *tooltip*.
- [x] Perbarui status bar saat online menjadi `Terhubung: [Warehouse] • Sync: [Tanggal/Jam]` (dan tetap `Mode Offline` saat offline tanpa hitungan pending).
- [x] Pastikan transaksi yang sudah `synced` tetap bisa diedit/dihapus melalui **popup konfirmasi khusus** yang menjelaskan bahwa perubahan akan ikut berlaku di perangkat lain saat Sync.

## 2. Soft-Delete & Update Sync (`desktop/` & `api/`)
- [x] **SQLite Lokal (`desktop/`):** Tambahkan kolom `deleted_at` (`TEXT`) pada `items` dan `transactions`; ubah `delete_item` / `delete_transaction` untuk menandai `deleted_at` & `sync_status = 'pending'` jika record sudah pernah `synced` (agar ikut terkirim saat `Push`).
- [x] **Laravel API (`api/`):**
  - Tambahkan `SoftDeletes` (`deleted_at`) pada `stock_transactions`.
  - Perbarui `SyncController::push` agar mendukung *update* berbasis `updated_at` (*Last-Write-Wins*) dan `deleted_at` pada `stock_transactions` (tidak hanya `insertOrIgnore`).
  - Perbarui `SyncController::pull` agar mengembalikan `stock_transactions` yang berstatus `withTrashed()`.

## 3. Audit Log Warehouse (`api/`)
- [x] Buat migrasi tabel `warehouse_logs` (`id`, `warehouse_id`, `user_id`, `action`, `target_uuid`, `summary`, `created_at`).
- [x] Catat log otomatis di `SyncController::push` untuk aksi penting (edit/hapus transaksi `synced`, hapus/pulihkan barang).
- [x] Tambahkan endpoint `GET /api/v1/warehouse/logs` (mengembalikan 50–100 log terbaru milik warehouse terkait) dan `GET /api/v1/warehouse/trash` + `POST /api/v1/warehouse/restore` untuk memulihkan barang/transaksi terhapus.

## 4. Fitur Sekunder di Dialog Pengaturan Server (`desktop/src/ui/server_dialog.py`)
- [x] Tambahkan tombol **Arsip / Pulihkan Data** dan **Riwayat Aktivitas** di dalam `ServerDialog` (hanya aktif jika profil sudah terhubung/memiliki token).
- [x] Pastikan layar utama aplikasi tidak bertambah tombol apa pun.

## 5. Testing Fase 2.5
- [x] Feature test Laravel untuk soft-delete sync transaksi, restore, dan `warehouse_logs`.
- [x] Unit test desktop untuk soft-delete lokal, konfirmasi edit/hapus transaksi `synced`, dan sinkronisasi ulang.
