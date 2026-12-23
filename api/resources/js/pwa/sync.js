import {
  clearAllData,
  clearDirtyFlags,
  commitAtomic,
  getDirtyCount,
  getDirtyRecords,
  getMeta,
  setMeta,
} from './db.js';

const BATCH_SIZE = 100;
const PUSH_BATCH_PACING_MS = 180;
const SYNC_LOG_META_KEY = 'sync_logs';
const MAX_SYNC_LOGS = 10;
const SINCE_OVERLAP_SECONDS = 2;
export const AUTO_SYNC_TIMEOUT_MS = 10000;
export const MANUAL_SYNC_TIMEOUT_MS = 15000;

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

let needsFollowupSync = false;
let beforeUnloadAttached = false;

function handleBeforeUnload(event) {
  if (!window.__pwaIsSyncing) return;
  event.preventDefault();
  event.returnValue = '';
}

function setBeforeUnloadGuard(active) {
  if (typeof window === 'undefined' || !window.addEventListener) return;
  if (active && !beforeUnloadAttached) {
    window.addEventListener('beforeunload', handleBeforeUnload);
    beforeUnloadAttached = true;
  } else if (!active && beforeUnloadAttached) {
    window.removeEventListener('beforeunload', handleBeforeUnload);
    beforeUnloadAttached = false;
  }
}

export function shiftSinceBack(isoString, seconds = SINCE_OVERLAP_SECONDS) {
  if (!isoString) return null;
  const ms = Date.parse(isoString);
  if (Number.isNaN(ms)) return isoString;
  return new Date(ms - seconds * 1000).toISOString();
}

export async function getSyncLogs() {
  try {
    const logs = await getMeta(SYNC_LOG_META_KEY);
    return Array.isArray(logs) ? logs : [];
  } catch {
    return [];
  }
}

async function appendSyncLog(entry) {
  try {
    const current = await getSyncLogs();
    const next = [{ at: new Date().toISOString(), ...entry }, ...current].slice(0, MAX_SYNC_LOGS);
    await setMeta(SYNC_LOG_META_KEY, next);
  } catch {
    // Jangan ganggu siklus sync bila pencatatan log lokal gagal
  }
}

function getCsrfToken() {
  return document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || '';
}

export async function fetchWithTimeout(url, options = {}, timeoutMs = MANUAL_SYNC_TIMEOUT_MS) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (err) {
    if (err && err.name === 'AbortError') {
      const timeoutErr = new Error(`Koneksi timeout (${Math.round(timeoutMs / 1000)} detik).`);
      timeoutErr.code = 'timeout';
      timeoutErr.retryable = true;
      timeoutErr.status = null;
      throw timeoutErr;
    }
    const netErr = new Error('Koneksi jaringan gagal. Periksa internet Anda.');
    netErr.code = 'network';
    netErr.retryable = true;
    netErr.status = null;
    throw netErr;
  } finally {
    clearTimeout(timer);
  }
}

function extractValidationMessage(data, fallback) {
  if (data && data.errors && typeof data.errors === 'object') {
    const firstKey = Object.keys(data.errors)[0];
    const firstVal = firstKey ? data.errors[firstKey] : null;
    if (Array.isArray(firstVal) && firstVal[0]) {
      return `${firstKey}: ${firstVal[0]}`;
    }
  }
  if (data && typeof data.message === 'string' && data.message.trim() !== '') {
    return data.message.trim();
  }
  return fallback;
}

