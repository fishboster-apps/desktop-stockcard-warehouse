<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
    <meta name="theme-color" content="#FFFFFF">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <title>Kartu Stok</title>
    <link rel="manifest" href="/manifest.webmanifest">
    <link rel="icon" type="image/png" sizes="192x192" href="/icons/icon-192.png">
    @vite(['resources/css/pwa.css', 'resources/js/pwa/app.js'])
</head>
<body>
    <div class="pwa-shell" id="pwa-app">
        <header class="pwa-topbar">
            <div class="pwa-topbar-title" id="topbar-warehouse">Kartu Stok</div>
            <div class="pwa-status-chip" id="status-chip">
                <span class="pwa-status-dot"></span>
                <span id="status-text">Online</span>
            </div>
        </header>

        <div class="pwa-sync-banner" id="sync-banner" hidden>
            <p class="pwa-sync-banner-text" id="sync-banner-text">
                Koneksi internet tersedia dan ada perubahan lokal belum dikirim. Tekan Sync Sekarang untuk melanjutkan.
            </p>
            <button type="button" class="btn btn-primary" id="btn-banner-sync">Sync Sekarang</button>
        </div>

        <main class="pwa-main" id="pwa-main">
            <section id="view-container">
                <p style="color: var(--text-secondary);">Memuat data gudang...</p>
            </section>
        </main>

        <div class="pwa-toast" id="pwa-toast" hidden></div>

        <nav class="pwa-bottom-nav" aria-label="Menu Utama">
            <button type="button" class="pwa-nav-item is-active" data-tab="items">Stok</button>
            <button type="button" class="pwa-nav-item" data-tab="bulk">Massal</button>
            <button type="button" class="pwa-nav-item" data-tab="summary">Ringkasan</button>
            <button type="button" class="pwa-nav-item" data-tab="more">Lainnya</button>
        </nav>
    </div>

    <script>
        if ('serviceWorker' in navigator) {
            window.addEventListener('load', () => {
                navigator.serviceWorker.register('/sw.js').catch(() => {});
            });
        }
    </script>
</body>
</html>
