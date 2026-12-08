# TODOLIST Phase 3.6: Penguncian Harga Bahan Baku & Penyempurnaan Ekspor Excel

Target fase ini adalah mengunci seluruh UI input/filter/ekspor harga **khusus Bahan Baku (`RAW_MATERIAL`)** serta menyempurnakan format Accounting Rp, rumus dinamis kolom `Sisa`, dan tata letak total pengeluaran pada ekspor Excel sesuai [PRD-v3.md](file:///d:/SandBox/Antigravity/stockCard/docs/PRD-v3.md).

## 1. Penguncian UI Harga Khusus Bahan Baku (`RAW_MATERIAL`)
- [x] **`trans_dialog.py` (`TransactionDialog` & `EditTransactionDialog`):** Tampilkan bagian collapsible `▶ Opsi Lanjutan` hanya jika `item.type == "RAW_MATERIAL"`.
- [x] **`item_dialog.py` (`ItemDialog`):** Tampilkan bagian collapsible `▶ Opsi Lanjutan` hanya jika `item_type == "RAW_MATERIAL"`.
- [x] **`bulk_trans_dialog.py` (`BulkTransactionDialog`):** Tampilkan checkbox `Tampilkan Harga` (dan kolom `Harga (Rp)`) hanya jika `category == "RAW_MATERIAL"`.
- [x] **`main_window.py` (`MainWindow`):** Pada popup menu filter tabel kanan, sembunyikan/nonaktifkan opsi kolom `Harga Satuan` & `Total Harga` ketika tab/item aktif adalah `FINISHED_GOODS`, dan pastikan kolom harga otomatis disembunyikan saat berpindah ke `FINISHED_GOODS`.
- [x] **`export_dialog.py` (`ExportDialog`):** Otomatis set `OFF` & `disabled` pada checkbox `Sertakan Data Harga & Pengeluaran` jika scope = `FINISHED_GOODS` atau `SELECTED` (item `FINISHED_GOODS`).
- [x] **`item_service.py` & `trans_service.py`:** Paksa `latest_price = 0`, `unit_price = 0`, dan `total_price = 0` apabila item bertipe `FINISHED_GOODS`.

## 2. Perbaikan Sheet Detail Kartu Stok (`excel_export.py`)
- [x] Perbaiki pencatatan indeks baris `written_tx_rows` agar `Harga Satuan (Rp)` & `Total Harga (Rp)` terisi pada seluruh baris transaksi.
- [x] Terapkan format **Accounting Rp** dan warna pembeda lembut pada header/kolom `Harga Satuan (Rp)` & `Total Harga (Rp)`.
- [x] Letakkan Total Pengeluaran di dalam baris `Total Masuk & Keluar` tepat di kolom `Total Harga (Rp)` menggunakan formula `=SUMIF(..., ">0", ...)` (hanya menjumlahkan transaksi Keluar).
- [x] Terapkan rumus dinamis Excel pada kolom `Sisa` (`=H6+F7-G7`, dst., dengan nilai kosong `Masuk`/`Keluar` diisi `0` berformat `#,##0;-#,##0;"-"`) dan total akhir `Sisa` (`=H6+F_total-G_total`).
- [x] Perlebar *merge* judul & periode hingga kolom `J` (atau `I` saat `hide_bal`) ketika `include_price=True`.

## 3. Perbaikan Sheet `RINGKASAN` (`excel_export.py`)
- [x] Saat `include_price=True`, tampilkan kolom **`Harga Satuan (Rp)`** (formula `=IF(Keluar>0, TotalHarga/Keluar, 0)`) dan **`Total Harga (Rp)`** dengan format **Accounting Rp** + warna pembeda lembut.
- [x] Baris **`TOTAL KESELURUHAN`** menjumlahkan kolom `Total Harga (Rp)` menggunakan formula `=SUM(...)` (tanpa menjumlahkan kolom `Harga Satuan`).

## 4. Pembaruan & Pengujian Test
- [x] Perbarui `desktop/tests/test_ui_v3.py`, `desktop/tests/test_price_services.py`, dan `desktop/tests/test_export_v3.py` sesuai aturan khusus Bahan Baku, rumus `Sisa`, serta format Accounting Rp.
- [x] Jalankan seluruh test terkait (`test_ui_v3.py`, `test_export_v3.py`, `test_export.py`, `test_export_dialog.py`, `test_trans_dialog.py`, `test_bulk_trans.py`, `test_main_window.py`) untuk memastikan 100% lulus.
