import {
  formatCurrencyId,
  formatNumberId,
  getActiveItemsWithBalance,
  getBulkGroups,
  getBulkGroupTransactions,
  saveBulkTransactions,
  softDeleteBulkGroup,
  updateBulkGroup,
} from '../store.js';
import { runSaveWithOptionalSync, showToast, updateConnectionAndGate } from '../sync.js';

function formatDateIdShort(dateStr) {
  const m = String(dateStr || '').match(/^(\d{4})-(\d{2})-(\d{2})$/);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : String(dateStr || '');
}

const BULK_HISTORY_PAGE_SIZE = 30;

const ICON_HISTORY = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M3 12a9 9 0 1 0 3-6.7L3 8"></path>
    <path d="M3 3v5h5"></path>
    <path d="M12 7v5l3 2"></path>
  </svg>
`;

const ICON_CLOSE_SHEET = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`;

export async function openBulkGroupDetailSheet({ bulkGroupUuid, onChanged = null, onBackToHistory = null } = {}) {
  const existingSheet = document.getElementById('pwa-sheet-overlay');
  if (existingSheet) existingSheet.remove();

  const rows = await getBulkGroupTransactions(bulkGroupUuid);
  const first = rows[0] || null;
  const isRaw = first?.item_type === 'RAW_MATERIAL';
  const isIn = first ? Number(first.in_qty) > 0 : true;
  const totalValue = isRaw ? rows.reduce((sum, r) => sum + (Number(r.total_price) || 0), 0) : 0;

  const overlay = document.createElement('div');
  overlay.id = 'pwa-sheet-overlay';
  overlay.className = 'pwa-sheet-overlay';
  overlay.innerHTML = `
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="bulk-detail-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header pwa-sheet-header-top">
        <div class="pwa-sheet-head-meta">
          <div class="pwa-sheet-title-row">
            <h2 class="pwa-sheet-title" id="bulk-detail-title">Detail Rombongan</h2>
            ${first ? `<span class="pwa-pill ${isIn ? 'is-in' : 'is-out'}">${isIn ? 'Masuk' : 'Keluar'}</span>` : ''}
          </div>
          ${
            first
              ? `<div class="pwa-row-sub pwa-tabular">${esc(formatDateIdShort(first.date))} · ${esc(first.description)}${first.created_by_username ? ` · Oleh: ${esc(first.created_by_username)}` : ''}</div>`
              : ''
          }
        </div>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup">
          ${ICON_CLOSE_SHEET}
        </button>
      </header>
      <div class="pwa-sheet-body">
        ${
          rows.length === 0
            ? '<div class="pwa-empty">Rombongan ini sudah tidak memiliki baris aktif.</div>'
            : `
          ${
            isRaw && totalValue > 0
              ? `<div class="pwa-submeta pwa-tabular" style="margin-bottom: 8px;">Total nilai: <strong>${formatCurrencyId(totalValue)}</strong></div>`
              : ''
          }
          <div class="pwa-list">
            ${rows
              .map((r) => {
                const qty = Number(r.in_qty) > 0 ? r.in_qty : r.out_qty;
                const unit = r.item_unit ? ` ${r.item_unit}` : '';
                const sub = [
                  r.batch_no ? `Batch: ${r.batch_no}` : '',
                  isRaw && r.exp ? `Exp: ${r.exp}` : !isRaw && r.distribution ? `Distribusi: ${r.distribution}` : '',
                ]
                  .filter(Boolean)
                  .join(' · ');
                return `
                  <div class="pwa-row pwa-item-card" style="cursor: default;">
                    <div class="pwa-item-info">
                      <div class="pwa-item-name">${esc(r.item_name)}</div>
                      ${sub ? `<div class="pwa-row-sub">${esc(sub)}</div>` : ''}
                    </div>
                    <div class="pwa-item-bal pwa-tabular">
                      ${formatNumberId(qty)}<span class="pwa-unit">${esc(unit)}</span>
                    </div>
                  </div>
                `;
              })
              .join('')}
          </div>
        `
        }
      </div>
      <footer class="pwa-sheet-footer" style="display: flex; gap: 8px;">
        ${onBackToHistory ? `<button type="button" class="btn btn-secondary" id="btn-bulk-back">Kembali</button>` : ''}
        ${
          rows.length > 0
            ? `<button type="button" class="btn btn-danger pwa-btn-block" id="btn-del-bulk-group" data-requires-sync-unlocked>Hapus Rombongan (${rows.length})</button>`
            : `<button type="button" class="btn btn-secondary pwa-btn-block" id="btn-bulk-close-empty">Tutup</button>`
        }
      </footer>
    </section>
  `;

  document.body.appendChild(overlay);
  const close = () => overlay.remove();
  overlay.querySelector('#sheet-close').addEventListener('click', close);
  overlay.querySelector('#btn-bulk-close-empty')?.addEventListener('click', close);
  overlay.addEventListener('click', (e) => {
    if (e.target === overlay && !window.__pwaIsSyncing) close();
  });
  overlay.querySelector('#btn-bulk-back')?.addEventListener('click', () => {
    close();
    onBackToHistory();
  });

  const btnDelGroup = overlay.querySelector('#btn-del-bulk-group');
  if (btnDelGroup) {
    btnDelGroup.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
    btnDelGroup.addEventListener('click', async () => {
      if (window.__pwaIsSyncing || window.__pwaSyncLocked) return;
      if (!confirm(`Hapus ${rows.length} transaksi dari rombongan ini?`)) return;
      btnDelGroup.disabled = true;
      btnDelGroup.textContent = 'Menyimpan...';
      let outcome = null;
      try {
        outcome = await runSaveWithOptionalSync(() => softDeleteBulkGroup(bulkGroupUuid), {
          onSyncStart: () => {
            btnDelGroup.disabled = true;
            btnDelGroup.textContent = 'Menyimpan & sinkron...';
          },
          onSyncEnd: () => {
            btnDelGroup.textContent = `Hapus Rombongan (${rows.length})`;
            btnDelGroup.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
          },
        });
      } catch (err) {
        showToast(err?.message || 'Gagal menghapus rombongan');
        btnDelGroup.textContent = `Hapus Rombongan (${rows.length})`;
        btnDelGroup.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
        return;
      }
      close();
      if (outcome?.error?.code === 'auth') return;
      if (onChanged) await onChanged();
    });
  }
}

