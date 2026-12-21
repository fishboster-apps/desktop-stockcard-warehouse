import {
  clearAllData,
  clearDirtyFlags,
  getDirtyCount,
  getDirtyRecords,
  getMeta,
  putMany,
  setMeta,
} from './db.js';

const BATCH_SIZE = 100;

function getCsrfToken() {
  return document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || '';
}

export function showToast(message) {
  const toast = document.getElementById('pwa-toast');
  if (!toast) return;
  toast.textContent = message;
  toast.hidden = false;
  clearTimeout(window.__pwaToastTimer);
  window.__pwaToastTimer = setTimeout(() => {
    toast.hidden = true;
  }, 2000);
}

const ICON_SHIELD_OFF = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m2 2 20 20"></path>
    <path d="M5 5a1 1 0 0 0-1 1v7c0 5 3.5 7.5 7.67 8.94a1 1 0 0 0 .67.01c2.35-.82 4.48-1.97 5.9-3.71"></path>
    <path d="M9.309 3.652A12.252 12.252 0 0 0 11.24 2.28a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1v7a9.784 9.784 0 0 1-.08 1.264"></path>
  </svg>
`;

export async function handleUnauthorized() {
  await clearAllData();
  const main = document.getElementById('view-container');
  const nav = document.querySelector('.pwa-bottom-nav');
  const banner = document.getElementById('sync-banner');
  const topbarActions = document.querySelector('.pwa-topbar-actions');
  const topbarTitle = document.getElementById('topbar-warehouse');
  const pwaMain = document.getElementById('pwa-main');

  if (banner) banner.hidden = true;
  if (nav) nav.style.display = 'none';
  if (topbarActions) topbarActions.style.display = 'none';
  if (topbarTitle) topbarTitle.textContent = 'Kartu Stok';
  if (pwaMain) pwaMain.classList.add('is-unauth');

  if (main) {
    main.innerHTML = `
      <div class="pwa-unauth-wrap">
        <section class="pwa-card pwa-unauth-card" aria-labelledby="session-expired-title">
          <div class="pwa-unauth-icon">${ICON_SHIELD_OFF}</div>
          <h1 class="pwa-unauth-title" id="session-expired-title">Sesi Tidak Aktif</h1>
          <p class="pwa-unauth-text">
            Sesi perangkat ini telah berakhir atau diputus dari server. Silakan pindai ulang QR Code dari Pengaturan Server di aplikasi Desktop.
          </p>
          <div class="pwa-unauth-note">
            Untuk keamanan, akses hanya dapat dibuka melalui QR Code baru dari Desktop.
          </div>
        </section>
      </div>
    `;
  }
}

export async function updateConnectionAndGate() {
  const isOnline = navigator.onLine;
  const dirtyCount = await getDirtyCount();
  const chip = document.getElementById('status-chip');
  const statusText = document.getElementById('status-text');
  const banner = document.getElementById('sync-banner');
  const bannerText = document.getElementById('sync-banner-text');
  const topbarSyncBtn = document.getElementById('btn-topbar-sync');
  const isSyncing = Boolean(window.__pwaIsSyncing);

  if (topbarSyncBtn) {
    topbarSyncBtn.classList.toggle('has-dirty', dirtyCount > 0);
    topbarSyncBtn.classList.toggle('is-syncing', isSyncing);
    topbarSyncBtn.disabled = !isOnline || isSyncing;
    topbarSyncBtn.title = !isOnline
      ? 'Offline — tidak dapat sinkron'
      : isSyncing
        ? 'Sedang menyinkronkan...'
        : dirtyCount > 0
          ? `Sinkronkan (${dirtyCount} perubahan belum dikirim)`
          : 'Sinkronkan data';
  }

  if (chip && statusText) {
    if (!isOnline) {
      chip.classList.add('is-warn');
      statusText.textContent = dirtyCount > 0 ? `Offline • Belum sync: ${dirtyCount}` : 'Offline';
    } else if (dirtyCount > 0) {
      chip.classList.add('is-warn');
      statusText.textContent = `Belum sync: ${dirtyCount}`;
    } else {
      chip.classList.remove('is-warn');
      statusText.textContent = 'Online';
    }
  }

  const mustSync = isOnline && dirtyCount > 0;
  window.__pwaSyncLocked = mustSync;

  if (banner && bannerText) {
    banner.hidden = !mustSync;
    if (mustSync) {
      bannerText.textContent = `Koneksi internet tersedia dan ada ${dirtyCount} perubahan lokal belum dikirim. Tekan Sync Sekarang untuk melanjutkan.`;
    }
  }

  document.querySelectorAll('[data-requires-sync-unlocked]').forEach((el) => {
    el.disabled = mustSync;
  });

  return { isOnline, dirtyCount, mustSync };
}

export async function syncNow() {
  if (window.__pwaIsSyncing) return false;
  if (!navigator.onLine) {
    showToast('Sedang offline. Hubungkan internet untuk sync.');
    return false;
  }

  window.__pwaIsSyncing = true;
  const btnBanner = document.getElementById('btn-banner-sync');
  const btnTopbar = document.getElementById('btn-topbar-sync');
  if (btnBanner) btnBanner.disabled = true;
  if (btnTopbar) {
    btnTopbar.disabled = true;
    btnTopbar.classList.add('is-syncing');
  }

  try {
    const dirtyItems = await getDirtyRecords('items');
    const dirtyTrans = await getDirtyRecords('transactions');

    // Push in batches of max 100
    for (let i = 0; i < Math.max(dirtyItems.length, dirtyTrans.length); i += BATCH_SIZE) {
      const itemBatch = dirtyItems.slice(i, i + BATCH_SIZE).map(({ is_dirty, ...rest }) => rest);
      const transBatch = dirtyTrans.slice(i, i + BATCH_SIZE).map(({ is_dirty, ...rest }) => rest);

      if (itemBatch.length === 0 && transBatch.length === 0) break;

      const pushRes = await fetch('/web-api/sync/push', {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
          'X-CSRF-TOKEN': getCsrfToken(),
        },
        body: JSON.stringify({ items: itemBatch, transactions: transBatch }),
      });

      if (pushRes.status === 401) {
        await handleUnauthorized();
        return false;
      }

      if (!pushRes.ok) {
        throw new Error(`Push gagal (${pushRes.status})`);
      }

      const pushData = await pushRes.json();
      const syncedItemUuids = Array.isArray(pushData.synced_item_uuids) ? pushData.synced_item_uuids : [];
      const syncedTransUuids = Array.isArray(pushData.synced_transaction_uuids)
        ? pushData.synced_transaction_uuids
        : [];
      await clearDirtyFlags('items', syncedItemUuids);
      await clearDirtyFlags('transactions', syncedTransUuids);
    }

    // Pull updates across all pages before advancing last_sync_at
    const lastSyncAt = await getMeta('last_sync_at');
    let itemsPage = 1;
    let transactionsPage = 1;
    let firstServerTime = null;
    let hasMore = true;

    while (hasMore) {
      const params = new URLSearchParams({
        items_page: String(itemsPage),
        transactions_page: String(transactionsPage),
        per_page: String(BATCH_SIZE),
      });
      if (lastSyncAt) {
        params.set('since', lastSyncAt);
      }

      const pullRes = await fetch(`/web-api/sync/pull?${params.toString()}`, {
        method: 'GET',
        credentials: 'same-origin',
        headers: { Accept: 'application/json' },
      });

      if (pullRes.status === 401) {
        await handleUnauthorized();
        return false;
      }

      if (!pullRes.ok) {
        throw new Error(`Pull gagal (${pullRes.status})`);
      }

      const pullData = await pullRes.json();
      if (!firstServerTime && pullData.server_time) {
        firstServerTime = pullData.server_time;
      }

      const pulledItems = (pullData.items || []).map((it) => ({ ...it, is_dirty: 0 }));
      const pulledTrans = (pullData.transactions || []).map((tr) => ({ ...tr, is_dirty: 0 }));

      await putMany('items', pulledItems);
      await putMany('transactions', pulledTrans);

      hasMore = Boolean(pullData.has_more);
      if (hasMore) {
        itemsPage += 1;
        transactionsPage += 1;
      }
    }

    if (firstServerTime) {
      await setMeta('last_sync_at', firstServerTime);
    }

    await updateConnectionAndGate();
    showToast('Sinkronisasi selesai');
    return true;
  } catch (err) {
    showToast(err.message || 'Gagal melakukan sinkronisasi');
    return false;
  } finally {
    window.__pwaIsSyncing = false;
    if (btnBanner) btnBanner.disabled = false;
    if (btnTopbar) {
      btnTopbar.classList.remove('is-syncing');
      btnTopbar.disabled = !navigator.onLine;
    }
    await updateConnectionAndGate();
  }
}
