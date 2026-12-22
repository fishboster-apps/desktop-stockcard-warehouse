# DESIGN-MOBILE: Panduan Desain & Prompt Stitch AI (PWA Mobile)

> **Status:** Final v1 — Sudah diterapkan pada Layer 1–8b (menggantikan `UI-RULE-MOBILE.md`).  
> **Scope:** Seluruh tampilan **Kartu Stok PWA Mobile** (`api/resources/views/pwa/`, `api/resources/css/pwa.css`, `api/resources/js/pwa/`).  
> **Sumber kebenaran data:** Skema database `api/database/migrations/` & logika `api/resources/js/pwa/store.js`.

---

## 1. Prinsip & Arah Visual

- **Light Mode bersih & kontras tinggi:** Mudah dibaca di gudang (pencahayaan terang maupun redup), mengikuti DNA fungsional aplikasi Desktop — namun boleh sedikit lebih tegas dan modern selama tetap **simpel, minim polusi warna, dan fungsional**.
- **Satu tangan & cepat dipakai (*thumb-friendly*):** Aksi utama (cari, tambah, `+ Masuk`, `- Keluar`, simpan) berada di area jangkauan jempol; tinggi area sentuh minimum `44px`.
- **Tegas untuk angka:** Saldo, qty, dan nominal rupiah menggunakan rata kanan + `tabular-nums`. Stok `<= 0` atau negatif wajib berwarna merah tegas.
- **Anti-zoom iOS & konsistensi Android:** Skala tipografi default/Android adalah **`15px / 13px / 10px`**. Khusus iOS (WebKit), seluruh `<input>`, `<select>`, dan `<textarea>` otomatis di-override ke **`font-size: 16px`** via `@supports (-webkit-touch-callout: none)` agar Safari/PWA iOS tidak auto-zoom.
- **Tanpa ketergantungan visual berat:** Ikon menggunakan SVG inline tipis (Lucide-style, `stroke-width: 1.75–2`), tanpa animasi berat, tanpa *glassmorphism*, tanpa shadow tebal, dan font memakai system stack / ringan agar cepat di HP spek rendah dan tetap tampil baik saat offline.

---

## 2. Batasan Fitur Riil (WAJIB Dipatuhi Desain & Stitch AI)

Bagian ini mengunci agar desain tetap **100% sesuai database dan implementasi nyata**:

### ❌ Fitur yang TIDAK ADA di Mobile (Dilarang Muncul di Desain)
- **TIDAK ADA fitur Arsip / Trash / Pulihkan (`Arsip / Pulihkan`).** Pemulihan data terhapus tidak disediakan di antarmuka Mobile. *(Catatan implementasi: saat penerapan desain baru nanti, tombol `Arsip / Pulihkan` di `more.js` harus dihapus agar UI sesuai dokumen ini.)*
- **TIDAK ADA halaman Login / Register username & password** di web (autentikasi hanya melalui scan QR sekali pakai dari Desktop).
- **TIDAK ADA Harga pada Produk Jadi (`FINISHED_GOODS`).** Kolom harga (`latest_price`, `unit_price`, `total_price`) hanya berlaku untuk Bahan Baku (`RAW_MATERIAL`).
- **TIDAK ADA** foto/thumbnail produk, scanner barcode/QR barang, avatar profil user, lonceng notifikasi, dark mode, export Excel di mobile, maupun grafik tren harian/mingguan.
- **TIDAK ADA** manajemen user/role (RBAC) atau daftar sesi perangkat lain di mobile (kelola sesi perangkat lain dilakukan di Desktop).

### ✅ Perbedaan Adaptif Berdasarkan Tipe Barang
- `FINISHED_GOODS` (**Produk Jadi**): memakai field **`distribution`** (label: *"Distribusi"*), **tanpa** harga.
- `RAW_MATERIAL` (**Bahan Baku**): memakai field **`exp`** (label: *"Expired (Exp)"*), **dengan** harga opsional (`latest_price`, `unit_price`, `total_price`).

---

## 3. Design Tokens (Baseline Usulan)

