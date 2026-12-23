import { getMeta, openDb, setMeta } from './db.js';
import { getBulkGroupTransactions } from './store.js';
import { handleUnauthorized, syncNow, updateConnectionAndGate } from './sync.js';
import { renderBulkView } from './views/bulk.js';
import { renderBulkGroupDetailView, renderBulkHistoryView } from './views/bulk_history.js';
import { renderDetailView } from './views/detail.js';
import { renderItemsView } from './views/items.js';
import { renderMoreView } from './views/more.js';
import { renderSummaryView } from './views/summary.js';

const appState = {
  activeTab: 'items',
  activeItemUuid: null,
  showBulkHistory: false,
  activeBulkGroupUuid: null,
  bulkGroupFrom: 'history', // 'history' | 'item'
  editBulkGroupUuid: null,
  editBulkRemovedUuids: [],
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

async function startEditBulkGroup(groupUuid) {
  const rows = await getBulkGroupTransactions(groupUuid);
  if (!rows.length) return;
  const first = rows[0];
  const isRaw = first.item_type === 'RAW_MATERIAL';
  const isIn = Number(first.in_qty) > 0;
  appState.editBulkGroupUuid = groupUuid;
  appState.editBulkRemovedUuids = [];
  appState.bulkMode = isIn ? 'IN' : 'OUT';
  appState.bulkItemType = first.item_type || 'FINISHED_GOODS';
  appState.bulkDate = first.date || new Date().toISOString().slice(0, 10);
  appState.bulkDesc = first.description || '';
  appState.bulkDist = isRaw ? '' : first.distribution || '';
  appState.bulkShowAdv = rows.some((r) => (r.notes && String(r.notes).trim()) || (isRaw && Number(r.unit_price || 0) > 0));
  appState.bulkRows = rows.map((r) => ({
    uuid: r.uuid,
    item_uuid: r.item_uuid,
    batch_no: r.batch_no || '',
    exp: isRaw ? r.exp || '' : '',
    qty: String(isIn ? r.in_qty : r.out_qty),
    notes: r.notes || '',
    unit_price: isRaw ? String(r.unit_price ?? 0) : '',
    priceTouched: isRaw && Number(r.unit_price || 0) > 0,
  }));
  appState.activeBulkGroupUuid = null;
  appState.showBulkHistory = false;
  await renderCurrentView();
}

async function renderCurrentView() {
  const container = document.getElementById('view-container');
  if (!container) return;

  if (appState.editBulkGroupUuid) {
    await renderBulkView(container, {
      state: appState,
      onEditCancel: async () => {
        appState.activeBulkGroupUuid = appState.activeBulkGroupUuid || null;
        appState.showBulkHistory = true;
        await renderCurrentView();
      },
      onEditDone: async (groupUuid) => {
        appState.activeBulkGroupUuid = groupUuid;
        appState.showBulkHistory = false;
        await renderCurrentView();
      },
    });
    return;
  }

  if (appState.activeBulkGroupUuid) {
    await renderBulkGroupDetailView(container, {
      bulkGroupUuid: appState.activeBulkGroupUuid,
      state: appState,
      onBack: async () => {
        appState.activeBulkGroupUuid = null;
        if (appState.bulkGroupFrom === 'item' && appState.activeItemUuid) {
          appState.showBulkHistory = false;
        } else {
          appState.showBulkHistory = true;
        }
        await renderCurrentView();
      },
      onEdit: async (groupUuid) => {
        await startEditBulkGroup(groupUuid);
      },
      onDeleted: async () => {
        appState.activeBulkGroupUuid = null;
        if (appState.bulkGroupFrom === 'item' && appState.activeItemUuid) {
          appState.showBulkHistory = false;
        } else {
          appState.showBulkHistory = true;
        }
        await renderCurrentView();
      },
    });
    return;
  }

  if (appState.showBulkHistory) {
    await renderBulkHistoryView(container, {
      state: appState,
      onBack: async () => {
        appState.showBulkHistory = false;
        await renderCurrentView();
      },
      onOpenGroup: async (groupUuid) => {
        appState.bulkGroupFrom = 'history';
        appState.activeBulkGroupUuid = groupUuid;
        await renderCurrentView();
      },
    });
    return;
  }

  if (appState.activeItemUuid) {
    await renderDetailView(container, {
      itemUuid: appState.activeItemUuid,
      state: appState,
      onBack: async () => {
        appState.activeItemUuid = null;
        await renderCurrentView();
      },
      onOpenBulkGroup: async (groupUuid) => {
        appState.bulkGroupFrom = 'item';
        appState.activeBulkGroupUuid = groupUuid;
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
      await renderBulkView(container, {
        state: appState,
        onOpenHistory: async () => {
          appState.showBulkHistory = true;
          await renderCurrentView();
        },
      });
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
      appState.showBulkHistory = false;
      appState.activeBulkGroupUuid = null;
      appState.editBulkGroupUuid = null;
      appState.editBulkRemovedUuids = [];
      await renderCurrentView();
    });
  });
});
