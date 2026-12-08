# TODOLIST Phase 3.7: Penambahan Kategori Opsional (`items.category`)

Target fase ini adalah menambahkan field **Kategori (`category`, nullable)** pada master item (`FINISHED_GOODS` dan `RAW_MATERIAL`) di SQLite lokal, Laravel API, Sync Engine, dan `ItemDialog` sebagai fondasi pengelompokan untuk Web App v4 tanpa membebani alur harian.

## 1. Skema & Migrasi Database
- [x] **SQLite Lokal (`schema.sql` & `connection.py`):**
  - Tambahkan kolom `category TEXT` pada tabel `items`.
  - Tambahkan pengecekan *idempotent* di `connection.py` (`ALTER TABLE items ADD COLUMN category TEXT;`) bagi database yang sudah ada.
- [x] **Laravel API (`2026_12_03_000003_create_items_table.php` & `Item.php`):**
  - Tambahkan `$table->string('category', 100)->nullable()->after('notes');` pada tabel `items`.
  - Tambahkan `'category'` ke `$fillable` pada model `Item`.

## 2. Backend Sync & Repository / Service Layer
- [x] **`SyncController.php` (`push` & `pull`):**
  - Tambahkan validasi `'items.*.category' => ['nullable', 'string', 'max:100']` pada `push` dan simpan nilainya (`null` jika tidak dikirim oleh client lama).
- [x] **`item_repo.py` & `item_service.py`:**
  - Sertakan `category` pada `create_item`, `update_item`, `get_item_by_id`, dan `get_items_by_type` (default `None`).
- [x] **`sync_service.py`:**
  - Sertakan `category` dalam payload `push` dan simpan saat `pull` (`item.get("category")`).

## 3. UI Master Item (`desktop/src/ui/item_dialog.py`)
- [x] Tampilkan toggle **`▶ Opsi Lanjutan`** (default tertutup) untuk **Produk Jadi** maupun **Bahan Baku**.
- [x] Di dalam `Opsi Lanjutan`, tampilkan field opsional **`Kategori:`** (`Entry` / `Combobox` dengan saran kategori yang sudah ada, boleh diketik bebas & boleh kosong) untuk semua kategori item, sedangkan **`Harga Acuan Terakhir (Rp):`** tetap hanya tampil jika `item_type == "RAW_MATERIAL"`.

## 4. Pengujian Fase 3.7
- [x] Uji migrasi SQLite menambahkan kolom `category` dengan default `NULL` pada DB lama.
- [x] Uji `ItemDialog` & `ItemService` menyimpan dan memperbarui `category` opsional (termasuk saat dibiarkan kosong).
- [x] Uji `SyncService` & `SyncController` (`push`/`pull`) membawa `category` dengan aman dan tetap kompatibel jika client lama tidak mengirimkannya.