### A. Palet Warna (Disiplin & Minim Polusi)
| Peran | Hex | Penggunaan |
| :--- | :--- | :--- |
| Page Background | `#F5F7FA` | Latar halaman utama |
| Surface | `#FFFFFF` | Kartu, Top Bar, Bottom Nav, Bottom Sheet, input |
| Subtle Surface | `#EEF1F5` | Segmented tab nonaktif, chip netral, hover/pressed |
| Border | `#DDE2E8` | Garis pemisah 1px antar elemen/kartu |
| Border Input | `#CBD5E1` | Tepi input & tombol sekunder |
| Text Primary | `#0F172A` | Judul, nama barang, angka saldo |
| Text Secondary | `#475569` | Label field, metadata utama |
| Text Muted | `#64748B` | Placeholder, timestamp, hint |
| Primary Accent | `#1D4ED8` | Aksi utama (`Simpan`, `Sync Sekarang`), tab aktif |
| In / Online | `#15803D` / `#DCFCE7` | Transaksi `Masuk`, status `Online` |
| Out / Danger | `#B91C1C` / `#FEE2E2` | Transaksi `Keluar`, stok `<= 0`, aksi `Hapus` / `Putuskan Sesi` |
| Warn / Offline | `#B45309` / `#FEF3C7` | Status `Offline`, `Belum Sync`, banner `Wajib Sync` |

### B. Tipografi (Keputusan Final)
- Font stack: `system-ui, -apple-system, "Segoe UI", Roboto, sans-serif` (offline-ready).
- **Android / Default:** `15px` (judul, nama barang, saldo item) · `13px` (body, label, tombol, input) · `10px` (caption, badge, nav label).
- **iOS WebKit Override:** `input, select, textarea` otomatis `16px` melalui `@supports (-webkit-touch-callout: none)` untuk mencegah auto-zoom iOS.
- **Angka Utama Khusus:** Seluruh elemen mengikuti strict `15 / 13 / 10` (hierarki melalui bobot `700/600/400`, warna, dan spacing). Warna stok: `< 0` merah (`#B91C1C`), `= 0` amber (`#B45309`), `> 0` hitam (`#0F172A`).

### C. Layout & Spacing
- Viewport desain referensi: `390 × 844` (di desktop tetap dibatasi container `max-width: 480px`).
- Padding horizontal layar: `16px`. Jarak antar kartu: `8px–10px`.
- Border radius: kartu/sheet `10px–12px` (sheet top radius `16px`), tombol/input `8px`, badge `999px` atau `6px`.
- Shadow: minimal/flat (`0 1px 2px rgba(15,23,42,0.04)` opsional hanya untuk sticky bar & bottom sheet).

---

## 4. Kerangka Global (App Shell)

- **Sticky Top Bar (`56px`):** Kiri = nama gudang aktif (ellipsis jika panjang); Kanan = Status Chip ringkas (`Online` / `Offline` / `Belum sync: N`) + **tombol ikon Sync** (`40×40px`, indikator titik kuning jika ada `dirty` data).
- **Banner Wajib Sync (kondisional):** Muncul tepat di bawah Top Bar hanya saat `navigator.onLine === true && dirtyCount > 0`.
- **Main Scrollable Area:** Padding bawah cukup agar konten terakhir tidak tertutup Bottom Nav.
- **Bottom Navigation Bar (`60px` + safe-area-inset-bottom):** 4 tab dengan ikon SVG + label singkat:
  1. `Stok` (icon: package/boxes)
  2. `Massal` (icon: layers/list-plus)
  3. `Ringkasan` (icon: bar-chart-2)
  4. `Lainnya` (icon: menu/sliders)
- **Bottom Sheet:** Untuk form Tambah/Ubah Barang & Transaksi Masuk/Keluar (header judul + tombol tutup `✕`, isi scrollable, footer `Simpan` sticky).
- **Toast:** Notifikasi ringkas di atas Bottom Nav untuk konfirmasi aksi & progres sync.

---

