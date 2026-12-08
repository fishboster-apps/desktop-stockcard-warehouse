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

export async function handleUnauthorized() {
  await clearAllData();
  const main = document.getElementById('view-container');
  const nav = document.querySelector('.pwa-bottom-nav');
  const banner = document.getElementById('sync-banner');
  if (banner) banner.hidden = true;
  if (nav) nav.style.display = 'none';
  if (main) {
    main.innerHTML = `
      <div style="background: var(--bg-surface); border: 1px solid var(--border-default); border-radius: 6px; padding: 16px;">
        <h2 style="font-size: 16px; margin: 0 0 8px;">Sesi Tidak Aktif</h2>
        <p style="font-size: 14px; color: var(--text-secondary); margin: 0;">
          Sesi perangkat ini telah berakhir atau diputus dari server. Silakan pindai ulang QR Code dari Pengaturan Server di aplikasi Desktop.
        </p>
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
  if (!navigator.onLine) {
    showToast('Sedang offline. Hubungkan internet untuk sync.');
    return false;
  }

  const btnBanner = document.getElementById('btn-banner-sync');
  if (btnBanner) btnBanner.disabled = true;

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
      await clearDirtyFlags('items', pushData.synced_items || itemBatch.map((x) => x.uuid));
      await clearDirtyFlags('transactions', pushData.synced_transactions || transBatch.map((x) => x.uuid));
    }

    // Pull updates
    const lastSyncAt = await getMeta('last_sync_at');
    const pullUrl = lastSyncAt
      ? `/web-api/sync/pull?since=${encodeURIComponent(lastSyncAt)}`
      : '/web-api/sync/pull';

    const pullRes = await fetch(pullUrl, {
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
    const pulledItems = (pullData.items || []).map((it) => ({ ...it, is_dirty: 0 }));
    const pulledTrans = (pullData.transactions || []).map((tr) => ({ ...tr, is_dirty: 0 }));

    await putMany('items', pulledItems);
    await putMany('transactions', pulledTrans);
    if (pullData.server_time) {
      await setMeta('last_sync_at', pullData.server_time);
    }

    await updateConnectionAndGate();
    showToast('Sinkronisasi selesai');
    return true;
  } catch (err) {
    showToast(err.message || 'Gagal melakukan sinkronisasi');
    return false;
  } finally {
    if (btnBanner) btnBanner.disabled = false;
  }
}
