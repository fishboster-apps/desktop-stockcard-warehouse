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

export async function renderBulkView(container, { state }) {
  const mode = state.bulkMode || 'IN'; // 'IN' | 'OUT'
  const dateVal = state.bulkDate || todayDateStr();
  const descVal = state.bulkDesc || '';
  if (!state.bulkRows || state.bulkRows.length === 0) {
    state.bulkRows = [createEmptyRow()];
  }

  const items = await getActiveItemsWithBalance();
  const itemMap = new Map(items.map((it) => [it.uuid, it]));

  container.innerHTML = `
    <div class="pwa-segmented" role="tablist">
      <button type="button" class="pwa-seg-btn ${mode === 'IN' ? 'is-active' : ''}" data-mode="IN">Massal: Masuk</button>
      <button type="button" class="pwa-seg-btn ${mode === 'OUT' ? 'is-active' : ''}" data-mode="OUT">Massal: Keluar</button>
    </div>

    <div class="pwa-card" style="margin-bottom: 10px;">
      <div class="pwa-field">
        <label for="m-date">Tanggal *</label>
        <input type="date" id="m-date" value="${esc(dateVal)}">
      </div>
      <div class="pwa-field" style="margin-bottom: 0;">
        <label for="m-desc">Keterangan Umum *</label>
        <input type="text" id="m-desc" value="${esc(descVal)}" placeholder="Misal: Penerimaan Supplier / Produksi">
      </div>
    </div>

    <div id="bulk-rows">
      ${state.bulkRows
        .map((row, idx) => {
          const selectedItem = itemMap.get(row.item_uuid);
          const isRaw = selectedItem?.type === 'RAW_MATERIAL';
          const priceVal = row.unit_price !== '' ? row.unit_price : selectedItem?.latest_price ?? 0;

          return `
            <div class="pwa-card pwa-bulk-card" data-idx="${idx}">
              <div class="pwa-bulk-head">
                <strong>Barang #${idx + 1}</strong>
                ${
                  state.bulkRows.length > 1
                    ? `<button type="button" class="btn btn-secondary btn-sm btn-remove-row" data-idx="${idx}" aria-label="Hapus baris">✕</button>`
                    : ''
                }
              </div>

              <div class="pwa-field">
                <label>Nama Barang *</label>
                <select class="m-item" data-idx="${idx}">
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
                  <label>No. Batch</label>
                  <input type="text" class="m-batch" data-idx="${idx}" value="${esc(row.batch_no)}" placeholder="Opsional">
                </div>
                <div class="pwa-field">
                  <label>Distribusi / Exp</label>
                  <input type="text" class="m-dist" data-idx="${idx}" value="${esc(row.distribution)}" placeholder="Opsional">
                </div>
              </div>

              <div class="pwa-field" style="margin-bottom: 0;">
                <label>Jumlah *</label>
                <input type="number" class="num-right m-qty" data-idx="${idx}" min="0.01" step="any" value="${esc(row.qty)}" placeholder="0" inputmode="decimal">
              </div>

              ${
                isRaw
                  ? `
                <button type="button" class="pwa-collapse-btn m-toggle-adv" data-idx="${idx}" style="margin-top:8px;">
                  ${row.showAdv ? '▼' : '▶'} Opsi Lanjutan (Harga Satuan)
                </button>
                <div class="m-adv-box" ${row.showAdv ? '' : 'hidden'}>
                  <div class="pwa-field" style="margin-bottom:0;">
                    <label>Harga Satuan (Rp)</label>
                    <input type="number" class="num-right m-price" data-idx="${idx}" min="0" step="1" value="${esc(priceVal)}" inputmode="numeric">
                  </div>
                </div>
              `
                  : ''
              }
            </div>
          `;
        })
        .join('')}
    </div>

    <div style="margin: 10px 0 12px;">
      <button type="button" class="btn btn-secondary" id="btn-add-row" style="width: 100%;" data-requires-sync-unlocked>+ Tambah Barang</button>
    </div>

    <div class="pwa-sticky-footer">
      <button type="button" class="btn ${mode === 'IN' ? 'btn-in' : 'btn-out'}" id="btn-save-bulk" style="width: 100%;" data-requires-sync-unlocked>
        Simpan Semua (${mode === 'IN' ? 'Masuk' : 'Keluar'})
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
      state.bulkRows[idx].unit_price = it ? String(it.latest_price ?? 0) : '';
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
    const desc = (state.bulkDesc || '').trim();
    if (!desc) {
      showToast('Keterangan umum wajib diisi');
      return;
    }

    const validRows = state.bulkRows
      .filter((r) => r.item_uuid && Number(r.qty) > 0)
      .map((r) => ({
        item_uuid: r.item_uuid,
        date: state.bulkDate || todayDateStr(),
        description: desc,
        batch_no: r.batch_no,
        distribution: r.distribution,
        in_qty: mode === 'IN' ? Number(r.qty) : 0,
        out_qty: mode === 'OUT' ? Number(r.qty) : 0,
        unit_price: r.unit_price !== '' ? Number(r.unit_price) : undefined,
      }));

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