## 5. Pemetaan Data Riil Database ↔ Elemen UI

| Tabel / Sumber | Kolom Riil yang Dipakai di UI Mobile |
| :--- | :--- |
| `items` | `uuid`, `type` (`FINISHED_GOODS` / `RAW_MATERIAL`), `code` (opsional), `name` (wajib), `unit` (opsional), `category` (opsional), `notes` (opsional), `latest_price` (khusus `RAW_MATERIAL`), `deleted_at` |
| `stock_transactions` | `uuid`, `item_uuid`, `date`, `description`, `distribution` (Produk Jadi), `exp` (Bahan Baku), `batch_no` (opsional), `notes` (opsional), `in_qty`, `out_qty`, `unit_price` & `total_price` (khusus `RAW_MATERIAL`), `deleted_at` |
| `warehouse_logs` | `summary`, `created_at`, `username` (hanya tampil di *Riwayat Aktivitas* tab Lainnya, read-only) |
| Session (`/web-api/session`) | `warehouse.name`, `warehouse.code`, `user.username`, `device_label`, `last_active_at`, `expires_at` |
| Computed (Client) | `balance` (total masuk − keluar), `running_balance` (sisa berjalan), `totalFinished`, `totalRaw`, `monthTransCount`, `monthRawExpense`, `lowStockItems` (stok `<= 0`), `dirtyCount`, `last_sync_at` |

---

## 6. Prompt Stitch AI per Layar (Siap Copy-Paste)

> **Cara pakai:** Di Stitch AI, salin **Blok 0 (Shared Style Anchor)** di bagian paling atas, lalu sambungkan langsung dengan **1 layar** di bawahnya (mis. Blok 0 + Layar 1). Gunakan **semua teks label Bahasa Indonesia apa adanya**. Generate satu per satu agar kualitas & konsistensi maksimal.

### Blok 0 — Shared Style Anchor *(tempel di awal setiap prompt)*
```text
Design a clean, high-contrast, light-mode mobile PWA screen (390x844px) for a warehouse stock card app named "Kartu Stok" used one-handed on a phone in a warehouse.

Visual style:
- Utilitarian, crisp, calm, high-legibility operational tool (inspired by modern warehouse/inventory apps, zero visual clutter, no heavy shadows, no glassmorphism, no dark mode).
- Background: #F5F7FA. Cards/bars/inputs: #FFFFFF. Subtle surface: #EEF1F5. Borders: 1px solid #DDE2E8. Input borders: #CBD5E1.
- Text primary: #0F172A, secondary: #475569, muted: #64748B.
- Functional accents ONLY: Primary Blue #1D4ED8 (primary CTAs, active tab), Stock In / Online Green #15803D (soft bg #DCFCE7), Stock Out / Danger Red #B91C1C (soft bg #FEE2E2), Offline / Unsynced Amber #B45309 (soft bg #FEF3C7).
- Typography: clean system sans-serif, tabular numerals for all numbers, right-aligned quantities/currency. Inputs visually sized comfortably (16px minimum).
- Icons: thin crisp outline SVG icons (Lucide style, 1.75px stroke). Minimum 44px touch targets. Border radius: 10px for cards, 8px for buttons/inputs.

Global shell (unless stated otherwise):
- Sticky top bar (56px, white, 1px bottom border): left shows warehouse name "Gudang Utama", right shows compact green status pill "Online" (with green dot) and a subtle icon-only sync/refresh button.
- Fixed bottom navigation bar (60px, white, 1px top border) with 4 items (outline SVG icon + label): "Stok", "Massal", "Ringkasan", "Lainnya".

Strict negative constraints (DO NOT INCLUDE):
- NO product photos/thumbnails, NO barcode scanner, NO user avatar, NO notification bell, NO archive/trash restore feature, NO login form, NO charts/sparklines, NO extra tabs beyond the 4 specified. All UI copy MUST be in Indonesian as written.
```

---

