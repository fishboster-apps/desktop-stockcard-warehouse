# TODOLIST Phase 5.1: Fondasi Conscious Auto-Sync & Ketahanan Data Mobile PWA (`api/`)

Target fase ini adalah membangun fondasi engine **Conscious Auto-Sync (`Save → Push → Pull`)** dan seluruh klausul ketahanan data **PRD v5** (Bagian 2.2, 2.3, 5.1) pada lapisan `db.js`, `store.js`, dan `sync.js` — tanpa mengubah skema MySQL Server, API backend, maupun struktur object store IndexedDB.

> **Catatan:** Integrasi ke layar (`items.js`, `detail.js`, `bulk.js`, `more.js`), styling tombol/status, dan build Vite dikerjakan pada **Phase 5.2**.

## 1. Helper Transaksi Atomik Multi-Store (`api/resources/js/pwa/db.js`)
- [x] Tambahkan helper `commitAtomic({ items = [], transactions = [], meta = [] })` yang menulis ke object store `items`, `transactions`, dan/atau `meta` dalam **1 transaksi IndexedDB `readwrite`** (jika 1 operasi gagal, seluruh transaksi otomatis *rollback*).
- [x] Biarkan skema `DB_NAME = 'stockcard_pwa_db'`, `DB_VERSION = 1`, dan fungsi existing (`putMany`, `getDirtyRecords`, `getDirtyCount`, `clearDirtyFlags`, `getMeta`, `setMeta`, `clearAllData`) tetap kompatibel.

