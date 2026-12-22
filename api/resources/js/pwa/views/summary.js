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
  <svg class="pwa-chevron-right" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m9 18 6-6-6-6"></path>
  </svg>
`;

export async function renderSummaryView(container, { state, onOpenDetail }) {
  const yearMonth = state.summaryMonth || currentYearMonth();
  const metrics = await getSummaryMetrics(yearMonth);
  const lowCount = metrics.lowStockItems.length;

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
        <strong class="pwa-metric-value ${lowCount > 0 ? 'is-negative' : ''}">
          ${formatNumberId(lowCount)}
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
      <span class="pwa-count-pill ${lowCount > 0 ? 'is-danger' : 'is-ok'}">${formatNumberId(lowCount)}</span>
    </div>

    <section class="pwa-list" aria-label="Daftar barang stok kosong atau minus">
      ${
        lowCount === 0
          ? `<div class="pwa-empty">Semua barang memiliki stok positif.</div>`
          : metrics.lowStockItems
              .map((it) => {
                const balClass = it.balance < 0 ? 'is-negative' : 'is-zero';
                const unitHtml = it.unit ? ` <span class="pwa-unit">${esc(it.unit)}</span>` : '';
                return `
                  <button type="button" class="pwa-row pwa-item-card" data-uuid="${esc(it.uuid)}">
                    <div class="pwa-item-info">
                      <div class="pwa-item-name">${esc(it.name)}</div>
                      <div class="pwa-row-sub">${esc(it.type === 'RAW_MATERIAL' ? 'Bahan Baku' : 'Produk Jadi')}</div>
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

  container.querySelectorAll('.pwa-row[data-uuid]').forEach((row) => {
    row.addEventListener('click', () => onOpenDetail(row.dataset.uuid));
  });
}