### Layar 1 — Tab `Stok` (Daftar Barang)
```text
[Paste Blok 0 here]

Screen: Tab "Stok" (active tab: "Stok" in #1D4ED8).
Content from top to bottom inside 16px horizontal padding:
1. Full-width segmented control (#EEF1F5 background, white active segment): "Produk Jadi" (active) | "Bahan Baku".
2. Search input with leading magnifying glass icon, placeholder "Cari kode atau nama barang...".
3. Filter & action row: dropdown select "Semua Kategori" (flex-1) next to a solid blue primary button "+ Tambah Item".
4. Compact summary line below controls: "Total: 12 item" (muted gray).
5. Vertical list of flat white item cards (8px gap, clean 1px border, tap-friendly). Show 6 realistic Indonesian warehouse finished-goods items:
   - Row 1: "Kripik Balado 200g" | Right bold balance: "145 bungkus" | Sub-meta: "FG-001 · Snack"
   - Row 2: "Kripik Jagung Bakar" | Right bold balance: "0 bungkus" (red #B91C1C) | Sub-meta: "FG-002 · Snack"
   - Row 3: "Saus Sambal Botol 340ml" | Right bold balance: "-4 botol" (red #B91C1C) | Sub-meta: "FG-003 · Saus"
   - Row 4: "Kecap Manis 600ml" | Right bold balance: "82 botol" | Sub-meta: "FG-004 · Saus"
   - Row 5: "Teh Melati Kotak" | Right bold balance: "310 kotak" | Sub-meta: "FG-005 · Minuman"
   - Row 6: "Biskuit Kelapa Kaleng" | Right bold balance: "24 kaleng" | Sub-meta: "FG-006" (no category, showing optional field)
No prices shown anywhere on Produk Jadi items. Clean, scannable, fast rhythm.
```

---

### Layar 2 — Bottom Sheet `Tambah / Ubah Barang`
```text
[Paste Blok 0 here]

Screen: Tab "Stok" visible dimmed in the background, with a clean mobile bottom sheet modal occupying ~82% height (16px rounded top corners, subtle handle bar at top).
Sheet header: Title "Tambah Barang" (18px bold) + close icon button (X) on the right.
Form fields (vertical stack, generous spacing, 16px input text, clear labels above inputs):
1. Select "Tipe Barang": options "Produk Jadi" / "Bahan Baku" (show "Bahan Baku" selected so optional price field is demonstrated).
2. Text input "Kode Barang" (placeholder "Opsional").
3. Text input "Nama Barang *" (placeholder "Nama barang", value "Gula Pasir Kristal").
4. Text input "Satuan" (placeholder "pcs, kg, dus, dll", value "kg").
5. Collapsible accordion row (subtle bordered row with chevron icon): "Opsi Lanjutan" — shown EXPANDED:
   - Text input "Kategori" (placeholder "Opsional", value "Bahan Utama").
   - Numeric input right-aligned "Harga Acuan Terakhir (Rp)" (value "15.000") — note: only shown when Tipe Barang is "Bahan Baku".
   - Textarea "Catatan" (placeholder "Catatan tambahan").
Sticky sheet footer (1px top border, white bg): full-width solid blue button "Simpan" (48px tall).
```

---

