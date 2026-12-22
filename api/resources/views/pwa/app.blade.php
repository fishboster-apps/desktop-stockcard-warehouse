<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
    <meta name="theme-color" content="#FFFFFF">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <meta name="app-version" content="{{ config('stockcard.version', '4.0.0') }}">
    <title>Kartu Stok</title>
    <link rel="manifest" href="/manifest.webmanifest">
    <link rel="icon" type="image/png" sizes="192x192" href="/icons/icon-192.png">
    @vite(['resources/css/pwa.css', 'resources/js/pwa/app.js'])
</head>
<body>
    <div class="pwa-shell" id="pwa-app">
        <header class="pwa-topbar">
            <div class="pwa-topbar-title" id="topbar-warehouse">Kartu Stok</div>
            <div class="pwa-topbar-actions">
                <div class="pwa-status-chip" id="status-chip">
                    <span class="pwa-status-dot" aria-hidden="true"></span>
                    <span id="status-text">Online</span>
                </div>
                <button type="button" class="pwa-icon-btn" id="btn-topbar-sync" aria-label="Sinkronkan data sekarang" title="Sinkronkan data">
                    <svg class="pwa-sync-svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                        <path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path>
                        <path d="M3 3v5h5"></path>
                        <path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"></path>
                        <path d="M16 16h5v5"></path>
                    </svg>
                    <span class="pwa-sync-badge-dot" aria-hidden="true"></span>
                </button>
            </div>
        </header>

        <div class="pwa-sync-banner" id="sync-banner" hidden>
            <div class="pwa-sync-banner-row">
                <svg class="pwa-banner-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"></path>
                    <path d="M12 9v4"></path>
                    <path d="M12 17h.01"></path>
                </svg>
                <p class="pwa-sync-banner-text" id="sync-banner-text">
                    Koneksi internet tersedia dan ada perubahan lokal belum dikirim. Tekan Sync Sekarang untuk melanjutkan.
                </p>
            </div>
            <button type="button" class="btn btn-primary pwa-btn-block" id="btn-banner-sync">Sync Sekarang</button>
        </div>

        <main class="pwa-main" id="pwa-main">
            <section id="view-container">
                <p style="color: var(--text-secondary);">Memuat data gudang...</p>
            </section>
        </main>

        <div class="pwa-toast" id="pwa-toast" hidden></div>

        <nav class="pwa-bottom-nav" aria-label="Menu Utama">
            <button type="button" class="pwa-nav-item is-active" data-tab="items">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M16.5 9.4 7.55 4.24"></path>
                    <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>
                    <polyline points="3.29 7 12 12 20.71 7"></polyline>
                    <line x1="12" x2="12" y1="22" y2="12"></line>
                </svg>
                <span>Stok</span>
            </button>
            <button type="button" class="pwa-nav-item" data-tab="bulk">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"></path>
                    <path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"></path>
                    <path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"></path>
                </svg>
                <span>Massal</span>
            </button>
            <button type="button" class="pwa-nav-item" data-tab="summary">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <line x1="18" x2="18" y1="20" y2="10"></line>
                    <line x1="12" x2="12" y1="20" y2="4"></line>
                    <line x1="6" x2="6" y1="20" y2="14"></line>
                </svg>
                <span>Ringkasan</span>
            </button>
            <button type="button" class="pwa-nav-item" data-tab="more">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <line x1="4" x2="20" y1="12" y2="12"></line>
                    <line x1="4" x2="20" y1="6" y2="6"></line>
                    <line x1="4" x2="20" y1="18" y2="18"></line>
                </svg>
                <span>Lainnya</span>
            </button>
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
