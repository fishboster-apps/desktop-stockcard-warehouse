# PRD v5: Conscious Auto-Sync (Save → Push + Pull) & Offline-First Terkendali

> **Versi:** `v4.1.0` *(SemVer — dokumen `PRD-v5`)* · **Status:** Implemented — Menunggu verifikasi E2E lintas perangkat & deploy Hostinger.  
> **Dukungan Versi Sebelumnya:** Mendukung penuh **v2 – v4** (`.exe` v2/v3/v4 tetap aman; **nol perubahan skema MySQL Server** & API).  
> **Prinsip Inti:** *Local-first durability, conscious visible sync, zero silent failure, zero idle polling.*

---

## 1. Overview

Pada **v4**, seluruh perubahan di **Desktop (`.exe`)** maupun **PWA Mobile** disimpan secara lokal dan baru dikirim/ditarik ketika pengguna menekan tombol **Sync** secara manual. Pola ini aman untuk *offline-first*, tetapi dalam pemakaian harian menimbulkan dua gesekan nyata:
1. Pengguna di HP maupun PC sering lupa menekan **Sync** setelah menyimpan transaksi, sehingga data antar perangkat terlambat seragam.
2. Pada PWA Mobile, banner **Wajib Sync** terlalu sering muncul setiap selesai menyimpan saat kondisi internet sebenarnya online.

**PRD v5** memperkenalkan pola **Conscious Auto-Sync** (*Auto-Sync Secara Sadar*):
- Ketika pengguna menekan **Simpan** dan kondisi **Online** (serta fitur Auto-Sync aktif), aplikasi **langsung menjalankan 1 siklus penuh `Push → Pull` secara terlihat** (indikator progres aktif & pengaman tutup aplikasi).
- **Tidak ada** proses sinkronisasi diam-diam di belakang layar (*silent background magic*) maupun *polling*/WebSocket berkala yang membebani shared hosting Hostinger.
- Ketika **Offline** atau koneksi gagal, data **tetap tersimpan aman di lokal** (*Local-First Durability*) dan dapat dikirim ulang melalui tombol **Sync** manual.

---

## 2. Requirements

### 2.1. Fungsional
- **Mobile PWA (`api/resources/js/pwa/`):**
  - **Auto-Sync aktif secara default** setiap kali aksi simpan berhasil (tambah/ubah/hapus barang, transaksi satuan, transaksi massal, hapus terpilih) saat `navigator.onLine === true`.
  - Setiap siklus menjalankan **`Push` data `dirty` → `Pull` seluruh halaman (`has_more`)** dalam satu alur terlihat.
  - Indikator progres jelas selama proses berjalan (mis. tombol berubah menjadi `Menyimpan & sinkron...` + ikon sync Top Bar berputar + input aksi sementara terkunci agar tidak *double-submit*).
  - Jika offline atau koneksi gagal/timeout → data tetap tersimpan lokal (`is_dirty = 1`) dengan toast singkat yang jelas (*"Tersimpan lokal (offline)"* atau *"Tersimpan lokal. Gagal kirim ke server"*).
  - Banner **Wajib Sync** kini hanya muncul bila benar-benar ada **sisa antrean offline** ketika koneksi kembali online.
  - Pengaman tutup/reload tab browser (`beforeunload`) aktif **hanya** selama siklus `Push → Pull` sedang berjalan.
- **Desktop (`desktop/`):**
  - Tambah pengaturan **`Auto-Sync saat simpan`** (`auto_sync_on_save`, tipe boolean) per profil server di **`ServerDialog`** (default **`OFF`** agar pengguna yang lebih suka batch manual tidak terkejut; pengguna bisa mengaktifkannya kapan saja saat profil sudah login/memiliki `access_token`).
  - Saat `auto_sync_on_save = ON` dan profil aktif terhubung:
    - Setelah data berhasil di-commit ke SQLite lokal, aplikasi langsung memicu siklus **`Push → Pull`** di *background thread* dengan **indikator progres yang jelas terlihat di UI** (progress bar deterministik + teks status bar `"Menyimpan & menyinkronkan..."` + tombol aksi simpan/sync sementara terkunci).
    - **Pengaman tutup jendela (`WM_DELETE_WINDOW`):** jika pengguna menekan tombol **`X`** saat sinkronisasi sedang berlangsung, jendela tidak langsung ditutup melainkan menampilkan peringatan singkat (*"Sinkronisasi sedang berjalan. Mohon tunggu hingga selesai."*) untuk mencegah proses terputus di tengah jalan.
  - Jika offline/gagal/timeout: data tetap aman di SQLite lokal (`sync_status = 'pending'`) dengan pemberitahuan non-blokir di status bar/toast (*"Tersimpan lokal (offline). Akan dikirim saat Sync berikutnya."*).