### Layar 3 — Detail Kartu Stok Barang
```text
[Paste Blok 0 here]

Screen: Item Detail / Stock Card view (drilled into from Tab "Stok"). No bottom navigation bar, or keep subtle back-focused layout. Use top header with back button "← Kembali" on the left and two compact action buttons on the right: secondary "Ubah" and danger outline "Hapus".

Header summary card (white, clean border):
- Item title: "Gula Pasir Kristal" (18px bold).
- Meta line (muted): "Bahan Baku · BB-014 · Bahan Utama".
- Highlighted balance block: label "Sisa Stok" and large bold value "125 kg" (24px bold, tabular nums). Also visually clear how negative/zero would turn red.
- Two equal-width primary action buttons side by side (46px tall): solid green "+ Masuk" (#15803D) and solid red "- Keluar" (#B91C1C).

Filter bar (compact horizontal row below card):
- Toggleable filter chips with checkmarks: "Masuk" (checked), "Keluar" (checked), "Harga" (unchecked, shown ONLY because this item is Bahan Baku).
- Right side: compact secondary button "Pilih" (enters multi-select delete mode).

Transaction history list (vertical white cards, newest first):
- Card 1: Top row: green soft badge "Masuk 50" + date "2026-12-18" | Right bold: "Sisa: 125". Middle: description "Pembelian Supplier Jaya". Sub-meta: "Batch: GP-1226 · Exp: Des 2027". Bottom row: small outline button "Ubah".
- Card 2: Top row: red soft badge "Keluar 25" + date "2026-12-17" | Right bold: "Sisa: 75". Middle: description "Pemakaian Produksi Shift Pagi". Sub-meta: "Batch: GP-1126". Bottom row: small outline button "Ubah".
- Card 3: Top row: green soft badge "Masuk 100" + date "2026-12-10" | Right bold: "Sisa: 100". Middle: description "Stok Awal Desember". Bottom row: small outline button "Ubah".
Include a clear subtle note or clean empty visual spacing. NO charts, NO edit history timeline, NO archive option.
```

---

### Layar 4 — Bottom Sheet `Transaksi Masuk / Keluar`
```text
[Paste Blok 0 here]

Screen: Detail Kartu Stok dimmed behind a bottom sheet modal (16px rounded top corners).
Sheet header: Title "Transaksi Masuk" (with a subtle green pill indicator "+ Masuk") + close button (X).
Item context mini-label under title: "Gula Pasir Kristal · Sisa saat ini: 125 kg" (muted).
Form fields (16px text, clear labels, comfortable spacing):
1. Date input "Tanggal *" (value "2026-12-21").
2. Text input "Keterangan *" (placeholder "Misal: Pembelian / Produksi / Opname").
3. Two-column row:
   - Left: Text input "Expired (Exp)" (placeholder "Opsional") — note: adaptive label ("Distribusi" for Produk Jadi, "Expired (Exp)" for Bahan Baku).
   - Right: Text input "No. Batch" (placeholder "Opsional").
4. Prominent right-aligned numeric input "Jumlah (kg) *" (large clear focus state, placeholder "0").
5. Text input "Catatan" (placeholder "Opsional").
6. Collapsible accordion row (collapsed by default): "Opsi Lanjutan (Harga Satuan)" with chevron icon (only for Bahan Baku).
Sticky sheet footer: full-width solid green button "Simpan" (48px tall). (Note: for Transaksi Keluar, accent & button turn red #B91C1C.)
```

---

### Layar 5 — Tab `Massal` (Input Massal)
```text
[Paste Blok 0 here]

Screen: Tab "Massal" (active tab: "Massal" in #1D4ED8).
Content from top to bottom:
1. Full-width segmented control: "Massal: Masuk" (active, subtle green accent text/border) | "Massal: Keluar".
2. Header card (white, bordered) applying to all rows:
   - Date input "Tanggal *" (value "2026-12-21").
   - Text input "Keterangan Umum *" (placeholder "Misal: Penerimaan Supplier / Produksi").
3. Dynamic row cards (show 2 rows):
   - Card "Barang #1" (header with bold label and subtle trash/X icon button on the right to remove row):
     - Select "Nama Barang *" (value "Gula Pasir Kristal (kg)").
     - Two-column row: "No. Batch" (placeholder "Opsional") | "Expired (Exp)" (placeholder "Opsional", adaptive label).
     - Numeric right-aligned input "Jumlah *" (value "25").
     - Collapsed accordion row: "Opsi Lanjutan (Harga Satuan)" (only shown because selected item is Bahan Baku).
   - Card "Barang #2" (header with X button):
     - Select "Nama Barang *" (value "Kripik Balado 200g (bungkus)").
     - Two-column row: "No. Batch" | "Distribusi".
     - Numeric right-aligned input "Jumlah *" (value "40").
     - No price accordion because selected item is Produk Jadi.
4. Full-width dashed/outline secondary button: "+ Tambah Barang".
5. Sticky action bar directly above the bottom navigation bar: full-width solid green button "Simpan Semua (Masuk)" (48px tall).
```