async function classifyHttpError(res, phaseLabel) {
  let body = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }

  const status = res.status;
  if (status === 401 || status === 403) {
    const err = new Error(`Sesi tidak aktif (${status}). Silakan scan ulang QR.`);
    err.code = 'auth';
    err.status = status;
    err.retryable = false;
    return err;
  }

  if (status === 422) {
    const detail = extractValidationMessage(body, `Data ditolak server (${phaseLabel} 422).`);
    const err = new Error(detail);
    err.code = 'validation';
    err.status = status;
    err.retryable = false;
    return err;
  }

  if (status === 429) {
    const err = new Error('Server sedang sibuk (429). Data lokal tetap aman.');
    err.code = 'rate_limit';
    err.status = status;
    err.retryable = true;
    return err;
  }

  const err = new Error(
    status >= 500
      ? `Server bermasalah (${status}). Data lokal tetap aman.`
      : `${phaseLabel} gagal (${status}).`
  );
  err.code = status >= 500 ? 'server' : 'http';
  err.status = status;
  err.retryable = status >= 500;
  return err;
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
  const dirtyCount = await getDirtyCount();
  const hasUnsyncedData = dirtyCount > 0;

  if (!hasUnsyncedData) {
    await clearAllData();
  }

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

  const descHtml = hasUnsyncedData
    ? `Ada <strong>${dirtyCount} data lokal aman</strong> belum terkirim; scan ulang QR untuk melanjutkan.`
    : 'Sesi perangkat ini telah berakhir atau diputus dari server. Silakan pindai ulang QR Code dari Pengaturan Server di aplikasi Desktop.';

  if (main) {
    main.innerHTML = `
      <div class="pwa-unauth-wrap">
        <section class="pwa-card pwa-unauth-card" aria-labelledby="session-expired-title">
          <div class="pwa-unauth-icon">${ICON_SHIELD_OFF}</div>
          <h1 class="pwa-unauth-title" id="session-expired-title">Sesi Tidak Aktif</h1>
          <p class="pwa-unauth-text">
            ${descHtml}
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
    } else if (isSyncing) {
      chip.classList.remove('is-warn');
      statusText.textContent = 'Sinkron...';
    } else if (dirtyCount > 0) {
      chip.classList.add('is-warn');
      statusText.textContent = `Belum sync: ${dirtyCount}`;
    } else {
      chip.classList.remove('is-warn');
      statusText.textContent = 'Online';
    }
  }

  const lastSyncAt = await getMeta('last_sync_at');
  const mustSync = isOnline && dirtyCount > 0 && !isSyncing;
  const needsInitialSync = isOnline && !lastSyncAt && dirtyCount === 0 && !isSyncing;
  window.__pwaSyncLocked = mustSync;

  if (banner && bannerText) {
    banner.hidden = !(mustSync || needsInitialSync);
    if (mustSync) {
      bannerText.textContent = `Koneksi internet tersedia dan ada ${dirtyCount} perubahan lokal belum dikirim. Tekan Sync Sekarang untuk melanjutkan.`;
    } else if (needsInitialSync) {
      bannerText.textContent = 'Perangkat baru — tekan Sync Sekarang untuk memuat data gudang.';
    }
  }

  document.querySelectorAll('[data-requires-sync-unlocked]').forEach((el) => {
    el.disabled = mustSync || isSyncing;
  });

  return { isOnline, dirtyCount, mustSync, needsInitialSync, isSyncing };
}

async function runSingleSyncCycle({ mode = 'manual', onStatus = null } = {}) {
  const timeoutMs = mode === 'auto' ? AUTO_SYNC_TIMEOUT_MS : MANUAL_SYNC_TIMEOUT_MS;
  let pushedCount = 0;
  let pulledCount = 0;

  try {
    const dirtyItems = await getDirtyRecords('items');
    const dirtyTrans = await getDirtyRecords('transactions');

    // 1. Push seluruh batch ITEMS terlebih dulu (menghindari error FK transaksi baru)
    for (let i = 0; i < dirtyItems.length; i += BATCH_SIZE) {
      const itemBatch = dirtyItems.slice(i, i + BATCH_SIZE).map(({ is_dirty, ...rest }) => rest);
      if (itemBatch.length === 0) break;

      onStatus?.('Menyinkronkan barang...');
      const pushRes = await fetchWithTimeout(
        '/web-api/sync/push',
        {
          method: 'POST',
          credentials: 'same-origin',
          headers: {
            'Content-Type': 'application/json',
            Accept: 'application/json',
            'X-CSRF-TOKEN': getCsrfToken(),
          },
          body: JSON.stringify({ items: itemBatch, transactions: [] }),
        },
        timeoutMs
      );

      if (pushRes.status === 401 || pushRes.status === 403) {
        const authErr = await classifyHttpError(pushRes, 'Push');
        await appendSyncLog({
          mode,
          pushed: pushedCount,
          pulled: 0,
          status: 'error',
          code: pushRes.status,
          message: authErr.message,
        });
        await handleUnauthorized();
        return { ok: false, abortFollowup: true, error: authErr };
      }

      if (!pushRes.ok) {
        throw await classifyHttpError(pushRes, 'Push');
      }

      const pushData = await pushRes.json();
      const syncedItemUuids = Array.isArray(pushData.synced_item_uuids) ? pushData.synced_item_uuids : [];
      await clearDirtyFlags('items', syncedItemUuids);
      pushedCount += syncedItemUuids.length;
      if (i + BATCH_SIZE < dirtyItems.length) {
        await sleep(PUSH_BATCH_PACING_MS);
      }
    }

    // 2. Push seluruh batch TRANSACTIONS setelah semua ITEMS selesai
    for (let i = 0; i < dirtyTrans.length; i += BATCH_SIZE) {
      const transBatch = dirtyTrans.slice(i, i + BATCH_SIZE).map(({ is_dirty, ...rest }) => rest);
      if (transBatch.length === 0) break;

      onStatus?.('Menyinkronkan transaksi...');
      const pushRes = await fetchWithTimeout(
        '/web-api/sync/push',
        {
          method: 'POST',
          credentials: 'same-origin',
          headers: {
            'Content-Type': 'application/json',
            Accept: 'application/json',
            'X-CSRF-TOKEN': getCsrfToken(),
          },
          body: JSON.stringify({ items: [], transactions: transBatch }),
        },
        timeoutMs
      );

      if (pushRes.status === 401 || pushRes.status === 403) {
        const authErr = await classifyHttpError(pushRes, 'Push');
        await appendSyncLog({
          mode,
          pushed: pushedCount,
          pulled: 0,
          status: 'error',
          code: pushRes.status,
          message: authErr.message,
        });
        await handleUnauthorized();
        return { ok: false, abortFollowup: true, error: authErr };
      }

      if (!pushRes.ok) {
        throw await classifyHttpError(pushRes, 'Push');
      }

      const pushData = await pushRes.json();
      const syncedTransUuids = Array.isArray(pushData.synced_transaction_uuids)
        ? pushData.synced_transaction_uuids
        : [];
      await clearDirtyFlags('transactions', syncedTransUuids);
      pushedCount += syncedTransUuids.length;
      if (i + BATCH_SIZE < dirtyTrans.length) {
        await sleep(PUSH_BATCH_PACING_MS);
      }
    }

    // 3. Pull: Initial pull (!lastSyncAt) commit per halaman; Delta pull buffer atomik semua halaman
    const lastSyncAt = await getMeta('last_sync_at');
    const isInitialPull = !lastSyncAt;
    const pullSince = shiftSinceBack(lastSyncAt, SINCE_OVERLAP_SECONDS);
    let itemsPage = 1;
    let transactionsPage = 1;
    let firstServerTime = null;
    let hasMore = true;
    const allPulledItems = [];
    const allPulledTrans = [];
    const statusTextEl = document.getElementById('status-text');

    while (hasMore) {
      const pageLabel = `Memuat data... hal. ${itemsPage}`;
      onStatus?.(pageLabel);
      if (statusTextEl && (itemsPage > 1 || isInitialPull)) {
        statusTextEl.textContent = pageLabel;
      }

      const params = new URLSearchParams({
        items_page: String(itemsPage),
        transactions_page: String(transactionsPage),
        per_page: String(BATCH_SIZE),
      });
      if (pullSince) {
        params.set('since', pullSince);
      }

      const pullRes = await fetchWithTimeout(
        `/web-api/sync/pull?${params.toString()}`,
        {
          method: 'GET',
          credentials: 'same-origin',
          headers: { Accept: 'application/json' },
        },
        timeoutMs
      );

      if (pullRes.status === 401 || pullRes.status === 403) {
        const authErr = await classifyHttpError(pullRes, 'Pull');
        await appendSyncLog({
          mode,
          pushed: pushedCount,
          pulled: pulledCount,
          status: 'error',
          code: pullRes.status,
          message: authErr.message,
        });
        await handleUnauthorized();
        return { ok: false, abortFollowup: true, error: authErr };
      }

      if (!pullRes.ok) {
        throw await classifyHttpError(pullRes, 'Pull');
      }

      const pullData = await pullRes.json();
      if (!firstServerTime && pullData.server_time) {
        firstServerTime = pullData.server_time;
      }

      const pulledItems = (pullData.items || []).map((it) => ({ ...it, is_dirty: 0 }));
      const pulledTrans = (pullData.transactions || []).map((tr) => ({
        ...tr,
        bulk_group_uuid: tr.bulk_group_uuid || null,
        created_by_username: tr.username || tr.created_by_username || null,
        is_dirty: 0,
      }));

      if (isInitialPull) {
        await commitAtomic({ items: pulledItems, transactions: pulledTrans });
        pulledCount += pulledItems.length + pulledTrans.length;
      } else {
        allPulledItems.push(...pulledItems);
        allPulledTrans.push(...pulledTrans);
      }

      hasMore = Boolean(pullData.has_more);
      if (hasMore) {
        itemsPage += 1;
        transactionsPage += 1;
      }
    }

    // 4. Commit hasil pull (delta) + majukan last_sync_at setelah seluruh halaman sukses
    const metaUpdates = firstServerTime ? [{ key: 'last_sync_at', value: firstServerTime }] : [];
    if (isInitialPull) {
      if (metaUpdates.length > 0) {
        await commitAtomic({ meta: metaUpdates });
      }
    } else {
      pulledCount = allPulledItems.length + allPulledTrans.length;
      await commitAtomic({
        items: allPulledItems,
        transactions: allPulledTrans,
        meta: metaUpdates,
      });
    }

    await appendSyncLog({
      mode,
      pushed: pushedCount,
      pulled: pulledCount,
      status: 'ok',
      code: 200,
      message: 'OK',
    });

    return { ok: true, abortFollowup: false, pushed: pushedCount, pulled: pulledCount };
  } catch (err) {
    const code = err?.code || err?.status || 'error';
    const message = err?.message || 'Gagal melakukan sinkronisasi';
    await appendSyncLog({
      mode,
      pushed: pushedCount,
      pulled: pulledCount,
      status: 'error',
      code,
      message,
    });
    const abortFollowup = code === 'auth' || code === 'rate_limit' || code === 'validation';
    return { ok: false, abortFollowup, error: err };
  }
}

export async function syncNowDetailed({ mode = 'manual', onStatus = null, silentToast = false } = {}) {
  if (window.__pwaIsSyncing) {
    needsFollowupSync = true;
    return { ok: false, queued: true };
  }

  if (!navigator.onLine) {
    await appendSyncLog({
      mode,
      pushed: 0,
      pulled: 0,
      status: 'offline',
      code: 'offline',
      message: 'Offline',
    });
    if (!silentToast) {
      showToast('Sedang offline. Hubungkan internet untuk sync.');
    }
    return { ok: false, offline: true };
  }

  window.__pwaIsSyncing = true;
  needsFollowupSync = false;
  setBeforeUnloadGuard(true);

  const btnBanner = document.getElementById('btn-banner-sync');
  const btnTopbar = document.getElementById('btn-topbar-sync');
  if (btnBanner) btnBanner.disabled = true;
  if (btnTopbar) {
    btnTopbar.disabled = true;
    btnTopbar.classList.add('is-syncing');
  }
  await updateConnectionAndGate();

  let lastResult = { ok: false, abortFollowup: false };
  try {
    let currentMode = mode;
    let keepRunning = true;

    while (keepRunning) {
      lastResult = await runSingleSyncCycle({ mode: currentMode, onStatus });
      if (needsFollowupSync && !lastResult.abortFollowup && navigator.onLine) {
        needsFollowupSync = false;
        currentMode = 'auto';
        keepRunning = true;
      } else {
        needsFollowupSync = false;
        keepRunning = false;
      }
    }

    if (!silentToast) {
      if (lastResult.ok) {
        showToast('Sinkronisasi selesai');
      } else if (lastResult.error?.code !== 'auth') {
        showToast(lastResult.error?.message || 'Gagal melakukan sinkronisasi');
      }
    }

    return lastResult;
  } finally {
    window.__pwaIsSyncing = false;
    needsFollowupSync = false;
    setBeforeUnloadGuard(false);
    if (btnBanner) btnBanner.disabled = false;
    if (btnTopbar) {
      btnTopbar.classList.remove('is-syncing');
      btnTopbar.disabled = !navigator.onLine;
    }
    await updateConnectionAndGate();
  }
}

export async function syncNow(options = {}) {
  const res = await syncNowDetailed(options);
  return Boolean(res.ok);
}

export async function runSaveWithOptionalSync(saveFn, { onSyncStart = null, onSyncEnd = null, onStatus = null } = {}) {
  const result = await saveFn();

  if (!navigator.onLine) {
    await updateConnectionAndGate();
    showToast('Tersimpan lokal (offline)');
    return { saved: true, synced: false, offline: true, result };
  }

  onSyncStart?.();
  let syncRes;
  try {
    syncRes = await syncNowDetailed({ mode: 'auto', onStatus, silentToast: true });
  } finally {
    onSyncEnd?.();
  }

  if (syncRes.ok) {
    showToast('Tersimpan & tersinkron');
    return { saved: true, synced: true, offline: false, result };
  }

  if (syncRes.queued) {
    return { saved: true, synced: false, queued: true, offline: false, result };
  }

  if (syncRes.error?.code === 'auth') {
    return { saved: true, synced: false, offline: false, error: syncRes.error, result };
  }

  if (syncRes.error?.code === 'validation') {
    showToast(`Tersimpan lokal. ${syncRes.error.message}`);
  } else {
    showToast('Tersimpan lokal. Gagal kirim ke server');
  }
  return { saved: true, synced: false, offline: false, error: syncRes.error, result };
}
