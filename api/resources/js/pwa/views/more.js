import { clearAllData, getDirtyCount, getMeta } from '../db.js';
import { getSyncLogs, handleUnauthorized, syncNowDetailed } from '../sync.js';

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
  return document.querySelector('meta[name="app-version"]')?.getAttribute('content') || '5.0.0';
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
  const [dirtyCount, lastSyncAt, warehouseInfo, sessionInfo, syncLogs] = await Promise.all([
    getDirtyCount(),
    getMeta('last_sync_at'),
    getMeta('warehouse_info'),
    getMeta('session_info'),
    getSyncLogs(),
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

      <section class="pwa-card pwa-more-card" aria-label="Sinkronisasi">
        <h2 class="pwa-card-title">Sinkronisasi</h2>
        <p class="pwa-card-desc">Auto-sync aktif saat simpan ketika online. Gunakan tombol ini untuk menarik update tanpa input atau mengirim antrean offline.</p>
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
        <button type="button" class="btn btn-primary pwa-btn-block" id="btn-manual-sync" ${!isOnline || window.__pwaIsSyncing ? 'disabled' : ''}>
          ${ICON_SYNC}
          <span>${window.__pwaIsSyncing ? 'Menyinkronkan...' : 'Sync Sekarang'}</span>
        </button>
      </section>

      <section class="pwa-card pwa-more-card" aria-label="Riwayat sync lokal">
        <h2 class="pwa-card-title">Riwayat Sync Lokal</h2>
        ${
          syncLogs.length === 0
            ? '<div class="pwa-row-sub">Belum ada riwayat sync di perangkat ini.</div>'
            : `
          <ul class="pwa-logs-list">
            ${syncLogs
              .map((lg) => {
                const pillClass = lg.status === 'ok' ? 'is-in' : lg.status === 'offline' ? 'is-warn' : 'is-out';
                const statusLabel = lg.status === 'ok' ? 'OK' : lg.status === 'offline' ? 'Offline' : `Gagal (${lg.code ?? '-'})`;
                const modeLabel = lg.mode === 'auto' ? 'Auto' : 'Manual';
                const detail =
                  lg.status === 'ok'
                    ? `Push: ${lg.pushed ?? 0} · Pull: ${lg.pulled ?? 0}`
                    : lg.message || '-';
                return `
                  <li>
                    <div class="pwa-card-head">
                      <span class="pwa-pill ${pillClass}">${esc(statusLabel)}</span>
                      <span class="pwa-row-sub pwa-tabular">${esc(modeLabel)} · ${esc(formatDateTime(lg.at))}</span>
                    </div>
                    <div class="pwa-row-sub pwa-tabular" style="margin-top: 4px;">${esc(detail)}</div>
                  </li>
                `;
              })
              .join('')}
          </ul>
        `
        }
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
    if (window.__pwaIsSyncing) return;
    btnManualSync.disabled = true;
    const span = btnManualSync.querySelector('span');
    if (span) span.textContent = 'Menyinkronkan...';
    const res = await syncNowDetailed({ mode: 'manual' });
    if (res?.error?.code === 'auth') return;
    await renderMoreView(container, { onSynced });
    if (res?.ok && onSynced) await onSynced();
  });

  container.querySelector('#btn-logout-web').addEventListener('click', async () => {
    const currentDirty = await getDirtyCount();
    const confirmMsg =
      currentDirty > 0
        ? `Ada ${currentDirty} perubahan lokal belum terkirim yang akan terhapus jika Anda keluar. Tetap putuskan sesi perangkat ini?`
        : 'Putuskan sesi web perangkat ini? Anda perlu scan ulang QR dari Desktop untuk masuk kembali.';
    if (!confirm(confirmMsg)) return;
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