export async function openBulkHistorySheet({ onChanged = null } = {}) {
  const existingSheet = document.getElementById('pwa-sheet-overlay');
  if (existingSheet) existingSheet.remove();

  let filterDir = 'ALL';
  let filterType = 'ALL';
  let visibleLimit = BULK_HISTORY_PAGE_SIZE;

  const overlay = document.createElement('div');
  overlay.id = 'pwa-sheet-overlay';
  overlay.className = 'pwa-sheet-overlay';
  overlay.innerHTML = `
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="bulk-hist-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header">
        <h2 class="pwa-sheet-title" id="bulk-hist-title">Riwayat Input Massal</h2>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup">
          ${ICON_CLOSE_SHEET}
        </button>
      </header>
      <div class="pwa-sheet-body">
        <div class="pwa-toolbar-row" style="margin-bottom: 8px;">
          <select id="bh-dir" aria-label="Filter arah">
            <option value="ALL">Semua Arah</option>
            <option value="IN">Masuk</option>
            <option value="OUT">Keluar</option>
          </select>
          <select id="bh-type" aria-label="Filter tipe">
            <option value="ALL">Semua Tipe</option>
            <option value="FINISHED_GOODS">Produk Jadi</option>
            <option value="RAW_MATERIAL">Bahan Baku</option>
          </select>
        </div>
        <div id="bh-meta" class="pwa-submeta pwa-tabular" style="margin-bottom: 8px;"></div>
        <div id="bh-list" class="pwa-list"></div>
        <div id="bh-more-wrap" style="margin-top: 10px;"></div>
      </div>
    </section>
  `;

  document.body.appendChild(overlay);
  const close = () => overlay.remove();
  overlay.querySelector('#sheet-close').addEventListener('click', close);
  overlay.addEventListener('click', (e) => {
    if (e.target === overlay) close();
  });

  const metaEl = overlay.querySelector('#bh-meta');
  const listEl = overlay.querySelector('#bh-list');
  const moreWrap = overlay.querySelector('#bh-more-wrap');
  const renderGroups = async () => {
    const groups = await getBulkGroups({ direction: filterDir, type: filterType });
    if (groups.length === 0) {
      metaEl.textContent = '';
      listEl.innerHTML = '<div class="pwa-empty">Belum ada riwayat input massal.</div>';
      moreWrap.innerHTML = '';
      return;
    }

    const total = groups.length;
    const shown = groups.slice(0, Math.min(visibleLimit, total));
    const remaining = Math.max(0, total - shown.length);
    const nextBatch = Math.min(BULK_HISTORY_PAGE_SIZE, remaining);

    metaEl.textContent =
      remaining > 0
        ? `Menampilkan ${shown.length} dari ${total} rombongan`
        : `Menampilkan ${total} rombongan`;

    listEl.innerHTML = shown
      .map((g) => {
        const isIn = g.direction === 'IN';
        const isRaw = g.item_type === 'RAW_MATERIAL';
        const metaParts = [
          formatDateIdShort(g.date),
          isRaw ? 'Bahan Baku' : 'Produk Jadi',
          `${g.item_count} item`,
          g.created_by_username ? `Oleh: ${g.created_by_username}` : '',
        ].filter(Boolean);
        return `
          <button type="button" class="pwa-row pwa-item-card" data-group-uuid="${esc(g.bulk_group_uuid)}">
            <div class="pwa-item-info">
              <div class="pwa-item-name">${esc(g.description || 'Input Massal')}</div>
              <div class="pwa-row-sub pwa-tabular">${esc(metaParts.join(' · '))}</div>
              ${isRaw && g.total_value > 0 ? `<div class="pwa-row-sub pwa-tabular">${formatCurrencyId(g.total_value)}</div>` : ''}
            </div>
            <span class="pwa-pill ${isIn ? 'is-in' : 'is-out'}">${isIn ? 'Masuk' : 'Keluar'}</span>
          </button>
        `;
      })
      .join('');

    if (remaining > 0) {
      moreWrap.innerHTML = `
        <button type="button" class="btn btn-secondary pwa-btn-block pwa-tabular" id="btn-bh-load-more">
          Muat ${nextBatch} lagi (sisa ${remaining})
        </button>
      `;
      moreWrap.querySelector('#btn-bh-load-more').addEventListener('click', () => {
        visibleLimit += BULK_HISTORY_PAGE_SIZE;
        renderGroups();
      });
    } else if (total > BULK_HISTORY_PAGE_SIZE) {
      moreWrap.innerHTML = `<div class="pwa-submeta pwa-tabular" style="text-align: center;">Semua ${total} rombongan ditampilkan</div>`;
    } else {
      moreWrap.innerHTML = '';
    }

    listEl.querySelectorAll('[data-group-uuid]').forEach((btn) => {
      btn.addEventListener('click', () => {
        openBulkGroupDetailSheet({
          bulkGroupUuid: btn.dataset.groupUuid,
          onChanged,
          onBackToHistory: () => openBulkHistorySheet({ onChanged }),
        });
      });
    });
  };

  overlay.querySelector('#bh-dir').addEventListener('change', (e) => {
    filterDir = e.target.value;
    visibleLimit = BULK_HISTORY_PAGE_SIZE;
    renderGroups();
  });
  overlay.querySelector('#bh-type').addEventListener('change', (e) => {
    filterType = e.target.value;
    visibleLimit = BULK_HISTORY_PAGE_SIZE;
    renderGroups();
  });

  await renderGroups();
}

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function todayDateStr() {
  return new Date().toISOString().slice(0, 10);
}

