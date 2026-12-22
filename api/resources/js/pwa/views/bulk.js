import { getActiveItemsWithBalance, saveBulkTransactions } from '../store.js';
import { runSaveWithOptionalSync, showToast, updateConnectionAndGate } from '../sync.js';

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

export async function renderBulkView(container, { state }) {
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
    btn.textContent = count > 0 ? `Simpan Semua · ${modeLabel} (${count})` : `Simpan Semua (${modeLabel})`;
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
      <div class="pwa-segmented" role="tablist" aria-label="Jenis transaksi massal">
        <button type="button" role="tab" aria-selected="${String(mode === 'IN')}" class="pwa-seg-btn ${mode === 'IN' ? 'is-active is-in' : ''}" data-mode="IN">Masuk</button>
        <button type="button" role="tab" aria-selected="${String(mode === 'OUT')}" class="pwa-seg-btn ${mode === 'OUT' ? 'is-active is-out' : ''}" data-mode="OUT">Keluar</button>
      </div>

      <section class="pwa-card pwa-bulk-header-card" aria-label="Informasi umum transaksi massal">
        <div class="pwa-field">
          <label>Tipe Barang</label>
          <div class="pwa-segmented pwa-bulk-type-seg" role="tablist" aria-label="Tipe barang">
            <button type="button" role="tab" aria-selected="${String(!isRaw)}" class="pwa-seg-btn ${!isRaw ? 'is-active' : ''}" data-item-type="FINISHED_GOODS">Produk Jadi</button>
            <button type="button" role="tab" aria-selected="${String(isRaw)}" class="pwa-seg-btn ${isRaw ? 'is-active' : ''}" data-item-type="RAW_MATERIAL">Bahan Baku</button>
          </div>
        </div>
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
      state.bulkRows.splice(Number(btn.dataset.idx), 1);
      renderBulkView(container, { state });
    });
  });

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
      item_uuid: r.item_uuid,
      date: state.bulkDate || todayDateStr(),
      description: desc,
      batch_no: r.batch_no,
      distribution: isRaw ? '' : state.bulkDist || '',
      exp: isRaw ? r.exp : '',
      notes: includeAdv ? r.notes : '',
      in_qty: mode === 'IN' ? Number(r.qty) : 0,
      out_qty: mode === 'OUT' ? Number(r.qty) : 0,
      unit_price: isRaw
        ? includeAdv && r.priceTouched && r.unit_price !== ''
          ? Number(r.unit_price)
          : undefined
        : 0,
    }));

    isSubmitting = true;
    btnSaveBulk.disabled = true;
    btnAddRow.disabled = true;
    btnSaveBulk.textContent = 'Menyimpan...';

    let savedCount = 0;
    let saveOutcome = null;
    try {
      saveOutcome = await runSaveWithOptionalSync(
        async () => {
          savedCount = await saveBulkTransactions(validRows);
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
    renderBulkView(container, { state });
  });

  await updateConnectionAndGate();
}
