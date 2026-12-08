import { clearAllData, getDirtyCount, getMeta } from '../db.js';
import { handleUnauthorized, showToast, syncNow } from '../sync.js';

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

function formatDateTime(iso) {
  if (!iso) return 'Belum pernah';
  return String(iso).slice(0, 16).replace('T', ' ');
}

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
    ${
      showInstallCard
        ? `
      <div class="pwa-card" id="install-pwa-card" style="margin-bottom: 10px;">
        <div class="pwa-section-title" style="margin-top: 0;">Pintasan Aplikasi</div>
        ${
          canPromptInstall
            ? `
          <div class="pwa-row-sub">Pasang Kartu Stok ke layar utama agar lebih cepat dibuka.</div>
          <div class="pwa-toolbar-row" style="margin-top: 8px;">
            <button type="button" class="btn btn-primary" style="flex:1;" id="btn-install-pwa">Pasang Pintasan</button>
            <button type="button" class="btn btn-secondary" id="btn-dismiss-install">Abaikan</button>
          </div>
        `
            : `
          <div class="pwa-row-sub">Untuk iPhone/iPad: ketuk ikon <strong>Bagikan (Share)</strong> lalu pilih <strong>Tambah ke Layar Utama</strong>.</div>
          <button type="button" class="btn btn-secondary btn-sm" id="btn-dismiss-install" style="margin-top: 8px;">Abaikan</button>
        `
        }
      </div>
    `
        : ''
    }

    <div class="pwa-card" style="margin-bottom: 10px;">
      <div class="pwa-section-title" style="margin-top: 0;">Sinkronisasi Manual</div>
      <div class="pwa-row-sub">Status: <strong>${isOnline ? 'Online' : 'Offline'}</strong> · Belum sync: <strong>${dirtyCount}</strong></div>
      <div class="pwa-row-sub" style="margin-top: 2px;">Sync terakhir: ${esc(formatDateTime(lastSyncAt))}</div>
      <button type="button" class="btn btn-primary" id="btn-manual-sync" style="width: 100%; margin-top: 10px;" ${!isOnline ? 'disabled' : ''}>
        Sync Sekarang
      </button>
    </div>

    <div class="pwa-card" style="margin-bottom: 10px;">
      <div class="pwa-section-title" style="margin-top: 0;">Info Gudang &amp; Sesi</div>
      <div class="pwa-row-sub">Gudang: <strong>${esc(warehouseInfo?.name || warehouseInfo?.code || '-')}</strong></div>
      <div class="pwa-row-sub">Pengguna: <strong>${esc(sessionInfo?.username || '-')}</strong></div>
      <div class="pwa-row-sub">Sesi berlaku s/d: ${esc(formatDateTime(sessionInfo?.expires_at))}</div>
      <button type="button" class="btn btn-danger" id="btn-logout-web" style="width: 100%; margin-top: 10px;">
        Putuskan Sesi Perangkat Ini
      </button>
    </div>

    <div class="pwa-card" style="margin-bottom: 10px;">
      <div class="pwa-section-title" style="margin-top: 0;">Alat Server (Khusus Online)</div>
      <div class="pwa-toolbar-row">
        <button type="button" class="btn btn-secondary" style="flex:1;" id="btn-open-trash" ${!isOnline ? 'disabled' : ''}>Arsip / Pulihkan</button>
        <button type="button" class="btn btn-secondary" style="flex:1;" id="btn-open-logs" ${!isOnline ? 'disabled' : ''}>Riwayat Aktivitas</button>
      </div>
      <div id="server-tool-output" style="margin-top: 10px;"></div>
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

  container.querySelector('#btn-manual-sync').addEventListener('click', async () => {
    const ok = await syncNow();
    if (ok) {
      await renderMoreView(container, { onSynced });
      if (onSynced) await onSynced();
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

  const toolOut = container.querySelector('#server-tool-output');

  container.querySelector('#btn-open-trash').addEventListener('click', async () => {
    toolOut.innerHTML = '<div class="pwa-row-sub">Memuat arsip...</div>';
    try {
      const res = await fetch('/web-api/warehouse/trash', { credentials: 'same-origin', headers: { Accept: 'application/json' } });
      if (res.status === 401) return handleUnauthorized();
      const data = await res.json();
      const items = data.items || [];
      const trans = data.transactions || [];
      if (items.length === 0 && trans.length === 0) {
        toolOut.innerHTML = '<div class="pwa-empty">Tidak ada data terhapus di server.</div>';
        return;
      }
      toolOut.innerHTML = `
        <div class="pwa-list">
          ${items
            .map(
              (it) => `
              <div class="pwa-row pwa-row-static">
                <div class="pwa-row-main">
                  <span class="pwa-row-title">[Barang] ${esc(it.name)}</span>
                  <button type="button" class="btn btn-secondary btn-sm btn-restore" data-type="item" data-uuid="${esc(it.uuid)}">Pulihkan</button>
                </div>
              </div>`
            )
            .join('')}
          ${trans
            .map(
              (tr) => `
              <div class="pwa-row pwa-row-static">
                <div class="pwa-row-main">
                  <span class="pwa-row-title">[Transaksi] ${esc(tr.date)} · ${esc(tr.description)}</span>
                  <button type="button" class="btn btn-secondary btn-sm btn-restore" data-type="transaction" data-uuid="${esc(tr.uuid)}">Pulihkan</button>
                </div>
              </div>`
            )
            .join('')}
        </div>
      `;

      toolOut.querySelectorAll('.btn-restore').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const r = await fetch('/web-api/warehouse/restore', {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
              'Content-Type': 'application/json',
              Accept: 'application/json',
              'X-CSRF-TOKEN': getCsrfToken(),
            },
            body: JSON.stringify({ type: btn.dataset.type, uuid: btn.dataset.uuid }),
          });
          if (r.status === 401) return handleUnauthorized();
          if (r.ok) {
            showToast('Data dipulihkan. Tekan Sync Sekarang untuk mengunduh.');
            btn.closest('.pwa-row')?.remove();
          }
        });
      });
    } catch {
      toolOut.innerHTML = '<div class="pwa-row-sub">Gagal memuat arsip.</div>';
    }
  });

  container.querySelector('#btn-open-logs').addEventListener('click', async () => {
    toolOut.innerHTML = '<div class="pwa-row-sub">Memuat riwayat...</div>';
    try {
      const res = await fetch('/web-api/warehouse/logs?limit=30', { credentials: 'same-origin', headers: { Accept: 'application/json' } });
      if (res.status === 401) return handleUnauthorized();
      const data = await res.json();
      const logs = data.logs || [];
      if (logs.length === 0) {
        toolOut.innerHTML = '<div class="pwa-empty">Belum ada riwayat aktivitas.</div>';
        return;
      }
      toolOut.innerHTML = `
        <div class="pwa-list">
          ${logs
            .map(
              (lg) => `
              <div class="pwa-row pwa-row-static">
                <div class="pwa-row-title">${esc(lg.summary)}</div>
                <div class="pwa-row-sub">${esc(formatDateTime(lg.created_at))} · ${esc(lg.username || '-')}</div>
              </div>`
            )
            .join('')}
        </div>
      `;
    } catch {
      toolOut.innerHTML = '<div class="pwa-row-sub">Gagal memuat riwayat.</div>';
    }
  });
}