- **Tombol `Sync` Manual (Desktop & Mobile):**
  - Tetap dipertahankan di kedua platform untuk:
    1. Menarik pembaruan dari perangkat lain ketika pengguna **hanya membaca data tanpa melakukan input**.
    2. Mengirim ulang antrean offline setelah koneksi pulih.
    3. Melakukan sinkronisasi penuh ketika `auto_sync_on_save = OFF` di Desktop.

### 2.2. Non-Fungsional, Pembatasan Scope & Keamanan
- **Zero Breaking Change Backend & Data Lama:**
  - Tidak ada perubahan skema **MySQL Server** maupun kontrak endpoint `/api/v1/sync/*` dan `/web-api/sync/*`.
  - Seluruh endpoint push tetap idempotent berbasis **UUIDv4**.
- **Anti-Race Condition (Single-Flight Mutex):**
  - Tidak boleh ada dua siklus `Push → Pull` yang berjalan bersamaan di satu client.
  - Jika aksi simpan kedua selesai saat siklus pertama masih berjalan, sistem menandai `needs_followup_sync = true` dan menjalankan tepat 1 siklus susulan setelah siklus pertama selesai.
- **Ramah Shared Hosting Hostinger (Zero Idle Load):**
  - Tidak ada WebSocket, SSE, maupun polling interval otomatis saat aplikasi idle.
  - Request ke server hanya terjadi ketika ada **aksi sadar pengguna** (`Simpan` dengan Auto-Sync aktif, atau klik `Sync`).
- **Fail-Fast Network Timeout:**
  - Mobile PWA menggunakan `AbortController` (`10 detik` per request pada auto-sync; `15 detik` pada manual sync) agar UX tidak menggantung saat sinyal gudang lemah.
  - Desktop menggunakan timeout HTTP terukur (`10 detik` connect/read pada auto-sync; `15 detik` pada manual sync).
- **Penanganan Auth Kedaluwarsa / Rate Limit (`401`, `403`, `429`):**
  - `401`/`403` menghentikan siklus auto-sync seketika (tanpa *retry loop*) dan mengarahkan pengguna login ulang / scan ulang QR.
  - `429` menghentikan sisa siklus tanpa menghapus flag `pending` / `is_dirty`; data tetap aman untuk diulang pada sync berikutnya.
- **Non-Goals (Eksplisit di Luar Scope v5 → Masuk Backlog v6):**
  - Tidak ada silent background sync tanpa indikator UI.
  - Tidak ada fitur `Arsip / Pulihkan` di Mobile PWA.
  - Tidak ada *realtime push* lintas perangkat tanpa aksi simpan/sync (WebSocket/polling).
  - Tidak ada perubahan strategi resolusi konflik (tetap *Last-Write-Wins* berbasis `updated_at` UTC).
  - Tidak ada fitur lupa/ganti password via email/OTP maupun RBAC multi-role.
  - Tidak ada pelacakan/pengelompokan nota *bulk* (`bulk_group_uuid`) di v5 — ditunda ke **v6** agar **MySQL Server 100% nol migrasi** di v5.

### 2.3. Klausul Ketahanan Data & Kompatibilitas (Wajib v5)
1. **Batas Transaksi & Rollback (*Atomic Boundary*):**
   - **Server (`POST /sync/push`):** Tetap dibungkus `DB::transaction(...)` — 1 record gagal dalam 1 batch membatalkan seluruh batch di MySQL.
   - **Simpan Lokal Massal (`Bulk`):** Seluruh baris + pembaruan `latest_price` wajib 1 transaksi atomik lokal.
   - **Multi-page `Pull`:** Commit atomik ke lokal dan `last_sync_at` hanya boleh maju setelah **seluruh halaman (`has_more`)** sukses.
   - **Status Sync vs Data Lokal:** Saat `push` gagal/timeout, **rollback status `pending`/`is_dirty`** (tetap `pending`/`is_dirty = 1`), namun **JANGAN hapus data input lokal** agar pekerjaan offline user tidak pernah hilang.
