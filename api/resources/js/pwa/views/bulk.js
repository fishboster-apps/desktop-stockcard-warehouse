import { getActiveItemsWithBalance, saveBulkTransactions } from '../store.js';
import { showToast, updateConnectionAndGate } from '../sync.js';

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
    distribution: '',
    qty: '',
    unit_price: '',
    showAdv: false,
  };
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

export async function renderBulkView(container, { state }) {
  const mode = state.bulkMode || 'IN'; // 'IN' | 'OUT'
  const dateVal = state.bulkDate || todayDateStr();
  const descVal = state.bulkDesc || '';
  if (!state.bulkRows || state.bulkRows.length === 0) {
    state.bulkRows = [createEmptyRow()];
  }

  const items = await getActiveItemsWithBalance();
  const itemMap = new Map(items.map((it) => [it.uuid, it]));
  const filledCount = state.bulkRows.filter((r) => r.item_uuid && Number(r.qty) > 0).length;

  const updateSaveLabel = () => {
    const btn = container.querySelector('#btn-save-bulk');
    if (!btn) return;
    const count = state.bulkRows.filter((r) => r.item_uuid && Number(r.qty) > 0).length;
    const modeLabel = mode === 'IN' ? 'Masuk' : 'Keluar';
    btn.textContent = count > 0 ? `Simpan Semua · ${modeLabel} (${count})` : `Simpan Semua (${modeLabel})`;
  };

  container.innerHTML = `
    <div class="pwa-bulk-wrap">
      <div class="pwa-segmented" role="tablist" aria-label="Jenis transaksi massal">
        <button type="button" role="tab" aria-selected="${String(mode === 'IN')}" class="pwa-seg-btn ${mode === 'IN' ? 'is-active is-in' : ''}" data-mode="IN">Massal: Masuk</button>
        <button type="button" role="tab" aria-selected="${String(mode === 'OUT')}" class="pwa-seg-btn ${mode === 'OUT' ? 'is-active is-out' : ''}" data-mode="OUT">Massal: Keluar</button>
      </div>

      <section class="pwa-card pwa-bulk-header-card" aria-label="Informasi umum transaksi massal">
        <div class="pwa-field">
          <label for="m-date">Tanggal <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="date" id="m-date" value="${esc(dateVal)}" class="pwa-tabular">
        </div>
        <div class="pwa-field" style="margin-bottom: 0;">
          <label for="m-desc">Keterangan Umum <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="m-desc" value="${esc(descVal)}" placeholder="Misal: Penerimaan Supplier / Produksi">
        </div>
      </section>

      <div id="bulk-rows">
        ${state.bulkRows
          .map((row, idx) => {
            const selectedItem = itemMap.get(row.item_uuid);
            const isRaw = selectedItem?.type === 'RAW_MATERIAL';
            const distOrExpLabel = isRaw ? 'Expired (Exp)' : 'Distribusi';
            const qtyLabel = selectedItem?.unit ? `Jumlah (${esc(selectedItem.unit)})` : 'Jumlah';
            const priceVal = row.unit_price !== '' ? row.unit_price : selectedItem?.latest_price ?? 0;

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
                    <option value="">-- Pilih Barang --</option>
                    ${items
                      .map(
                        (it) =>
                          `<option value="${esc(it.uuid)}" ${it.uuid === row.item_uuid ? 'selected' : ''}>${esc(it.name)} (${esc(it.unit || '-')})</option>`
                      )
                      .join('')}
                  </select>
                </div>

                <div class="pwa-field-row">
                  <div class="pwa-field">
                    <label for="m-batch-${idx}">No. Batch</label>
                    <input type="text" id="m-batch-${idx}" class="m-batch" data-idx="${idx}" value="${esc(row.batch_no)}" placeholder="Opsional">
                  </div>
                  <div class="pwa-field">
                    <label for="m-dist-${idx}">${distOrExpLabel}</label>
                    <input type="text" id="m-dist-${idx}" class="m-dist" data-idx="${idx}" value="${esc(row.distribution)}" placeholder="Opsional">
                  </div>
                </div>

                <div class="pwa-field" style="margin-bottom: 0;">
                  <label for="m-qty-${idx}">${qtyLabel} <span class="pwa-req" aria-hidden="true">*</span></label>
                  <input type="number" id="m-qty-${idx}" class="num-right m-qty" data-idx="${idx}" min="0.01" step="any" value="${esc(row.qty)}" placeholder="0" inputmode="decimal">
                </div>

                ${
                  isRaw
                    ? `
                  <div class="pwa-accordion" style="margin-top: 10px;">
                    <button type="button" class="pwa-accordion-toggle m-toggle-adv" data-idx="${idx}" aria-expanded="${String(Boolean(row.showAdv))}">
                      <span>Opsi Lanjutan (Harga Satuan)</span>
                      ${ICON_CHEVRON}
                    </button>
                    <div class="pwa-accordion-body m-adv-box" ${row.showAdv ? '' : 'hidden'}>
                      <div class="pwa-field" style="margin-bottom: 0;">
                        <label for="m-price-${idx}">Harga Satuan (Rp)</label>
                        <input type="number" id="m-price-${idx}" class="num-right m-price" data-idx="${idx}" min="0" step="1" value="${esc(priceVal)}" inputmode="numeric">
                      </div>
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

  container.querySelectorAll('.pwa-seg-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.bulkMode = btn.dataset.mode;
      renderBulkView(container, { state });
    });
  });

  container.querySelector('#m-date').addEventListener('change', (e) => {
    state.bulkDate = e.target.value;
  });

  container.querySelector('#m-desc').addEventListener('input', (e) => {
    state.bulkDesc = e.target.value;
  });

  container.querySelectorAll('.m-item').forEach((sel) => {
    sel.addEventListener('change', () => {
      const idx = Number(sel.dataset.idx);
      state.bulkRows[idx].item_uuid = sel.value;
      const it = itemMap.get(sel.value);
      state.bulkRows[idx].unit_price = it && it.type === 'RAW_MATERIAL' ? String(it.latest_price ?? 0) : '';
      renderBulkView(container, { state });
    });
  });

  container.querySelectorAll('.m-batch').forEach((inp) => {
    inp.addEventListener('input', () => {
      state.bulkRows[Number(inp.dataset.idx)].batch_no = inp.value;
    });
  });

  container.querySelectorAll('.m-dist').forEach((inp) => {
    inp.addEventListener('input', () => {
      state.bulkRows[Number(inp.dataset.idx)].distribution = inp.value;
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
      state.bulkRows[Number(inp.dataset.idx)].unit_price = inp.value;
    });
  });

  container.querySelectorAll('.m-toggle-adv').forEach((btn) => {
    btn.addEventListener('click', () => {
      const idx = Number(btn.dataset.idx);
      state.bulkRows[idx].showAdv = !state.bulkRows[idx].showAdv;
      renderBulkView(container, { state });
    });
  });

  container.querySelectorAll('.btn-remove-row').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.bulkRows.splice(Number(btn.dataset.idx), 1);
      renderBulkView(container, { state });
    });
  });

  container.querySelector('#btn-add-row').addEventListener('click', () => {
    state.bulkRows.push(createEmptyRow());
    renderBulkView(container, { state });
  });

  container.querySelector('#btn-save-bulk').addEventListener('click', async () => {
    if (window.__pwaSyncLocked) {
      showToast('Wajib sync terlebih dahulu sebelum menyimpan perubahan.');
      return;
    }

    const desc = (state.bulkDesc || '').trim();
    if (!desc) {
      showToast('Keterangan umum wajib diisi');
      return;
    }

    const validRows = state.bulkRows
      .filter((r) => r.item_uuid && Number(r.qty) > 0)
      .map((r) => {
        const it = itemMap.get(r.item_uuid);
        const isRaw = it?.type === 'RAW_MATERIAL';
        return {
          item_uuid: r.item_uuid,
          date: state.bulkDate || todayDateStr(),
          description: desc,
          batch_no: r.batch_no,
          distribution: isRaw ? '' : r.distribution,
          exp: isRaw ? r.distribution : '',
          in_qty: mode === 'IN' ? Number(r.qty) : 0,
          out_qty: mode === 'OUT' ? Number(r.qty) : 0,
          unit_price: isRaw && r.unit_price !== '' ? Number(r.unit_price) : isRaw ? undefined : 0,
        };
      });

    if (validRows.length === 0) {
      showToast('Pilih minimal 1 barang dengan jumlah > 0');
      return;
    }

    const savedCount = await saveBulkTransactions(validRows);
    state.bulkRows = [createEmptyRow()];
    state.bulkDesc = '';
    await updateConnectionAndGate();
    showToast(`${savedCount} transaksi disimpan`);
    renderBulkView(container, { state });
  });

  await updateConnectionAndGate();
}
