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

export async function renderSummaryView(container, { state, onOpenDetail }) {
  const yearMonth = state.summaryMonth || currentYearMonth();
  const metrics = await getSummaryMetrics(yearMonth);

  container.innerHTML = `
    <div class="pwa-card" style="margin-bottom: 10px;">
      <div class="pwa-field" style="margin-bottom: 0;">
        <label for="r-month">Periode Bulan</label>
        <input type="month" id="r-month" value="${esc(yearMonth)}">
      </div>
    </div>

    <div class="pwa-metrics-grid">
      <div class="pwa-metric-card">
        <span class="pwa-metric-label">Produk Jadi</span>
        <strong class="pwa-metric-value">${formatNumberId(metrics.totalFinished)}</strong>
      </div>
      <div class="pwa-metric-card">
        <span class="pwa-metric-label">Bahan Baku</span>
        <strong class="pwa-metric-value">${formatNumberId(metrics.totalRaw)}</strong>
      </div>
      <div class="pwa-metric-card">
        <span class="pwa-metric-label">Mutasi Bulan Ini</span>
        <strong class="pwa-metric-value">${formatNumberId(metrics.monthTransCount)}</strong>
      </div>
      <div class="pwa-metric-card">
        <span class="pwa-metric-label">Stok &le; 0</span>
        <strong class="pwa-metric-value ${metrics.lowStockItems.length > 0 ? 'is-negative' : ''}">
          ${formatNumberId(metrics.lowStockItems.length)}
        </strong>
      </div>
    </div>

    <div class="pwa-card" style="margin: 10px 0;">
      <div class="pwa-metric-label">Pengeluaran Bahan Baku (${esc(yearMonth)})</div>
      <div class="pwa-metric-value" style="margin-top: 4px;">${formatCurrencyId(metrics.monthRawExpense)}</div>
    </div>

    <div class="pwa-section-title">Barang Stok Kosong / Minus</div>
    <div class="pwa-list">
      ${
        metrics.lowStockItems.length === 0
          ? `<div class="pwa-empty">Semua barang memiliki stok positif.</div>`
          : metrics.lowStockItems
              .map(
                (it) => `
                <button type="button" class="pwa-row" data-uuid="${esc(it.uuid)}">
                  <div class="pwa-row-main">
                    <span class="pwa-row-title">${esc(it.name)}</span>
                    <span class="pwa-row-value is-negative">${formatNumberId(it.balance)} ${esc(it.unit || '')}</span>
                  </div>
                  <div class="pwa-row-sub">${esc(it.type === 'RAW_MATERIAL' ? 'Bahan Baku' : 'Produk Jadi')}</div>
                </button>
              `
              )
              .join('')
      }
    </div>
  `;

  container.querySelector('#r-month').addEventListener('change', (e) => {
    state.summaryMonth = e.target.value || currentYearMonth();
    renderSummaryView(container, { state, onOpenDetail });
  });

  container.querySelectorAll('.pwa-row[data-uuid]').forEach((row) => {
    row.addEventListener('click', () => onOpenDetail(row.dataset.uuid));
  });
}
