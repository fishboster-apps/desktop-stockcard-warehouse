# TODOLIST Phase 3.4: Pembaruan UI *Progressive Disclosure* & Filter Panel Kanan

Target fase ini adalah mengimplementasikan input harga tersembunyi (*Opsi Lanjutan*), *popup* filter & kolom opsional pada panel Riwayat Transaksi, serta pengaturan checkbox anti-tabrakan pada `ExportDialog` sesuai [PRD-v3.md](file:///d:/SandBox/Antigravity/stockCard/docs/PRD-v3.md) dan [UI-RULE.md](file:///d:/SandBox/Antigravity/stockCard/docs/UI-RULE.md).

## 1. Dialog Transaksi Satuan & Edit (`desktop/src/ui/trans_dialog.py`)
- [x] Tambahkan bagian collapsible **`▶ Opsi Lanjutan (Harga Satuan)`** (default tertutup) pada `TransactionDialog` dan `EditTransactionDialog`.
- [x] Auto-fill `unit_price` dari `item.latest_price` (default `0`) pada transaksi baru, atau dari `transaction.unit_price` pada mode Edit.
- [x] Saat toggle dibuka/tutup, sesuaikan tinggi dialog secara dinamis agar tombol `Simpan` & `Batal` (`side="bottom"`) tetap terlihat utuh.

## 2. Dialog Transaksi Massal (`desktop/src/ui/bulk_trans_dialog.py`)
- [x] Tambahkan toggle **`Opsi Lanjutan: Tampilkan Kolom Harga`** (default `OFF`) di area atas form bulk.
- [x] Saat tersembunyi (`OFF`), setiap baris tetap otomatis mengirim `latest_price` item di balik layar tanpa mengganggu alur *keyboard-first* (`Tab`/`Enter`).
- [x] Saat ditampilkan (`ON`), munculkan kolom input `Harga Satuan (Rp)` per baris agar dapat disesuaikan bila perlu.

## 3. Dialog Master Item (`desktop/src/ui/item_dialog.py`)
- [x] Tambahkan bagian collapsible **`▶ Opsi Lanjutan (Harga Acuan)`** (default tertutup) berisi field `Harga Acuan Terakhir (Rp)` (default `0`).

## 4. Popup Filter & Kolom Opsional (`desktop/src/ui/main_window.py`)
- [x] Tambahkan tombol ikon **Filter & Kolom** ringkas di sebelah kanan teks petunjuk (`"Pilih item di sebelah kiri..."`), rata kanan tabel, dengan ukuran seimbang terhadap tinggi teks.
- [x] Implementasikan *popup menu* native (`tk.Menu`) dengan pemisah:
  - Bagian 1 — **Filter Transaksi:** `[✓] Masuk`, `[✓] Keluar` (minimal 1 harus aktif; tampilkan indikator halus pada ikon jika salah satu dimatikan).
  - Bagian 2 — **Kolom Tambahan:** `[ ] Harga Satuan`, `[ ] Total Harga` (default `OFF`).
- [x] Terapkan aturan: saat hanya `Masuk` atau hanya `Keluar` yang aktif, kolom **`Sisa` otomatis disembunyikan** dari tabel kanan.

## 5. Dialog Ekspor Excel (`desktop/src/ui/export_dialog.py`)
- [x] Pertahankan opsi primer (`Lewati item tanpa mutasi...`, `Sertakan sheet Ringkasan`) tetap tampil.
- [x] Tambahkan bagian collapsible **`▶ Opsi Lanjutan`** (default tertutup) berisi:
  - `Hanya cetak sheet Ringkasan (tanpa detail kartu stok)` (default `OFF`)
  - `Sertakan Data Harga & Pengeluaran` (default `OFF`)
  - `Pisahkan tabel per bulan` (default `ON`)
- [x] Terapkan matriks anti-tabrakan state:
  - Jika `Hanya cetak sheet Ringkasan` = `ON` → kunci `Sertakan sheet Ringkasan` = `ON (disabled)` & `disabled` `Pisahkan tabel per bulan`.
  - Jika Scope = `SELECTED` → `disabled (OFF)` `Hanya cetak sheet Ringkasan`.
  - Jika Periode = `MONTHLY` → `disabled` `Pisahkan tabel per bulan`.
- [x] Teruskan parameter `only_summary` dan `include_price` ke proses ekspor.

## 6. UI Test Fase 3.4
- [x] Uji `TransactionDialog` & `EditTransactionDialog` auto-fill `latest_price` dan pengiriman `unit_price`.
- [x] Uji `ExportDialog` state matrix (anti-tabrakan checkbox `only_summary`, `include_summary`, `split_monthly`).
- [x] Uji `MainWindow` popup filter (`Masuk`/`Keluar` minimal 1 aktif, kolom `Sisa` tersembunyi saat terfilter satu jenis, kolom harga tampil hanya saat dicentang).