---

### Layar 6 — Tab `Ringkasan`
```text
[Paste Blok 0 here]

Screen: Tab "Ringkasan" (active tab: "Ringkasan" in #1D4ED8).
Content from top to bottom:
1. Compact period selector card (white): inline label "Periode Bulan" with month picker input "Desember 2026" (YYYY-MM).
2. 2×2 metric grid (equal clean white cards, 10px gap):
   - "Produk Jadi" → "48"
   - "Bahan Baku" → "32"
   - "Mutasi Bulan Ini" → "164"
   - "Stok ≤ 0" → "3" (value highlighted in red #B91C1C)
3. Full-width highlight card (white, clean border):
   - Label: "Pengeluaran Bahan Baku (2026-12)"
   - Bold tabular currency value (22px): "Rp 18.450.000"
   - Small subtle muted caption: "Hanya dihitung dari transaksi masuk Bahan Baku."
4. Section header: "Barang Stok Kosong / Minus" with count badge "3".
5. Tappable white list cards (chevron right icon indicating drill-down to Detail):
   - "Saus Sambal Botol 340ml" | "-4 botol" (red) | Sub: "Produk Jadi"
   - "Kripik Jagung Bakar" | "0 bungkus" (red) | Sub: "Produk Jadi"
   - "Plastik Seal 20x30" | "0 pcs" (red) | Sub: "Bahan Baku"
NO charts, NO pie graphs, NO export buttons.
```

---

### Layar 7 — Tab `Lainnya` (Tanpa Arsip / Trash!)
```text
[Paste Blok 0 here]

Screen: Tab "Lainnya" (active tab: "Lainnya" in #1D4ED8).
IMPORTANT: There is NO "Arsip / Pulihkan" or Trash feature on mobile. Do NOT include any Archive/Trash button or section.

Content from top to bottom (clean stacked white cards, 12px gap):
1. Conditional PWA Install card (subtle blue-tinted border):
   - Title: "Pintasan Aplikasi" with smartphone icon.
   - Body: "Pasang Kartu Stok ke layar utama agar lebih cepat dibuka."
   - Button row: primary blue "Pasang Pintasan" + secondary "Abaikan".
2. Card "Sinkronisasi Manual":
   - Key-value rows: "Status" → "Online" (green badge), "Belum sync" → "0", "Sync terakhir" → "2026-12-21 15:40".
   - Full-width primary blue button "Sync Sekarang" with refresh icon.
   - (Subtle note: when syncing, shows compact inline progress like "Mengirim batch 1/2...").
3. Card "Info Gudang & Sesi":
   - Key-value rows: "Gudang" → "Gudang Utama", "Pengguna" → "budi", "Sesi berlaku s/d" → "2027-01-20 15:40".
   - Full-width red outline danger button "Putuskan Sesi Perangkat Ini".
4. Card "Riwayat Aktivitas" (read-only server audit log, online only):
   - Clean section title "Riwayat Aktivitas" with subtle button "Muat Riwayat" on the right.
   - Compact 3-item preview list:
     - "Tambah transaksi: Pembelian Supplier Jaya (2026-12-18)" · "2026-12-18 14:22 · budi"
     - "Edit barang: Gula Pasir Kristal" · "2026-12-17 09:15 · ani"
     - "Hapus transaksi: Salah input (2026-12-16)" · "2026-12-16 16:08 · budi"
```

---

