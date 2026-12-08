# StockCard — Aplikasi Kartu Stok (Offline-First & Multi-Warehouse Sync)

Aplikasi kartu stok barang berbasis desktop (**Python + SQLite**) yang berjalan secara **offline-first** sebagai mode utama, serta mendukung sinkronisasi **multi-warehouse** opsional melalui **Laravel API** dengan autentikasi bergaya *Mumble Client* (`address`, `address_key`, `warehouse`, `warehouse_key`, `username`, `password`).

---

## Struktur Repositori

```text
stockCard/
├── desktop/   # Aplikasi desktop Python (.exe), SQLite lokal, dan unit tests
├── api/       # Backend Laravel API (Sanctum, multi-warehouse sync, feature tests)
└── docs/      # PRD, arsitektur, dan todolist pengembangan per fase
```

---

## Menjalankan Aplikasi Desktop (`desktop/`)

1. Masuk ke folder `desktop/` dan aktifkan virtual environment:
   ```powershell
   cd desktop
   .venv\Scripts\Activate.ps1
   ```
2. Install dependensi (jika belum):
   ```powershell
   pip install -r requirements.txt
   ```
3. Jalankan aplikasi:
   ```powershell
   python main.py
   ```
4. Jalankan unit tests:
   ```powershell
   python -m pytest -q
   ```
5. Build file `.exe` (output di `desktop/dist/KartuStok.exe`):
   ```powershell
   python -m PyInstaller KartuStok.spec --clean --noconfirm
   ```

---

## Menjalankan Backend API (`api/`)

1. Masuk ke folder `api/` dan install dependensi Composer:
   ```powershell
   cd api
   composer install
   ```
2. Salin `.env.example` ke `.env`, atur koneksi database (MySQL / SQLite), lalu generate key:
   ```powershell
   php artisan key:generate
   ```
3. Atur hash `STOCKCARD_ADDRESS_KEY_HASH` di `.env` (dapat dibuat via `php artisan tinker --execute="echo Hash::make('your-key');"`).
4. Jalankan migrasi dan feature tests:
   ```powershell
   php artisan migrate
   php artisan test
   ```

---

## Dokumentasi Pengembangan
- [UI Rule Desktop](docs/UI-RULE-DESKTOP.md)
- [UI Rule Mobile (PWA)](docs/UI-RULE-MOBILE.md)
- [PRD v2 (Online-Offline First)](docs/PRD-v2.md)
- [Phase 2.1 — Skema Lokal & Profil Koneksi](docs/TODOLIST-2/TODOLIST-PHASE-2-1.md)
- [Phase 2.2 — Backend Laravel API](docs/TODOLIST-2/TODOLIST-PHASE-2-2.md)
- [Phase 2.3 — Client Sync Engine & UI](docs/TODOLIST-2/TODOLIST-PHASE-2-3.md)
- [Phase 2.4 — Build `.exe` & Deploy Hostinger](docs/TODOLIST-2/TODOLIST-PHASE-2-4.md)
- [Phase 2.5 — UX Polish, Soft-Delete Sync & Audit Log](docs/TODOLIST-2/TODOLIST-PHASE-2-5.md)
- [PRD v3 (Harga Snapshot Bahan Baku & Penyesuaian Ekspor)](docs/PRD-v3.md)
- [Phase 3.1 — Migrasi Skema SQLite Lokal (v1/v2 → v3)](docs/TODOLIST-3/TODOLIST-PHASE-3-1.md)
- [Phase 3.2 — Backend Laravel API (Kompatibilitas Sync v2/v3)](docs/TODOLIST-3/TODOLIST-PHASE-3-2.md)
- [Phase 3.3 — Logika Bisnis & Sync Desktop](docs/TODOLIST-3/TODOLIST-PHASE-3-3.md)
- [Phase 3.4 — Pembaruan UI Progressive Disclosure & Filter](docs/TODOLIST-3/TODOLIST-PHASE-3-4.md)
- [Phase 3.5 — Ekspor Excel Harga & Pengujian](docs/TODOLIST-3/TODOLIST-PHASE-3-5.md)
- [Phase 3.6 — Penguncian Harga Bahan Baku & Penyempurnaan Excel](docs/TODOLIST-3/TODOLIST-PHASE-3-6.md)
- [PRD v4 (PWA Mobile Web App, QR Auth & Mode Offline)](docs/PRD-v4.md)
- [Phase 4.1 — Database, Stealth Security Gate & QR Pairing API](docs/TODOLIST-4/TODOLIST-PHASE-4-1.md)
- [Phase 4.2 — Desktop Buka Web (QR Pairing & Manajemen Sesi Web)](docs/TODOLIST-4/TODOLIST-PHASE-4-2.md)
- [Phase 4.3 — Fondasi PWA, IndexedDB, Mesin Sync Manual & Landing Page](docs/TODOLIST-4/TODOLIST-PHASE-4-3.md)
- [Phase 4.4 — Implementasi Layar Inti & Parity Fitur PWA Mobile](docs/TODOLIST-4/TODOLIST-PHASE-4-4.md)
