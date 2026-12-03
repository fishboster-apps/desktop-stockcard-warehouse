"""Excel export service for comprehensive Dashboard Analytics.

Generates a multi-sheet, beautifully styled Excel workbook using openpyxl:
- Sheet 1: Ringkasan Eksekutif (Executive Summary / KPI Snapshot)
- Sheet 2: Peringkat Keluar (All SKUs ranked by period out-quantity)
- Sheet 3: Pelanggan & Mitra / Keperluan Pemakaian (Aggregated description breakdown)
- Sheet 4: Distribusi Wilayah (Finished Goods distribution channels, omitted for Raw Material)
- Sheet 5: Kondisi Inventaris (Dual tables: Attention Items & Healthy Items)
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Union

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

# Typography & Color Palette
FONT_NAME = "Segoe UI"
FONT_TITLE = Font(name=FONT_NAME, size=14, bold=True, color="FFFFFF")
FONT_SUBTITLE = Font(name=FONT_NAME, size=10, italic=True, color="FFFFFF")
FONT_SECTION = Font(name=FONT_NAME, size=11, bold=True, color="1F4E79")
FONT_HEADER = Font(name=FONT_NAME, size=10, bold=True, color="1F4E79")
FONT_HEADER_ATTENTION = Font(name=FONT_NAME, size=10, bold=True, color="721C24")
FONT_HEADER_HEALTHY = Font(name=FONT_NAME, size=10, bold=True, color="0F5132")
FONT_BODY = Font(name=FONT_NAME, size=10, bold=False)
FONT_BODY_BOLD = Font(name=FONT_NAME, size=10, bold=True)
FONT_BODY_MUTED = Font(name=FONT_NAME, size=9, italic=True, color="666666")

# Fills
FILL_TITLE = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
FILL_HEADER = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
FILL_ZEBRA = PatternFill(start_color="F9FAFB", end_color="F9FAFB", fill_type="solid")
FILL_KPI_BOX = PatternFill(start_color="F2F4F8", end_color="F2F4F8", fill_type="solid")
FILL_ATTENTION_HEADER = PatternFill(start_color="F8D7DA", end_color="F8D7DA", fill_type="solid")
FILL_HEALTHY_HEADER = PatternFill(start_color="D1E7DD", end_color="D1E7DD", fill_type="solid")
FILL_TOTAL = PatternFill(start_color="E9ECEF", end_color="E9ECEF", fill_type="solid")

# Borders
BORDER_THIN = Side(border_style="thin", color="D0D7DE")
BORDER_MEDIUM = Side(border_style="medium", color="1F4E79")
BORDER_DOUBLE = Side(border_style="double", color="1F4E79")

CELL_BORDER = Border(left=BORDER_THIN, right=BORDER_THIN, top=BORDER_THIN, bottom=BORDER_THIN)
HEADER_BORDER = Border(left=BORDER_THIN, right=BORDER_THIN, top=BORDER_MEDIUM, bottom=BORDER_MEDIUM)
TOTAL_BORDER = Border(left=BORDER_THIN, right=BORDER_THIN, top=BORDER_THIN, bottom=BORDER_DOUBLE)

# Alignments
ALIGN_CENTER = Alignment(horizontal="center", vertical="center")
ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center")

# Number formats
FMT_INT = "#,##0"
FMT_QTY = "#,##0.##"
FMT_PERCENT = "0.0%"


def get_qty_number_format(val: Union[int, float]) -> str:
    """Return appropriate Excel number format string without trailing commas.

    - Whole numbers (e.g. 757, 1244.0): '#,##0' -> displayed as '757' and '1.244'
    - Fractional numbers (e.g. 12.5, 0.75): '#,##0.##' -> displayed as '12,5'
    """
    try:
        if float(val).is_integer():
            return FMT_INT
        return FMT_QTY
    except (ValueError, TypeError):
        return FMT_INT


def _auto_adjust_columns(ws: openpyxl.worksheet.worksheet.Worksheet, min_width: int = 10, max_width: int = 50) -> None:
    """Adjust column widths based on maximum string length in rows."""
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            # Skip merged title row in width calculation
            if cell.row == 1:
                continue
            val_str = str(cell.value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        adjusted = max(min_width, min(max_len + 3, max_width))
        ws.column_dimensions[col_letter].width = adjusted


class DashboardExportService:
    """Generates structured executive analytical Excel workbooks."""

    @classmethod
    def generate_excel(
        cls,
        data: Dict[str, Any],
        output_path: Union[str, Path],
    ) -> None:
        """Create and save a multi-sheet analytical report from dashboard data."""
        wb = openpyxl.Workbook()

        # Remove default initial sheet
        default_sheet = wb.active

        # 1. Sheet: Ringkasan Eksekutif
        ws_summary = wb.create_sheet(title="Ringkasan Eksekutif")
        cls._build_summary_sheet(ws_summary, data)

        # 2. Sheet: Peringkat Keluar (All SKUs)
        ws_ranking = wb.create_sheet(title="Peringkat Keluar")
        cls._build_ranking_sheet(ws_ranking, data)

        # 3. Sheet: Pelanggan & Mitra / Keperluan Pemakaian
        cat_is_fg = (data.get("item_type") == "FINISHED_GOODS")
        sheet3_title = "Pelanggan & Mitra" if cat_is_fg else "Keperluan Pemakaian"
        ws_keterangan = wb.create_sheet(title=sheet3_title)
        cls._build_keterangan_sheet(ws_keterangan, data, cat_is_fg)

        # 4. Sheet: Distribusi Wilayah (Only for Finished Goods)
        if cat_is_fg:
            ws_dist = wb.create_sheet(title="Distribusi Wilayah")
            cls._build_distribution_sheet(ws_dist, data)

        # 5. Sheet: Kondisi Inventaris (Dual Table: Attention & Healthy)
        ws_inventory = wb.create_sheet(title="Kondisi Inventaris")
        cls._build_inventory_sheet(ws_inventory, data)

        # Clean up default sheet
        if default_sheet in wb.worksheets:
            wb.remove(default_sheet)

        wb.save(str(output_path))

    @classmethod
    def _build_summary_sheet(cls, ws: openpyxl.worksheet.worksheet.Worksheet, data: Dict[str, Any]) -> None:
        """Render executive overview with KPI grid and primary drivers."""
        ws.views.sheetView[0].showGridLines = True
        ws.freeze_panes = "A4"

        cat_is_fg = (data.get("item_type") == "FINISHED_GOODS")
        cat_title = "PRODUK JADI" if cat_is_fg else "BAHAN BAKU"
        period_label = data.get("period_label", "Periode")

        # Row 1: Header Title
        ws.merge_cells("A1:G1")
        cell_t = ws["A1"]
        cell_t.value = f"RINGKASAN EKSEKUTIF ANALISIS STOK - {cat_title}"
        cell_t.font = FONT_TITLE
        cell_t.fill = FILL_TITLE
        cell_t.alignment = ALIGN_CENTER
        ws.row_dimensions[1].height = 28

        # Row 2: Subtitle Metadata
        ws.merge_cells("A2:G2")
        cell_sub = ws["A2"]
        now_str = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        cell_sub.value = f"Periode: {period_label}  |  Tanggal Cetak: {now_str}  |  Rentang: {data.get('period_start')} s/d {data.get('period_end')}"
        cell_sub.font = FONT_SUBTITLE
        cell_sub.fill = FILL_TITLE
        cell_sub.alignment = ALIGN_CENTER
        ws.row_dimensions[2].height = 20

        # Row 3: Blank separator
        ws.row_dimensions[3].height = 10

        # Row 4-11: Key KPI Metrics Table
        kpis = data.get("kpis", {})
        kpi_rows = [
            ("Total SKU Terdaftar", f"{kpis.get('total_skus', 0)} Item", "Jumlah total master barang aktif di database"),
            ("Stok Kritis (Minus)", f"{kpis.get('minus_items', 0)} Item", "Barang dengan saldo < 0 (memerlukan pengecekan mutasi masuk)"),
            ("Stok Habis (0)", f"{kpis.get('critical_items', 0) - kpis.get('minus_items', 0)} Item", "Barang dengan saldo tepat 0 (perlu pengadaan/produksi)"),
            ("Dead Stock (>30 Hari)", f"{kpis.get('dead_stock', 0)} Item", "Barang dengan saldo positif tanpa mutasi keluar > 30 hari"),
            ("Total Volume Keluar Periode", f"{kpis.get('total_out_period', 0):,.0f} Unit".replace(",", "."), "Akumulasi mutasi barang keluar dalam periode terpilih"),
            ("Total Volume Masuk Periode", f"{kpis.get('total_in_period', 0):,.0f} Unit".replace(",", "."), "Akumulasi mutasi barang masuk dalam periode terpilih"),
        ]

        ws.cell(row=4, column=1, value="INDIKATOR KINERJA UTAMA (KPI)").font = FONT_SECTION
        ws.merge_cells("A4:C4")

        headers = ["Indikator / Metrik", "Nilai", "Keterangan Operasional"]
        for c_idx, h_text in enumerate(headers, start=1):
            c = ws.cell(row=5, column=c_idx, value=h_text)
            c.font = FONT_HEADER
            c.fill = FILL_HEADER
            c.border = HEADER_BORDER
            c.alignment = ALIGN_CENTER if c_idx == 2 else ALIGN_LEFT
        ws.row_dimensions[5].height = 24

        curr_r = 6
        for ind, val, desc in kpi_rows:
            c1 = ws.cell(row=curr_r, column=1, value=ind)
            c2 = ws.cell(row=curr_r, column=2, value=val)
            c3 = ws.cell(row=curr_r, column=3, value=desc)
            for c in (c1, c2, c3):
                c.font = FONT_BODY
                c.border = CELL_BORDER
            c2.font = FONT_BODY_BOLD
            c2.alignment = ALIGN_CENTER
            ws.row_dimensions[curr_r].height = 20
            curr_r += 1

        # Summary Drivers Section (Top 1 Highlights)
        curr_r += 1
        ws.cell(row=curr_r, column=1, value="SOROTAN UTAMA PERIODE INI").font = FONT_SECTION
        curr_r += 1

        driver_headers = ["Kategori Sorotan", "Nama / Entitas Teratas", "Volume Terkait"]
        for c_idx, h_text in enumerate(driver_headers, start=1):
            c = ws.cell(row=curr_r, column=c_idx, value=h_text)
            c.font = FONT_HEADER
            c.fill = FILL_HEADER
            c.border = HEADER_BORDER
            c.alignment = ALIGN_CENTER if c_idx == 3 else ALIGN_LEFT
        ws.row_dimensions[curr_r].height = 24
        curr_r += 1

        fast_moving = data.get("fast_moving", [])
        top_fm = fast_moving[0] if fast_moving else None
        top_fm_name = f"{top_fm['name']} ({top_fm.get('code', '-')})" if top_fm else "Tidak ada transaksi"
        top_fm_qty = f"{top_fm['total_out']:,.0f} {top_fm.get('unit', '')}".replace(",", ".") if top_fm else "-"

        top_ket_list = data.get("top_keterangan", [])
        top_ket = top_ket_list[0] if top_ket_list else None
        ket_label_title = "Mitra / Pelanggan Terbesar" if cat_is_fg else "Keperluan Pemakaian Terbesar"
        top_ket_name = top_ket["label"] if top_ket else "Tidak ada transaksi"
        top_ket_qty = f"{top_ket['total_qty']:,.0f}".replace(",", ".") if top_ket else "-"

        driver_rows = [
            ("Barang Terlaris / Paling Banyak Keluar", top_fm_name, top_fm_qty),
            (ket_label_title, top_ket_name, top_ket_qty),
        ]

        if cat_is_fg:
            top_dist_list = data.get("top_distribution", [])
            top_dist = top_dist_list[0] if top_dist_list else None
            top_dist_name = top_dist["label"] if top_dist else "Tidak ada transaksi"
            top_dist_qty = f"{top_dist['total_qty']:,.0f}".replace(",", ".") if top_dist else "-"
            driver_rows.append(("Destinasi Distribusi Terbesar", top_dist_name, top_dist_qty))

        for cat_name, ent_name, vol_str in driver_rows:
            c1 = ws.cell(row=curr_r, column=1, value=cat_name)
            c2 = ws.cell(row=curr_r, column=2, value=ent_name)
            c3 = ws.cell(row=curr_r, column=3, value=vol_str)
            for c in (c1, c2, c3):
                c.font = FONT_BODY
                c.border = CELL_BORDER
            c2.font = FONT_BODY_BOLD
            c3.alignment = ALIGN_CENTER
            ws.row_dimensions[curr_r].height = 20
            curr_r += 1

        _auto_adjust_columns(ws, min_width=15, max_width=60)

    @classmethod
    def _build_ranking_sheet(cls, ws: openpyxl.worksheet.worksheet.Worksheet, data: Dict[str, Any]) -> None:
        """Render all SKUs sorted by period out-quantity descending."""
        ws.views.sheetView[0].showGridLines = True
        ws.freeze_panes = "A3"

        period_label = data.get("period_label", "Periode")
        total_out_period = float(data.get("kpis", {}).get("total_out_period", 0))

        # Title
        ws.merge_cells("A1:H1")
        cell_t = ws["A1"]
        cell_t.value = f"PERINGKAT PERPUTARAN BARANG KELUAR - {period_label.upper()}"
        cell_t.font = FONT_TITLE
        cell_t.fill = FILL_TITLE
        cell_t.alignment = ALIGN_CENTER
        ws.row_dimensions[1].height = 28

        # Headers
        headers = [
            ("Peringkat", ALIGN_CENTER),
            ("Kode Item", ALIGN_CENTER),
            ("Nama Item", ALIGN_LEFT),
            ("Satuan", ALIGN_CENTER),
            ("Total Keluar (Periode)", ALIGN_RIGHT),
            ("Total Masuk (Periode)", ALIGN_RIGHT),
            ("Sisa Stok Saat Ini", ALIGN_RIGHT),
            ("% Kontribusi Keluar", ALIGN_RIGHT),
        ]

        for col_idx, (h_title, h_align) in enumerate(headers, start=1):
            c = ws.cell(row=2, column=col_idx, value=h_title)
            c.font = FONT_HEADER
            c.fill = FILL_HEADER
            c.border = HEADER_BORDER
            c.alignment = h_align
        ws.row_dimensions[2].height = 25

        export_data = data.get("export", {})
        all_fast_moving = export_data.get("all_fast_moving", [])

        curr_r = 3
        total_out_sum = 0.0
        total_in_sum = 0.0

        for idx, item in enumerate(all_fast_moving, start=1):
            out_qty = float(item["total_out"])
            in_qty = float(item["total_in"])
            bal = float(item["current_balance"])
            pct = (out_qty / total_out_period) if total_out_period > 0 else 0.0

            total_out_sum += out_qty
            total_in_sum += in_qty

            c_rank = ws.cell(row=curr_r, column=1, value=idx)
            c_code = ws.cell(row=curr_r, column=2, value=item.get("code") or "-")
            c_name = ws.cell(row=curr_r, column=3, value=item.get("name"))
            c_unit = ws.cell(row=curr_r, column=4, value=item.get("unit") or "-")
            c_out = ws.cell(row=curr_r, column=5, value=out_qty)
            c_in = ws.cell(row=curr_r, column=6, value=in_qty)
            c_bal = ws.cell(row=curr_r, column=7, value=bal)
            c_pct = ws.cell(row=curr_r, column=8, value=pct)

            c_rank.alignment = ALIGN_CENTER
            c_code.alignment = ALIGN_CENTER
            c_name.alignment = ALIGN_LEFT
            c_unit.alignment = ALIGN_CENTER
            c_out.alignment = ALIGN_RIGHT
            c_in.alignment = ALIGN_RIGHT
            c_bal.alignment = ALIGN_RIGHT
            c_pct.alignment = ALIGN_RIGHT

            c_out.number_format = get_qty_number_format(out_qty)
            c_in.number_format = get_qty_number_format(in_qty)
            c_bal.number_format = get_qty_number_format(bal)
            c_pct.number_format = FMT_PERCENT

            # Format negative stock in red bold
            if bal < 0:
                c_bal.font = Font(name=FONT_NAME, size=10, bold=True, color="C00000")
            elif bal == 0:
                c_bal.font = Font(name=FONT_NAME, size=10, bold=True, color="B45309")

            is_even = (idx % 2 == 0)
            for c in (c_rank, c_code, c_name, c_unit, c_out, c_in, c_bal, c_pct):
                c.border = CELL_BORDER
                if is_even and c != c_bal:
                    c.fill = FILL_ZEBRA

            ws.row_dimensions[curr_r].height = 20
            curr_r += 1

        # Summary Row
        ws.cell(row=curr_r, column=1, value="TOTAL").alignment = ALIGN_CENTER
        ws.cell(row=curr_r, column=2, value="")
        ws.cell(row=curr_r, column=3, value=f"{len(all_fast_moving)} SKU Terdaftar")
        ws.cell(row=curr_r, column=4, value="")
        c_tot_out = ws.cell(row=curr_r, column=5, value=total_out_sum)
        c_tot_in = ws.cell(row=curr_r, column=6, value=total_in_sum)
        ws.cell(row=curr_r, column=7, value="")
        c_tot_pct = ws.cell(row=curr_r, column=8, value=1.0 if total_out_period > 0 else 0.0)

        c_tot_out.number_format = get_qty_number_format(total_out_sum)
        c_tot_in.number_format = get_qty_number_format(total_in_sum)
        c_tot_pct.number_format = FMT_PERCENT

        for col_i in range(1, 9):
            c = ws.cell(row=curr_r, column=col_i)
            c.font = FONT_BODY_BOLD
            c.fill = FILL_TOTAL
            c.border = TOTAL_BORDER

        ws.row_dimensions[curr_r].height = 22
        _auto_adjust_columns(ws, min_width=12, max_width=50)

    @classmethod
    def _build_keterangan_sheet(
        cls,
        ws: openpyxl.worksheet.worksheet.Worksheet,
        data: Dict[str, Any],
        is_finished_goods: bool,
    ) -> None:
        """Render breakdown by transaction description (Customers or Internal Production usage)."""
        ws.views.sheetView[0].showGridLines = True
        ws.freeze_panes = "A3"

        period_label = data.get("period_label", "Periode")
        total_out_period = float(data.get("kpis", {}).get("total_out_period", 0))

        entity_title = "PELANGGAN / MITRA PENERIMA" if is_finished_goods else "KEPERLUAN PEMAKAIAN / PRODUKSI"

        # Title
        ws.merge_cells("A1:E1")
        cell_t = ws["A1"]
        cell_t.value = f"ANALISIS MUTASI KELUAR BERDASARKAN {entity_title} - {period_label.upper()}"
        cell_t.font = FONT_TITLE
        cell_t.fill = FILL_TITLE
        cell_t.alignment = ALIGN_CENTER
        ws.row_dimensions[1].height = 28

        headers = [
            ("Peringkat", ALIGN_CENTER),
            (entity_title.title(), ALIGN_LEFT),
            ("Total Volume Keluar", ALIGN_RIGHT),
            ("Frekuensi Transaksi", ALIGN_CENTER),
            ("% Kontribusi", ALIGN_RIGHT),
        ]

        for col_idx, (h_title, h_align) in enumerate(headers, start=1):
            c = ws.cell(row=2, column=col_idx, value=h_title)
            c.font = FONT_HEADER
            c.fill = FILL_HEADER
            c.border = HEADER_BORDER
            c.alignment = h_align
        ws.row_dimensions[2].height = 25

        export_data = data.get("export", {})
        all_keterangan = export_data.get("all_keterangan", [])

        curr_r = 3
        total_qty_sum = 0.0
        total_trans_sum = 0

        for idx, item in enumerate(all_keterangan, start=1):
            qty = float(item["total_qty"])
            cnt = int(item.get("trans_count", 0))
            pct = (qty / total_out_period) if total_out_period > 0 else 0.0

            total_qty_sum += qty
            total_trans_sum += cnt

            c_rank = ws.cell(row=curr_r, column=1, value=idx)
            c_label = ws.cell(row=curr_r, column=2, value=item.get("label"))
            c_qty = ws.cell(row=curr_r, column=3, value=qty)
            c_cnt = ws.cell(row=curr_r, column=4, value=cnt)
            c_pct = ws.cell(row=curr_r, column=5, value=pct)

            c_rank.alignment = ALIGN_CENTER
            c_label.alignment = ALIGN_LEFT
            c_qty.alignment = ALIGN_RIGHT
            c_cnt.alignment = ALIGN_CENTER
            c_pct.alignment = ALIGN_RIGHT

            c_qty.number_format = get_qty_number_format(qty)
            c_cnt.number_format = FMT_INT
            c_pct.number_format = FMT_PERCENT

            is_even = (idx % 2 == 0)
            for c in (c_rank, c_label, c_qty, c_cnt, c_pct):
                c.font = FONT_BODY
                c.border = CELL_BORDER
                if is_even:
                    c.fill = FILL_ZEBRA

            ws.row_dimensions[curr_r].height = 20
            curr_r += 1

        # Summary Row
        ws.cell(row=curr_r, column=1, value="TOTAL").alignment = ALIGN_CENTER
        ws.cell(row=curr_r, column=2, value=f"{len(all_keterangan)} Entitas Terdata")
        c_tot_qty = ws.cell(row=curr_r, column=3, value=total_qty_sum)
        c_tot_cnt = ws.cell(row=curr_r, column=4, value=total_trans_sum)
        c_tot_pct = ws.cell(row=curr_r, column=5, value=1.0 if total_out_period > 0 else 0.0)

        c_tot_qty.number_format = get_qty_number_format(total_qty_sum)
        c_tot_cnt.number_format = FMT_INT
        c_tot_pct.number_format = FMT_PERCENT

        for col_i in range(1, 6):
            c = ws.cell(row=curr_r, column=col_i)
            c.font = FONT_BODY_BOLD
            c.fill = FILL_TOTAL
            c.border = TOTAL_BORDER

        ws.row_dimensions[curr_r].height = 22
        _auto_adjust_columns(ws, min_width=14, max_width=60)

    @classmethod
    def _build_distribution_sheet(cls, ws: openpyxl.worksheet.worksheet.Worksheet, data: Dict[str, Any]) -> None:
        """Render distribution channel breakdown (cities / regions)."""
        ws.views.sheetView[0].showGridLines = True
        ws.freeze_panes = "A3"

        period_label = data.get("period_label", "Periode")
        total_out_period = float(data.get("kpis", {}).get("total_out_period", 0))

        # Title
        ws.merge_cells("A1:E1")
        cell_t = ws["A1"]
        cell_t.value = f"ANALISIS JALUR DISTRIBUSI WILAYAH PENGIRIMAN - {period_label.upper()}"
        cell_t.font = FONT_TITLE
        cell_t.fill = FILL_TITLE
        cell_t.alignment = ALIGN_CENTER
        ws.row_dimensions[1].height = 28

        headers = [
            ("Peringkat", ALIGN_CENTER),
            ("Destinasi Wilayah / Kota", ALIGN_LEFT),
            ("Total Volume Terkirim", ALIGN_RIGHT),
            ("Frekuensi Pengiriman", ALIGN_CENTER),
            ("% Kontribusi Wilayah", ALIGN_RIGHT),
        ]

        for col_idx, (h_title, h_align) in enumerate(headers, start=1):
            c = ws.cell(row=2, column=col_idx, value=h_title)
            c.font = FONT_HEADER
            c.fill = FILL_HEADER
            c.border = HEADER_BORDER
            c.alignment = h_align
        ws.row_dimensions[2].height = 25

        export_data = data.get("export", {})
        all_dist = export_data.get("all_distribution", [])

        curr_r = 3
        total_qty_sum = 0.0
        total_trans_sum = 0

        for idx, item in enumerate(all_dist, start=1):
            qty = float(item["total_qty"])
            cnt = int(item.get("trans_count", 0))
            pct = (qty / total_out_period) if total_out_period > 0 else 0.0

            total_qty_sum += qty
            total_trans_sum += cnt

            c_rank = ws.cell(row=curr_r, column=1, value=idx)
            c_label = ws.cell(row=curr_r, column=2, value=item.get("label"))
            c_qty = ws.cell(row=curr_r, column=3, value=qty)
            c_cnt = ws.cell(row=curr_r, column=4, value=cnt)
            c_pct = ws.cell(row=curr_r, column=5, value=pct)

            c_rank.alignment = ALIGN_CENTER
            c_label.alignment = ALIGN_LEFT
            c_qty.alignment = ALIGN_RIGHT
            c_cnt.alignment = ALIGN_CENTER
            c_pct.alignment = ALIGN_RIGHT

            c_qty.number_format = get_qty_number_format(qty)
            c_cnt.number_format = FMT_INT
            c_pct.number_format = FMT_PERCENT

            is_even = (idx % 2 == 0)
            for c in (c_rank, c_label, c_qty, c_cnt, c_pct):
                c.font = FONT_BODY
                c.border = CELL_BORDER
                if is_even:
                    c.fill = FILL_ZEBRA

            ws.row_dimensions[curr_r].height = 20
            curr_r += 1

        # Summary Row
        ws.cell(row=curr_r, column=1, value="TOTAL").alignment = ALIGN_CENTER
        ws.cell(row=curr_r, column=2, value=f"{len(all_dist)} Wilayah Terdata")
        c_tot_qty = ws.cell(row=curr_r, column=3, value=total_qty_sum)
        c_tot_cnt = ws.cell(row=curr_r, column=4, value=total_trans_sum)
        c_tot_pct = ws.cell(row=curr_r, column=5, value=1.0 if total_out_period > 0 else 0.0)

        c_tot_qty.number_format = get_qty_number_format(total_qty_sum)
        c_tot_cnt.number_format = FMT_INT
        c_tot_pct.number_format = FMT_PERCENT

        for col_i in range(1, 6):
            c = ws.cell(row=curr_r, column=col_i)
            c.font = FONT_BODY_BOLD
            c.fill = FILL_TOTAL
            c.border = TOTAL_BORDER

        ws.row_dimensions[curr_r].height = 22
        _auto_adjust_columns(ws, min_width=14, max_width=50)

    @classmethod
    def _build_inventory_sheet(cls, ws: openpyxl.worksheet.worksheet.Worksheet, data: Dict[str, Any]) -> None:
        """Render dual tables: Attention Items (Critical) and Healthy Items (Safe)."""
        ws.views.sheetView[0].showGridLines = True
        ws.freeze_panes = "A4"

        cat_is_fg = (data.get("item_type") == "FINISHED_GOODS")
        cat_title = "PRODUK JADI" if cat_is_fg else "BAHAN BAKU"
        period_label = data.get("period_label", "Periode")

        # Title
        ws.merge_cells("A1:H1")
        cell_t = ws["A1"]
        cell_t.value = f"MONITORING KESEHATAN INVENTARIS STOK - {cat_title}"
        cell_t.font = FONT_TITLE
        cell_t.fill = FILL_TITLE
        cell_t.alignment = ALIGN_CENTER
        ws.row_dimensions[1].height = 28

        attention_items = data.get("attention_items", [])
        healthy_items = data.get("healthy_items", [])

        # ----------------------------------------------------------------------
        # SECTION 1: TABEL A - STOK MEMERLUKAN PERHATIAN
        # ----------------------------------------------------------------------
        ws.merge_cells("A2:H2")
        c_sec_a = ws["A2"]
        c_sec_a.value = f"🔴 DAFTAR STOK MEMERLUKAN PERHATIAN OPERASIONAL & PENGADAAN ({len(attention_items)} Item)"
        c_sec_a.font = Font(name=FONT_NAME, size=11, bold=True, color="721C24")
        c_sec_a.fill = FILL_ATTENTION_HEADER
        c_sec_a.alignment = ALIGN_LEFT
        ws.row_dimensions[2].height = 24

        headers_a = [
            ("Status", ALIGN_CENTER),
            ("Kode Item", ALIGN_CENTER),
            ("Nama Item", ALIGN_LEFT),
            ("Sisa Stok", ALIGN_RIGHT),
            ("Satuan", ALIGN_CENTER),
            ("Keluar Terakhir", ALIGN_CENTER),
            ("Hari Tidak Aktif", ALIGN_CENTER),
            ("Keterangan Operasional / Tindakan", ALIGN_LEFT),
        ]

        for col_idx, (h_title, h_align) in enumerate(headers_a, start=1):
            c = ws.cell(row=3, column=col_idx, value=h_title)
            c.font = FONT_HEADER_ATTENTION
            c.fill = FILL_ATTENTION_HEADER
            c.border = HEADER_BORDER
            c.alignment = h_align
        ws.row_dimensions[3].height = 24

        curr_r = 4
        if not attention_items:
            ws.merge_cells(f"A{curr_r}:H{curr_r}")
            c_empty = ws.cell(row=curr_r, column=1, value="✅ Tidak ada item yang memerlukan perhatian. Kondisi inventaris prima.")
            c_empty.font = FONT_BODY_BOLD
            c_empty.alignment = ALIGN_CENTER
            ws.row_dimensions[curr_r].height = 22
            curr_r += 1
        else:
            for item in attention_items:
                bal = float(item["balance"])
                status_code = item["status"]
                days = item.get("days_inactive")
                days_str = f"{days} hari" if days is not None else "-"

                if status_code == "MINUS":
                    action_note = "Stok minus! Harap verifikasi mutasi masuk fisik atau data input."
                elif status_code == "HABIS":
                    action_note = "Stok habis (0). Segera ajukan surat pesanan atau rencana produksi."
                else:
                    action_note = f"Dead stock ({days_str} tanpa pengeluaran). Evaluasi perputaran modal."

                c_status = ws.cell(row=curr_r, column=1, value=item.get("status_label"))
                c_code = ws.cell(row=curr_r, column=2, value=item.get("code") or "-")
                c_name = ws.cell(row=curr_r, column=3, value=item.get("name"))
                c_bal = ws.cell(row=curr_r, column=4, value=bal)
                c_unit = ws.cell(row=curr_r, column=5, value=item.get("unit") or "-")
                c_last = ws.cell(row=curr_r, column=6, value=item.get("last_out_date") or "-")
                c_days = ws.cell(row=curr_r, column=7, value=days_str)
                c_note = ws.cell(row=curr_r, column=8, value=action_note)

                c_status.alignment = ALIGN_CENTER
                c_code.alignment = ALIGN_CENTER
                c_name.alignment = ALIGN_LEFT
                c_bal.alignment = ALIGN_RIGHT
                c_unit.alignment = ALIGN_CENTER
                c_last.alignment = ALIGN_CENTER
                c_days.alignment = ALIGN_CENTER
                c_note.alignment = ALIGN_LEFT

                c_bal.number_format = get_qty_number_format(bal)

                # Status specific highlight
                if status_code == "MINUS":
                    c_bal.font = Font(name=FONT_NAME, size=10, bold=True, color="C00000")
                elif status_code == "HABIS":
                    c_bal.font = Font(name=FONT_NAME, size=10, bold=True, color="B45309")

                for c in (c_status, c_code, c_name, c_bal, c_unit, c_last, c_days, c_note):
                    if c != c_bal or status_code not in ("MINUS", "HABIS"):
                        c.font = FONT_BODY
                    c.border = CELL_BORDER

                ws.row_dimensions[curr_r].height = 20
                curr_r += 1

        # Blank spacing row
        curr_r += 1
        ws.row_dimensions[curr_r].height = 16
        curr_r += 1

        # ----------------------------------------------------------------------
        # SECTION 2: TABEL B - STOK AMAN & AKTIF
        # ----------------------------------------------------------------------
        ws.merge_cells(f"A{curr_r}:H{curr_r}")
        c_sec_b = ws[f"A{curr_r}"]
        c_sec_b.value = f"🟢 DAFTAR STOK AMAN & AKTIF ({len(healthy_items)} Item)"
        c_sec_b.font = Font(name=FONT_NAME, size=11, bold=True, color="0F5132")
        c_sec_b.fill = FILL_HEALTHY_HEADER
        c_sec_b.alignment = ALIGN_LEFT
        ws.row_dimensions[curr_r].height = 24
        curr_r += 1

        headers_b = [
            ("No", ALIGN_CENTER),
            ("Kode Item", ALIGN_CENTER),
            ("Nama Item", ALIGN_LEFT),
            ("Sisa Stok", ALIGN_RIGHT),
            ("Satuan", ALIGN_CENTER),
            ("Keluar Terakhir", ALIGN_CENTER),
            ("Hari Tidak Aktif", ALIGN_CENTER),
            ("Status Inventaris", ALIGN_CENTER),
        ]

        for col_idx, (h_title, h_align) in enumerate(headers_b, start=1):
            c = ws.cell(row=curr_r, column=col_idx, value=h_title)
            c.font = FONT_HEADER_HEALTHY
            c.fill = FILL_HEALTHY_HEADER
            c.border = HEADER_BORDER
            c.alignment = h_align
        ws.row_dimensions[curr_r].height = 24
        curr_r += 1

        if not healthy_items:
            ws.merge_cells(f"A{curr_r}:H{curr_r}")
            c_empty = ws.cell(row=curr_r, column=1, value="Tidak ada data item dengan stok aman.")
            c_empty.font = FONT_BODY_MUTED
            c_empty.alignment = ALIGN_CENTER
            ws.row_dimensions[curr_r].height = 20
            curr_r += 1
        else:
            for idx, item in enumerate(healthy_items, start=1):
                bal = float(item["balance"])
                days = item.get("days_inactive")
                days_str = f"{days} hari" if days is not None else "-"

                c_no = ws.cell(row=curr_r, column=1, value=idx)
                c_code = ws.cell(row=curr_r, column=2, value=item.get("code") or "-")
                c_name = ws.cell(row=curr_r, column=3, value=item.get("name"))
                c_bal = ws.cell(row=curr_r, column=4, value=bal)
                c_unit = ws.cell(row=curr_r, column=5, value=item.get("unit") or "-")
                c_last = ws.cell(row=curr_r, column=6, value=item.get("last_out_date") or "-")
                c_days = ws.cell(row=curr_r, column=7, value=days_str)
                c_stat = ws.cell(row=curr_r, column=8, value="🟢 Stok Aman")

                c_no.alignment = ALIGN_CENTER
                c_code.alignment = ALIGN_CENTER
                c_name.alignment = ALIGN_LEFT
                c_bal.alignment = ALIGN_RIGHT
                c_unit.alignment = ALIGN_CENTER
                c_last.alignment = ALIGN_CENTER
                c_days.alignment = ALIGN_CENTER
                c_stat.alignment = ALIGN_CENTER

                c_bal.number_format = get_qty_number_format(bal)

                is_even = (idx % 2 == 0)
                for c in (c_no, c_code, c_name, c_bal, c_unit, c_last, c_days, c_stat):
                    c.font = FONT_BODY
                    c.border = CELL_BORDER
                    if is_even:
                        c.fill = FILL_ZEBRA

                ws.row_dimensions[curr_r].height = 20
                curr_r += 1

        _auto_adjust_columns(ws, min_width=12, max_width=50)