2. **Proteksi Data Offline saat `401 Unauthorized` (Mobile PWA):**
   - Sebelum `clearAllData()` dijalankan pada respons `401`, **wajib cek `dirtyCount > 0`**.
   - Jika masih ada antrean offline lokal, **JANGAN hapus IndexedDB** — tampilkan status `Sesi Tidak Aktif` dengan pesan *"Ada N data lokal aman belum terkirim; scan ulang QR untuk melanjutkan."*
3. **Overlap Window `last_sync_at` (2 Detik):**
   - Saat melakukan `pull`, mundurkan parameter `since` sebesar **2 detik** dari `last_sync_at` terakhir untuk mencegah record kedua pada detik yang sama terlewat (aman karena `UPSERT` berbasis UUIDv4 idempotent).
4. **Urutan Ketergantungan `Items → Transactions`:**
   - Pada `push`, seluruh batch `items` **wajib selesai lebih dulu** sebelum batch `transactions` dikirim (menghindari error *foreign key* saat item baru dibuat bersamaan dengan transaksinya).
5. **Pemisahan Error Sementara vs Permanen (`422`):**
   - Error `network`, `timeout`, `429`, `5xx` bersifat **retryable** (biarkan antre sebagai `pending`/`dirty`).
   - Error validasi permanen (`422`) harus **diisolasi & dilaporkan** (tampilkan ringkasan alasan/baris) agar 1 record korup tidak menyandera seluruh antrean batch berikutnya.
6. **Normalisasi Waktu Server & Mini Log Sync Lokal:**
   - `last_sync_at` selalu bersumber dari **`server_time` respons server** (bukan jam perangkat lokal).
   - Simpan **10 riwayat sync terakhir** secara lokal (waktu, jumlah push/pull, status/kode error) di `meta` IndexedDB / Desktop untuk diagnosa cepat.
7. **Kompatibilitas `.exe` Lama (*Backward Compatibility*):**
   - Di **v5**, `.exe` v4 lama **100% aman digunakan** karena MySQL Server dan kontrak API tidak berubah.
   - Pada **v6** nanti (mis. `bulk_group_uuid`), kolom wajib `NULLABLE`, validasi API opsional (`nullable`), dan server wajib mempertahankan nilai lama jika client lama tidak mengirim field tersebut.

---

## 3. Core Features

1. **Conscious Auto-Sync (`Save → Push → Pull`) di Mobile PWA (Default ON):**
   - Terintegrasi ke seluruh operasi simpan: `saveItem`, `softDeleteItem`, `saveTransaction`, `softDeleteTransactions`, `saveBulkTransactions`.
   - Status visual tunggal yang jujur: `Menyimpan...` → `Sinkron...` → `Tersimpan & sinkron` (atau `Tersimpan lokal (offline)`).
2. **Toggle `Auto-Sync saat simpan` di Desktop (`ServerDialog`):**
   - Disimpan di tabel SQLite lokal `server_profiles` (`auto_sync_on_save INTEGER NOT NULL DEFAULT 0`).
   - Tersedia hanya/bermakna untuk profil yang sudah terhubung (`access_token` tersedia).
3. **Single-Flight Sync Coordinator (Anti-Double-Sync):**
   - Menyatukan jalur manual sync dan auto-sync dalam satu koordinator agar tidak bentrok transaksi SQLite/IndexedDB atau mengirim batch ganda.
4. **Visible Lock & Close Guard:**
   - **Desktop:** `WM_DELETE_WINDOW` menolak penutupan mendadak selama `_is_syncing == True` + progress bar nyata di status bar.
   - **Mobile:** `beforeunload` aktif hanya selama `window.__pwaIsSyncing === true` + ikon sync Top Bar berputar + tombol aksi simpan dinonaktifkan selama siklus aktif.
5. **Banner `Wajib Sync` yang Lebih Bermakna (Mobile PWA):**
   - Karena penyimpanan online otomatis mem-push data, banner kuning kini **eksklusif** menandakan sisa data offline yang tertahan saat internet kembali tersedia.

---

## 4. User Flow

### 4.1. Input Saat Online (Mobile PWA — Default Auto-Sync)
1. Pengguna mengisi form *Transaksi Masuk* / *Massal* / *Item*, lalu menekan **Simpan**.
2. Data langsung di-commit ke **IndexedDB** (`is_dirty = 1`).
3. Karena `navigator.onLine === true`, siklus **`Push → Pull`** otomatis berjalan:
   - Tombol/status menampilkan **`Menyimpan & sinkron...`**, ikon sync Top Bar berputar.
   - Push mengirim data `is_dirty = 1` (biasanya 1–N baris saja).
   - Pull menarik seluruh pembaruan sejak `last_sync_at` (loop `has_more`).
