import {
  formatCurrencyId,
  formatNumberId,
  getItemByUuid,
  getItemTransactionsWithBalance,
  saveTransaction,
  softDeleteItem,
  softDeleteTransactions,
} from '../store.js';
import { runSaveWithOptionalSync, showToast, updateConnectionAndGate } from '../sync.js';
import { openBulkGroupDetailSheet } from './bulk.js';
import { openItemFormSheet } from './items.js';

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

function formatDateId(dateStr) {
  const m = String(dateStr || '').match(/^(\d{4})-(\d{2})-(\d{2})$/);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : String(dateStr || '');
}

const ICON_CLOSE = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`;

const ICON_CHEVRON = `
  <svg class="pwa-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>
`;

export function openTransFormSheet({ item, mode = 'IN', existingTrans = null, onSaved = null }) {
  const existingSheet = document.getElementById('pwa-sheet-overlay');
  if (existingSheet) existingSheet.remove();

  const isEdit = Boolean(existingTrans);
  const isRaw = item.type === 'RAW_MATERIAL';
  const isIn = isEdit ? Number(existingTrans.in_qty) > 0 : mode === 'IN';
  const qtyVal = isEdit ? (isIn ? existingTrans.in_qty : existingTrans.out_qty) : '';
  const defaultPrice = isEdit ? existingTrans.unit_price : item.latest_price ?? 0;
  const distOrExpLabel = isRaw ? 'Expired (Exp)' : 'Distribusi';
  const distOrExpVal = isRaw
    ? existingTrans?.exp || existingTrans?.distribution || ''
    : existingTrans?.distribution || existingTrans?.exp || '';
  const expandPrice = isEdit && isRaw && Number(existingTrans?.unit_price || 0) > 0;

  const overlay = document.createElement('div');
  overlay.id = 'pwa-sheet-overlay';
  overlay.className = 'pwa-sheet-overlay';
  overlay.innerHTML = `
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="trans-sheet-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header pwa-sheet-header-top">
        <div class="pwa-sheet-head-meta">
          <div class="pwa-sheet-title-row">
            <h2 class="pwa-sheet-title" id="trans-sheet-title">${isEdit ? 'Ubah Transaksi' : isIn ? 'Transaksi Masuk' : 'Transaksi Keluar'}</h2>
            ${isEdit ? `<span class="pwa-pill ${isIn ? 'is-in' : 'is-out'}">${isIn ? '+ Masuk' : '- Keluar'}</span>` : ''}
          </div>
          <div class="pwa-row-sub pwa-truncate pwa-tabular">${esc(item.name)} · Sisa saat ini: ${formatNumberId(item.balance)} ${esc(item.unit || '')}</div>
        </div>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup form transaksi">
          ${ICON_CLOSE}
        </button>
      </header>
      <form id="trans-form" class="pwa-sheet-body">
        <div class="pwa-field">
          <label for="t-date">Tanggal <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="date" id="t-date" required value="${esc(existingTrans?.date || todayDateStr())}" class="pwa-tabular">
        </div>
        <div class="pwa-field">
          <label for="t-desc">Keterangan <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="t-desc" required value="${esc(existingTrans?.description)}" placeholder="Misal: Pembelian / Produksi / Opname">
        </div>
        <div class="pwa-field-row">
          <div class="pwa-field">
            <label for="t-dist">${distOrExpLabel}</label>
            <input type="text" id="t-dist" value="${esc(distOrExpVal)}" placeholder="Opsional">
          </div>
          <div class="pwa-field">
            <label for="t-batch">No. Batch</label>
            <input type="text" id="t-batch" value="${esc(existingTrans?.batch_no)}" placeholder="Opsional">
          </div>
        </div>
        <div class="pwa-field">
          <label for="t-qty">Jumlah (${esc(item.unit || 'unit')}) <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="number" id="t-qty" class="num-right pwa-qty-input ${isIn ? 'is-in' : 'is-out'}" required min="0.01" step="any" value="${esc(qtyVal)}" placeholder="0" inputmode="decimal">
        </div>
        <div class="pwa-field">
          <label for="t-notes">Catatan</label>
          <input type="text" id="t-notes" value="${esc(existingTrans?.notes)}" placeholder="Opsional">
        </div>

        ${
          isRaw
            ? `
          <div class="pwa-accordion">
            <button type="button" class="pwa-accordion-toggle" id="btn-toggle-adv" aria-expanded="${String(expandPrice)}">
              <span>Opsi Lanjutan (Harga Satuan)</span>
              ${ICON_CHEVRON}
            </button>
            <div class="pwa-accordion-body" id="adv-section" ${expandPrice ? '' : 'hidden'}>
              <div class="pwa-field" style="margin-bottom: 0;">
                <label for="t-price">Harga Satuan (Rp)</label>
                <input type="number" id="t-price" class="num-right" min="0" step="1" value="${esc(defaultPrice)}" inputmode="numeric">
              </div>
            </div>
          </div>
        `
            : ''
        }
      </form>
      <footer class="pwa-sheet-footer">
        <button type="submit" form="trans-form" class="btn ${isIn ? 'btn-in' : 'btn-out'} pwa-btn-block pwa-btn-lg" data-requires-sync-unlocked>
          Simpan
        </button>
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

  const btnAdv = overlay.querySelector('#btn-toggle-adv');
  const advSection = overlay.querySelector('#adv-section');
  if (btnAdv && advSection) {
    btnAdv.addEventListener('click', () => {
      const open = advSection.hidden;
      advSection.hidden = !open;
      btnAdv.setAttribute('aria-expanded', String(open));
    });
  }

  overlay.querySelector('#trans-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (isSubmitting || window.__pwaIsSyncing) return;
    if (window.__pwaSyncLocked) {
      showToast('Wajib sync terlebih dahulu sebelum menyimpan perubahan.');
      return;
    }
    const qty = Number(overlay.querySelector('#t-qty').value) || 0;
    if (qty <= 0) return;

    const priceEl = overlay.querySelector('#t-price');
    const unitPrice = isRaw ? (priceEl ? Number(priceEl.value) || 0 : Number(defaultPrice) || 0) : 0;
    const distExpVal = overlay.querySelector('#t-dist').value;

    const payload = {
      item_uuid: item.uuid,
      date: overlay.querySelector('#t-date').value,
      description: overlay.querySelector('#t-desc').value,
      distribution: isRaw ? '' : distExpVal,
      exp: isRaw ? distExpVal : '',
      batch_no: overlay.querySelector('#t-batch').value,
      notes: overlay.querySelector('#t-notes').value,
      in_qty: isIn ? qty : 0,
      out_qty: isIn ? 0 : qty,
      unit_price: unitPrice,
    };

    isSubmitting = true;
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = 'Menyimpan...';
    }

    let saveOutcome = null;
    try {
      saveOutcome = await runSaveWithOptionalSync(
        () => saveTransaction(payload, existingTrans?.uuid || null),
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
      showToast(err?.message || 'Gagal menyimpan transaksi');
      if (submitBtn) {
        submitBtn.textContent = 'Simpan';
        submitBtn.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
      }
      return;
    } finally {
      isSubmitting = false;
    }

    close();
    if (saveOutcome?.error?.code === 'auth') return;
    if (onSaved) await onSaved();
  });
}

