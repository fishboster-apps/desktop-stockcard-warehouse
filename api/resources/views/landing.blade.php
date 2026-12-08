<!DOCTYPE html>
<html lang="id" class="scroll-smooth">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>StockCard — Kartu Stok Gudang Offline-First</title>
    <script src="https://cdn.tailwindcss.com?plugins=forms,container-queries"></script>
    <script id="tailwind-config" data-stitch-original-src="6d3ef8639582287b===../../tailwind.config.js">/** @type {import('tailwindcss').Config} */
        globalThis.tailwind = globalThis.tailwind || {};
        globalThis.tailwind.config = {
            darkMode: 'class',
            theme: {
                extend: {
                    colors: {
                        'primary': '#1D4ED8',
                        'on-primary': '#FFFFFF',
                        'primary-hover': '#1E40AF',
                        'primary-container': '#EFEFFF',
                        'on-primary-container': '#001551',
                        'surface': '#F8F9FA',
                        'on-surface': '#111827',
                        'surface-card': '#FFFFFF',
                        'on-surface-card': '#111827',
                        'on-surface-muted': '#4B5563',
                        'outline': '#D9DFE6',
                        'success': '#15803D',
                        'on-success': '#FFFFFF',
                        'success-container': '#DCFCE7',
                        'on-success-container': '#14532D',
                        'error': '#B91C1C',
                        'on-error': '#FFFFFF',
                        'error-container': '#FEE2E2',
                        'on-error-container': '#7F1D1D',
                    },
                    borderRadius: {
                        'sm': '4px',
                        'DEFAULT': '6px',
                        'md': '8px',
                        'lg': '12px',
                        'full': '9999px',
                    },
                    spacing: {
                        'gutter-xs': '4px',
                        'gutter-sm': '8px',
                        'gutter-md': '16px',
                        'gutter-lg': '24px',
                        'gutter-xl': '32px',
                        'section': '64px',
                        'page-margin': '24px',
                    },
                    fontFamily: {
                        'display': ['"Archivo"', 'sans-serif'],
                        'headline': ['"Archivo"', 'sans-serif'],
                        'title': ['"Archivo"', 'sans-serif'],
                        'body': ['"Lato"', 'sans-serif'],
                        'label': ['"Lato"', 'sans-serif'],
                        'mono': ['"Source Code Pro"', 'monospace'],
                    },
                    fontSize: {
                        'display-lg': ['40px', { lineHeight: '48px', letterSpacing: '-0.5px', fontWeight: '700' }],
                        'display-lg-mobile': ['28px', { lineHeight: '36px', letterSpacing: '-0.25px', fontWeight: '700' }],
                        'headline-lg': ['28px', { lineHeight: '36px', letterSpacing: '-0.25px', fontWeight: '700' }],
                        'headline-md': ['20px', { lineHeight: '28px', letterSpacing: '0px', fontWeight: '600' }],
                        'title-md': ['18px', { lineHeight: '26px', letterSpacing: '0px', fontWeight: '600' }],
                        'body-lg': ['17px', { lineHeight: '26px', letterSpacing: '0px', fontWeight: '400' }],
                        'body-md': ['15px', { lineHeight: '24px', letterSpacing: '0px', fontWeight: '400' }],
                        'body-sm': ['13px', { lineHeight: '20px', letterSpacing: '0px', fontWeight: '400' }],
                        'label-lg': ['15px', { lineHeight: '20px', letterSpacing: '0px', fontWeight: '600' }],
                        'label-sm': ['12px', { lineHeight: '16px', letterSpacing: '0.25px', fontWeight: '600' }],
                        'mono-sm': ['13px', { lineHeight: '18px', letterSpacing: '0px', fontWeight: '500' }],
                    },
                    transitionDuration: {
                        'state-change': '120ms',
                    },
                    transitionDelay: {
                        'state-change': '0ms',
                    },
                    transitionTimingFunction: {
                        'state-change': 'ease-out',
                    },
                },
            },
        };
        if (typeof module !== 'undefined') module.exports = globalThis.tailwind.config;
    </script>
    <link
        href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;700&amp;family=Lato:wght@400;600;700&amp;family=Source+Code+Pro:wght@500&amp;display=swap"
        rel="stylesheet">
    <link
        href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&amp;display=block"
        rel="stylesheet">
    <style>
        .material-symbols-outlined,
        .material-symbols-rounded,
        .material-symbols-sharp,
        .material-icons {
            display: inline-block;
            width: 1em;
            height: 1em;
            line-height: 1 !important;
            box-sizing: content-box;
            overflow: hidden;
            white-space: nowrap;
            direction: ltr;
            vertical-align: middle;
        }
    </style>