4. Setelah selesai:
   - Flag `is_dirty` berubah menjadi `0` untuk UUID yang terkonfirmasi server.
   - UI di-render ulang dengan data terbaru (termasuk perubahan dari Desktop/HP lain).
   - Toast singkat: **`Tersimpan & tersinkron`**.

### 4.2. Input Saat Offline / Sinyal Lemah (Mobile PWA)
1. Pengguna menekan **Simpan**.
2. Data di-commit aman ke **IndexedDB** (`is_dirty = 1`).
3. Jika offline (atau request timeout / network error):
   - Tidak ada error fatal; sheet tetap tertutup normal agar kerja gudang tidak terhambat.
   - Chip Top Bar berubah menjadi amber **`Offline • Belum sync: N`**.
   - Toast singkat: **`Tersimpan lokal (offline)`** (atau **`Tersimpan lokal. Koneksi gagal`**).
4. Saat pengguna kembali online dan membuka aplikasi:
   - Banner amber **`Wajib Sync`** muncul menampilkan jumlah antrean offline yang tersisa.
   - Menekan **`Sync Sekarang`** mengirim seluruh antrean + menarik update server.

### 4.3. Input Saat Online dengan `Auto-Sync saat simpan = ON` (Desktop)
1. Pengguna mengaktifkan checkbox **`Auto-Sync saat simpan`** di **`ServerDialog`**.
2. Pengguna menyimpan item/transaksi (tunggal atau massal) di `MainWindow` / dialog.
3. Data langsung di-commit ke **SQLite lokal** (`sync_status = 'pending'`).
4. UI menampilkan progress bar & teks status **`Menyimpan & menyinkronkan...`**, tombol Sync/Simpan terkunci sementara, dan tombol tutup jendela (`X`) dilindungi *close guard*.
5. `SyncService.sync()` menjalankan **`Push → Pull`** di *background thread*.
6. Setelah selesai:
   - Tabel `MainWindow` di-refresh agar pembaruan dari perangkat lain langsung terlihat.
   - Status bar menampilkan **`Terhubung: [Warehouse] • Sync: [Waktu]`**.
7. Jika gagal jaringan/timeout:
   - Data tetap `pending` di SQLite.
   - Status bar menampilkan **`Tersimpan lokal (offline/gagal sync) • Pending: N`**.

### 4.4. Hanya Membaca Data Tanpa Input (Desktop & Mobile)
- Karena tidak ada polling otomatis, pengguna cukup menekan tombol **Sync** (ikon refresh di Top Bar Mobile / tombol Sync di Desktop) kapan pun ingin memastikan stok terbaru dari perangkat lain.

---

## 5. Architecture

### 5.1. Diagram Alur `Save → Push → Pull` (Single-Flight)

```text
[User klik Simpan]
        │
        ▼
[1. Commit Lokal FIRST] ──(gagal validasi/DB)──► [Tampilkan error, berhenti]
  (SQLite / IndexedDB: pending / dirty)
        │
        ▼ (sukses lokal)
[2. Cek: Auto-Sync aktif && Online && Auth valid?]
   ├── TIDAK ──► [Selesai: Toast "Tersimpan lokal", chip/pending +1]
   └── YA
        │
        ▼
[3. Single-Flight Guard: sedang sync?]
   ├── YA ────► [Set needs_followup_sync = true, kembali ke UI]
   └── TIDAK ─► [Lock UI + Aktifkan Close Guard + Progress Indicator]
                    │
                    ▼
                [4. PUSH dirty batch (UUIDv4, idempotent)]
                    │ (hanya tandai clean untuk UUID yang terkonfirmasi server)
                    ▼
                [5. PULL updates (loop has_more, per_page=100)]
                    │ (simpan server_time dari respons pull PERTAMA)
                    ▼
                [6. Commit hasil pull lokal + update last_sync_at]
                    │
                    ▼
                [7. Release Lock + Refresh View + Cek needs_followup_sync]
                    ├── Error 401/403 ──► [Stop loop, minta login/QR ulang]
                    ├── Error 429/net ──► [Biarkan pending/dirty, toast lokal]
                    └── Sukses ─────────► [Toast "Tersimpan & tersinkron"]
```

