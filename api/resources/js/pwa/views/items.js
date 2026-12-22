import { formatNumberId, getActiveItemsWithBalance, getCategories, saveItem } from '../store.js';
import { runSaveWithOptionalSync, showToast, updateConnectionAndGate } from '../sync.js';

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

const ICON_CLOSE = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`;

const ICON_SEARCH = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <circle cx="11" cy="11" r="8"></circle>
    <path d="m21 21-4.3-4.3"></path>
  </svg>
`;

const ICON_CHEVRON = `
  <svg class="pwa-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>
`;

export function openItemFormSheet({ existingItem = null, defaultType = 'FINISHED_GOODS', onSaved = null } = {}) {
  const existingSheet = document.getElementById('pwa-sheet-overlay');
  if (existingSheet) existingSheet.remove();

  const isEdit = Boolean(existingItem);
  const currentType = existingItem?.type || defaultType;
  const hasAdvData =
    isEdit &&
    Boolean(
      (existingItem.category && String(existingItem.category).trim()) ||
        (currentType === 'RAW_MATERIAL' && Number(existingItem.latest_price || 0) > 0) ||
        (existingItem.notes && String(existingItem.notes).trim())
    );

  const overlay = document.createElement('div');
  overlay.id = 'pwa-sheet-overlay';
  overlay.className = 'pwa-sheet-overlay';
  overlay.innerHTML = `
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="sheet-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header">
        <h2 class="pwa-sheet-title" id="sheet-title">${isEdit ? 'Ubah Barang' : 'Tambah Barang'}</h2>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup form">
          ${ICON_CLOSE}
        </button>
      </header>
      <form id="item-form" class="pwa-sheet-body">
        <div class="pwa-field">
          <label for="f-type">Tipe Barang</label>
          <select id="f-type" ${isEdit ? 'disabled' : ''}>
            <option value="FINISHED_GOODS" ${currentType === 'FINISHED_GOODS' ? 'selected' : ''}>Produk Jadi</option>
            <option value="RAW_MATERIAL" ${currentType === 'RAW_MATERIAL' ? 'selected' : ''}>Bahan Baku</option>
          </select>
        </div>
        <div class="pwa-field">
          <label for="f-code">Kode Barang</label>
          <input type="text" id="f-code" value="${esc(existingItem?.code)}" placeholder="Opsional">
        </div>
        <div class="pwa-field">
          <label for="f-name">Nama Barang <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="f-name" required value="${esc(existingItem?.name)}" placeholder="Nama barang">
        </div>
        <div class="pwa-field">
          <label for="f-unit">Satuan</label>
          <input type="text" id="f-unit" value="${esc(existingItem?.unit)}" placeholder="pcs, kg, dus, dll">
        </div>

        <div class="pwa-accordion">
          <button type="button" class="pwa-accordion-toggle" id="btn-toggle-adv" aria-expanded="${String(hasAdvData)}">
            <span>Opsi Lanjutan</span>
            ${ICON_CHEVRON}
          </button>
          <div class="pwa-accordion-body" id="adv-section" ${hasAdvData ? '' : 'hidden'}>
            <div class="pwa-field">
              <label for="f-category">Kategori</label>
              <input type="text" id="f-category" value="${esc(existingItem?.category)}" placeholder="Opsional">
            </div>
            <div class="pwa-field" id="wrap-latest-price" ${currentType === 'RAW_MATERIAL' ? '' : 'hidden'}>
              <label for="f-latest-price">Harga Acuan Terakhir (Rp)</label>
              <input type="number" id="f-latest-price" class="num-right" min="0" step="1" value="${esc(existingItem?.latest_price ?? 0)}" inputmode="numeric">
            </div>
            <div class="pwa-field" style="margin-bottom: 0;">
              <label for="f-notes">Catatan</label>
              <textarea id="f-notes" rows="2" placeholder="Catatan tambahan">${esc(existingItem?.notes)}</textarea>
            </div>
          </div>
        </div>
      </form>
      <footer class="pwa-sheet-footer">
        <button type="submit" form="item-form" class="btn btn-primary pwa-btn-block pwa-btn-lg" data-requires-sync-unlocked>Simpan</button>
      </footer>
    </section>
  `;

  document.body.appendChild(overlay);
  const submitBtn = overlay.querySelector('[data-requires-sync-unlocked]');
  if (submitBtn) submitBtn.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);

  let isSubmitting = false;
  const close = () => overlay.remove();
  overlay.querySelector('#sheet-close').addEventListener('click', close);
  overlay.addEventListener('click', (e) => {
    if (e.target === overlay && !isSubmitting) close();
  });

  const typeSelect = overlay.querySelector('#f-type');
  const wrapPrice = overlay.querySelector('#wrap-latest-price');
  typeSelect.addEventListener('change', () => {
    wrapPrice.hidden = typeSelect.value !== 'RAW_MATERIAL';
  });

  const btnAdv = overlay.querySelector('#btn-toggle-adv');
  const advSection = overlay.querySelector('#adv-section');
  btnAdv.addEventListener('click', () => {
    const open = advSection.hidden;
    advSection.hidden = !open;
    btnAdv.setAttribute('aria-expanded', String(open));
  });

  overlay.querySelector('#item-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (isSubmitting || window.__pwaIsSyncing) return;
    if (window.__pwaSyncLocked) {
      showToast('Wajib sync terlebih dahulu sebelum menyimpan perubahan.');
      return;
    }
    const name = overlay.querySelector('#f-name').value.trim();
    if (!name) return;

    const itemType = typeSelect.value;
    const payload = {
      type: itemType,
      code: overlay.querySelector('#f-code').value,
      name,
      unit: overlay.querySelector('#f-unit').value,
      category: overlay.querySelector('#f-category').value,
      latest_price: itemType === 'RAW_MATERIAL' ? overlay.querySelector('#f-latest-price').value : 0,
      notes: overlay.querySelector('#f-notes').value,
    };

    isSubmitting = true;
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = 'Menyimpan...';
    }

    let saveOutcome = null;
    try {
      saveOutcome = await runSaveWithOptionalSync(
        () => saveItem(payload, existingItem?.uuid || null),
        {
          onSyncStart: () => {
            if (submitBtn) {
              submitBtn.disabled = true;
              submitBtn.textContent = 'Menyimpan & sinkron...';
            }
          },
          onSyncEnd: () => {
            if (submitBtn) {
              submitBtn.textContent = 'Simpan';
              submitBtn.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
            }
          },
        }
      );
    } catch (err) {
      showToast(err?.message || 'Gagal menyimpan barang');
      if (submitBtn) {
        submitBtn.textContent = 'Simpan';
        submitBtn.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
      }
      isSubmitting = false;
      return;
    } finally {
      isSubmitting = false;
    }

    close();
    if (saveOutcome?.error?.code === 'auth') return;
    if (onSaved) await onSaved();
  });
}