</head>

<body class="bg-surface text-on-surface font-body antialiased">
    <div class="min-h-[1024px] flex flex-col" data-stitch-vh="min-h-[1024px]===min-h-screen">

        <!-- 1. Header / Navbar Sederhana -->
        <header class="bg-surface-card border-b border-outline">
            <div
                class="max-w-6xl mx-auto px-page-margin py-gutter-md flex flex-wrap items-center justify-between gap-gutter-md">
                <a href="#"
                    class="flex items-center gap-gutter-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded">
                    <div
                        class="w-9 h-9 rounded bg-primary-container border border-outline flex items-center justify-center shrink-0">
                        <span class="material-symbols-outlined text-primary text-headline-md"
                            aria-hidden="true">inventory_2</span>
                    </div>
                    <div class="flex flex-col">
                        <span class="font-headline text-title-md text-on-surface leading-none">StockCard</span>
                        <span class="font-body text-body-sm text-on-surface-muted mt-gutter-xs">Kartu Stok Gudang</span>
                    </div>
                </a>

                <nav aria-label="Navigasi utama" class="flex flex-wrap items-center gap-gutter-md md:gap-gutter-lg">
                    <a href="#fitur"
                        class="font-label text-label-lg text-on-surface-muted hover:text-on-surface transition-colors duration-state-change ease-state-change">Fitur</a>
                    <a href="#teknologi"
                        class="font-label text-label-lg text-on-surface-muted hover:text-on-surface transition-colors duration-state-change ease-state-change">Teknologi</a>
                    <a href="#kontak"
                        class="font-label text-label-lg text-on-surface-muted hover:text-on-surface transition-colors duration-state-change ease-state-change">Kontak</a>
                    <!-- COMPONENT: button-secondary -->
                    <a href="https://github.com/fishboster-apps/desktop-stockcard-warehouse" target="_blank"
                        rel="noopener noreferrer" data-component-id="button-secondary" data-component-type="button"
                        data-component-variant="secondary"
                        class="inline-flex items-center justify-center gap-gutter-sm px-gutter-md py-2 rounded bg-surface-card text-on-surface border border-outline hover:bg-surface transition-colors duration-state-change ease-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary">
                        <span data-design-text-token="label-lg"
                            class="font-label text-label-lg whitespace-nowrap">GitHub Repo</span>
                    </a>
                </nav>
            </div>
        </header>

        <main class="flex-1">
            <!-- 2. Hero Section (2 Kolom di Desktop, 1 Kolom di Mobile) -->
            <section class="bg-surface-card border-b border-outline">
                <div
                    class="max-w-6xl mx-auto px-page-margin py-12 md:py-section grid grid-cols-1 lg:grid-cols-12 gap-gutter-xl items-center">
                    <!-- Kolom Kiri -->
                    <div class="lg:col-span-6 flex flex-col gap-gutter-lg">
                        <div class="flex flex-wrap items-center gap-gutter-sm">
                            <span
                                class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-success-container text-on-success-container font-label text-label-sm">
                                <span class="w-1.5 h-1.5 rounded-full bg-success" aria-hidden="true"></span>
                                Open Source • Windows Desktop
                            </span>
                            <span
                                class="inline-flex items-center px-2.5 py-1 rounded bg-surface border border-outline text-on-surface-muted font-mono text-mono-sm">
                                SQLite + Laravel API
                            </span>
                        </div>

                        <!-- COMPONENT: typography-display -->
                        <h1 data-component-id="typography-display" data-component-type="typography"
                            data-component-variant="display" data-design-text-token="display-lg"
                            class="font-display text-display-lg-mobile md:text-display-lg text-on-surface text-balance">
                            Pencatatan Kartu Stok Offline-First yang Cepat &amp; Konsisten</h1>

                        <!-- COMPONENT: typography-body -->
                        <p data-component-id="typography-body" data-component-type="typography"
                            data-component-variant="body" data-design-text-token="body-lg"
                            class="font-body text-body-lg text-on-surface-muted text-pretty max-w-prose">Aplikasi
                            Desktop Windows ringan (SQLite) dengan sinkronisasi Multi-Warehouse via Laravel API dan
                            akses PWA Mobile berbasis QR Code sekali pakai.</p>

                        <div class="flex flex-wrap items-center gap-gutter-md pt-gutter-xs">
                            <!-- COMPONENT: button-primary -->
                            <a href="https://github.com/fishboster-apps/desktop-stockcard-warehouse" target="_blank"
                                rel="noopener noreferrer" data-component-id="button-primary"
                                data-component-type="button" data-component-variant="primary"
                                class="inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded bg-primary text-on-primary hover:bg-primary-hover transition-colors duration-state-change ease-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2">
                                <span data-design-text-token="label-lg"
                                    class="font-label text-label-lg whitespace-nowrap">Lihat di GitHub</span>
                            </a>

                            <!-- COMPONENT: button-with-icon -->
                            <a href="https://github.com/fishboster-apps/desktop-stockcard-warehouse/releases"
                                target="_blank" rel="noopener noreferrer" data-component-id="button-with-icon"
                                data-component-type="button" data-component-variant="with-icon"
                                class="inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded bg-surface-card text-on-surface border border-outline hover:bg-surface transition-colors duration-state-change ease-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2">
                                <span class="material-symbols-outlined text-title-md" aria-hidden="true">download</span>
                                <span data-design-text-token="label-lg"
                                    class="font-label text-label-lg whitespace-nowrap">Unduh Rilis Desktop (.exe)</span>
                            </a>
                        </div>
                    </div>

                    <!-- Kolom Kanan: Showcase Screenshot Aplikasi Desktop -->
                    <div class="lg:col-span-6">
                        <figure class="bg-surface border border-outline rounded-lg p-gutter-sm">
                            <div class="bg-surface-card border border-outline rounded overflow-hidden">
                                <img src="/images/desktop-view.png"
                                    alt="Tampilan Aplikasi Desktop StockCard untuk Produk Jadi dan Bahan Baku"
                                    class="w-full h-auto object-cover block">
                            </div>
                            <figcaption
                                class="pt-gutter-sm px-gutter-xs flex items-center justify-between gap-gutter-sm">
                                <!-- COMPONENT: typography-label -->
                                <span data-component-id="typography-label" data-component-type="typography"
                                    data-component-variant="label" data-design-text-token="label-sm"
                                    class="font-label text-label-sm text-on-surface-muted">Tampilan Aplikasi Desktop
                                    StockCard (Produk Jadi &amp; Bahan Baku)</span>
                            </figcaption>
                        </figure>
                    </div>
                </div>
            </section>

            <!-- 3. Section Fitur Utama (Grid 3 Kartu Datar dengan Border 1px) -->
            <section id="fitur" class="bg-surface border-b border-outline">
                <div class="max-w-6xl mx-auto px-page-margin py-12 md:py-section flex flex-col gap-gutter-xl">
                    <div class="flex flex-col gap-gutter-xs max-w-prose">
                        <h2 class="font-headline text-headline-md md:text-headline-lg text-on-surface">Fitur Utama</h2>
                        <p class="font-body text-body-md text-on-surface-muted">Dirancang untuk operasional gudang
                            harian yang menuntut kecepatan input tanpa ketergantungan koneksi internet.</p>
                    </div>

                    <div class="grid grid-cols-1 md:grid-cols-3 gap-gutter-lg items-stretch">
                        <!-- Kartu 1 -->
                        <!-- COMPONENT: card-outlined -->
                        <article data-component-id="card-outlined" data-component-type="card"
                            data-component-variant="outlined"
                            class="bg-surface-card text-on-surface-card border border-outline rounded-md p-gutter-lg flex flex-col gap-gutter-sm h-full">
                            <header class="flex flex-col items-start gap-gutter-sm">
                                <div
                                    class="w-9 h-9 rounded bg-primary-container flex items-center justify-center shrink-0">
                                    <span class="material-symbols-outlined text-primary text-headline-md"
                                        aria-hidden="true">desktop_windows</span>
                                </div>
                                <h3 data-design-text-token="title-md"
                                    class="font-title text-title-md text-on-surface-card">Desktop Offline-First</h3>
                            </header>
                            <div>
                                <p data-design-text-token="body-md"
                                    class="font-body text-body-md text-on-surface-muted text-pretty">
                                    Pencatatan stok harian instan dengan SQLite lokal, input massal cepat, dan navigasi
                                    keyboard penuh.
                                </p>
                            </div>
                        </article>

                        <!-- Kartu 2 -->
                        <!-- COMPONENT: card-outlined -->
                        <article data-component-id="card-outlined" data-component-type="card"
                            data-component-variant="outlined"
                            class="bg-surface-card text-on-surface-card border border-outline rounded-md p-gutter-lg flex flex-col gap-gutter-sm h-full">
                            <header class="flex flex-col items-start gap-gutter-sm">
                                <div
                                    class="w-9 h-9 rounded bg-primary-container flex items-center justify-center shrink-0">
                                    <span class="material-symbols-outlined text-primary text-headline-md"
                                        aria-hidden="true">table_view</span>
                                </div>
                                <h3 data-design-text-token="title-md"
                                    class="font-title text-title-md text-on-surface-card">Pelacakan Harga &amp; Ekspor
                                    Excel</h3>
                            </header>
                            <div>
                                <p data-design-text-token="body-md"
                                    class="font-body text-body-md text-on-surface-muted text-pretty">
                                    Snapshot harga satuan pada Bahan Baku, rekap pengeluaran bulanan, dan ekspor laporan
                                    <code
                                        class="font-mono text-mono-sm text-on-surface bg-surface px-1 py-0.5 rounded border border-outline">.xlsx</code>
                                    siap cetak.
                                </p>
                            </div>
                        </article>

                        <!-- Kartu 3 -->
                        <!-- COMPONENT: card-outlined -->
                        <article data-component-id="card-outlined" data-component-type="card"
                            data-component-variant="outlined"
                            class="bg-surface-card text-on-surface-card border border-outline rounded-md p-gutter-lg flex flex-col gap-gutter-sm h-full">
                            <header class="flex flex-col items-start gap-gutter-sm">
                                <div
                                    class="w-9 h-9 rounded bg-primary-container flex items-center justify-center shrink-0">
                                    <span class="material-symbols-outlined text-primary text-headline-md"
                                        aria-hidden="true">sync</span>
                                </div>
                                <h3 data-design-text-token="title-md"
                                    class="font-title text-title-md text-on-surface-card">Sinkronisasi Multi-Gudang
                                    &amp; PWA Mobile</h3>
                            </header>
                            <div>
                                <p data-design-text-token="body-md"
                                    class="font-body text-body-md text-on-surface-muted text-pretty">
                                    Sinkronisasi aman berbasis UUID ke server Laravel serta akses PWA mobile ringan
                                    lewat scan QR dari pengaturan server desktop.
                                </p>
                            </div>
                        </article>
                    </div>
                </div>
            </section>

            <!-- 4. Section Tech Stack (Ikon Resmi Masing-Masing Teknologi dalam Baris Rapi) -->
            <section id="teknologi" class="bg-surface-card border-b border-outline">
                <div class="max-w-6xl mx-auto px-page-margin py-12 md:py-section flex flex-col gap-gutter-xl">
                    <div class="flex flex-col gap-gutter-xs max-w-prose">
                        <h2 class="font-headline text-headline-md md:text-headline-lg text-on-surface">Teknologi yang
                            Digunakan</h2>
                        <p class="font-body text-body-md text-on-surface-muted">Dibangun dengan fondasi teknologi yang
                            stabil, ringan, dan mudah dipelihara.</p>
                    </div>

                    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-gutter-md items-stretch">
                        <!-- Python & Tkinter -->
                        <div
                            class="bg-surface border border-outline rounded-md p-gutter-md flex items-center gap-gutter-md">
                            <div class="w-10 h-10 rounded bg-surface-card border border-outline flex items-center justify-center shrink-0"
                                aria-hidden="true">
                                <svg class="w-6 h-6" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                                    <path
                                        d="M11.914 2C8.08 2 8.32 3.662 8.32 3.662L8.324 5.385H12.01V5.902H6.86C6.86 5.902 4 5.578 4 9.754C4 13.93 6.495 13.782 6.495 13.782H7.97V11.848C7.97 11.848 7.89 9.354 10.425 9.354H13.78C13.78 9.354 16.01 9.39 16.01 7.196V3.972C16.01 3.972 16.348 2 11.914 2ZM9.852 3.162C10.27 3.162 10.608 3.5 10.608 3.918C10.608 4.336 10.27 4.674 9.852 4.674C9.434 4.674 9.096 4.336 9.096 3.918C9.096 3.5 9.434 3.162 9.852 3.162Z"
                                        fill="#3776AB"></path>
                                    <path
                                        d="M12.086 22C15.92 22 15.68 20.338 15.68 20.338L15.676 18.615H11.99V18.098H17.14C17.14 18.098 20 18.422 20 14.246C20 10.07 17.505 10.218 17.505 10.218H16.03V12.152C16.03 12.152 16.11 14.646 13.575 14.646H10.22C10.22 14.646 7.99 14.61 7.99 16.804V20.028C7.99 20.028 7.652 22 12.086 22ZM14.148 20.838C13.73 20.838 13.392 20.5 13.392 20.082C13.392 19.664 13.73 19.326 14.148 19.326C14.566 19.326 14.904 19.664 14.904 20.082C14.904 20.5 14.566 20.838 14.148 20.838Z"
                                        fill="#FFD43B"></path>
                                </svg>
                            </div>
                            <div class="flex flex-col">
                                <span class="font-title text-label-lg text-on-surface">Python &amp; Tkinter</span>
                                <span class="font-body text-body-sm text-on-surface-muted">Aplikasi Desktop</span>
                            </div>
                        </div>

                        <!-- SQLite -->
                        <div
                            class="bg-surface border border-outline rounded-md p-gutter-md flex items-center gap-gutter-md">
                            <div class="w-10 h-10 rounded bg-surface-card border border-outline flex items-center justify-center shrink-0"
                                aria-hidden="true">
                                <svg class="w-6 h-6" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                                    <ellipse cx="12" cy="6" rx="7" ry="3" stroke="#0F80CC" stroke-width="1.8"
                                        fill="#E6F4FA"></ellipse>
                                    <path d="M5 6V12C5 13.657 8.134 15 12 15C15.866 15 19 13.657 19 12V6"
                                        stroke="#0F80CC" stroke-width="1.8"></path>
                                    <path d="M5 12V18C5 19.657 8.134 21 12 21C15.866 21 19 19.657 19 18V12"
                                        stroke="#0F80CC" stroke-width="1.8"></path>
                                </svg>
                            </div>
                            <div class="flex flex-col">
                                <span class="font-title text-label-lg text-on-surface">SQLite</span>
                                <span class="font-body text-body-sm text-on-surface-muted">Database Lokal Offline</span>
                            </div>
                        </div>

                        <!-- Laravel / PHP -->
                        <div
                            class="bg-surface border border-outline rounded-md p-gutter-md flex items-center gap-gutter-md">
                            <div class="w-10 h-10 rounded bg-surface-card border border-outline flex items-center justify-center shrink-0"
                                aria-hidden="true">
                                <svg class="w-6 h-6" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                                    <path
                                        d="M4 6.5L8.5 4L13 6.5V11.5L17.5 9L21 11V16L16.5 18.5L12 16V11L7.5 13.5L4 11.5V6.5Z"
                                        stroke="#FF2D20" stroke-width="1.7" stroke-linejoin="round"></path>
                                    <path d="M8.5 4V9L13 11.5" stroke="#FF2D20" stroke-width="1.5"
                                        stroke-linejoin="round"></path>
                                </svg>
                            </div>
                            <div class="flex flex-col">
                                <span class="font-title text-label-lg text-on-surface">Laravel / PHP</span>
                                <span class="font-body text-body-sm text-on-surface-muted">Backend API &amp; Sync</span>
                            </div>
                        </div>

                        <!-- MySQL -->
                        <div
                            class="bg-surface border border-outline rounded-md p-gutter-md flex items-center gap-gutter-md">
                            <div class="w-10 h-10 rounded bg-surface-card border border-outline flex items-center justify-center shrink-0"
                                aria-hidden="true">
                                <svg class="w-6 h-6" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                                    <path
                                        d="M4 17C6.5 13 9.5 7 14 7C16.5 7 18.5 8.5 20 11C18 11 16.5 11.5 15.5 13C14.5 14.5 15 17 17 18.5C14 18.5 12 17 11.5 14.5C10.5 15.5 8.5 17.5 4 17Z"
                                        stroke="#00758F" stroke-width="1.7" stroke-linejoin="round" fill="#E6F3F6">
                                    </path>
                                    <circle cx="16.5" cy="9.5" r="0.9" fill="#F29111"></circle>
                                </svg>
                            </div>
                            <div class="flex flex-col">
                                <span class="font-title text-label-lg text-on-surface">MySQL</span>
                                <span class="font-body text-body-sm text-on-surface-muted">Database Server</span>
                            </div>
                        </div>

                        <!-- PWA -->
                        <div
                            class="bg-surface border border-outline rounded-md p-gutter-md flex items-center gap-gutter-md">
                            <div class="w-10 h-10 rounded bg-surface-card border border-outline flex items-center justify-center shrink-0"
                                aria-hidden="true">
                                <svg class="w-6 h-6" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                                    <rect x="7" y="3" width="10" height="18" rx="2" stroke="#1D4ED8" stroke-width="1.8"
                                        fill="#EFEFFF"></rect>
                                    <path d="M10.5 6.5H13.5" stroke="#1D4ED8" stroke-width="1.6" stroke-linecap="round">
                                    </path>
                                    <circle cx="12" cy="17.5" r="1" fill="#1D4ED8"></circle>
                                </svg>
                            </div>
                            <div class="flex flex-col">
                                <span class="font-title text-label-lg text-on-surface">PWA</span>
                                <span class="font-body text-body-sm text-on-surface-muted">HTML, CSS, JS,
                                    IndexedDB</span>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            <!-- 5. Section Kontak & Repositori (Bersih, Lugas, Mudah Dihubungi) -->
            <section id="kontak" class="bg-surface border-b border-outline">
                <div class="max-w-6xl mx-auto px-page-margin py-12 md:py-section flex flex-col gap-gutter-xl">
                    <div class="flex flex-col gap-gutter-xs max-w-prose">
                        <h2 class="font-headline text-headline-lg text-on-surface">Kontak &amp; Dukungan</h2>
                        <p class="font-body text-body-md text-on-surface-muted">Butuh bantuan implementasi, saran fitur,
                            atau ingin berkontribusi?</p>
                    </div>

                    <div class="grid grid-cols-1 md:grid-cols-3 gap-gutter-lg items-stretch">
                        <!-- WhatsApp -->
                        <!-- COMPONENT: card-interactive -->
                        <a href="https://wa.me/6285791978816" target="_blank" rel="noopener noreferrer"
                            data-component-id="card-interactive" data-component-type="card"
                            data-component-variant="interactive"
                            class="bg-surface-card text-on-surface-card border border-outline rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-md hover:border-primary transition-colors duration-state-change ease-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary">
                            <header class="flex items-center justify-between gap-gutter-sm">
                                <span data-design-text-token="label-sm"
                                    class="font-label text-label-sm text-success uppercase">WhatsApp</span>
                                <span class="material-symbols-outlined text-on-surface-muted text-title-md"
                                    aria-hidden="true">open_in_new</span>
                            </header>
                            <div class="flex flex-col gap-gutter-xs">
                                <p data-design-text-token="title-md"
                                    class="font-title text-title-md text-on-surface-card tabular-nums">0857-9197-8816
                                    (Lubis)</p>
                                <span class="font-body text-body-sm text-on-surface-muted">Chat langsung via
                                    WhatsApp</span>
                            </div>
                        </a>

                        <!-- Email -->
                        <!-- COMPONENT: card-interactive -->
                        <a href="mailto:fishboster.apps@gmail.com" data-component-id="card-interactive"
                            data-component-type="card" data-component-variant="interactive"
                            class="bg-surface-card text-on-surface-card border border-outline rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-md hover:border-primary transition-colors duration-state-change ease-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary">
                            <header class="flex items-center justify-between gap-gutter-sm">
                                <span data-design-text-token="label-sm"
                                    class="font-label text-label-sm text-on-surface-muted uppercase">Email</span>
                                <span class="material-symbols-outlined text-on-surface-muted text-title-md"
                                    aria-hidden="true">mail</span>
                            </header>
                            <div class="flex flex-col gap-gutter-xs">
                                <p data-design-text-token="title-md"
                                    class="font-title text-title-md text-on-surface-card break-all">
                                    fishboster.apps@gmail.com</p>
                                <span class="font-body text-body-sm text-on-surface-muted">Kirim pertanyaan atau
                                    masukan</span>
                            </div>
                        </a>

                        <!-- GitHub Repository -->
                        <!-- COMPONENT: card-interactive -->
                        <a href="https://github.com/fishboster-apps/desktop-stockcard-warehouse" target="_blank"
                            rel="noopener noreferrer" data-component-id="card-interactive" data-component-type="card"
                            data-component-variant="interactive"
                            class="bg-surface-card text-on-surface-card border border-outline rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-md hover:border-primary transition-colors duration-state-change ease-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary">
                            <header class="flex items-center justify-between gap-gutter-sm">
                                <span data-design-text-token="label-sm"
                                    class="font-label text-label-sm text-on-surface-muted uppercase">GitHub
                                    Repository</span>
                                <span class="material-symbols-outlined text-on-surface-muted text-title-md"
                                    aria-hidden="true">open_in_new</span>
                            </header>
                            <div class="flex flex-col gap-gutter-xs">
                                <p data-design-text-token="mono-sm"
                                    class="font-mono text-mono-sm text-on-surface-card break-all">
                                    github.com/fishboster-apps/desktop-stockcard-warehouse</p>
                                <span class="font-body text-body-sm text-on-surface-muted">Kode sumber, isu, dan
                                    rilis</span>
                            </div>
                        </a>
                    </div>
                </div>
            </section>
        </main>

        <!-- 6. Footer Sederhana -->
        <footer class="bg-surface-card">
            <div
                class="max-w-6xl mx-auto px-page-margin py-gutter-lg flex flex-col sm:flex-row items-start sm:items-center justify-between gap-gutter-sm">
                <p class="font-body text-body-sm text-on-surface-muted">StockCard — Aplikasi Kartu Stok Gudang
                    Offline-First</p>
                <p class="font-body text-body-sm text-on-surface-muted">Open Source • Dokumentasi &amp; Rilis tersedia
                    di GitHub</p>
            </div>
        </footer>

    </div>


</body>

</html>