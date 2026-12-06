# TODOLIST Phase 3.3: Logika Bisnis & Sync Desktop (`Services`)

Target fase ini adalah mengimplementasikan aturan *auto-fill* `latest_price`, *snapshot* `unit_price`/`total_price`, agregasi pengeluaran bulanan dari transaksi Keluar, serta sinkronisasi field harga di `SyncService`.

## 1. Pembaruan `ItemService` (`desktop/src/services/item_service.py`)
- [x] Pastikan `create_item` dan `update_item` meneruskan `latest_price` (opsional, default `0` saat create dan `None`/tidak menimpa saat update jika tidak diubah).

## 2. Pembaruan `TransactionService` (`desktop/src/services/trans_service.py`)
- [x] **Transaksi Masuk (`IN`):**
  - Ambil `latest_price` dari master item sebagai nilai default jika `unit_price` tidak diisi.
  - Hitung `total_price = in_qty * unit_price`.
  - Jika `unit_price` diisi/diubah pada transaksi Masuk baru, perbarui `items.latest_price` ke nilai terbaru tersebut.
- [x] **Transaksi Keluar (`OUT` — Pemakaian & Opname Mingguan):**
  - Ambil `latest_price` dari master item secara otomatis sebagai snapshot `unit_price` (default `0`).
  - Hitung `total_price = out_qty * unit_price`.
  - Jika `unit_price` diubah secara khusus pada transaksi Keluar, **hanya simpan pada record transaksi tersebut** tanpa mengubah `items.latest_price`.
- [x] **Transaksi Massal (*Bulk*) & Edit Transaksi:**
  - Terapkan aturan *auto-fill* & snapshot yang sama pada `create_transactions_bulk`.
  - Pada `update_transaction` (Edit Transaksi), perbarui `unit_price` & `total_price` record tersebut saja tanpa menimpa `items.latest_price`.

## 3. Pembaruan `ReportService` (`desktop/src/services/report_service.py`)
- [x] Tambahkan agregasi **Total Pengeluaran (`total_expense`)** per item dan keseluruhan pada periode laporan dari penjumlahan `total_price` transaksi **Keluar (`out_qty > 0`)**.
- [x] Tambahkan hitungan jumlah transaksi Keluar yang masih memiliki `unit_price = 0` (`zero_price_out_count`) untuk ditampilkan sebagai catatan pada laporan Excel.

## 4. Pembaruan `SyncService` (`desktop/src/services/sync_service.py`)
- [x] Sertakan `latest_price` pada payload `items` dan `unit_price`, `total_price` pada payload `transactions` saat `push`.
- [x] Simpan `latest_price`, `unit_price`, dan `total_price` (dengan fallback `0` jika tidak ada) saat menerima data `pull` dari server.

## 5. Unit Test Fase 3.3
- [x] Uji transaksi `IN` baru memperbarui `items.latest_price` dan menyimpan snapshot.
- [x] Uji transaksi `OUT` mengambil snapshot `latest_price` dan override harga `OUT` tidak mengubah `items.latest_price`.
- [x] Uji edit transaksi lama tidak mengubah `items.latest_price` maupun laporan pengeluaran bulan lain.
- [x] Uji `ReportService` menghitung `total_expense` hanya dari `OUT` serta menghitung `zero_price_out_count` dengan benar.
- [x] Uji `SyncService` (`push`/`pull`) membawa field harga dengan aman termasuk fallback `0` dari server v2.
