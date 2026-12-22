import { formatCurrencyId, formatNumberId, getSummaryMetrics } from '../store.js';

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function currentYearMonth() {
  return new Date().toISOString().slice(0, 7);
}

const ICON_CHEVRON_RIGHT = `
  <svg class="pwa-chevron-right" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m9 18 6-6-6-6"></path>
  </svg>
`;

export async function renderSummaryView(container, { state, onOpenDetail }) {
  const yearMonth = state.summaryMonth || currentYearMonth();
  const typeFilter = state.summaryLowFilter || 'ALL'; // 'ALL' | 'FINISHED_GOODS' | 'RAW_MATERIAL'
  const metrics = await getSummaryMetrics(yearMonth);

  const allLow = metrics.lowStockItems;
  const fgLowCount = allLow.filter((it) => it.type === 'FINISHED_GOODS').length;
  const rmLowCount = allLow.filter((it) => it.type === 'RAW_MATERIAL').length;
  const filteredLow =
    typeFilter === 'ALL' ? allLow : allLow.filter((it) => it.type === typeFilter);

  container.innerHTML = `
    <section class="pwa-card pwa-period-card" aria-label="Pilih periode">
      <label for="r-month" class="pwa-period-label">Periode Bulan</label>
      <input type="month" id="r-month" value="${esc(yearMonth)}" class="pwa-period-input pwa-tabular">
    </section>

    <section class="pwa-metrics-grid" aria-label="Metrik ringkasan stok">
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Produk Jadi</span>
        <strong class="pwa-metric-value">${formatNumberId(metrics.totalFinished)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Bahan Baku</span>
        <strong class="pwa-metric-value">${formatNumberId(metrics.totalRaw)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Mutasi Bulan Ini</span>
        <strong class="pwa-metric-value">${formatNumberId(metrics.monthTransCount)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Stok &le; 0</span>
        <strong class="pwa-metric-value ${allLow.length > 0 ? 'is-negative' : ''}">
          ${formatNumberId(allLow.length)}
        </strong>
      </article>
    </section>

    <section class="pwa-card pwa-expense-card" aria-label="Pengeluaran bahan baku">
      <div class="pwa-expense-label">Pengeluaran Bahan Baku (${esc(yearMonth)})</div>
      <div class="pwa-expense-value">${formatCurrencyId(metrics.monthRawExpense)}</div>
      <div class="pwa-row-sub">Hanya dihitung dari transaksi masuk Bahan Baku.</div>
    </section>

    <div class="pwa-section-head">
      <h2 class="pwa-section-title" style="margin: 0;">Barang Stok Kosong / Minus</h2>
      <span class="pwa-count-pill ${allLow.length > 0 ? 'is-danger' : 'is-ok'}">${formatNumberId(allLow.length)}</span>
    </div>

    <div class="pwa-filter-chips pwa-summary-chips" role="tablist" aria-label="Filter tipe stok kosong">
      <button type="button" class="pwa-filter-chip ${typeFilter === 'ALL' ? 'is-active' : ''}" data-low-filter="ALL" aria-pressed="${String(typeFilter === 'ALL')}">
        Semua (${formatNumberId(allLow.length)})
      </button>
      <button type="button" class="pwa-filter-chip ${typeFilter === 'FINISHED_GOODS' ? 'is-active' : ''}" data-low-filter="FINISHED_GOODS" aria-pressed="${String(typeFilter === 'FINISHED_GOODS')}">
        Produk Jadi (${formatNumberId(fgLowCount)})
      </button>
      <button type="button" class="pwa-filter-chip ${typeFilter === 'RAW_MATERIAL' ? 'is-active' : ''}" data-low-filter="RAW_MATERIAL" aria-pressed="${String(typeFilter === 'RAW_MATERIAL')}">
        Bahan Baku (${formatNumberId(rmLowCount)})
      </button>
    </div>

    <section class="pwa-list" aria-label="Daftar barang stok kosong atau minus">
      ${
        allLow.length === 0
          ? `<div class="pwa-empty">Semua barang memiliki stok positif.</div>`
          : filteredLow.length === 0
            ? `<div class="pwa-empty">Tidak ada stok kosong/minus pada kategori ini.</div>`
            : filteredLow
                .map((it) => {
                  const balClass = it.balance < 0 ? 'is-negative' : 'is-zero';
                  const unitHtml = it.unit ? ` <span class="pwa-unit">${esc(it.unit)}</span>` : '';
                  return `
                    <button type="button" class="pwa-row pwa-item-card" data-uuid="${esc(it.uuid)}">
                      <div class="pwa-item-info">
                        <div class="pwa-item-name">${esc(it.name)}</div>
                        ${
                          typeFilter === 'ALL'
                            ? `<div class="pwa-row-sub">${esc(it.type === 'RAW_MATERIAL' ? 'Bahan Baku' : 'Produk Jadi')}</div>`
                            : ''
                        }
                      </div>
                      <div class="pwa-summary-right">
                        <span class="pwa-item-bal ${balClass}">${formatNumberId(it.balance)}${unitHtml}</span>
                        ${ICON_CHEVRON_RIGHT}
                      </div>
                    </button>
                  `;
                })
                .join('')
      }
    </section>
  `;

  container.querySelector('#r-month').addEventListener('change', (e) => {
    state.summaryMonth = e.target.value || currentYearMonth();
    renderSummaryView(container, { state, onOpenDetail });
  });

  container.querySelectorAll('[data-low-filter]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.summaryLowFilter = btn.dataset.lowFilter;
      renderSummaryView(container, { state, onOpenDetail });
    });
  });

  container.querySelectorAll('.pwa-row[data-uuid]').forEach((row) => {
    row.addEventListener('click', () => onOpenDetail(row.dataset.uuid));
  });
}