let searchDebounceTimer = null;

export async function renderItemsView(container, { state, onOpenDetail }) {
  const activeType = state.itemType || 'FINISHED_GOODS';
  const search = state.itemSearch || '';
  const category = state.itemCategory || '';

  const [allTypeItems, categories] = await Promise.all([
    getActiveItemsWithBalance({ type: activeType }),
    getCategories(activeType),
  ]);

  container.innerHTML = `
    <div class="pwa-segmented" role="tablist" aria-label="Tipe barang">
      <button type="button" role="tab" aria-selected="${String(activeType === 'FINISHED_GOODS')}" class="pwa-seg-btn ${activeType === 'FINISHED_GOODS' ? 'is-active' : ''}" data-type="FINISHED_GOODS">Produk Jadi</button>
      <button type="button" role="tab" aria-selected="${String(activeType === 'RAW_MATERIAL')}" class="pwa-seg-btn ${activeType === 'RAW_MATERIAL' ? 'is-active' : ''}" data-type="RAW_MATERIAL">Bahan Baku</button>
    </div>

    <div class="pwa-toolbar">
      <div class="pwa-search-wrap">
        <span class="pwa-search-icon">${ICON_SEARCH}</span>
        <input type="search" id="item-search" aria-label="Cari kode atau nama barang" value="${esc(search)}" placeholder="Cari kode atau nama barang...">
        <button type="button" class="pwa-search-clear" id="btn-clear-search" aria-label="Bersihkan pencarian" ${search ? '' : 'hidden'}>
          ${ICON_CLOSE}
        </button>
      </div>
      <div class="pwa-toolbar-row">
        <select id="item-category" aria-label="Filter Kategori">
          <option value="">Semua Kategori</option>
          ${categories.map((c) => `<option value="${esc(c)}" ${c === category ? 'selected' : ''}>${esc(c)}</option>`).join('')}
        </select>
        <button type="button" class="btn btn-primary pwa-btn-nowrap" id="btn-add-item" data-requires-sync-unlocked>+ Tambah</button>
      </div>
      <div class="pwa-submeta" id="item-count-meta"></div>
    </div>

    <div class="pwa-list" id="item-list"></div>
  `;

  const listEl = container.querySelector('#item-list');
  const metaEl = container.querySelector('#item-count-meta');
  const searchInput = container.querySelector('#item-search');
  const clearBtn = container.querySelector('#btn-clear-search');
  const catSelect = container.querySelector('#item-category');

  const renderItemList = () => {
    const q = (state.itemSearch || '').trim().toLowerCase();
    const cat = state.itemCategory || '';
    const isFiltered = Boolean(q || cat);

    const filtered = allTypeItems.filter((it) => {
      if (cat && (it.category || '') !== cat) return false;
      if (q) {
        const hay = `${it.code || ''} ${it.name || ''}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    if (metaEl) {
      metaEl.textContent = isFiltered
        ? `${filtered.length} dari ${allTypeItems.length} item`
        : `Total: ${allTypeItems.length} item`;
    }

    if (clearBtn) {
      clearBtn.hidden = !searchInput.value;
    }

    if (filtered.length === 0) {
      listEl.innerHTML = isFiltered
        ? `
          <div class="pwa-empty">
            <div>Tidak ada barang yang cocok dengan filter ini.</div>
            <button type="button" class="btn btn-secondary btn-sm" id="btn-reset-filter" style="margin-top: 10px;">Reset Filter</button>
          </div>
        `
        : `<div class="pwa-empty">Belum ada barang pada daftar ini.</div>`;

      listEl.querySelector('#btn-reset-filter')?.addEventListener('click', () => {
        state.itemSearch = '';
        state.itemCategory = '';
        searchInput.value = '';
        catSelect.value = '';
        renderItemList();
        searchInput.focus();
      });
      return;
    }

    listEl.innerHTML = filtered
      .map((it) => {
        const balClass = it.balance < 0 ? 'is-negative' : it.balance === 0 ? 'is-zero' : '';
        const meta = [it.code || '-', it.category].filter(Boolean).join(' · ');
        const unitHtml = it.unit ? ` <span class="pwa-unit">${esc(it.unit)}</span>` : '';
        return `
          <button type="button" class="pwa-row pwa-item-card" data-uuid="${esc(it.uuid)}">
            <div class="pwa-item-info">
              <div class="pwa-item-name">${esc(it.name)}</div>
              <div class="pwa-row-sub pwa-truncate">${esc(meta)}</div>
            </div>
            <div class="pwa-item-bal ${balClass}">
              ${formatNumberId(it.balance)}${unitHtml}
            </div>
          </button>
        `;
      })
      .join('');

    listEl.querySelectorAll('.pwa-row').forEach((row) => {
      row.addEventListener('click', () => onOpenDetail(row.dataset.uuid));
    });
  };

  renderItemList();

  container.querySelectorAll('.pwa-seg-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.itemType = btn.dataset.type;
      state.itemCategory = '';
      renderItemsView(container, { state, onOpenDetail });
    });
  });

  searchInput.addEventListener('input', () => {
    state.itemSearch = searchInput.value;
    if (clearBtn) clearBtn.hidden = !searchInput.value;
    clearTimeout(searchDebounceTimer);
    searchDebounceTimer = setTimeout(renderItemList, 120);
  });

  clearBtn.addEventListener('click', () => {
    state.itemSearch = '';
    searchInput.value = '';
    clearBtn.hidden = true;
    clearTimeout(searchDebounceTimer);
    renderItemList();
    searchInput.focus();
  });

  catSelect.addEventListener('change', () => {
    state.itemCategory = catSelect.value;
    renderItemList();
  });

  container.querySelector('#btn-add-item').addEventListener('click', () => {
    openItemFormSheet({
      defaultType: activeType,
      onSaved: () => renderItemsView(container, { state, onOpenDetail }),
    });
  });

  await updateConnectionAndGate();
}
