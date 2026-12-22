import { getMeta, openDb, setMeta } from './db.js';
import { handleUnauthorized, syncNow, updateConnectionAndGate } from './sync.js';
import { renderBulkView } from './views/bulk.js';
import { renderDetailView } from './views/detail.js';
import { renderItemsView } from './views/items.js';
import { renderMoreView } from './views/more.js';
import { renderSummaryView } from './views/summary.js';

const appState = {
  activeTab: 'items',
  activeItemUuid: null,
  itemType: 'FINISHED_GOODS',
  itemSearch: '',
  itemCategory: '',
};

async function loadSessionInfo() {
  const titleEl = document.getElementById('topbar-warehouse');
  const cachedWarehouse = await getMeta('warehouse_info');
  if (cachedWarehouse && titleEl) {
    titleEl.textContent = cachedWarehouse.name || cachedWarehouse.code || 'Kartu Stok';
  }

  if (!navigator.onLine) return;

  try {
    const res = await fetch('/web-api/session', {
      credentials: 'same-origin',
      headers: { Accept: 'application/json' },
    });

    if (res.status === 401) {
      await handleUnauthorized();
      return;
    }

    if (res.ok) {
      const data = await res.json();
      if (data.warehouse) {
        await setMeta('warehouse_info', data.warehouse);
        if (titleEl) {
          titleEl.textContent = data.warehouse.name || data.warehouse.code || 'Kartu Stok';
        }
      }
      await setMeta('session_info', {
        username: data.user?.username || '-',
        expires_at: data.expires_at || null,
      });
    }
  } catch {
    // Tetap gunakan cache lokal jika jaringan gagal
  }
}

async function renderCurrentView() {
  const container = document.getElementById('view-container');
  if (!container) return;

  if (appState.activeItemUuid) {
    await renderDetailView(container, {
      itemUuid: appState.activeItemUuid,
      state: appState,
      onBack: async () => {
        appState.activeItemUuid = null;
        await renderCurrentView();
      },
    });
    return;
  }

  const openDetail = async (uuid) => {
    appState.activeItemUuid = uuid;
    await renderCurrentView();
  };

  switch (appState.activeTab) {
    case 'items':
      await renderItemsView(container, { state: appState, onOpenDetail: openDetail });
      break;
    case 'bulk':
      await renderBulkView(container, { state: appState });
      break;
    case 'summary':
      await renderSummaryView(container, { state: appState, onOpenDetail: openDetail });
      break;
    case 'more':
      await renderMoreView(container, { onSynced: renderCurrentView });
      break;
  }
}

document.addEventListener('DOMContentLoaded', async () => {
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    window.__pwaInstallPrompt = e;
    if (appState.activeTab === 'more' && !appState.activeItemUuid) {
      renderCurrentView();
    }
  });

  window.addEventListener('appinstalled', () => {
    window.__pwaInstallPrompt = null;
    localStorage.setItem('pwa_install_dismissed', '1');
    if (appState.activeTab === 'more' && !appState.activeItemUuid) {
      renderCurrentView();
    }
  });

  await openDb();
  await loadSessionInfo();
  await updateConnectionAndGate();
  await renderCurrentView();

  window.addEventListener('online', () => updateConnectionAndGate());
  window.addEventListener('offline', () => updateConnectionAndGate());

  const btnBannerSync = document.getElementById('btn-banner-sync');
  if (btnBannerSync) {
    btnBannerSync.addEventListener('click', async () => {
      const ok = await syncNow({ mode: 'manual' });
      if (ok) await renderCurrentView();
    });
  }

  const btnTopbarSync = document.getElementById('btn-topbar-sync');
  if (btnTopbarSync) {
    btnTopbarSync.addEventListener('click', async () => {
      const ok = await syncNow({ mode: 'manual' });
      if (ok) await renderCurrentView();
    });
  }

  const navItems = document.querySelectorAll('.pwa-nav-item');
  navItems.forEach((btn) => {
    btn.addEventListener('click', async () => {
      navItems.forEach((el) => el.classList.remove('is-active'));
      btn.classList.add('is-active');
      appState.activeTab = btn.dataset.tab;
      appState.activeItemUuid = null;
      await renderCurrentView();
    });
  });
});