### Layar 8 — State Khusus (`Wajib Sync` Banner & `Sesi Tidak Aktif`)
```text
[Paste Blok 0 here]

Design TWO side-by-side mobile frames (390x844px each) showing critical operational states:

Left frame — "State: Online & Wajib Sync" (Tab "Stok"):
- Top bar status pill is AMBER (#B45309 on #FEF3C7): "Belum sync: 3", and top-bar sync icon has a small amber dot.
- Directly below top bar: prominent full-width AMBER warning banner (#FEF3C7 bg, #B45309 left/bottom border):
  - Alert icon + text: "Koneksi internet tersedia dan ada 3 perubahan lokal belum dikirim. Tekan Sync Sekarang untuk melanjutkan."
  - Full-width primary blue button "Sync Sekarang".
- Below banner: Tab "Stok" content slightly muted/locked where action buttons ("+ Tambah Item") appear visibly disabled.

Right frame — "State: Sesi Tidak Aktif" (Session Revoked / Expired):
- Top bar shows "Kartu Stok" (no bottom navigation bar, no login form, no username/password fields).
- Centered clean white empty-state card with shield-off / qr-code outline icon:
  - Title: "Sesi Tidak Aktif" (18px bold).
  - Body text: "Sesi perangkat ini telah berakhir atau diputus dari server. Silakan pindai ulang QR Code dari Pengaturan Server di aplikasi Desktop."
  - Secondary neutral note: "Untuk keamanan, akses hanya dapat dibuka melalui QR Code baru dari Desktop."
```

---

## 7. Alur Lempar-Tangkap Hasil Stitch AI → Kode PWA

Agar proses iterasi cepat dan tidak menghasilkan kode bloat (seperti `cdn.tailwindcss.com`), gunakan alur **4 langkah**:

1. **Generate & seleksi di Stitch AI:** Anda jalankan Blok 0 + Layar 1–8 satu per satu di Stitch sampai layout & feel-nya pas.
2. **Simpan aset hasil Stitch ke repo (1 folder khusus, mis. `docs/design-refs/mobile/`):** Cukup taruh **screenshot PNG** (wajib — untuk akurasi visual) + **HTML export dari Stitch** (opsional — berguna untuk mengambil nilai px/warna/spacing/ikon SVG exact).
3. **Review cepat:** Sebutkan layar mana yang mau disesuaikan atau digabung (mis. *"pakai Layar 1 & 3 dari Stitch, tapi jarak kartu agak dirapatkan"*).
4. **Implementasi bersih ke PWA asli:** Saya terjemahkan desain terpilih ke [pwa.css](file:///d:/SandBox/Antigravity/stockCard/api/resources/css/pwa.css), [app.blade.php](file:///d:/SandBox/Antigravity/stockCard/api/resources/views/pwa/app.blade.php), dan view JS di `api/resources/js/pwa/views/` — **100% vanilla CSS + Vite bundle ringan tanpa Tailwind CDN**, sekaligus menghapus tombol `Arsip / Pulihkan` di `more.js` agar selaras dengan dokumen ini, lalu rebuild & uji `npm.cmd run build`.

---

## 8. Checklist QA Sebelum Implementasi Selesai

- [x] Tidak ada fitur `Arsip / Pulihkan` (`trash`) di UI Mobile.
- [x] Tipografi strict `15 / 13 / 10` di Android/default; input/select/textarea `16px` di iOS WebKit.
- [x] Harga hanya muncul untuk `RAW_MATERIAL` (tidak pernah di `FINISHED_GOODS`).
- [x] Label `Distribusi` / `Expired (Exp)` adaptif mengikuti `item.type` (dan dipisah di `Massal` & filter chip `Ringkasan`).
- [x] Toggle global `Opsi Lanjutan` di `Massal` menyimpan draft saat dimatikan dan memberi `confirm()` singkat jika masih ada draft manual saat simpan.
- [x] Tombol `Ubah` di kartu transaksi Detail sejajar kanan dengan keterangan/meta; tampilan tanggal `DD/MM/YYYY`.
- [x] Tombol Sync mudah dijangkau dari Top Bar + progres sync berjalan.
- [x] Semua angka saldo/qty/nominal memakai `tabular-nums` rata kanan; `< 0` merah, `= 0` amber.
- [x] Bottom nav tepat 4 tab dengan ikon SVG `20×20` defensif + `safe-area-inset-bottom`.
- [x] Banner Wajib Sync & layar Sesi Tidak Aktif jelas tanpa form login.
- [x] Hasil `npm run build` di `api/public/build/` ter-track & bebas dependensi CDN eksternal.