## 2. Atomisitas Mutasi Lokal (`api/resources/js/pwa/store.js`)
- [x] Perbarui `saveBulkTransactions(rows)` agar penyimpanan seluruh baris `transactions` + pembaruan `items.latest_price` dijalankan dalam **1 pemanggilan `commitAtomic(...)`** (PRD v5 Bagian 2.3 #1).
- [x] Perbarui `saveTransaction(payload, existingUuid)` agar simpan transaksi + pembaruan `items.latest_price` (khusus `Masuk` baru Bahan Baku) dijalankan dalam **1 pemanggilan `commitAtomic(...)`**.
- [x] Perbarui `softDeleteItem(uuid)` agar soft-delete item beserta seluruh transaksi anaknya dijalankan dalam **1 pemanggilan `commitAtomic(...)`**.

## 3. Fail-Fast Network Timeout & Klasifikasi Error (`api/resources/js/pwa/sync.js`)
- [x] Buat helper `fetchWithTimeout(url, options, timeoutMs)` berbasis `AbortController`:
  - Timeout **`10000` ms (10 detik)** untuk mode auto-sync.
  - Timeout **`15000` ms (15 detik)** untuk mode manual sync.
  - Pastikan `clearTimeout` selalu dipanggil di `finally` dan bedakan `AbortError` sebagai error timeout (*retryable*).
- [x] Pisahkan klasifikasi respons error HTTP & jaringan:
  - **Auth (`401` / `403`):** Hentikan siklus seketika tanpa *retry loop* dan arahkan ke `handleUnauthorized()`.
  - **Rate Limit / Sementara (`429`, `5xx`, timeout, offline/network):** Bersifat *retryable*; pertahankan `is_dirty = 1` dan data lokal tetap utuh.
  - **Validasi Permanen (`422`):** Ekstrak ringkasan pesan/field error dari body JSON Laravel (mis. `errors` / `message`), hentikan batch terkait tanpa menghapus data lokal, dan tampilkan alasan yang jelas agar 1 record korup tidak menyandera antrean secara diam-diam.

## 4. Proteksi Data Offline saat `401` / `403` (`api/resources/js/pwa/sync.js`)
- [x] Perbarui `handleUnauthorized()` agar **wajib mengecek `dirtyCount = await getDirtyCount()` sebelum `clearAllData()`** (PRD v5 Bagian 2.3 #2):
  - Jika `dirtyCount === 0`: bersihkan IndexedDB via `clearAllData()` seperti perilaku v4.
  - Jika `dirtyCount > 0`: **JANGAN hapus IndexedDB**; tetap tampilkan layar `Sesi Tidak Aktif` dengan pesan jujur: *"Ada {N} data lokal aman belum terkirim; scan ulang QR untuk melanjutkan."*

## 5. Ketahanan Alur `Push → Pull` di `syncNow()` (`api/resources/js/pwa/sync.js`)
- [x] **Urutan Ketergantungan `Items → Transactions` (Bagian 2.3 #4):**
  - Kirim seluruh batch `items` (maks `BATCH_SIZE = 100` per request) sampai habis **terlebih dulu**, baru kemudian kirim seluruh batch `transactions`.
  - Hanya jalankan `clearDirtyFlags` untuk UUID yang dikembalikan server (`synced_item_uuids` / `synced_transaction_uuids`).
- [x] **Overlap Window `since` 2 Detik (Bagian 2.3 #3):**
  - Buat helper `shiftSinceBack(isoString, seconds = 2)` yang memundurkan `last_sync_at` sebesar 2 detik sebelum dikirim sebagai query `since` ke `/web-api/sync/pull` (aman karena `UPSERT` berbasis UUIDv4 idempotent dan cocok dengan `Carbon::parse()->utc()` di `SyncController::pull`).
- [x] **Pull Atomik Lintas Halaman (Bagian 2.3 #1 & #6):**
  - Simpan `firstServerTime` dari respons pull **pertama** (`pullData.server_time`).
  - Tampung seluruh `pulledItems` dan `pulledTrans` lintas loop `while (hasMore)` ke buffer memori terlebih dulu (jangan commit parsial di tengah loop).
  - Setelah seluruh halaman (`has_more === false`) berhasil diterima, commit `items`, `transactions`, dan `meta: [{ key: 'last_sync_at', value: firstServerTime }]` dalam **1 transaksi `commitAtomic(...)`**.
  - Jika halaman ke-2+ gagal/timeout: batalkan commit hasil pull dan biarkan `last_sync_at` lama tidak berubah.
- [x] **Mini Log Sync Lokal (Bagian 2.3 #6):**
  - Simpan maksimal **10 riwayat sync terakhir** di `meta` key `sync_logs` (berisi: `at`, `mode` `'auto'|'manual'`, `pushed`, `pulled`, `status` `'ok'|'error'|'offline'`, `code`, `message`).
  - Export helper `getSyncLogs()` agar mudah ditampilkan pada Phase 5.2 (`views/more.js`).

## 6. Single-Flight Mutex, `beforeunload` Guard & `runSaveWithOptionalSync()` (`api/resources/js/pwa/sync.js`)
- [x] Implementasikan mekanisme single-flight di dalam `syncNow({ mode = 'manual', onStatus = null } = {})`:
  - Gunakan flag `window.__pwaIsSyncing` dan `needsFollowupSync`.
  - Jika dipanggil saat siklus pertama masih berjalan: tandai `needsFollowupSync = true` (serta simpan `onStatus`/prioritas error) alih-alih menjalankan 2 request bersamaan atau membuang trigger.
  - Setelah siklus pertama selesai (dan tidak terkena `401`/`403`/`429`/`422`), jalankan tepat **1 siklus susulan** jika `needsFollowupSync === true`.
- [x] Tambahkan listener `beforeunload` yang aktif **hanya** selama `window.__pwaIsSyncing === true` (`event.preventDefault(); event.returnValue = '';`) dan dilepas / tidak memblokir begitu siklus selesai.
- [x] Perbarui `updateConnectionAndGate()` agar:
  - Selama `window.__pwaIsSyncing === true`: **jangan** memunculkan banner kuning `Wajib Sync` untuk perubahan yang sedang langsung di-sync; tetap kunci tombol ber-atribut `[data-requires-sync-unlocked]` agar tidak *double-submit*.
  - Setelah selesai (`!isSyncing`): banner kuning `Wajib Sync` **eksklusif** muncul bila `navigator.onLine === true && dirtyCount > 0` (sisa antrean offline/gagal).
- [x] Buat dan export helper `runSaveWithOptionalSync(saveFn, { onSyncStart, onSyncEnd } = {})`:
  1. Jalankan `saveFn()` untuk commit lokal **terlebih dulu** (jika gagal validasi/DB, lempar error tanpa memicu sync).
  2. Jika `navigator.onLine === false`: perbarui chip/status, tampilkan toast `"Tersimpan lokal (offline)"`, kembalikan `{ saved: true, synced: false, offline: true, result }`.
  3. Jika `navigator.onLine === true`: panggil `onSyncStart?.()`, jalankan `syncNow({ mode: 'auto' })`, lalu panggil `onSyncEnd?.()`.
     - Sukses: toast `"Tersimpan & tersinkron"`, kembalikan `{ saved: true, synced: true, offline: false, result }`.
     - Gagal/timeout/429/422 (bukan `401`/`403`): pertahankan data lokal `is_dirty = 1`, toast ringkas `"Tersimpan lokal. Gagal kirim ke server"` (atau detail `422` bila relevan), kembalikan `{ saved: true, synced: false, offline: false, error, result }`.

## 7. Verifikasi Dasar Fase 5.1
- [x] Pastikan `api/resources/js/pwa/db.js`, `store.js`, dan `sync.js` bebas syntax/import error (`npm.cmd run build` di `api/` sementara lulus atau cek ES module bundling).
- [ ] Uji cepat skenario inti (via DevTools / test manual sebelum lanjut ke Phase 5.2):
  - `commitAtomic` rollback saat salah satu operasi dipaksa gagal.
  - `push` mengirim seluruh `items` sebelum `transactions`.
  - `pull` memakai `since` mundur 2 detik dan baru memajukan `last_sync_at` setelah semua halaman selesai.
  - `handleUnauthorized()` mempertahankan IndexedDB saat `dirtyCount > 0`.
  - Dua panggilan `syncNow()` beruntun menjalankan 1 siklus aktif + tepat 1 siklus susulan.
  - `beforeunload` aktif hanya saat `window.__pwaIsSyncing === true`.
  - `sync_logs` di `meta` menyimpan maksimal 10 entri terbaru.
