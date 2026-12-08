import { formatNumberId, getActiveItemsWithBalance, getCategories, saveItem } from '../store.js';
import { showToast, updateConnectionAndGate } from '../sync.js';

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export function openItemFormSheet({ existingItem = null, defaultType = 'FINISHED_GOODS', onSaved = null } = {}) {
  const existingSheet = document.getElementById('pwa-sheet-overlay');
  if (existingSheet) existingSheet.remove();

  const isEdit = Boolean(existingItem);
  const currentType = existingItem?.type || defaultType;

  const overlay = document.createElement('div');
  overlay.id = 'pwa-sheet-overlay';
  overlay.className = 'pwa-sheet-overlay';
  overlay.innerHTML = `
    <div class="pwa-sheet" role="dialog" aria-modal="true">
      <div class="pwa-sheet-header">
        <h2 class="pwa-sheet-title">${isEdit ? 'Ubah Barang' : 'Tambah Barang'}</h2>
        <button type="button" class="btn btn-secondary btn-sm" id="sheet-close">Tutup</button>
      </div>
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
          <label for="f-name">Nama Barang *</label>
          <input type="text" id="f-name" required value="${esc(existingItem?.name)}" placeholder="Nama barang">
        </div>
        <div class="pwa-field">
          <label for="f-unit">Satuan</label>
          <input type="text" id="f-unit" value="${esc(existingItem?.unit)}" placeholder="pcs, kg, dus, dll">
        </div>

        <button type="button" class="pwa-collapse-btn" id="btn-toggle-adv" aria-expanded="false">
          ▶ Opsi Lanjutan
        </button>
        <div id="adv-section" hidden>
          <div class="pwa-field">
            <label for="f-category">Kategori</label>
            <input type="text" id="f-category" value="${esc(existingItem?.category)}" placeholder="Opsional">
          </div>
          <div class="pwa-field" id="wrap-latest-price" ${currentType === 'RAW_MATERIAL' ? '' : 'hidden'}>
            <label for="f-latest-price">Harga Acuan Terakhir (Rp)</label>
            <input type="number" id="f-latest-price" class="num-right" min="0" step="1" value="${esc(existingItem?.latest_price ?? 0)}" inputmode="numeric">
          </div>
          <div class="pwa-field">
            <label for="f-notes">Catatan</label>
            <textarea id="f-notes" placeholder="Catatan tambahan">${esc(existingItem?.notes)}</textarea>
          </div>
        </div>

        <div class="pwa-sheet-footer">
          <button type="submit" class="btn btn-primary" style="width: 100%;" data-requires-sync-unlocked>Simpan</button>
        </div>
      </form>
    </div>
  `;

  document.body.appendChild(overlay);

  const close = () => overlay.remove();
  overlay.querySelector('#sheet-close').addEventListener('click', close);
  overlay.addEventListener('click', (e) => {
    if (e.target === overlay) close();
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
    btnAdv.textContent = open ? '▼ Opsi Lanjutan' : '▶ Opsi Lanjutan';
  });

  overlay.querySelector('#item-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const name = overlay.querySelector('#f-name').value.trim();
    if (!name) return;

    await saveItem(
      {
        type: typeSelect.value,
        code: overlay.querySelector('#f-code').value,
        name,
        unit: overlay.querySelector('#f-unit').value,
        category: overlay.querySelector('#f-category').value,
        latest_price: overlay.querySelector('#f-latest-price').value,
        notes: overlay.querySelector('#f-notes').value,
      },
      existingItem?.uuid || null
    );

    await updateConnectionAndGate();
    showToast(isEdit ? 'Barang diperbarui' : 'Barang disimpan');
    close();
    if (onSaved) await onSaved();
  });
}

export async function renderItemsView(container, { state, onOpenDetail }) {
  const activeType = state.itemType || 'FINISHED_GOODS';
  const search = state.itemSearch || '';
  const category = state.itemCategory || '';

  const [items, categories] = await Promise.all([
    getActiveItemsWithBalance({ type: activeType, search, category }),
    getCategories(activeType),
  ]);

  container.innerHTML = `
    <div class="pwa-segmented" role="tablist">
      <button type="button" class="pwa-seg-btn ${activeType === 'FINISHED_GOODS' ? 'is-active' : ''}" data-type="FINISHED_GOODS">Produk Jadi</button>
      <button type="button" class="pwa-seg-btn ${activeType === 'RAW_MATERIAL' ? 'is-active' : ''}" data-type="RAW_MATERIAL">Bahan Baku</button>
    </div>

    <div class="pwa-toolbar">
      <input type="search" id="item-search" value="${esc(search)}" placeholder="Cari kode atau nama barang...">
      <div class="pwa-toolbar-row">
        <select id="item-category" aria-label="Filter Kategori">
          <option value="">Semua Kategori</option>
          ${categories.map((c) => `<option value="${esc(c)}" ${c === category ? 'selected' : ''}>${esc(c)}</option>`).join('')}
        </select>
        <button type="button" class="btn btn-primary" id="btn-add-item" data-requires-sync-unlocked>+ Tambah Item</button>
      </div>
      <div class="pwa-submeta">
        <span>Total: ${items.length} item</span>
      </div>
    </div>

    <div class="pwa-list" id="item-list">
      ${
        items.length === 0
          ? `<div class="pwa-empty">Belum ada barang pada daftar ini.</div>`
          : items
              .map((it) => {
                const isNeg = it.balance < 0;
                const meta = [it.code || '-', it.category].filter(Boolean).join(' · ');
                return `
                  <button type="button" class="pwa-row" data-uuid="${esc(it.uuid)}">
                    <div class="pwa-row-main">
                      <span class="pwa-row-title">${esc(it.name)}</span>
                      <span class="pwa-row-value ${isNeg ? 'is-negative' : ''}">
                        ${formatNumberId(it.balance)} ${esc(it.unit || '')}
                      </span>
                    </div>
                    <div class="pwa-row-sub">${esc(meta)}</div>
                  </button>
                `;
              })
              .join('')
      }
    </div>
  `;

  container.querySelectorAll('.pwa-seg-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.itemType = btn.dataset.type;
      state.itemCategory = '';
      renderItemsView(container, { state, onOpenDetail });
    });
  });

  const searchInput = container.querySelector('#item-search');
  searchInput.addEventListener('input', () => {
    state.itemSearch = searchInput.value;
    renderItemsView(container, { state, onOpenDetail });
  });

  const catSelect = container.querySelector('#item-category');
  catSelect.addEventListener('change', () => {
    state.itemCategory = catSelect.value;
    renderItemsView(container, { state, onOpenDetail });
  });

  container.querySelector('#btn-add-item').addEventListener('click', () => {
    openItemFormSheet({
      defaultType: activeType,
      onSaved: () => renderItemsView(container, { state, onOpenDetail }),
    });
  });

  container.querySelectorAll('#item-list .pwa-row').forEach((row) => {
    row.addEventListener('click', () => onOpenDetail(row.dataset.uuid));
  });

  await updateConnectionAndGate();
}
