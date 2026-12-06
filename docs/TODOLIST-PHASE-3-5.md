# TODOLIST Phase 3.5: Ekspor Excel Harga/Pengeluaran & Pengujian Menyeluruh

Target fase ini adalah mengimplementasikan mode ekspor **`only_summary`** dan **`include_price`** pada [excel_export.py](file:///d:/SandBox/Antigravity/stockCard/desktop/src/export/excel_export.py) serta menjalankan pengujian regresi penuh di sisi desktop Python dan backend Laravel.

## 1. Orkestrasi Workbook (`generate_stock_card_workbook` & `export_stock_cards_to_excel`)
- [x] Teruskan parameter `only_summary: bool = False` dan `include_price: bool = False` dari `export_stock_cards_to_excel()` ke `generate_stock_card_workbook()`.
- [x] Jika `only_summary=True`, paksa pembuatan sheet `Ringkasan` saja dan lewati pembuatan seluruh sheet detail kartu stok per item.
- [x] Pastikan perilaku default (`only_summary=False`, `include_price=False`) menghasilkan struktur workbook yang 100% identik dengan versi sebelumnya.

## 2. Pembaruan Sheet Detail Kartu Stok (`populate_stock_card_sheet`)
- [x] Ketika `include_price=True`:
  - Tambahkan kolom **`Harga Satuan (Rp)`** dan **`Total Harga (Rp)`** di sisi kanan tabel mutasi dengan format angka Indonesia (`#,##0`).
  - Tambahkan baris/informasi **`Total Pengeluaran (Keluar)`** di bagian ringkasan bawah tabel (dihitung dari transaksi Keluar saja, bukan Masuk).
  - Tambahkan catatan kaki jika terdapat transaksi Keluar dengan `unit_price = 0` pada periode tersebut.
- [x] Pastikan lebar kolom & tata letak cetak A4 tetap rapi dan muat dalam satu lebar halaman (`fitToWidth = 1`).

## 3. Pembaruan Sheet Ringkasan (`populate_summary_sheet`)
- [x] Ketika `include_price=True`:
  - Tambahkan kolom **`Total Pengeluaran (Rp)`** per item pada tabel ringkasan.
  - Tambahkan baris **`Grand Total Pengeluaran`** di bagian bawah tabel ringkasan.
  - Tampilkan catatan kaki jumlah total transaksi Keluar yang belum memiliki harga (`Rp 0`) apabila nilainya `> 0`.

## 4. Pengujian Ekspor & Regresi Menyeluruh
- [x] Buat unit test baru (`desktop/tests/test_export_v3.py`) untuk menguji:
  - Ekspor default (`include_price=False, only_summary=False`) tidak menyertakan kolom harga.
  - Ekspor `include_price=True` menampilkan kolom harga, `Total Pengeluaran (Keluar)`, `Grand Total Pengeluaran`, dan catatan transaksi `Rp 0`.
  - Ekspor `only_summary=True` hanya menghasilkan 1 sheet (`Ringkasan`) tanpa lembar detail item.
- [x] Jalankan seluruh test suite desktop (`pytest`) dan backend Laravel (`php artisan test`) untuk memastikan zero regression dari v1/v2 ke v3.