const ICON_BACK = `
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m12 19-7-7 7-7"></path>
    <path d="M19 12H5"></path>
  </svg>
`;

const ICON_CHECK = `
  <svg class="pwa-chip-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M20 6 9 17l-5-5"></path>
  </svg>
`;

const DETAIL_PAGE_SIZE = 50;

export async function renderDetailView(container, { itemUuid, state, onBack, onOpenBulkGroup = null }) {
  const item = await getItemByUuid(itemUuid);
  if (!item) {
    onBack();
    return;
  }

  if (state.detailLastItemUuid !== itemUuid) {
    state.detailLastItemUuid = itemUuid;
    state.detailSelectMode = false;
    state.detailSelectedUuids = new Set();
    state.detailVisibleLimit = DETAIL_PAGE_SIZE;
  }

  if (!Number.isFinite(state.detailVisibleLimit) || state.detailVisibleLimit < DETAIL_PAGE_SIZE) {
    state.detailVisibleLimit = DETAIL_PAGE_SIZE;
  }

  const isRaw = item.type === 'RAW_MATERIAL';
  const filterIn = state.detailFilterIn !== false;
  const filterOut = state.detailFilterOut !== false;
  const showSisa = filterIn && filterOut;
  const showPrice = Boolean(state.detailShowPrice) && isRaw;
  const selectMode = Boolean(state.detailSelectMode);
  const selectedUuids = state.detailSelectedUuids || new Set();

  const allTrans = await getItemTransactionsWithBalance(itemUuid);
  const filteredTrans = allTrans
    .filter((tr) => {
      const isIn = Number(tr.in_qty) > 0;
      return (isIn && filterIn) || (!isIn && filterOut);
    })
    .reverse();

  const totalFiltered = filteredTrans.length;
  const visibleLimit = Math.min(state.detailVisibleLimit, totalFiltered);
  const visibleTrans = filteredTrans.slice(0, visibleLimit);
  const remainingCount = Math.max(0, totalFiltered - visibleTrans.length);
  const nextBatchCount = Math.min(DETAIL_PAGE_SIZE, remainingCount);
  const filterSuffix = !filterOut ? ' (Masuk saja)' : !filterIn ? ' (Keluar saja)' : '';
  const countMetaText =
    totalFiltered === 0
      ? ''
      : remainingCount > 0
        ? `Menampilkan ${visibleTrans.length} dari ${totalFiltered} transaksi${filterSuffix}`
        : `Menampilkan ${totalFiltered} transaksi${filterSuffix}`;

  const itemBalClass = item.balance < 0 ? 'is-negative' : item.balance === 0 ? 'is-zero' : '';
  const metaParts = [isRaw ? 'Bahan Baku' : 'Produk Jadi', item.code, item.category].filter(Boolean);
  const unitHtml = item.unit ? ` <span class="pwa-unit">${esc(item.unit)}</span>` : '';

  container.innerHTML = `
    <div class="pwa-detail-nav">
      <button type="button" class="pwa-back-btn" id="btn-back">
        ${ICON_BACK}
        <span>Kembali</span>
      </button>
      <div class="pwa-detail-actions-sm">
        <button type="button" class="btn btn-secondary btn-sm" id="btn-edit-item" data-requires-sync-unlocked>Ubah</button>
        <button type="button" class="btn btn-danger btn-sm" id="btn-del-item" data-requires-sync-unlocked>Hapus</button>
      </div>
    </div>

    <section class="pwa-detail-header" aria-label="Ringkasan barang">
      <h1 class="pwa-detail-title">${esc(item.name)}</h1>
      <div class="pwa-row-sub">${esc(metaParts.join(' · '))}</div>

      <div class="pwa-detail-balance-box">
        <span class="pwa-detail-bal-label">Sisa Stok</span>
        <strong class="pwa-detail-bal-val ${itemBalClass}">${formatNumberId(item.balance)}${unitHtml}</strong>
      </div>

      <div class="pwa-detail-cta-grid">
        <button type="button" class="btn btn-in pwa-detail-cta" id="btn-rec-in" data-requires-sync-unlocked>+ Masuk</button>
        <button type="button" class="btn btn-out pwa-detail-cta" id="btn-rec-out" data-requires-sync-unlocked>- Keluar</button>
      </div>
    </section>

    <section class="pwa-filter-bar" aria-label="Filter riwayat transaksi">
      <div class="pwa-filter-chips">
        <button type="button" class="pwa-filter-chip ${filterIn ? 'is-active' : ''}" id="chk-in" aria-pressed="${String(filterIn)}">
          ${filterIn ? ICON_CHECK : ''}
          <span>Masuk</span>
        </button>
        <button type="button" class="pwa-filter-chip ${filterOut ? 'is-active' : ''}" id="chk-out" aria-pressed="${String(filterOut)}">
          ${filterOut ? ICON_CHECK : ''}
          <span>Keluar</span>
        </button>
        ${
          isRaw
            ? `
          <button type="button" class="pwa-filter-chip ${showPrice ? 'is-active' : ''}" id="chk-price" aria-pressed="${String(showPrice)}">
            ${showPrice ? ICON_CHECK : ''}
            <span>Harga</span>
          </button>
        `
            : ''
        }
      </div>
      <button type="button" class="btn btn-secondary btn-sm pwa-btn-nowrap" id="btn-toggle-select" data-requires-sync-unlocked>
        ${selectMode ? 'Batal Pilih' : 'Pilih'}
      </button>
    </section>

    ${countMetaText ? `<div class="pwa-submeta pwa-tabular" style="margin-top: -4px; margin-bottom: 10px;">${esc(countMetaText)}</div>` : ''}

    ${
      selectMode
        ? `
      <div class="pwa-select-bar">
        <button type="button" class="btn btn-secondary btn-sm" id="btn-select-all">Pilih Semua (${visibleTrans.length})</button>
        <button type="button" class="btn btn-danger btn-sm" id="btn-del-selected" ${selectedUuids.size === 0 ? 'disabled' : ''}>
          Hapus Terpilih (${selectedUuids.size})
        </button>
      </div>
    `
        : ''
    }

    <section class="pwa-list" aria-label="Riwayat transaksi">
      ${
        visibleTrans.length === 0
          ? `<div class="pwa-empty">Belum ada transaksi untuk barang ini.</div>`
          : visibleTrans
              .map((tr) => {
                const isIn = Number(tr.in_qty) > 0;
                const qty = isIn ? tr.in_qty : tr.out_qty;
                const subParts = [];
                if (tr.batch_no) subParts.push(`Batch: ${tr.batch_no}`);
                if (isRaw && tr.exp) subParts.push(`Exp: ${tr.exp}`);
                else if (!isRaw && tr.distribution) subParts.push(`Distribusi: ${tr.distribution}`);
                else if (isRaw && tr.distribution) subParts.push(`Exp: ${tr.distribution}`);
                else if (!isRaw && tr.exp) subParts.push(`Distribusi: ${tr.exp}`);
                const subInfo = subParts.join(' · ');
                const balClass = tr.running_balance < 0 ? 'is-negative' : tr.running_balance === 0 ? 'is-zero' : '';
                const checked = selectedUuids.has(tr.uuid) ? 'checked' : '';

                return `
                  <article class="pwa-trans-card">
                    <div class="pwa-trans-top">
                      <div class="pwa-trans-left">
                        ${selectMode ? `<input type="checkbox" class="chk-trans" data-uuid="${esc(tr.uuid)}" aria-label="Pilih transaksi" ${checked}>` : ''}
                        <span class="pwa-badge ${isIn ? 'is-in' : 'is-out'}">${isIn ? 'Masuk' : 'Keluar'} ${formatNumberId(qty)}</span>
                        ${
                          tr.bulk_group_uuid
                            ? `<button type="button" class="pwa-badge pwa-badge-bulk btn-open-bulk-group" data-group-uuid="${esc(tr.bulk_group_uuid)}">Massal</button>`
                            : ''
                        }
                        <span class="pwa-row-sub pwa-tabular">${esc(formatDateId(tr.date))}</span>
                      </div>
                      ${
                        showSisa
                          ? `<span class="pwa-row-value ${balClass}">Sisa: ${formatNumberId(tr.running_balance)}</span>`
                          : ''
                      }
                    </div>
                    <div class="pwa-trans-body">
                      <div class="pwa-trans-info">
                        <div class="pwa-trans-desc">${esc(tr.description)}</div>
                        ${subInfo ? `<div class="pwa-row-sub">${esc(subInfo)}</div>` : ''}
                        ${tr.created_by_username ? `<div class="pwa-row-sub">Oleh: ${esc(tr.created_by_username)}</div>` : ''}
                        ${tr.notes ? `<div class="pwa-trans-notes">${esc(tr.notes)}</div>` : ''}
                        ${
                          showPrice
                            ? `<div class="pwa-row-sub pwa-tabular">Harga: ${formatCurrencyId(tr.unit_price)} · Total: ${formatCurrencyId(tr.total_price)}</div>`
                            : ''
                        }
                      </div>
                      ${
                        !selectMode
                          ? `<button type="button" class="btn btn-secondary btn-sm pwa-btn-nowrap btn-edit-trans" data-uuid="${esc(tr.uuid)}" data-requires-sync-unlocked>Ubah</button>`
                          : ''
                      }
                    </div>
                  </article>
                `;
              })
              .join('')
      }
    </section>

    ${
      remainingCount > 0
        ? `
      <div style="margin-top: 10px;">
        <button type="button" class="btn btn-secondary pwa-btn-block pwa-tabular" id="btn-load-more-trans">
          Muat ${nextBatchCount} lagi (sisa ${remainingCount})
        </button>
      </div>
    `
        : totalFiltered > DETAIL_PAGE_SIZE
          ? `<div class="pwa-submeta pwa-tabular" style="text-align: center; margin-top: 10px;">Semua ${totalFiltered} transaksi ditampilkan</div>`
          : ''
    }
  `;

  container.querySelector('#btn-back').addEventListener('click', onBack);

  container.querySelector('#btn-edit-item').addEventListener('click', () => {
    openItemFormSheet({
      existingItem: item,
      onSaved: () => renderDetailView(container, { itemUuid, state, onBack }),
    });
  });

  const btnDelItem = container.querySelector('#btn-del-item');
  btnDelItem.addEventListener('click', async () => {
    if (window.__pwaIsSyncing || window.__pwaSyncLocked) return;
    if (!confirm(`Hapus barang "${item.name}"?`)) return;
    btnDelItem.disabled = true;
    btnDelItem.textContent = 'Menyimpan...';
    let saveOutcome = null;
    try {
      saveOutcome = await runSaveWithOptionalSync(() => softDeleteItem(item.uuid), {
        onSyncStart: () => {
          btnDelItem.disabled = true;
          btnDelItem.textContent = 'Menyimpan & sinkron...';
        },
        onSyncEnd: () => {
          btnDelItem.textContent = 'Hapus';
          btnDelItem.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
        },
      });
    } catch (err) {
      showToast(err?.message || 'Gagal menghapus barang');
      btnDelItem.textContent = 'Hapus';
      btnDelItem.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
      return;
    }
    if (saveOutcome?.error?.code === 'auth') return;
    onBack();
  });

  container.querySelector('#btn-rec-in').addEventListener('click', () => {
    openTransFormSheet({
      item,
      mode: 'IN',
      onSaved: () => renderDetailView(container, { itemUuid, state, onBack }),
    });
  });

  container.querySelector('#btn-rec-out').addEventListener('click', () => {
    openTransFormSheet({
      item,
      mode: 'OUT',
      onSaved: () => renderDetailView(container, { itemUuid, state, onBack }),
    });
  });

  container.querySelector('#chk-in').addEventListener('click', () => {
    const nextIn = !filterIn;
    if (!nextIn && !filterOut) return;
    state.detailFilterIn = nextIn;
    state.detailVisibleLimit = DETAIL_PAGE_SIZE;
    renderDetailView(container, { itemUuid, state, onBack });
  });

  container.querySelector('#chk-out').addEventListener('click', () => {
    const nextOut = !filterOut;
    if (!filterIn && !nextOut) return;
    state.detailFilterOut = nextOut;
    state.detailVisibleLimit = DETAIL_PAGE_SIZE;
    renderDetailView(container, { itemUuid, state, onBack });
  });

  const chkPrice = container.querySelector('#chk-price');
  if (chkPrice) {
    chkPrice.addEventListener('click', () => {
      state.detailShowPrice = !showPrice;
      renderDetailView(container, { itemUuid, state, onBack });
    });
  }

  container.querySelector('#btn-toggle-select').addEventListener('click', () => {
    state.detailSelectMode = !selectMode;
    state.detailSelectedUuids = new Set();
    renderDetailView(container, { itemUuid, state, onBack });
  });

  const btnLoadMore = container.querySelector('#btn-load-more-trans');
  if (btnLoadMore) {
    btnLoadMore.addEventListener('click', () => {
      state.detailVisibleLimit = (state.detailVisibleLimit || DETAIL_PAGE_SIZE) + DETAIL_PAGE_SIZE;
      renderDetailView(container, { itemUuid, state, onBack });
    });
  }

  container.querySelectorAll('.btn-open-bulk-group').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (onOpenBulkGroup) {
        onOpenBulkGroup(btn.dataset.groupUuid);
      } else {
        openBulkGroupDetailSheet({
          bulkGroupUuid: btn.dataset.groupUuid,
          onChanged: () => renderDetailView(container, { itemUuid, state, onBack, onOpenBulkGroup }),
        });
      }
    });
  });

  if (selectMode) {
    const btnDelSelected = container.querySelector('#btn-del-selected');
    const syncSelectedBtn = () => {
      const count = selectedUuids.size;
      if (btnDelSelected) {
        btnDelSelected.textContent = `Hapus Terpilih (${count})`;
        btnDelSelected.disabled = count === 0 || Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
      }
    };

    container.querySelectorAll('.chk-trans').forEach((chk) => {
      chk.addEventListener('change', () => {
        if (chk.checked) selectedUuids.add(chk.dataset.uuid);
        else selectedUuids.delete(chk.dataset.uuid);
        state.detailSelectedUuids = selectedUuids;
        syncSelectedBtn();
      });
    });

    container.querySelector('#btn-select-all').addEventListener('click', () => {
      const nextSelected = new Set(visibleTrans.map((t) => t.uuid));
      state.detailSelectedUuids = nextSelected;
      selectedUuids.clear();
      nextSelected.forEach((id) => selectedUuids.add(id));
      container.querySelectorAll('.chk-trans').forEach((chk) => {
        chk.checked = selectedUuids.has(chk.dataset.uuid);
      });
      syncSelectedBtn();
    });

    btnDelSelected.addEventListener('click', async () => {
      if (selectedUuids.size === 0 || window.__pwaIsSyncing || window.__pwaSyncLocked) return;
      const count = selectedUuids.size;
      if (!confirm(`Hapus ${count} transaksi terpilih?`)) return;
      btnDelSelected.disabled = true;
      btnDelSelected.textContent = 'Menyimpan...';
      const targetUuids = Array.from(selectedUuids);
      let saveOutcome = null;
      try {
        saveOutcome = await runSaveWithOptionalSync(() => softDeleteTransactions(targetUuids), {
          onSyncStart: () => {
            btnDelSelected.disabled = true;
            btnDelSelected.textContent = 'Menyimpan & sinkron...';
          },
          onSyncEnd: () => {
            btnDelSelected.textContent = `Hapus Terpilih (${count})`;
            btnDelSelected.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
          },
        });
      } catch (err) {
        showToast(err?.message || 'Gagal menghapus transaksi');
        btnDelSelected.textContent = `Hapus Terpilih (${count})`;
        btnDelSelected.disabled = Boolean(window.__pwaSyncLocked || window.__pwaIsSyncing);
        return;
      }
      state.detailSelectMode = false;
      state.detailSelectedUuids = new Set();
      if (saveOutcome?.error?.code === 'auth') return;
      renderDetailView(container, { itemUuid, state, onBack });
    });
  } else {
    const transMap = new Map(visibleTrans.map((t) => [t.uuid, t]));
    container.querySelectorAll('.btn-edit-trans').forEach((btn) => {
      btn.addEventListener('click', () => {
        openTransFormSheet({
          item,
          existingTrans: transMap.get(btn.dataset.uuid),
          onSaved: () => renderDetailView(container, { itemUuid, state, onBack }),
        });
      });
    });
  }

  await updateConnectionAndGate();
}
