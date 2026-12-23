import {
  formatCurrencyId,
  formatNumberId,
  getBulkGroups,
  getBulkGroupTransactions,
  softDeleteBulkGroup,
} from '../store.js';
import { runSaveWithOptionalSync, showToast, updateConnectionAndGate } from '../sync.js';

const BULK_HISTORY_PAGE_SIZE = 30;

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function formatDateId(dateStr) {
  const m = String(dateStr || '').match(/^(\d{4})-(\d{2})-(\d{2})$/);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : String(dateStr || '');
}

const ICON_BACK = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m12 19-7-7 7-7"></path>
    <path d="M19 12H5"></path>
  </svg>
`;

const ICON_SEARCH = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <circle cx="11" cy="11" r="8"></circle>
    <path d="m21 21-4.3-4.3"></path>
  </svg>
`;

const ICON_CLOSE = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`;

let bulkSearchDebounce = null;

export async function renderBulkHistoryView(container, { state, onBack, onOpenGroup } = {}) {
  const dir = state.bulkHistDir || 'ALL';
  const type = state.bulkHistType || 'ALL';
  const search = state.bulkHistSearch || '';
  if (!Number.isFinite(state.bulkHistVisibleLimit) || state.bulkHistVisibleLimit < BULK_HISTORY_PAGE_SIZE) {
    state.bulkHistVisibleLimit = BULK_HISTORY_PAGE_SIZE;
  }

  const allGroups = await getBulkGroups({ direction: dir, type });

  container.innerHTML = `
    <div class="pwa-detail-nav">
      <button type="button" class="pwa-back-btn" id="btn-bh-back">
        ${ICON_BACK}
        <span>Kembali</span>
      </button>
    </div>

    <section class="pwa-toolbar" aria-label="Filter riwayat input massal">
      <h1 class="pwa-detail-title" style="margin-bottom: 6px;">Riwayat Input Massal</h1>
      <div class="pwa-search-wrap">
        <span class="pwa-search-icon">${ICON_SEARCH}</span>
        <input type="search" id="bh-search" aria-label="Cari keterangan atau penginput" value="${esc(search)}" placeholder="Cari keterangan, distribusi, atau penginput...">
        <button type="button" class="pwa-search-clear" id="btn-bh-clear-search" aria-label="Bersihkan pencarian" ${search ? '' : 'hidden'}>
          ${ICON_CLOSE}
        </button>
      </div>
      <div class="pwa-toolbar-row">
        <select id="bh-dir-filter" aria-label="Filter arah">
          <option value="ALL" ${dir === 'ALL' ? 'selected' : ''}>Semua Arah</option>
          <option value="IN" ${dir === 'IN' ? 'selected' : ''}>Masuk</option>
          <option value="OUT" ${dir === 'OUT' ? 'selected' : ''}>Keluar</option>
        </select>
        <select id="bh-type-filter" aria-label="Filter tipe">
          <option value="ALL" ${type === 'ALL' ? 'selected' : ''}>Semua Tipe</option>
          <option value="FINISHED_GOODS" ${type === 'FINISHED_GOODS' ? 'selected' : ''}>Produk Jadi</option>
          <option value="RAW_MATERIAL" ${type === 'RAW_MATERIAL' ? 'selected' : ''}>Bahan Baku</option>
        </select>
      </div>
      <div class="pwa-submeta pwa-tabular" id="bh-count-meta"></div>
    </section>

    <section class="pwa-list" id="bh-group-list" aria-label="Daftar rombongan massal"></section>
    <div id="bh-load-more-wrap" style="margin-top: 10px;"></div>
  `;

  const searchInput = container.querySelector('#bh-search');
  const clearBtn = container.querySelector('#btn-bh-clear-search');
  const metaEl = container.querySelector('#bh-count-meta');
  const listEl = container.querySelector('#bh-group-list');
  const moreWrap = container.querySelector('#bh-load-more-wrap');

  const renderList = () => {
    const q = (state.bulkHistSearch || '').trim().toLowerCase();
    const filtered = q
      ? allGroups.filter((g) => {
          const hay = `${g.description || ''} ${g.distribution || ''} ${g.created_by_username || ''}`.toLowerCase();
          return hay.includes(q);
        })
      : allGroups;

    if (clearBtn) clearBtn.hidden = !searchInput.value;

    if (filtered.length === 0) {
      metaEl.textContent = '';
      listEl.innerHTML = `<div class="pwa-empty">${q ? 'Tidak ada rombongan yang cocok dengan pencarian.' : 'Belum ada riwayat input massal.'}</div>`;
      moreWrap.innerHTML = '';
      return;
    }

    const total = filtered.length;
    const limit = Math.min(state.bulkHistVisibleLimit || BULK_HISTORY_PAGE_SIZE, total);
    const shown = filtered.slice(0, limit);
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
          formatDateId(g.date),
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

    listEl.querySelectorAll('[data-group-uuid]').forEach((btn) => {
      btn.addEventListener('click', () => onOpenGroup?.(btn.dataset.groupUuid));
    });

    if (remaining > 0) {
      moreWrap.innerHTML = `
        <button type="button" class="btn btn-secondary pwa-btn-block pwa-tabular" id="btn-bh-more">
          Muat ${nextBatch} lagi (sisa ${remaining})
        </button>
      `;
      moreWrap.querySelector('#btn-bh-more').addEventListener('click', () => {
        state.bulkHistVisibleLimit = (state.bulkHistVisibleLimit || BULK_HISTORY_PAGE_SIZE) + BULK_HISTORY_PAGE_SIZE;
        renderList();
      });
    } else if (total > BULK_HISTORY_PAGE_SIZE) {
      moreWrap.innerHTML = `<div class="pwa-submeta pwa-tabular" style="text-align: center;">Semua ${total} rombongan ditampilkan</div>`;
    } else {
      moreWrap.innerHTML = '';
    }
  };

  renderList();

  container.querySelector('#btn-bh-back').addEventListener('click', () => onBack?.());
  container.querySelector('#bh-dir-filter').addEventListener('change', (e) => {
    state.bulkHistDir = e.target.value;
    state.bulkHistVisibleLimit = BULK_HISTORY_PAGE_SIZE;
    renderBulkHistoryView(container, { state, onBack, onOpenGroup });
  });
  container.querySelector('#bh-type-filter').addEventListener('change', (e) => {
    state.bulkHistType = e.target.value;
    state.bulkHistVisibleLimit = BULK_HISTORY_PAGE_SIZE;
    renderBulkHistoryView(container, { state, onBack, onOpenGroup });
  });
  searchInput.addEventListener('input', () => {
    state.bulkHistSearch = searchInput.value;
    state.bulkHistVisibleLimit = BULK_HISTORY_PAGE_SIZE;
    clearTimeout(bulkSearchDebounce);
    bulkSearchDebounce = setTimeout(renderList, 120);
  });
  clearBtn.addEventListener('click', () => {
    state.bulkHistSearch = '';
    state.bulkHistVisibleLimit = BULK_HISTORY_PAGE_SIZE;
    searchInput.value = '';
    renderList();
    searchInput.focus();
  });

  await updateConnectionAndGate();
}

export async function renderBulkGroupDetailView(
  container,
  { bulkGroupUuid, onBack, onEdit, onDeleted } = {}
) {
  const rows = await getBulkGroupTransactions(bulkGroupUuid);
  const first = rows[0] || null;
  const isRaw = first?.item_type === 'RAW_MATERIAL';
  const isIn = first ? Number(first.in_qty) > 0 : true;
  const totalValue = isRaw ? rows.reduce((sum, r) => sum + (Number(r.total_price) || 0), 0) : 0;

  container.innerHTML = `
    <div class="pwa-detail-nav">
      <button type="button" class="pwa-back-btn" id="btn-bg-back">
        ${ICON_BACK}
        <span>Kembali</span>
      </button>
      ${
        rows.length > 0
          ? `
        <div class="pwa-detail-actions-sm">
          <button type="button" class="btn btn-secondary btn-sm" id="btn-bg-edit" data-requires-sync-unlocked>Ubah</button>
          <button type="button" class="btn btn-danger btn-sm" id="btn-bg-del" data-requires-sync-unlocked>Hapus</button>
        </div>
      `
          : ''
      }
    </div>

    ${
      !first
        ? `<div class="pwa-empty">Rombongan ini sudah tidak memiliki baris aktif.</div>`
        : `
      <section class="pwa-detail-header" aria-label="Ringkasan rombongan">
        <div class="pwa-sheet-title-row" style="margin-bottom: 4px;">
          <h1 class="pwa-detail-title">${esc(first.description || 'Input Massal')}</h1>
          <span class="pwa-pill ${isIn ? 'is-in' : 'is-out'}">${isIn ? 'Masuk' : 'Keluar'}</span>
        </div>
        <div class="pwa-row-sub pwa-tabular">
          ${esc(
            [
              formatDateId(first.date),
              isRaw ? 'Bahan Baku' : 'Produk Jadi',
              `${rows.length} barang`,
              !isRaw && first.distribution ? `Distribusi: ${first.distribution}` : '',
              first.created_by_username ? `Oleh: ${first.created_by_username}` : '',
            ]
              .filter(Boolean)
              .join(' · ')
          )}
        </div>
        ${
          isRaw && totalValue > 0
            ? `
          <div class="pwa-detail-balance-box" style="margin-top: 10px;">
            <span class="pwa-detail-bal-label">Total Nilai</span>
            <strong class="pwa-detail-bal-val pwa-tabular">${formatCurrencyId(totalValue)}</strong>
          </div>
        `
            : ''
        }
      </section>

      <section class="pwa-list" aria-label="Daftar barang dalam rombongan" style="margin-top: 10px;">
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
                  ${r.notes ? `<div class="pwa-trans-notes">${esc(r.notes)}</div>` : ''}
                  ${
                    isRaw && Number(r.unit_price || 0) > 0
                      ? `<div class="pwa-row-sub pwa-tabular">Harga: ${formatCurrencyId(r.unit_price)} · Total: ${formatCurrencyId(r.total_price)}</div>`
                      : ''
                  }
                </div>
                <div class="pwa-item-bal pwa-tabular">
                  ${formatNumberId(qty)}<span class="pwa-unit">${esc(unit)}</span>
                </div>
              </div>
            `;
          })
          .join('')}
      </section>

      <div style="margin-top: 12px;">
        <button type="button" class="btn btn-danger pwa-btn-block" id="btn-bg-del-footer" data-requires-sync-unlocked>
          Hapus Rombongan (${rows.length})
        </button>
      </div>
    `
    }
  `;

  container.querySelector('#btn-bg-back').addEventListener('click', () => onBack?.());

  const btnEdit = container.querySelector('#btn-bg-edit');
  if (btnEdit) {
    btnEdit.addEventListener('click', () => onEdit?.(bulkGroupUuid));
  }

  const handleDelete = async (triggerBtn) => {
    if (window.__pwaIsSyncing || window.__pwaSyncLocked) return;
    if (!confirm(`Hapus ${rows.length} transaksi dalam rombongan ini?`)) return;
    triggerBtn.disabled = true;
    triggerBtn.textContent = 'Menyimpan...';
    let outcome = null;
    try {
      outcome = await runSaveWithOptionalSync(() => softDeleteBulkGroup(bulkGroupUuid), {
        onSyncStart: () => {
          triggerBtn.disabled = true;
          triggerBtn.textContent = 'Menyimpan & sinkron...';
        },
        onSyncEnd: () => {
          triggerBtn.textContent = `Hapus Rombongan (${rows.length})`;
          triggerBtn.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
        },
      });
    } catch (err) {
      showToast(err?.message || 'Gagal menghapus rombongan');
      triggerBtn.textContent = `Hapus Rombongan (${rows.length})`;
      triggerBtn.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
      return;
    }
    if (outcome?.error?.code === 'auth') return;
    onDeleted?.();
  };

  container.querySelector('#btn-bg-del')?.addEventListener('click', (e) => handleDelete(e.currentTarget));
  container.querySelector('#btn-bg-del-footer')?.addEventListener('click', (e) => handleDelete(e.currentTarget));

  await updateConnectionAndGate();
}
