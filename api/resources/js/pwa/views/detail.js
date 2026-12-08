import {
  formatCurrencyId,
  formatNumberId,
  getItemByUuid,
  getItemTransactionsWithBalance,
  saveTransaction,
  softDeleteItem,
  softDeleteTransactions,
} from '../store.js';
import { showToast, updateConnectionAndGate } from '../sync.js';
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

export function openTransFormSheet({ item, mode = 'IN', existingTrans = null, onSaved = null }) {
  const existingSheet = document.getElementById('pwa-sheet-overlay');
  if (existingSheet) existingSheet.remove();

  const isEdit = Boolean(existingTrans);
  const isIn = isEdit ? Number(existingTrans.in_qty) > 0 : mode === 'IN';
  const qtyVal = isEdit ? (isIn ? existingTrans.in_qty : existingTrans.out_qty) : '';
  const defaultPrice = isEdit ? existingTrans.unit_price : item.latest_price ?? 0;

  const overlay = document.createElement('div');
  overlay.id = 'pwa-sheet-overlay';
  overlay.className = 'pwa-sheet-overlay';
  overlay.innerHTML = `
    <div class="pwa-sheet" role="dialog" aria-modal="true">
      <div class="pwa-sheet-header">
        <h2 class="pwa-sheet-title">${isEdit ? 'Ubah Transaksi' : isIn ? 'Transaksi Masuk' : 'Transaksi Keluar'}</h2>
        <button type="button" class="btn btn-secondary btn-sm" id="sheet-close">Tutup</button>
      </div>
      <form id="trans-form" class="pwa-sheet-body">
        <div class="pwa-field">
          <label for="t-date">Tanggal *</label>
          <input type="date" id="t-date" required value="${esc(existingTrans?.date || todayDateStr())}">
        </div>
        <div class="pwa-field">
          <label for="t-desc">Keterangan *</label>
          <input type="text" id="t-desc" required value="${esc(existingTrans?.description)}" placeholder="Misal: Pembelian / Produksi / Opname">
        </div>
        <div class="pwa-field-row">
          <div class="pwa-field">
            <label for="t-dist">Distribusi / Exp</label>
            <input type="text" id="t-dist" value="${esc(existingTrans?.distribution || existingTrans?.exp)}" placeholder="Opsional">
          </div>
          <div class="pwa-field">
            <label for="t-batch">No. Batch</label>
            <input type="text" id="t-batch" value="${esc(existingTrans?.batch_no)}" placeholder="Opsional">
          </div>
        </div>
        <div class="pwa-field">
          <label for="t-qty">Jumlah (${esc(item.unit || 'unit')}) *</label>
          <input type="number" id="t-qty" class="num-right" required min="0.01" step="any" value="${esc(qtyVal)}" inputmode="decimal">
        </div>
        <div class="pwa-field">
          <label for="t-notes">Catatan</label>
          <input type="text" id="t-notes" value="${esc(existingTrans?.notes)}" placeholder="Opsional">
        </div>

        ${
          item.type === 'RAW_MATERIAL'
            ? `
          <button type="button" class="pwa-collapse-btn" id="btn-toggle-adv" aria-expanded="false">
            ▶ Opsi Lanjutan (Harga Satuan)
          </button>
          <div id="adv-section" hidden>
            <div class="pwa-field">
              <label for="t-price">Harga Satuan (Rp)</label>
              <input type="number" id="t-price" class="num-right" min="0" step="1" value="${esc(defaultPrice)}" inputmode="numeric">
            </div>
          </div>
        `
            : ''
        }

        <div class="pwa-sheet-footer">
          <button type="submit" class="btn ${isIn ? 'btn-in' : 'btn-out'}" style="width: 100%;" data-requires-sync-unlocked>
            Simpan
          </button>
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

  const btnAdv = overlay.querySelector('#btn-toggle-adv');
  const advSection = overlay.querySelector('#adv-section');
  if (btnAdv && advSection) {
    btnAdv.addEventListener('click', () => {
      const open = advSection.hidden;
      advSection.hidden = !open;
      btnAdv.setAttribute('aria-expanded', String(open));
      btnAdv.textContent = open ? '▼ Opsi Lanjutan (Harga Satuan)' : '▶ Opsi Lanjutan (Harga Satuan)';
    });
  }

  overlay.querySelector('#trans-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const qty = Number(overlay.querySelector('#t-qty').value) || 0;
    if (qty <= 0) return;

    const priceEl = overlay.querySelector('#t-price');
    const unitPrice = priceEl ? Number(priceEl.value) || 0 : Number(defaultPrice) || 0;

    await saveTransaction(
      {
        item_uuid: item.uuid,
        date: overlay.querySelector('#t-date').value,
        description: overlay.querySelector('#t-desc').value,
        distribution: overlay.querySelector('#t-dist').value,
        batch_no: overlay.querySelector('#t-batch').value,
        notes: overlay.querySelector('#t-notes').value,
        in_qty: isIn ? qty : 0,
        out_qty: isIn ? 0 : qty,
        unit_price: unitPrice,
      },
      existingTrans?.uuid || null
    );

    await updateConnectionAndGate();
    showToast('Transaksi disimpan');
    close();
    if (onSaved) await onSaved();
  });
}

export async function renderDetailView(container, { itemUuid, state, onBack }) {
  const item = await getItemByUuid(itemUuid);
  if (!item) {
    onBack();
    return;
  }

  const filterIn = state.detailFilterIn !== false;
  const filterOut = state.detailFilterOut !== false;
  const showSisa = filterIn && filterOut;
  const showPrice = Boolean(state.detailShowPrice) && item.type === 'RAW_MATERIAL';
  const selectMode = Boolean(state.detailSelectMode);
  const selectedUuids = state.detailSelectedUuids || new Set();

  const allTrans = await getItemTransactionsWithBalance(itemUuid);
  const filteredTrans = allTrans
    .filter((tr) => {
      const isIn = Number(tr.in_qty) > 0;
      return (isIn && filterIn) || (!isIn && filterOut);
    })
    .reverse();

  const isNeg = item.balance < 0;
  const metaParts = [item.type === 'RAW_MATERIAL' ? 'Bahan Baku' : 'Produk Jadi', item.code, item.category].filter(Boolean);

  container.innerHTML = `
    <div class="pwa-detail-header">
      <div class="pwa-detail-top">
        <button type="button" class="btn btn-secondary btn-sm" id="btn-back">← Kembali</button>
        <div class="pwa-detail-actions-sm">
          <button type="button" class="btn btn-secondary btn-sm" id="btn-edit-item" data-requires-sync-unlocked>Ubah</button>
          <button type="button" class="btn btn-danger btn-sm" id="btn-del-item" data-requires-sync-unlocked>Hapus</button>
        </div>
      </div>
      <h1 class="pwa-detail-title">${esc(item.name)}</h1>
      <div class="pwa-row-sub">${esc(metaParts.join(' · '))}</div>
      <div class="pwa-detail-balance">
        <span>Sisa Stok:</span>
        <strong class="${isNeg ? 'is-negative' : ''}">${formatNumberId(item.balance)} ${esc(item.unit || '')}</strong>
      </div>
      <div class="pwa-toolbar-row" style="margin-top: 10px;">
        <button type="button" class="btn btn-in" style="flex:1;" id="btn-rec-in" data-requires-sync-unlocked>+ Masuk</button>
        <button type="button" class="btn btn-out" style="flex:1;" id="btn-rec-out" data-requires-sync-unlocked>- Keluar</button>
      </div>
    </div>

    <div class="pwa-filter-bar">
      <label class="pwa-check-chip"><input type="checkbox" id="chk-in" ${filterIn ? 'checked' : ''}> Masuk</label>
      <label class="pwa-check-chip"><input type="checkbox" id="chk-out" ${filterOut ? 'checked' : ''}> Keluar</label>
      ${
        item.type === 'RAW_MATERIAL'
          ? `<label class="pwa-check-chip"><input type="checkbox" id="chk-price" ${showPrice ? 'checked' : ''}> Harga</label>`
          : ''
      }
      <button type="button" class="btn btn-secondary btn-sm" id="btn-toggle-select" style="margin-left:auto;" data-requires-sync-unlocked>
        ${selectMode ? 'Batal Pilih' : 'Pilih'}
      </button>
    </div>

    ${
      selectMode
        ? `
      <div class="pwa-toolbar-row" style="margin-bottom: 8px;">
        <button type="button" class="btn btn-secondary btn-sm" id="btn-select-all">Pilih Semua</button>
        <button type="button" class="btn btn-danger btn-sm" id="btn-del-selected" ${selectedUuids.size === 0 ? 'disabled' : ''}>
          Hapus Terpilih (${selectedUuids.size})
        </button>
      </div>
    `
        : ''
    }

    <div class="pwa-list">
      ${
        filteredTrans.length === 0
          ? `<div class="pwa-empty">Belum ada transaksi untuk barang ini.</div>`
          : filteredTrans
              .map((tr) => {
                const isIn = Number(tr.in_qty) > 0;
                const qty = isIn ? tr.in_qty : tr.out_qty;
                const subInfo = [tr.batch_no ? `Batch: ${tr.batch_no}` : '', tr.distribution || tr.exp || '']
                  .filter(Boolean)
                  .join(' · ');
                const checked = selectedUuids.has(tr.uuid) ? 'checked' : '';
                return `
                  <div class="pwa-row pwa-row-static">
                    <div class="pwa-row-main">
                      <div style="display:flex; align-items:center; gap:8px;">
                        ${selectMode ? `<input type="checkbox" class="chk-trans" data-uuid="${esc(tr.uuid)}" ${checked}>` : ''}
                        <span class="pwa-badge ${isIn ? 'is-in' : 'is-out'}">${isIn ? 'Masuk' : 'Keluar'} ${formatNumberId(qty)}</span>
                        <span class="pwa-row-sub">${esc(tr.date)}</span>
                      </div>
                      ${
                        showSisa
                          ? `<span class="pwa-row-value ${tr.running_balance < 0 ? 'is-negative' : ''}">Sisa: ${formatNumberId(tr.running_balance)}</span>`
                          : ''
                      }
                    </div>
                    <div class="pwa-row-title" style="margin-top:4px; font-weight:500;">${esc(tr.description)}</div>
                    ${subInfo ? `<div class="pwa-row-sub">${esc(subInfo)}</div>` : ''}
                    ${
                      showPrice
                        ? `<div class="pwa-row-sub">Harga: ${formatCurrencyId(tr.unit_price)} · Total: ${formatCurrencyId(tr.total_price)}</div>`
                        : ''
                    }
                    ${
                      !selectMode
                        ? `<div style="margin-top:6px;"><button type="button" class="btn btn-secondary btn-sm btn-edit-trans" data-uuid="${esc(tr.uuid)}" data-requires-sync-unlocked>Ubah</button></div>`
                        : ''
                    }
                  </div>
                `;
              })
              .join('')
      }
    </div>
  `;

  container.querySelector('#btn-back').addEventListener('click', onBack);

  container.querySelector('#btn-edit-item').addEventListener('click', () => {
    openItemFormSheet({
      existingItem: item,
      onSaved: () => renderDetailView(container, { itemUuid, state, onBack }),
    });
  });

  container.querySelector('#btn-del-item').addEventListener('click', async () => {
    if (!confirm(`Hapus barang "${item.name}"?`)) return;
    await softDeleteItem(item.uuid);
    await updateConnectionAndGate();
    showToast('Barang dihapus');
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

  const chkIn = container.querySelector('#chk-in');
  const chkOut = container.querySelector('#chk-out');
  chkIn.addEventListener('change', () => {
    if (!chkIn.checked && !chkOut.checked) {
      chkIn.checked = true;
      return;
    }
    state.detailFilterIn = chkIn.checked;
    renderDetailView(container, { itemUuid, state, onBack });
  });
  chkOut.addEventListener('change', () => {
    if (!chkIn.checked && !chkOut.checked) {
      chkOut.checked = true;
      return;
    }
    state.detailFilterOut = chkOut.checked;
    renderDetailView(container, { itemUuid, state, onBack });
  });

  const chkPrice = container.querySelector('#chk-price');
  if (chkPrice) {
    chkPrice.addEventListener('change', () => {
      state.detailShowPrice = chkPrice.checked;
      renderDetailView(container, { itemUuid, state, onBack });
    });
  }

  container.querySelector('#btn-toggle-select').addEventListener('click', () => {
    state.detailSelectMode = !selectMode;
    state.detailSelectedUuids = new Set();
    renderDetailView(container, { itemUuid, state, onBack });
  });

  if (selectMode) {
    container.querySelectorAll('.chk-trans').forEach((chk) => {
      chk.addEventListener('change', () => {
        if (chk.checked) selectedUuids.add(chk.dataset.uuid);
        else selectedUuids.delete(chk.dataset.uuid);
        state.detailSelectedUuids = selectedUuids;
        renderDetailView(container, { itemUuid, state, onBack });
      });
    });

    container.querySelector('#btn-select-all').addEventListener('click', () => {
      state.detailSelectedUuids = new Set(filteredTrans.map((t) => t.uuid));
      renderDetailView(container, { itemUuid, state, onBack });
    });

    container.querySelector('#btn-del-selected').addEventListener('click', async () => {
      if (selectedUuids.size === 0) return;
      if (!confirm(`Hapus ${selectedUuids.size} transaksi terpilih?`)) return;
      await softDeleteTransactions(Array.from(selectedUuids));
      state.detailSelectMode = false;
      state.detailSelectedUuids = new Set();
      await updateConnectionAndGate();
      showToast('Transaksi dihapus');
      renderDetailView(container, { itemUuid, state, onBack });
    });
  } else {
    const transMap = new Map(filteredTrans.map((t) => [t.uuid, t]));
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