### 5.2. Modul yang Disentuh (Tanpa Rewrite Besar)
- **Desktop (`desktop/`):**
  - `src/db/connection.py` & `src/db/schema.sql`: tambah migrasi aman `auto_sync_on_save` + auto-backup `.db` sebelum migrasi.
  - `src/db/profile_repo.py`: terima & simpan `auto_sync_on_save` pada `create_profile` / `update_profile`.
  - `src/services/sync_client.py`: dukungan timeout parameter opsional untuk fail-fast auto-sync.
  - `src/services/sync_service.py`: pastikan koordinator dapat menerima callback progres & tetap thread-safe (SQLite thread lock / koneksi terpisah sesuai pola existing).
  - `src/ui/server_dialog.py`: tambah checkbox **`Auto-Sync saat simpan (Push + Pull)`**.
  - `src/ui/main_window.py`: tambah helper `_trigger_auto_sync_if_enabled()`, single-flight flag `_sync_running` + `_sync_followup_needed`, dan handler **`WM_DELETE_WINDOW`** close guard.
- **Mobile PWA (`api/resources/js/pwa/`):**
  - `sync.js`: tambah helper `fetchWithTimeout()` (`AbortController`), fungsi `runSaveWithOptionalSync()`, single-flight `window.__pwaIsSyncing` + `needsFollowupSync`, serta listener `beforeunload`.
  - `views/items.js`, `views/detail.js`, `views/bulk.js`: ganti alur pasca-simpan ke `runSaveWithOptionalSync()` dengan state tombol **`Menyimpan & sinkron...`**.
  - `views/more.js`: tampilkan info singkat perilaku *"Auto-sync aktif saat simpan ketika online"*.
- **Backend Laravel (`api/`):**
  - **Tidak ada perubahan wajib** pada API v5 (kontrak `push`, `pull`, `synced_item_uuids`, `synced_transaction_uuids`, `has_more`, `server_time` sudah mendukung penuh).
  - *Optimasi skalabilitas opsional (jika trafik bertumbuh):* evaluasi caching hasil verifikasi `X-Address-Key` per hash di memory/cache agar tidak menjalankan bcrypt di setiap batch sync besar di Hostinger.

### 5.3. Pertimbangan Skalabilitas
- **1–15 perangkat per gudang:** Nol idle traffic ke Hostinger; setiap simpan umumnya mengirim `1`–`10` baris (`< 5 KB`) dan menarik delta `since=last_sync_at` (biasanya `0`–`5` baris).
- **Koneksi lambat / putus di tengah batch:** Karena `push` idempotent dan `pull` baru memajukan `last_sync_at` setelah semua halaman `has_more` selesai, *retry* selalu aman tanpa duplikasi maupun kehilangan data.
- **Skala lebih besar (v6 trigger):** Jika suatu gudang melebihi `20+` perangkat aktif atau `> 500` transaksi/hari, evaluasi ETag/delta summary ringan (`GET /sync/check`) dan `PRAGMA busy_timeout` lebih besar pada SQLite.

---

## 6. Database Schema

### 6.1. Penambahan pada SQLite Lokal Desktop (`server_profiles`)
Tambahan **1 kolom opsional** (migrasi idempotent `ALTER TABLE` + auto-backup `.db` sesuai standar v2/v3):

```sql
ALTER TABLE server_profiles
ADD COLUMN auto_sync_on_save INTEGER NOT NULL DEFAULT 0;
```

- `0` = Manual Sync saja (perilaku v4, *default aman*).
- `1` = Conscious Auto-Sync aktif saat simpan (Push → Pull terlihat).

### 6.2. Laravel MySQL (Server) & IndexedDB (PWA)
- **MySQL Server:** **Tidak ada perubahan skema.**
- **IndexedDB PWA:** **Tidak ada perubahan store/index** (tetap memakai `items`, `transactions`, `meta` dengan flag `is_dirty`).

---

## 7. Tech Stack & Constraints

- **Desktop:** Python 3.10+, `tkinter.ttk`, SQLite3, `requests`, PyInstaller (`.exe`).
- **Mobile PWA:** Vanilla ES Modules + Vanilla CSS (strict **`15 / 13 / 10`** Android, **`16px` input** iOS WebKit), IndexedDB, Service Worker `v3+`, Vite build (`api/public/build/` ter-track).
- **Backend:** Laravel API (Sanctum + Web Session Cookie), MySQL/SQLite, Shared Hosting Hostinger.

---

## 8. Design Guidelines

### 8.1. Matriks Status & Feedback Visual (Jujur & Tidak Berisik)

