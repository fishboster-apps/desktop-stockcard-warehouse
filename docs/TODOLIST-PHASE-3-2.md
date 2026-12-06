# TODOLIST Phase 3.2: Backend Laravel API (Kompatibilitas Sync v2/v3)

Target fase ini adalah menambahkan dukungan penyimpanan dan sinkronisasi field harga (`latest_price`, `unit_price`, `total_price`) pada Laravel API secara *backward-compatible* sehingga client v2 maupun v3 dapat melakukan `push` dan `pull` tanpa kendala.

## 1. Migrasi Database Laravel (`api/database/migrations/`)
- [x] Buat migrasi penambahan kolom `latest_price` (`DECIMAL(15, 2) NOT NULL DEFAULT 0`) pada tabel `items` setelah kolom `notes`.
- [x] Buat migrasi penambahan kolom `unit_price` (`DECIMAL(15, 2) NOT NULL DEFAULT 0`) dan `total_price` (`DECIMAL(15, 2) NOT NULL DEFAULT 0`) pada tabel `stock_transactions` setelah kolom `out_qty`.

## 2. Pembaruan Model Eloquent (`api/app/Models/`)
- [x] Tambahkan `latest_price` ke `$fillable` dan `$casts` (`float`) pada model `Item`.
- [x] Tambahkan `unit_price` dan `total_price` ke `$fillable` dan `$casts` (`float`) pada model `StockTransaction`.

## 3. Pembaruan Endpoint Sync (`SyncController.php`)
- [x] Perbarui validasi payload `POST /api/v1/sync/push` agar menerima `latest_price`, `unit_price`, dan `total_price` sebagai `nullable|numeric|min:0` (dengan fallback default `0` jika tidak dikirim oleh client v2).
- [x] Simpan `latest_price`, `unit_price`, dan `total_price` pada operasi `upsert` / `updateOrCreate` saat `push`.
- [x] Pastikan respons `GET /api/v1/sync/pull` menyertakan field `latest_price` pada `items` serta `unit_price` dan `total_price` pada `stock_transactions`.

## 4. Feature Test Fase 3.2 (`api/tests/Feature/`)
- [x] Uji `push` dari client v3 (menyertakan `latest_price`, `unit_price`, `total_price`) tersimpan akurat dan dikembalikan pada `pull`.
- [x] Uji `push` dari client v2 (tanpa field harga) tetap berhasil dengan nilai default `0` di server.