function createEmptyRow() {
  return {
    item_uuid: '',
    batch_no: '',
    exp: '',
    qty: '',
    notes: '',
    unit_price: '',
    priceTouched: false,
  };
}

const ICON_CLOSE = `
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`;

const ICON_CHEVRON = `
  <svg class="pwa-chevron" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>
`;

function rowHasAnyInput(r) {
  return Boolean(
    r.item_uuid ||
      String(r.batch_no || '').trim() ||
      String(r.exp || '').trim() ||
      String(r.qty || '').trim() ||
      String(r.notes || '').trim() ||
      r.priceTouched
  );
}

function hasHiddenDraft(rows, isRaw) {
  return rows.some(
    (r) => String(r.notes || '').trim() !== '' || (isRaw && r.priceTouched)
  );
}

const ICON_BACK_BULK = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m12 19-7-7 7-7"></path>
    <path d="M19 12H5"></path>
  </svg>
`;

export async function renderBulkView(
  container,
  { state, onOpenHistory = null, onEditDone = null, onEditCancel = null } = {}
) {
  const isEditing = Boolean(state.editBulkGroupUuid);
  const mode = state.bulkMode || 'IN'; // 'IN' | 'OUT'
  const itemType = state.bulkItemType || state.itemType || 'FINISHED_GOODS';
  state.bulkItemType = itemType;
  const isRaw = itemType === 'RAW_MATERIAL';

  const dateVal = state.bulkDate || todayDateStr();
  const descVal = state.bulkDesc || '';
  const distVal = state.bulkDist || '';
  const showAdv = Boolean(state.bulkShowAdv);

  if (!state.bulkRows || state.bulkRows.length === 0) {
    state.bulkRows = [createEmptyRow()];
  }

  const items = await getActiveItemsWithBalance({ type: itemType });
  const itemMap = new Map(items.map((it) => [it.uuid, it]));
  const filledCount = state.bulkRows.filter((r) => r.item_uuid && Number(r.qty) > 0).length;
  const hiddenDraft = !showAdv && hasHiddenDraft(state.bulkRows, isRaw);

  const updateSaveLabel = () => {
    const btn = container.querySelector('#btn-save-bulk');
    if (!btn) return;
    const count = state.bulkRows.filter((r) => r.item_uuid && Number(r.qty) > 0).length;
    const modeLabel = mode === 'IN' ? 'Masuk' : 'Keluar';
    if (isEditing) {
      btn.textContent = count > 0 ? `Simpan Perubahan (${count})` : 'Simpan Perubahan';
    } else {
      btn.textContent = count > 0 ? `Simpan Semua · ${modeLabel} (${count})` : `Simpan Semua (${modeLabel})`;
    }
  };

  const updateAdvToggleState = () => {
    const advBtn = container.querySelector('#btn-bulk-adv');
    const advText = container.querySelector('#bulk-adv-text');
    if (!advBtn || !advText) return;
    const draft = !showAdv && hasHiddenDraft(state.bulkRows, isRaw);
    advBtn.classList.toggle('has-draft', draft);
    advText.textContent = draft ? 'Opsi Lanjutan (ada draft)' : 'Opsi Lanjutan';
  };

  container.innerHTML = `
    <div class="pwa-bulk-wrap">
      ${
        isEditing
          ? `
        <div class="pwa-detail-nav">
          <button type="button" class="pwa-back-btn" id="btn-edit-bulk-cancel">
            ${ICON_BACK_BULK}
            <span>Kembali</span>
          </button>
          <span class="pwa-pill ${mode === 'IN' ? 'is-in' : 'is-out'}">${mode === 'IN' ? 'Masuk' : 'Keluar'} · ${isRaw ? 'Bahan Baku' : 'Produk Jadi'}</span>
        </div>
        <h1 class="pwa-detail-title" style="margin-bottom: 4px;">Edit Rombongan</h1>
      `
          : `
        <div class="pwa-segmented" role="tablist" aria-label="Tipe barang">
          <button type="button" role="tab" aria-selected="${String(!isRaw)}" class="pwa-seg-btn ${!isRaw ? 'is-active' : ''}" data-item-type="FINISHED_GOODS">Produk Jadi</button>
          <button type="button" role="tab" aria-selected="${String(isRaw)}" class="pwa-seg-btn ${isRaw ? 'is-active' : ''}" data-item-type="RAW_MATERIAL">Bahan Baku</button>
        </div>
      `
      }

      <section class="pwa-card pwa-bulk-header-card" aria-label="Informasi umum transaksi massal">
        ${
          !isEditing
            ? `
          <div class="pwa-field">
            <label>Arah Transaksi</label>
            <div class="pwa-bulk-top-bar" style="margin-bottom: 0;">
              <div class="pwa-segmented" role="tablist" aria-label="Jenis transaksi massal" style="flex: 1;">
                <button type="button" role="tab" aria-selected="${String(mode === 'IN')}" class="pwa-seg-btn ${mode === 'IN' ? 'is-active is-in' : ''}" data-mode="IN">Masuk</button>
                <button type="button" role="tab" aria-selected="${String(mode === 'OUT')}" class="pwa-seg-btn ${mode === 'OUT' ? 'is-active is-out' : ''}" data-mode="OUT">Keluar</button>
              </div>
              <button type="button" class="pwa-icon-btn pwa-bulk-history-btn" id="btn-bulk-history" title="Riwayat Input Massal" aria-label="Riwayat Input Massal">
                ${ICON_HISTORY}
              </button>
            </div>
          </div>
        `
            : ''
        }
        <div class="pwa-field">
          <label for="m-date">Tanggal <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="date" id="m-date" value="${esc(dateVal)}" class="pwa-tabular">
        </div>
        <div class="pwa-field" ${isRaw ? 'style="margin-bottom: 0;"' : ''}>
          <label for="m-desc">Keterangan Umum <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="m-desc" value="${esc(descVal)}" placeholder="Misal: Penerimaan Supplier / Produksi">
        </div>
        ${
          !isRaw
            ? `
          <div class="pwa-field" style="margin-bottom: 0;">
            <label for="m-dist-header">Distribusi</label>
            <input type="text" id="m-dist-header" value="${esc(distVal)}" placeholder="Opsional (berlaku semua baris)">
          </div>
        `
            : ''
        }
      </section>

      <div class="pwa-bulk-adv-bar">
        <button type="button" class="pwa-bulk-adv-btn ${showAdv ? 'is-open' : ''} ${hiddenDraft ? 'has-draft' : ''}" id="btn-bulk-adv" aria-expanded="${String(showAdv)}">
          <span id="bulk-adv-text">${hiddenDraft ? 'Opsi Lanjutan (ada draft)' : 'Opsi Lanjutan'}</span>
          ${ICON_CHEVRON}
        </button>
        <span class="pwa-row-sub">${isRaw ? 'Catatan & Harga' : 'Catatan'}</span>
      </div>

      <div id="bulk-rows">
        ${state.bulkRows
          .map((row, idx) => {
            const selectedItem = itemMap.get(row.item_uuid);
            const qtyLabel = selectedItem?.unit ? `Jumlah (${esc(selectedItem.unit)})` : 'Jumlah';
            const priceVal = row.priceTouched
              ? row.unit_price
              : selectedItem
                ? selectedItem.latest_price ?? 0
                : '';

            return `
              <article class="pwa-card pwa-bulk-card" data-idx="${idx}">
                <header class="pwa-bulk-head">
                  <strong>Barang #${idx + 1}</strong>
                  ${
                    state.bulkRows.length > 1
                      ? `<button type="button" class="pwa-bulk-remove btn-remove-row" data-idx="${idx}" aria-label="Hapus Barang #${idx + 1}">${ICON_CLOSE}</button>`
                      : ''
                  }
                </header>

                <div class="pwa-field">
                  <label for="m-item-${idx}">Nama Barang <span class="pwa-req" aria-hidden="true">*</span></label>
                  <select id="m-item-${idx}" class="m-item" data-idx="${idx}">
                    <option value="">-- Pilih ${isRaw ? 'Bahan Baku' : 'Produk Jadi'} --</option>
                    ${items
                      .map(
                        (it) =>
                          `<option value="${esc(it.uuid)}" ${it.uuid === row.item_uuid ? 'selected' : ''}>${esc(it.name)} (${esc(it.unit || '-')})</option>`
                      )
                      .join('')}
                  </select>
                </div>

                ${
                  isRaw
                    ? `
                  <div class="pwa-field-row">
                    <div class="pwa-field">
                      <label for="m-batch-${idx}">No. Batch</label>
                      <input type="text" id="m-batch-${idx}" class="m-batch" data-idx="${idx}" value="${esc(row.batch_no)}" placeholder="Opsional">
                    </div>
                    <div class="pwa-field">
                      <label for="m-exp-${idx}">Expired (Exp)</label>
                      <input type="text" id="m-exp-${idx}" class="m-exp" data-idx="${idx}" value="${esc(row.exp)}" placeholder="Opsional">
                    </div>
                  </div>
                `
                    : `
                  <div class="pwa-field">
                    <label for="m-batch-${idx}">No. Batch</label>
                    <input type="text" id="m-batch-${idx}" class="m-batch" data-idx="${idx}" value="${esc(row.batch_no)}" placeholder="Opsional">
                  </div>
                `
                }

                <div class="pwa-field" ${showAdv ? '' : 'style="margin-bottom: 0;"'}>
                  <label for="m-qty-${idx}">${qtyLabel} <span class="pwa-req" aria-hidden="true">*</span></label>
                  <input type="number" id="m-qty-${idx}" class="num-right m-qty" data-idx="${idx}" min="0.01" step="any" value="${esc(row.qty)}" placeholder="0" inputmode="decimal">
                </div>

                ${
                  showAdv
                    ? `
                  <div class="pwa-bulk-adv-fields">
                    ${
                      isRaw
                        ? `
                      <div class="pwa-field">
                        <label for="m-price-${idx}">Harga Satuan (Rp)</label>
                        <input type="number" id="m-price-${idx}" class="num-right m-price" data-idx="${idx}" min="0" step="1" value="${esc(priceVal)}" placeholder="0" inputmode="numeric">
                      </div>
                    `
                        : ''
                    }
                    <div class="pwa-field" style="margin-bottom: 0;">
                      <label for="m-notes-${idx}">Catatan</label>
                      <input type="text" id="m-notes-${idx}" class="m-notes" data-idx="${idx}" value="${esc(row.notes)}" placeholder="Opsional">
                    </div>
                  </div>
                `
                    : ''
                }
              </article>
            `;
          })
          .join('')}
      </div>

      <button type="button" class="btn pwa-btn-dashed pwa-btn-block" id="btn-add-row" data-requires-sync-unlocked>
        + Tambah Barang
      </button>
    </div>

    <div class="pwa-bulk-footer">
      <button type="button" class="btn ${mode === 'IN' ? 'btn-in' : 'btn-out'} pwa-btn-block pwa-btn-lg" id="btn-save-bulk" data-requires-sync-unlocked>
        ${filledCount > 0 ? `Simpan Semua · ${mode === 'IN' ? 'Masuk' : 'Keluar'} (${filledCount})` : `Simpan Semua (${mode === 'IN' ? 'Masuk' : 'Keluar'})`}
      </button>
    </div>
  `;

  container.querySelectorAll('[data-mode]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.bulkMode = btn.dataset.mode;
      renderBulkView(container, { state });
    });
  });

  container.querySelectorAll('[data-item-type]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const nextType = btn.dataset.itemType;
      if (nextType === itemType) return;
      if (state.bulkRows.some(rowHasAnyInput)) {
        if (!confirm('Ganti tipe barang akan mengosongkan baris saat ini. Lanjutkan?')) return;
      }
      state.bulkItemType = nextType;
      state.bulkRows = [createEmptyRow()];
      state.bulkDist = '';
      renderBulkView(container, { state });
    });
  });

  container.querySelector('#m-date').addEventListener('change', (e) => {
    state.bulkDate = e.target.value;
  });

  container.querySelector('#m-desc').addEventListener('input', (e) => {
    state.bulkDesc = e.target.value;
  });

  const distHeader = container.querySelector('#m-dist-header');
  if (distHeader) {
    distHeader.addEventListener('input', (e) => {
      state.bulkDist = e.target.value;
    });
  }

  container.querySelector('#btn-bulk-adv').addEventListener('click', () => {
    state.bulkShowAdv = !showAdv;
    renderBulkView(container, { state });
  });

  container.querySelectorAll('.m-item').forEach((sel) => {
    sel.addEventListener('change', () => {
      const idx = Number(sel.dataset.idx);
      state.bulkRows[idx].item_uuid = sel.value;
      const it = itemMap.get(sel.value);
      state.bulkRows[idx].unit_price = it && isRaw ? String(it.latest_price ?? 0) : '';
      state.bulkRows[idx].priceTouched = false;
      renderBulkView(container, { state });
    });
  });

  container.querySelectorAll('.m-batch').forEach((inp) => {
    inp.addEventListener('input', () => {
      state.bulkRows[Number(inp.dataset.idx)].batch_no = inp.value;
    });
  });

  container.querySelectorAll('.m-exp').forEach((inp) => {
    inp.addEventListener('input', () => {
      state.bulkRows[Number(inp.dataset.idx)].exp = inp.value;
    });
  });

  container.querySelectorAll('.m-qty').forEach((inp) => {
    inp.addEventListener('input', () => {
      state.bulkRows[Number(inp.dataset.idx)].qty = inp.value;
      updateSaveLabel();
    });
  });

  container.querySelectorAll('.m-price').forEach((inp) => {
    inp.addEventListener('input', () => {
      const idx = Number(inp.dataset.idx);
      state.bulkRows[idx].unit_price = inp.value;
      state.bulkRows[idx].priceTouched = true;
      updateAdvToggleState();
    });
  });

  container.querySelectorAll('.m-notes').forEach((inp) => {
    inp.addEventListener('input', () => {
      state.bulkRows[Number(inp.dataset.idx)].notes = inp.value;
      updateAdvToggleState();
    });
  });

  container.querySelectorAll('.btn-remove-row').forEach((btn) => {
    btn.addEventListener('click', () => {
      const idx = Number(btn.dataset.idx);
      const removed = state.bulkRows[idx];
      if (isEditing && removed && removed.uuid) {
        if (!Array.isArray(state.editBulkRemovedUuids)) state.editBulkRemovedUuids = [];
        state.editBulkRemovedUuids.push(removed.uuid);
      }
      state.bulkRows.splice(idx, 1);
      renderBulkView(container, { state, onOpenHistory, onEditDone, onEditCancel });
    });
  });

  const btnEditCancel = container.querySelector('#btn-edit-bulk-cancel');
  if (btnEditCancel) {
    btnEditCancel.addEventListener('click', () => {
      state.editBulkGroupUuid = null;
      state.editBulkRemovedUuids = [];
      state.bulkRows = [createEmptyRow()];
      state.bulkDesc = '';
      state.bulkDist = '';
      state.bulkShowAdv = false;
      onEditCancel?.();
    });
  }

  const btnBulkHistory = container.querySelector('#btn-bulk-history');
  if (btnBulkHistory) {
    btnBulkHistory.addEventListener('click', () => {
      if (onOpenHistory) {
        onOpenHistory();
      } else {
        openBulkHistorySheet({ onChanged: () => renderBulkView(container, { state, onOpenHistory }) });
      }
    });
  }

  const btnAddRow = container.querySelector('#btn-add-row');
  const btnSaveBulk = container.querySelector('#btn-save-bulk');
  let isSubmitting = false;

  btnAddRow.addEventListener('click', () => {
    if (isSubmitting || window.__pwaIsSyncing) return;
    state.bulkRows.push(createEmptyRow());
    renderBulkView(container, { state });
  });

  btnSaveBulk.addEventListener('click', async () => {
    if (isSubmitting || window.__pwaIsSyncing) return;
    if (window.__pwaSyncLocked) {
      showToast('Wajib sync terlebih dahulu sebelum menyimpan perubahan.');
      return;
    }

    const desc = (state.bulkDesc || '').trim();
    if (!desc) {
      showToast('Keterangan umum wajib diisi');
      return;
    }

    const validDrafts = state.bulkRows.filter((r) => r.item_uuid && Number(r.qty) > 0);
    if (validDrafts.length === 0) {
      showToast('Pilih minimal 1 barang dengan jumlah > 0');
      return;
    }

    const includeAdv = Boolean(state.bulkShowAdv);
    if (!includeAdv && hasHiddenDraft(validDrafts, isRaw)) {
      if (!confirm('Opsi Lanjutan mati. Catatan/Harga tidak akan ikut disimpan. Tetap simpan?')) {
        return;
      }
    }

    const validRows = validDrafts.map((r) => ({
      uuid: r.uuid || null,
      direction: mode,
      item_uuid: r.item_uuid,
      date: state.bulkDate || todayDateStr(),
      description: desc,
      batch_no: r.batch_no,
      distribution: isRaw ? '' : state.bulkDist || '',
      exp: isRaw ? r.exp : '',
      notes: includeAdv ? r.notes : isEditing ? r.notes : '',
      in_qty: mode === 'IN' ? Number(r.qty) : 0,
      out_qty: mode === 'OUT' ? Number(r.qty) : 0,
      unit_price: isRaw
        ? includeAdv && r.priceTouched && r.unit_price !== ''
          ? Number(r.unit_price)
          : isEditing && r.unit_price !== ''
            ? Number(r.unit_price)
            : undefined
        : 0,
    }));

    const editingGroupUuid = state.editBulkGroupUuid;
    const removedUuids = Array.isArray(state.editBulkRemovedUuids) ? [...state.editBulkRemovedUuids] : [];

    isSubmitting = true;
    btnSaveBulk.disabled = true;
    btnAddRow.disabled = true;
    btnSaveBulk.textContent = 'Menyimpan...';

    let savedCount = 0;
    let saveOutcome = null;
    try {
      saveOutcome = await runSaveWithOptionalSync(
        async () => {
          if (editingGroupUuid) {
            savedCount = await updateBulkGroup(editingGroupUuid, {
              date: state.bulkDate || todayDateStr(),
              description: desc,
              distribution: isRaw ? '' : state.bulkDist || '',
              rows: validRows,
              removedUuids,
            });
          } else {
            savedCount = await saveBulkTransactions(validRows);
          }
          state.editBulkGroupUuid = null;
          state.editBulkRemovedUuids = [];
          state.bulkRows = [createEmptyRow()];
          state.bulkDesc = '';
          state.bulkDist = '';
          state.bulkShowAdv = false;
          return savedCount;
        },
        {
          onSyncStart: () => {
            btnSaveBulk.disabled = true;
            btnAddRow.disabled = true;
            btnSaveBulk.textContent = 'Menyimpan & sinkron...';
          },
          onSyncEnd: () => {
            updateSaveLabel();
            const locked = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
            btnSaveBulk.disabled = locked;
            btnAddRow.disabled = locked;
          },
        }
      );
    } catch (err) {
      showToast(err?.message || 'Gagal menyimpan transaksi massal');
      updateSaveLabel();
      const locked = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
      btnSaveBulk.disabled = locked;
      btnAddRow.disabled = locked;
      return;
    } finally {
      isSubmitting = false;
    }

    if (saveOutcome?.offline) {
      showToast(`${savedCount} transaksi tersimpan lokal (offline)`);
    } else if (saveOutcome && !saveOutcome.synced && !saveOutcome.queued && saveOutcome.error?.code !== 'auth') {
      if (saveOutcome.error?.code === 'validation') {
        showToast(`${savedCount} transaksi tersimpan lokal. ${saveOutcome.error.message}`);
      } else {
        showToast(`${savedCount} transaksi tersimpan lokal. Gagal kirim ke server`);
      }
    }

    if (saveOutcome?.error?.code === 'auth') return;
    if (editingGroupUuid && onEditDone) {
      await onEditDone(editingGroupUuid);
      return;
    }
    renderBulkView(container, { state, onOpenHistory });
  });

  await updateConnectionAndGate();
}