| Kondisi | Mobile PWA | Desktop (`.exe`) |
| :--- | :--- | :--- |
| **Sedang Auto-Sync** | Tombol `Menyimpan & sinkron...` (disabled) + ikon sync Top Bar berputar | Progress bar aktif + status bar `Menyimpan & menyinkronkan...` + `WM_DELETE_WINDOW` guard |
| **Sukses Online** | Toast `Tersimpan & tersinkron` + chip hijau `Online` | Status bar `Terhubung: [Warehouse] • Sync: [Waktu]` |
| **Simpan Offline** | Toast `Tersimpan lokal (offline)` + chip amber `Offline • Belum sync: N` | Status bar `Tersimpan lokal (offline) • Pending: N` |
| **Gagal / Timeout / 429** | Toast `Tersimpan lokal. Gagal kirim ke server` + chip amber `Belum sync: N` | Pesan ringkas di status bar; data tetap `pending` |
| **User Coba Tutup Saat Sync** | Native browser `beforeunload` warning | Dialog peringatan singkat; tutup dicegah hingga selesai |

### 8.2. Prinsip UX Anti-Polusi
- **Mobile:** Tetap strict **`15 / 13 / 10`**, nol popup konfirmasi setelah simpan sukses, nol modal full-screen yang memblokir saat offline.
- **Desktop:** Checkbox `Auto-Sync saat simpan` diberi teks singkat tanpa paragraf panjang di `ServerDialog`.
- **Satu sumber kebenaran status:** Banner kuning `Wajib Sync` di Mobile tidak lagi muncul setelah simpan online sukses — hanya untuk sisa antrean offline.

---

## 9. Development Process Flow

| Fase | Lingkup | Kriteria Selesai (*Acceptance Criteria*) |
| :--- | :--- | :--- |
| **Phase 5.1 — Fondasi Mobile PWA** | `sync.js` (`fetchWithTimeout`, single-flight mutex, `beforeunload`, `runSaveWithOptionalSync`) | Unit/manual test: online simpan → langsung push+pull (`is_dirty = 0`); offline simpan → fallback lokal (`is_dirty = 1`) & muncul banner saat kembali online. |
| **Phase 5.2 — Integrasi View PWA** | `items.js`, `detail.js`, `bulk.js`, `more.js` + rebuild Vite | Semua operasi simpan & hapus (tunggal & massal) menampilkan `Menyimpan & sinkron...`, bebas double-submit, dan refresh daftar otomatis pasca-pull. |
| **Phase 5.3 — Pengaturan & Engine Desktop** | Migrasi `auto_sync_on_save`, `profile_repo.py`, checkbox `ServerDialog`, single-flight + `WM_DELETE_WINDOW` guard di `MainWindow` | Toggle tersimpan persisten; saat ON & online, simpan memicu Push→Pull dengan progress bar dan menolak tutup jendela saat sync; saat OFF, perilaku persis v4. |
| **Phase 5.4 — Uji E2E & Rilis** | Uji Desktop ↔ Hostinger ↔ Mobile PWA (online, offline, flaky timeout, `401`, `429`, double-save cepat) + update `README.md` & build `.exe` | Tidak ada data hilang/duplikat saat dua perangkat menyimpan bergantian atau koneksi terputus di tengah proses. |

### Matriks Pengujian Kritis (Wajib Lulus Sebelum Rilis v5)
1. **Online Normal:** Input di Mobile → cek di Desktop (setelah klik Sync / simpan) langsung muncul; input di Desktop (`Auto-Sync ON`) → cek di Mobile langsung masuk saat Sync / simpan.
2. **Offline Fallback:** Matikan jaringan di Mobile/Desktop → simpan 3 transaksi → data tetap ada setelah app dibuka ulang → nyalakan jaringan → banner/pending muncul → `Sync` mengirim tepat 3 transaksi tanpa duplikat.
3. **Rapid Double-Save:** Simpan 2 transaksi berturut-turut saat sync pertama masih berjalan → kedua transaksi terkirim via `needs_followup_sync` (tidak ada transaksi tertinggal atau error SQLite lock).
4. **Premature Close Guard:** Coba tekan `X` di Desktop / tutup tab di Mobile saat sync aktif → peringatan muncul & proses tidak diam-diam diabaikan.
5. **Auth Expired (`401`):** Cabut sesi web dari Desktop → simpan di Mobile → auto-sync berhenti bersih tanpa loop & menampilkan `Sesi Tidak Aktif`.
6. **Timeout / Server Down:** Simulasikan timeout >10 detik → UI kembali responsif dalam ~10 detik dan data tetap tersimpan lokal.
