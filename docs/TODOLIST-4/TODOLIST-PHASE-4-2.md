# TODOLIST Phase 4.2: Desktop `Buka Web` (QR Pairing & Manajemen Sesi Web)

Target fase ini adalah menambahkan fitur **`🌐 Buka Web`** pada dialog **Pengaturan Koneksi Server** (`ServerDialog`) di aplikasi Desktop (`desktop/`) agar admin dapat membuat QR Code / Link sekali pakai serta memantau dan memutus sesi web yang aktif.

## 1. Dependensi QR Code (`desktop/requirements.txt`)
- [x] Tambahkan `qrcode>=7.4` ke `desktop/requirements.txt` dan install ke `.venv` (memanfaatkan `Pillow` yang sudah tersedia untuk render `ImageTk.PhotoImage` di `tkinter`).
- [ ] Verifikasi `KartuStok.spec` tetap dapat mem-bundle modul `qrcode` tanpa missing import saat build `.exe`.

## 2. Client API Pairing & Sesi (`desktop/src/services/sync_client.py`)
- [x] Tambahkan method `create_web_pairing_token()` yang memanggil `POST /api/v1/web-auth/pairing-token` (mengembalikan `pairing_url` dan `expires_at`).
- [x] Tambahkan method `list_web_sessions()` yang memanggil `GET /api/v1/web-auth/sessions` (mengembalikan daftar sesi aktif: `id`, `device_label`, `last_active_at`, `created_at`).
- [x] Tambahkan method `revoke_web_session(session_id: int)` yang memanggil `DELETE /api/v1/web-auth/sessions/{id}`.
- [x] Tambahkan method `revoke_all_web_sessions()` yang memanggil `DELETE /api/v1/web-auth/sessions`.

## 3. UI Dialog `Buka Web` (`desktop/src/ui/server_dialog.py`)
- [x] Tambahkan tombol **`🌐 Buka Web`** pada `tools_frame` di `ServerDialog`:
  - Tombol **aktif** hanya jika profil terpilih sudah memiliki `access_token` (terautentikasi); **nonaktif (`disabled`)** jika belum login.
- [x] Buat modal dialog `WebPairingDialog` (mengikuti standar `docs/UI-RULE-DESKTOP.md`):
  - **Area QR Code:** Render `pairing_url` menjadi gambar QR Code yang tajam di tengah dialog, disertai label masa berlaku/hitung mundur (`Berlaku 5 menit • 1x pakai`).
  - **Aksi Link & Refresh:**
    - Tombol **`Salin Link URL`** (menyalin `pairing_url` ke clipboard sistem dan mengubah teks tombol menjadi `"Tersalin!"` selama 2 detik).
    - Tombol **`Buat QR Baru`** untuk meregenerasi token jika sudah kedaluwarsa.
  - **Area Sesi Web Aktif:**
    - Daftar ringkas perangkat web yang sedang aktif (`device_label` & waktu aktif terakhir).
    - Tombol **`Putuskan`** per sesi dan tombol **`Putuskan Semua Sesi Web`** (dengan konfirmasi singkat) untuk mencabut akses HP secara instan.

## 4. Unit Test Fase 4.2 (`desktop/tests/`)
- [x] Uji `SyncClient` untuk `create_web_pairing_token`, `list_web_sessions`, `revoke_web_session`, dan `revoke_all_web_sessions` menggunakan mock HTTP response.
- [x] Uji state tombol `Buka Web` di `ServerDialog` (`disabled` saat belum ada token, `normal` saat profil sudah login) dan verifikasi render gambar QR Code dari URL tanpa error.
