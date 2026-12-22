import { clearAllData, getDirtyCount, getMeta } from '../db.js';
import { handleUnauthorized, syncNow } from '../sync.js';

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function getCsrfToken() {
  return document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || '';
}

function getAppVersion() {
  return document.querySelector('meta[name="app-version"]')?.getAttribute('content') || '4.0.0';
}

function formatDateTime(iso) {
  if (!iso) return 'Belum pernah';
  return String(iso).slice(0, 16).replace('T', ' ');
}

const ICON_PHONE = `
  <svg class="pwa-install-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <rect width="14" height="20" x="5" y="2" rx="2" ry="2"></rect>
    <path d="M12 18h.01"></path>
  </svg>
`;

const ICON_SYNC = `
  <svg class="pwa-btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path>
    <path d="M3 3v5h5"></path>
    <path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"></path>
    <path d="M16 16h5v5"></path>
  </svg>
`;

export async function renderMoreView(container, { onSynced = null } = {}) {
  const [dirtyCount, lastSyncAt, warehouseInfo, sessionInfo] = await Promise.all([
    getDirtyCount(),
    getMeta('last_sync_at'),
    getMeta('warehouse_info'),
    getMeta('session_info'),
  ]);

  const isOnline = navigator.onLine;
  const isStandalone = window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone === true;
  const isDismissed = localStorage.getItem('pwa_install_dismissed') === '1';
  const isIos = /iPad|iPhone|iPod/.test(navigator.userAgent) && !window.MSStream;
  const canPromptInstall = Boolean(window.__pwaInstallPrompt);
  const showInstallCard = !isStandalone && !isDismissed && (canPromptInstall || isIos);

  container.innerHTML = `
    <div class="pwa-more-stack">
      ${
        showInstallCard
          ? `
        <section class="pwa-card pwa-install-card" id="install-pwa-card" aria-label="Pintasan aplikasi">
          <div class="pwa-install-head">
            ${ICON_PHONE}
            <div>
              <h2 class="pwa-card-title">Pintasan Aplikasi</h2>
              <p class="pwa-card-desc">
                ${
                  canPromptInstall
                    ? 'Pasang Kartu Stok ke layar utama agar lebih cepat dibuka.'
                    : 'Untuk iPhone/iPad: ketuk ikon <strong>Bagikan (Share)</strong> lalu pilih <strong>Tambah ke Layar Utama</strong>.'
                }
              </p>
            </div>
          </div>
          <div class="pwa-toolbar-row">
            ${
              canPromptInstall
                ? `<button type="button" class="btn btn-primary" style="flex: 1;" id="btn-install-pwa">Pasang Pintasan</button>`
                : ''
            }
            <button type="button" class="btn btn-secondary ${canPromptInstall ? '' : 'btn-sm'}" id="btn-dismiss-install">Abaikan</button>
          </div>
        </section>
      `
          : ''
      }

      <section class="pwa-card pwa-more-card" aria-label="Sinkronisasi manual">
        <h2 class="pwa-card-title">Sinkronisasi Manual</h2>
        <dl class="pwa-kv-list">
          <div class="pwa-kv-row">
            <dt>Status</dt>
            <dd>
              <span class="pwa-pill ${isOnline ? 'is-in' : 'is-warn'}">${isOnline ? 'Online' : 'Offline'}</span>
            </dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Belum sync</dt>
            <dd class="pwa-kv-strong pwa-tabular">${dirtyCount}</dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Sync terakhir</dt>
            <dd class="pwa-tabular">${esc(formatDateTime(lastSyncAt))}</dd>
          </div>
        </dl>
        <button type="button" class="btn btn-primary pwa-btn-block" id="btn-manual-sync" ${!isOnline ? 'disabled' : ''}>
          ${ICON_SYNC}
          <span>Sync Sekarang</span>
        </button>
      </section>

      <section class="pwa-card pwa-more-card" aria-label="Info gudang dan sesi">
        <h2 class="pwa-card-title">Info Gudang &amp; Sesi</h2>
        <dl class="pwa-kv-list">
          <div class="pwa-kv-row">
            <dt>Gudang</dt>
            <dd class="pwa-kv-strong">${esc(warehouseInfo?.name || warehouseInfo?.code || '-')}</dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Pengguna</dt>
            <dd class="pwa-kv-strong">${esc(sessionInfo?.username || '-')}</dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Sesi berlaku s/d</dt>
            <dd class="pwa-tabular">${esc(formatDateTime(sessionInfo?.expires_at))}</dd>
          </div>
        </dl>
        <button type="button" class="btn btn-danger pwa-btn-block" id="btn-logout-web">
          Putuskan Sesi Perangkat Ini
        </button>
      </section>

      <section class="pwa-card pwa-more-card" aria-label="Riwayat aktivitas">
        <div class="pwa-card-head">
          <h2 class="pwa-card-title">Riwayat Aktivitas</h2>
          <button type="button" class="btn btn-secondary btn-sm pwa-btn-nowrap" id="btn-open-logs" ${!isOnline ? 'disabled' : ''}>
            Muat Riwayat
          </button>
        </div>
        <div id="server-logs-output" class="pwa-logs-output">
          <div class="pwa-row-sub">${isOnline ? 'Tekan Muat Riwayat untuk melihat aktivitas gudang terbaru.' : 'Hubungkan internet untuk melihat riwayat aktivitas server.'}</div>
        </div>
      </section>

      <div class="pwa-version-foot">Kartu Stok &middot; v${esc(getAppVersion())}</div>
    </div>
  `;

  const btnInstall = container.querySelector('#btn-install-pwa');
  if (btnInstall && window.__pwaInstallPrompt) {
    btnInstall.addEventListener('click', async () => {
      window.__pwaInstallPrompt.prompt();
      const choice = await window.__pwaInstallPrompt.userChoice;
      if (choice?.outcome === 'accepted') {
        window.__pwaInstallPrompt = null;
        localStorage.setItem('pwa_install_dismissed', '1');
      }
      await renderMoreView(container, { onSynced });
    });
  }

  const btnDismissInstall = container.querySelector('#btn-dismiss-install');
  if (btnDismissInstall) {
    btnDismissInstall.addEventListener('click', () => {
      localStorage.setItem('pwa_install_dismissed', '1');
      container.querySelector('#install-pwa-card')?.remove();
    });
  }

  const btnManualSync = container.querySelector('#btn-manual-sync');
  btnManualSync.addEventListener('click', async () => {
    btnManualSync.disabled = true;
    const span = btnManualSync.querySelector('span');
    if (span) span.textContent = 'Menyinkronkan...';
    const ok = await syncNow();
    if (ok) {
      await renderMoreView(container, { onSynced });
      if (onSynced) await onSynced();
    } else {
      btnManualSync.disabled = !navigator.onLine;
      if (span) span.textContent = 'Sync Sekarang';
    }
  });

  container.querySelector('#btn-logout-web').addEventListener('click', async () => {
    if (!confirm('Putuskan sesi web perangkat ini? Anda perlu scan ulang QR dari Desktop untuk masuk kembali.')) return;
    try {
      await fetch('/web-api/logout', {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          Accept: 'application/json',
          'X-CSRF-TOKEN': getCsrfToken(),
        },
      });
    } catch {
      // Tetap bersihkan sesi lokal
    }
    await clearAllData();
    await handleUnauthorized();
  });

  const logsOut = container.querySelector('#server-logs-output');
  container.querySelector('#btn-open-logs').addEventListener('click', async () => {
    logsOut.innerHTML = '<div class="pwa-row-sub">Memuat riwayat...</div>';
    try {
      const res = await fetch('/web-api/warehouse/logs?limit=30', {
        credentials: 'same-origin',
        headers: { Accept: 'application/json' },
      });
      if (res.status === 401) return handleUnauthorized();
      const data = await res.json();
      const logs = data.logs || [];
      if (logs.length === 0) {
        logsOut.innerHTML = '<div class="pwa-row-sub">Belum ada riwayat aktivitas.</div>';
        return;
      }
      logsOut.innerHTML = `
        <ul class="pwa-logs-list">
          ${logs
            .map(
              (lg) => `
              <li>
                <div class="pwa-log-summary">${esc(lg.summary)}</div>
                <div class="pwa-row-sub pwa-tabular">${esc(formatDateTime(lg.created_at))} · ${esc(lg.username || '-')}</div>
              </li>`
            )
            .join('')}
        </ul>
      `;
    } catch {
      logsOut.innerHTML = '<div class="pwa-row-sub">Gagal memuat riwayat.</div>';
    }
  });
}
