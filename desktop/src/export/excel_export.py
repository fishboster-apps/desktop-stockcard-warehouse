"""Excel export generator for monthly stock cards using openpyxl.

Formatted for A4 portrait printing with narrow margins, dynamic headers,
and Excel SUM formulas.
"""

from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Set, Union

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

# Typography & Color Palette
FONT_NAME = "Segoe UI"
FONT_TITLE = Font(name=FONT_NAME, size=14, bold=True)
FONT_SECTION = Font(name=FONT_NAME, size=10, bold=True)
FONT_HEADER = Font(name=FONT_NAME, size=10, bold=True)
FONT_BODY = Font(name=FONT_NAME, size=10, bold=False)
FONT_BODY_BOLD = Font(name=FONT_NAME, size=10, bold=True)
FONT_BODY_MUTED = Font(name=FONT_NAME, size=10, italic=True, color="555555")

FILL_HEADER = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
FILL_TOTAL = PatternFill(start_color="FAFAFA", end_color="FAFAFA", fill_type="solid")
FILL_SUMMARY_HEADER = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
FONT_SUMMARY_HEADER = Font(name=FONT_NAME, size=10, bold=True, color="FFFFFF")
FILL_MONTH_BANNER = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
FONT_MONTH_BANNER = Font(name=FONT_NAME, size=10, bold=True, color="1F4E79")

MONTH_NAMES_FULL_ID = {
    1: "Januari", 2: "Februari", 3: "Maret", 4: "April", 5: "Mei", 6: "Juni",
    7: "Juli", 8: "Agustus", 9: "September", 10: "Oktober", 11: "November", 12: "Desember",
}

BORDER_THIN = Side(border_style="thin", color="CCCCCC")
BORDER_HEADER = Side(border_style="thin", color="999999")
BORDER_DOUBLE = Side(border_style="double", color="333333")

CELL_BORDER = Border(left=BORDER_THIN, right=BORDER_THIN, top=BORDER_THIN, bottom=BORDER_THIN)
HEADER_BORDER = Border(left=BORDER_HEADER, right=BORDER_HEADER, top=BORDER_HEADER, bottom=BORDER_HEADER)
TOTAL_BORDER = Border(left=BORDER_THIN, right=BORDER_THIN, top=BORDER_THIN, bottom=BORDER_DOUBLE)

ALIGN_CENTER = Alignment(horizontal="center", vertical="center")
ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
ALIGN_LEFT_WRAP = Alignment(horizontal="left", vertical="center", wrap_text=True)
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center")

NUMBER_FORMAT_INTEGER = "#,##0"
NUMBER_FORMAT_DECIMAL = "#,##0.##"
NUMBER_FORMAT_NO = "0"
NUMBER_FORMAT_QTY_DASH = '#,##0;-#,##0;"-"'
NUMBER_FORMAT_ACCOUNTING_RP = '_-"Rp"* #,##0_-;-"Rp"* #,##0_-;_-"Rp"* "-"_-;_-@_-'
FILL_PRICE_HEADER = PatternFill(start_color="1E6B52", end_color="1E6B52", fill_type="solid")
FILL_PRICE_CELL = PatternFill(start_color="F4FAF7", end_color="F4FAF7", fill_type="solid")
NUMBER_FORMAT_QTY = "#,##0.##"


def get_qty_number_format(val: Union[int, float]) -> str:
    """Return appropriate Excel number format string without trailing commas.

    - Whole numbers (e.g. 757, 1257.0): '#,##0' -> displayed as '757' and '1.257'
    - Fractional numbers (e.g. 12.5, 0.75): '#,##0.##' -> displayed as '12,5'
    """
    try:
        if float(val).is_integer():
            return NUMBER_FORMAT_INTEGER
        return NUMBER_FORMAT_DECIMAL
    except (ValueError, TypeError):
        return NUMBER_FORMAT_INTEGER


def sanitize_sheet_title(name: str, existing_titles: Optional[Set[str]] = None) -> str:
    """Sanitize and ensure uniqueness of an Excel worksheet title (max 31 chars)."""
    # Remove invalid characters: \ / ? * [ ] :
    clean = re.sub(r"[\\/*?:\[\]]", "_", name.strip())
    if not clean:
        clean = "Sheet"
    
    # Truncate to maximum 31 characters
    clean = clean[:31]

    if existing_titles is None:
        return clean

    unique_title = clean
    counter = 2
    while unique_title.lower() in (t.lower() for t in existing_titles):
        suffix = f"_{counter}"
        max_base_len = 31 - len(suffix)
        unique_title = f"{clean[:max_base_len]}{suffix}"
        counter += 1

    existing_titles.add(unique_title)
    return unique_title


def setup_sheet_page_layout(ws: openpyxl.worksheet.worksheet.Worksheet) -> None:
    """Configure page setup for A4 portrait printing with narrow margins."""
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT

    # Enable fit to 1 page wide, automatic height
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    # Narrow margins (in inches): top/bottom 0.5, left/right 0.25
    ws.page_margins.top = 0.5
    ws.page_margins.bottom = 0.5
    ws.page_margins.left = 0.25
    ws.page_margins.right = 0.25
    ws.page_margins.header = 0.2
    ws.page_margins.footer = 0.2

    # Repeat table header row (row 5) on multi-page printouts
    ws.print_title_rows = "5:5"


def populate_summary_sheet(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    cards: List[Dict[str, Any]],
    period_type: Optional[str] = None,
    period_label: Optional[str] = None,
    include_price: bool = False,
) -> None:
    """Populate summary sheet (RINGKASAN) displaying stock recapitulation across all items."""
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    ws.page_margins.top = 0.5
    ws.page_margins.bottom = 0.5
    ws.page_margins.left = 0.3
    ws.page_margins.right = 0.3
    ws.page_margins.header = 0.2
    ws.page_margins.footer = 0.2
    ws.print_title_rows = "5:5"

    # Check if keyword filtering is active on cards
    is_keyword_filtered = any(bool(c.get("keyword")) or c.get("hide_balance_column") for c in cards)
    keyword_val = next((c.get("keyword") for c in cards if c.get("keyword")), None)

    # Infer period type if not provided
    if period_type is None and cards:
        period_type = cards[0].get("period_type", "ANNUAL")
    is_annual = (period_type == "ANNUAL") or (cards and cards[0].get("month") is None and period_type != "CUSTOM")
    is_custom = (period_type == "CUSTOM")

    # If keyword is filtered, balance columns are omitted
    show_balance_cols = (is_annual or is_custom) and not is_keyword_filtered

    if period_label is None and cards:
        if is_annual:
            period_label = cards[0].get("period_label", f"Tahun {cards[0].get('year')}")
        else:
            period_label = cards[0].get("period_label", f"{cards[0].get('month')} {cards[0].get('year')}")
    elif period_label is None:
        period_label = "-"

    # 1. Document Title (Row 1)
    if show_balance_cols:
        end_col_letter = "J" if include_price else "H"
    else:
        end_col_letter = "H" if include_price else "F"
    ws.merge_cells(f"A1:{end_col_letter}1")
    title_cell = ws["A1"]
    title_cell.value = "RINGKASAN REKAPITULASI KARTU STOK"
    title_cell.font = FONT_TITLE
    title_cell.alignment = ALIGN_CENTER
    ws.row_dimensions[1].height = 26
    ws.row_dimensions[2].height = 6

    # 2. Metadata (Row 3 & 4)
    ws.merge_cells(f"A3:{end_col_letter}3")
    meta_cell = ws["A3"]
    meta_cell.value = f"Periode : {period_label}"
    meta_cell.font = FONT_SECTION
    meta_cell.alignment = ALIGN_LEFT
    ws.row_dimensions[3].height = 18

    if is_keyword_filtered and keyword_val:
        ws.merge_cells(f"A4:{end_col_letter}4")
        kw_cell = ws["A4"]
        kw_cell.value = f"Filter Keterangan : \"{keyword_val}\""
        kw_cell.font = FONT_BODY_BOLD
        kw_cell.alignment = ALIGN_LEFT
        ws.row_dimensions[4].height = 18
    else:
        ws.row_dimensions[4].height = 6

    # 3. Table Headers (Row 5)
    if show_balance_cols:
        headers = [
            ("No", ALIGN_CENTER),
            ("Kode Barang", ALIGN_CENTER),
            ("Nama Barang", ALIGN_LEFT),
            ("Satuan", ALIGN_CENTER),
            ("Saldo Awal", ALIGN_RIGHT),
            ("Total Masuk", ALIGN_RIGHT),
            ("Total Keluar", ALIGN_RIGHT),
            ("Saldo Akhir", ALIGN_RIGHT),
        ]
    else:
        headers = [
            ("No", ALIGN_CENTER),
            ("Kode Barang", ALIGN_CENTER),
            ("Nama Barang", ALIGN_LEFT),
            ("Satuan", ALIGN_CENTER),
            ("Total Masuk", ALIGN_RIGHT),
            ("Total Keluar", ALIGN_RIGHT),
        ]
    if include_price:
        headers.append(("Harga Satuan (Rp)", ALIGN_RIGHT))
        headers.append(("Total Harga (Rp)", ALIGN_RIGHT))

    for col_idx, (header_text, align) in enumerate(headers, start=1):
        cell = ws.cell(row=5, column=col_idx, value=header_text)
        cell.font = FONT_SUMMARY_HEADER
        cell.fill = FILL_PRICE_HEADER if (include_price and col_idx > len(headers) - 2) else FILL_SUMMARY_HEADER
        cell.border = HEADER_BORDER
        cell.alignment = align

    ws.row_dimensions[5].height = 22

    # 4. Data Rows (Row 6..N)
    current_row = 6
    for idx, card in enumerate(cards, start=1):
        item = card.get("item", {})
        code = item.get("code") or "-"
        name = item.get("name") or "-"
        unit = item.get("unit") or "-"
        total_in = float(card.get("total_in", 0.0))
        total_out = float(card.get("total_out", 0.0))

        if show_balance_cols:
            init_bal = float(card.get("initial_balance", 0.0))
            ending_bal = float(card.get("ending_balance", 0.0))
            row_data = [
                (idx, ALIGN_CENTER),
                (code, ALIGN_CENTER),
                (name, ALIGN_LEFT_WRAP),
                (unit, ALIGN_CENTER),
                (init_bal, ALIGN_RIGHT),
                (total_in, ALIGN_RIGHT),
                (total_out, ALIGN_RIGHT),
                (ending_bal, ALIGN_RIGHT),
            ]
        else:
            row_data = [
                (idx, ALIGN_CENTER),
                (code, ALIGN_CENTER),
                (name, ALIGN_LEFT_WRAP),
                (unit, ALIGN_CENTER),
                (total_in, ALIGN_RIGHT),
                (total_out, ALIGN_RIGHT),
            ]
        if include_price:
            keluar_col_letter = "G" if show_balance_cols else "F"
            tot_harga_col_letter = "J" if show_balance_cols else "H"
            unit_formula = f"=IF({keluar_col_letter}{current_row}>0, {tot_harga_col_letter}{current_row}/{keluar_col_letter}{current_row}, 0)"
            row_data.append((unit_formula, ALIGN_RIGHT))
            row_data.append((float(card.get("total_expense", 0.0)), ALIGN_RIGHT))

        for col_idx, (val, align) in enumerate(row_data, start=1):
            cell = ws.cell(row=current_row, column=col_idx, value=val)
            cell.font = FONT_BODY
            cell.border = CELL_BORDER
            cell.alignment = align
            if col_idx == 1:
                cell.number_format = NUMBER_FORMAT_NO
            elif include_price and col_idx >= len(row_data) - 1:
                cell.number_format = NUMBER_FORMAT_ACCOUNTING_RP
                cell.fill = FILL_PRICE_CELL
            elif isinstance(val, (int, float)) and col_idx >= 5:
                cell.number_format = get_qty_number_format(val)

        ws.row_dimensions[current_row].height = 20
        current_row += 1

    def _col_fmt(key: str) -> str:
        total_val = sum(float(c.get(key, 0.0) or 0.0) for c in cards)
        if abs(total_val - round(total_val)) < 0.005:
            return NUMBER_FORMAT_INTEGER
        return NUMBER_FORMAT_DECIMAL

    # 5. Grand Total Row with SUM Formulas
    total_row = current_row
    last_data_row = current_row - 1

    ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=4)
    lbl_cell = ws.cell(row=total_row, column=1, value="TOTAL KESELURUHAN :")
    lbl_cell.font = FONT_BODY_BOLD
    lbl_cell.alignment = ALIGN_RIGHT

    for c in range(1, 5):
        cell = ws.cell(row=total_row, column=c)
        cell.fill = FILL_TOTAL
        cell.border = TOTAL_BORDER

    if show_balance_cols:
        for col_idx, letter, key in [
            (5, "E", "initial_balance"),
            (6, "F", "total_in"),
            (7, "G", "total_out"),
            (8, "H", "ending_balance"),
        ]:
            c_cell = ws.cell(row=total_row, column=col_idx)
            if last_data_row >= 6:
                c_cell.value = f"=SUM({letter}6:{letter}{last_data_row})"
            else:
                c_cell.value = 0.0
            c_cell.font = FONT_BODY_BOLD
            c_cell.alignment = ALIGN_RIGHT
            c_cell.fill = FILL_TOTAL
            c_cell.border = TOTAL_BORDER
            c_cell.number_format = _col_fmt(key)

    if include_price:
        unit_col_idx = 9 if show_balance_cols else 7
        tot_col_idx = 10 if show_balance_cols else 8
        unit_letter = "I" if show_balance_cols else "G"
        tot_letter = "J" if show_balance_cols else "H"

        u_cell = ws.cell(row=total_row, column=unit_col_idx, value="")
        u_cell.font = FONT_BODY_BOLD
        u_cell.fill = FILL_TOTAL
        u_cell.border = TOTAL_BORDER

        exp_cell = ws.cell(row=total_row, column=tot_col_idx)
        exp_cell.value = f"=SUM({tot_letter}6:{tot_letter}{last_data_row})" if last_data_row >= 6 else 0.0
        exp_cell.font = FONT_BODY_BOLD
        exp_cell.alignment = ALIGN_RIGHT
        exp_cell.fill = FILL_TOTAL
        exp_cell.border = TOTAL_BORDER
        exp_cell.number_format = NUMBER_FORMAT_ACCOUNTING_RP
        ws.column_dimensions[unit_letter].width = 18
        ws.column_dimensions[tot_letter].width = 20

        zero_count = sum(int(c.get("zero_price_out_count", 0)) for c in cards)
        if zero_count > 0:
            note_row = total_row + 2
            ws.merge_cells(f"A{note_row}:{end_col_letter}{note_row}")
            note_cell = ws.cell(
                row=note_row,
                column=1,
                value=f"* Catatan: Terdapat {zero_count} transaksi keluar dengan harga Rp 0.",
            )
            note_cell.font = FONT_BODY
    else:
        for col_idx, letter, key in [(5, "E", "total_in"), (6, "F", "total_out")]:
            c_cell = ws.cell(row=total_row, column=col_idx)
            if last_data_row >= 6:
                c_cell.value = f"=SUM({letter}6:{letter}{last_data_row})"
            else:
                c_cell.value = 0.0
            c_cell.font = FONT_BODY_BOLD
            c_cell.alignment = ALIGN_RIGHT
            c_cell.fill = FILL_TOTAL
            c_cell.border = TOTAL_BORDER
            c_cell.number_format = _col_fmt(key)

    if include_price:
        unit_col_idx = 9 if show_balance_cols else 7
        tot_col_idx = 10 if show_balance_cols else 8
        unit_letter = "I" if show_balance_cols else "G"
        tot_letter = "J" if show_balance_cols else "H"

        u_cell = ws.cell(row=total_row, column=unit_col_idx, value="")
        u_cell.font = FONT_BODY_BOLD
        u_cell.fill = FILL_TOTAL
        u_cell.border = TOTAL_BORDER

        exp_cell = ws.cell(row=total_row, column=tot_col_idx)
        exp_cell.value = f"=SUM({tot_letter}6:{tot_letter}{last_data_row})" if last_data_row >= 6 else 0.0
        exp_cell.font = FONT_BODY_BOLD
        exp_cell.alignment = ALIGN_RIGHT
        exp_cell.fill = FILL_TOTAL
        exp_cell.border = TOTAL_BORDER
        exp_cell.number_format = NUMBER_FORMAT_ACCOUNTING_RP
        ws.column_dimensions[unit_letter].width = 18
        ws.column_dimensions[tot_letter].width = 20

        zero_count = sum(int(c.get("zero_price_out_count", 0)) for c in cards)
        if zero_count > 0:
            note_row = total_row + 2
            ws.merge_cells(f"A{note_row}:{end_col_letter}{note_row}")
            note_cell = ws.cell(
                row=note_row,
                column=1,
                value=f"* Catatan: Terdapat {zero_count} transaksi keluar dengan harga Rp 0.",
            )
            note_cell.font = FONT_BODY

    ws.row_dimensions[total_row].height = 22

    # 6. Column Widths
    if show_balance_cols:
        column_widths = {
            "A": 6.0,   # No
            "B": 16.0,  # Kode Barang
            "C": 34.0,  # Nama Barang
            "D": 10.0,  # Satuan
            "E": 14.0,  # Saldo Awal
            "F": 14.0,  # Total Masuk
            "G": 14.0,  # Total Keluar
            "H": 14.0,  # Saldo Akhir
        }
    else:
        column_widths = {
            "A": 6.0,   # No
            "B": 16.0,  # Kode Barang
            "C": 36.0,  # Nama Barang
            "D": 12.0,  # Satuan
            "E": 16.0,  # Total Masuk
            "F": 16.0,  # Total Keluar
        }

    for col_letter, width in column_widths.items():
        ws.column_dimensions[col_letter].width = width


def format_date_id(iso_date: str) -> str:
    """Convert ISO date 'YYYY-MM-DD' to Indonesian format 'dd-mm-yyyy'."""
    if not iso_date:
        return ""
    try:
        parts = iso_date.strip().split("-")
        if len(parts) == 3:
            return f"{parts[2]}-{parts[1]}-{parts[0]}"
        return iso_date
    except Exception:
        return iso_date


def populate_stock_card_sheet(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    card: Dict[str, Any],
    split_monthly: bool = False,
    include_price: bool = False,
) -> None:
    """Populate a single worksheet with formatted stock card data."""
    setup_sheet_page_layout(ws)
    written_tx_rows: List[tuple] = []

    item = card["item"]
    is_raw_material = item.get("type") == "RAW_MATERIAL"
    unit_str = item.get("unit") or "-"
    item_name = item.get("name", "")
    period_str = card.get("period_label", f"{card.get('month')} {card.get('year')}")
    keyword = card.get("keyword")
    hide_bal = bool(card.get("hide_balance_column") or keyword)

    # --------------------------------------------------------------------------
    # 1. Document Title (Row 1)
    # --------------------------------------------------------------------------
    title_end_col = ("I" if include_price else "G") if hide_bal else ("J" if include_price else "H")
    ws.merge_cells(f"A1:{title_end_col}1")
    title_cell = ws["A1"]
    title_cell.value = "KARTU STOK"
    title_cell.font = FONT_TITLE
    title_cell.alignment = ALIGN_CENTER
    ws.row_dimensions[1].height = 26

    # Row 2: Empty spacing
    ws.row_dimensions[2].height = 6

    # --------------------------------------------------------------------------
    # 2. Metadata Information (Rows 3 & 4)
    # --------------------------------------------------------------------------
    if hide_bal:
        ws.merge_cells("A3:D3")
        name_cell = ws["A3"]
        name_cell.value = f"Nama Barang : {item_name}"
        name_cell.font = FONT_SECTION
        name_cell.alignment = ALIGN_LEFT

        ws.merge_cells("E3:G3")
        period_cell = ws["E3"]
        period_cell.value = f"Periode : {period_str}"
        period_cell.font = FONT_SECTION
        period_cell.alignment = ALIGN_RIGHT

        ws.merge_cells("A4:D4")
        unit_cell = ws["A4"]
        unit_cell.value = f"Satuan          : {unit_str}"
        unit_cell.font = FONT_BODY
        unit_cell.alignment = ALIGN_LEFT

        ws.merge_cells("E4:G4")
        kw_cell = ws["E4"]
        kw_cell.value = f"Filter Keterangan : \"{keyword}\""
        kw_cell.font = FONT_BODY_BOLD
        kw_cell.alignment = ALIGN_RIGHT
    else:
        ws.merge_cells("A3:E3")
        name_cell = ws["A3"]
        name_cell.value = f"Nama Barang : {item_name}"
        name_cell.font = FONT_SECTION
        name_cell.alignment = ALIGN_LEFT

        ws.merge_cells(f"F3:{title_end_col}3")
        period_cell = ws["F3"]
        period_cell.value = f"Periode : {period_str}"
        period_cell.font = FONT_SECTION
        period_cell.alignment = ALIGN_RIGHT

        ws.merge_cells("A4:E4")
        unit_cell = ws["A4"]
        unit_cell.value = f"Satuan          : {unit_str}"
        unit_cell.font = FONT_BODY
        unit_cell.alignment = ALIGN_LEFT

    ws.row_dimensions[3].height = 18
    ws.row_dimensions[4].height = 18

    # --------------------------------------------------------------------------
    # 3. Table Column Headers (Row 5)
    # --------------------------------------------------------------------------
    # Column 4 is contextual: "Exp" for RAW_MATERIAL, "Distribusi" for FINISHED_GOODS
    col4_title = "Exp" if is_raw_material else "Distribusi"
    if hide_bal:
        headers = [
            ("No", ALIGN_CENTER),
            ("Tanggal", ALIGN_CENTER),
            ("Keterangan", ALIGN_LEFT),
            (col4_title, ALIGN_LEFT),
            ("No. Batch", ALIGN_CENTER),
            ("Masuk", ALIGN_RIGHT),
            ("Keluar", ALIGN_RIGHT),
        ]
    else:
        headers = [
            ("No", ALIGN_CENTER),
            ("Tanggal", ALIGN_CENTER),
            ("Keterangan", ALIGN_LEFT),
            (col4_title, ALIGN_LEFT),
            ("No. Batch", ALIGN_CENTER),
            ("Masuk", ALIGN_RIGHT),
            ("Keluar", ALIGN_RIGHT),
            ("Sisa", ALIGN_RIGHT),
        ]

    for col_idx, (header_text, align) in enumerate(headers, start=1):
        cell = ws.cell(row=5, column=col_idx, value=header_text)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.border = HEADER_BORDER
        cell.alignment = align

    ws.row_dimensions[5].height = 22

    # --------------------------------------------------------------------------
    # 4. Data Rows & Total Row
    # --------------------------------------------------------------------------
    init_bal = float(card.get("initial_balance", 0.0))
    is_annual = (card.get("period_type") == "ANNUAL") or (card.get("period_type") != "CUSTOM" and card.get("month") is None)
    transactions = card.get("transactions", [])

    has_card_decimals = (not init_bal.is_integer()) or any(
        (not float(tx.get("in_qty", 0.0)).is_integer()) or
        (not float(tx.get("out_qty", 0.0)).is_integer()) or
        (not float(tx.get("balance", 0.0)).is_integer())
        for tx in transactions
    )
    card_total_format = NUMBER_FORMAT_DECIMAL if has_card_decimals else NUMBER_FORMAT_INTEGER

    if hide_bal:
        if split_monthly and (is_annual or card.get("period_type") == "CUSTOM") and transactions:
            # ----------------------------------------------------------------------
            # 4. Filtered Keyword Layout with Monthly Partitioning (7 Columns A..G)
            # ----------------------------------------------------------------------
            txs_by_period: Dict[tuple, List[Dict[str, Any]]] = {}
            for tx in transactions:
                try:
                    parts = tx["date"].split("-")
                    y, m = int(parts[0]), int(parts[1])
                except Exception:
                    y, m = card.get("year", 2026), 1
                txs_by_period.setdefault((y, m), []).append(tx)

            current_row = 6
            subtotal_rows: List[int] = []

            for (y, m) in sorted(txs_by_period.keys()):
                month_txs = txs_by_period[(y, m)]
                m_name = MONTH_NAMES_FULL_ID.get(m, f"Bulan {m}")

                # 4.1 Month Section Header Banner (Cols 1..7)
                ws.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=7)
                banner_cell = ws.cell(row=current_row, column=1, value=f"--- BULAN {m_name.upper()} {y} ---")
                banner_cell.font = FONT_MONTH_BANNER
                banner_cell.alignment = ALIGN_CENTER
                for c in range(1, 8):
                    cell = ws.cell(row=current_row, column=c)
                    cell.fill = FILL_MONTH_BANNER
                    cell.border = CELL_BORDER
                ws.row_dimensions[current_row].height = 20
                current_row += 1

                # 4.2 Transaction Data Rows for this Month
                start_tx_row = current_row
                for tx in month_txs:
                    written_tx_rows.append((current_row, tx))
                    in_qty = float(tx.get("in_qty", 0.0))
                    out_qty = float(tx.get("out_qty", 0.0))
                    dist_or_exp = tx.get("exp") if is_raw_material else tx.get("distribution")

                    row_data = [
                        (tx.get("no"), ALIGN_CENTER, None),
                        (tx.get("date_display", tx.get("date")), ALIGN_CENTER, None),
                        (tx.get("description"), ALIGN_LEFT_WRAP, None),
                        (dist_or_exp or "-", ALIGN_LEFT_WRAP, None),
                        (tx.get("batch_no") or "-", ALIGN_CENTER, None),
                        (in_qty if in_qty > 0 else "-", ALIGN_RIGHT, None),
                        (out_qty if out_qty > 0 else "-", ALIGN_RIGHT, None),
                    ]

                    for col_idx, (val, align, _) in enumerate(row_data, start=1):
                        cell = ws.cell(row=current_row, column=col_idx, value=val)
                        cell.font = FONT_BODY
                        cell.border = CELL_BORDER
                        cell.alignment = align
                        if col_idx == 1:
                            cell.number_format = NUMBER_FORMAT_NO
                        elif isinstance(val, (int, float)):
                            cell.number_format = get_qty_number_format(val)

                    ws.row_dimensions[current_row].height = 20
                    current_row += 1
                end_tx_row = current_row - 1

                # 4.3 Monthly Subtotal Row (Cols 1..5 merged, F and G summed)
                subtotal_row = current_row
                ws.merge_cells(start_row=subtotal_row, start_column=1, end_row=subtotal_row, end_column=5)
                sub_lbl = ws.cell(row=subtotal_row, column=1, value=f"Subtotal {m_name} :")
                sub_lbl.font = FONT_BODY_BOLD
                sub_lbl.alignment = ALIGN_RIGHT

                for c in range(1, 6):
                    cell = ws.cell(row=subtotal_row, column=c)
                    cell.fill = FILL_TOTAL
                    cell.border = TOTAL_BORDER

                sum_in = ws.cell(row=subtotal_row, column=6)
                sum_in.value = f"=SUM(F{start_tx_row}:F{end_tx_row})"
                sum_in.font = FONT_BODY_BOLD
                sum_in.alignment = ALIGN_RIGHT
                sum_in.fill = FILL_TOTAL
                sum_in.border = TOTAL_BORDER
                sum_in.number_format = card_total_format

                sum_out = ws.cell(row=subtotal_row, column=7)
                sum_out.value = f"=SUM(G{start_tx_row}:G{end_tx_row})"
                sum_out.font = FONT_BODY_BOLD
                sum_out.alignment = ALIGN_RIGHT
                sum_out.fill = FILL_TOTAL
                sum_out.border = TOTAL_BORDER
                sum_out.number_format = card_total_format

                ws.row_dimensions[subtotal_row].height = 22
                subtotal_rows.append(subtotal_row)
                current_row += 1

            # 4.4 Grand Total Row
            total_row = current_row
            ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=5)
            total_text = "Total Masuk & Keluar (Setahun) :" if is_annual else "Total Masuk & Keluar (Seluruh Periode) :"
            total_lbl_cell = ws.cell(row=total_row, column=1, value=total_text)
            total_lbl_cell.font = FONT_BODY_BOLD
            total_lbl_cell.alignment = ALIGN_RIGHT

            for c in range(1, 6):
                cell = ws.cell(row=total_row, column=c)
                cell.fill = FILL_TOTAL
                cell.border = TOTAL_BORDER

            sum_in_cell = ws.cell(row=total_row, column=6)
            sub_in_refs = ",".join(f"F{r}" for r in subtotal_rows) if subtotal_rows else "0"
            sum_in_cell.value = f"=SUM({sub_in_refs})" if subtotal_rows else 0.0
            sum_in_cell.font = FONT_BODY_BOLD
            sum_in_cell.alignment = ALIGN_RIGHT
            sum_in_cell.fill = FILL_TOTAL
            sum_in_cell.border = TOTAL_BORDER
            sum_in_cell.number_format = card_total_format

            sum_out_cell = ws.cell(row=total_row, column=7)
            sub_out_refs = ",".join(f"G{r}" for r in subtotal_rows) if subtotal_rows else "0"
            sum_out_cell.value = f"=SUM({sub_out_refs})" if subtotal_rows else 0.0
            sum_out_cell.font = FONT_BODY_BOLD
            sum_out_cell.alignment = ALIGN_RIGHT
            sum_out_cell.fill = FILL_TOTAL
            sum_out_cell.border = TOTAL_BORDER
            sum_out_cell.number_format = card_total_format

            ws.row_dimensions[total_row].height = 22

            column_widths = {
                "A": 5.5,   # No
                "B": 12.0,  # Tanggal
                "C": 30.0,  # Keterangan
                "D": 20.0,  # Distribusi / Exp
                "E": 14.0,  # No. Batch
                "F": 13.0,  # Masuk
                "G": 13.0,  # Keluar
            }
            for col_letter, width in column_widths.items():
                ws.column_dimensions[col_letter].width = width

        else:
            # ----------------------------------------------------------------------
            # 4. Filtered Keyword Layout (Continuous, 7 Columns A..G)
            # ----------------------------------------------------------------------
            current_row = 6
            for tx in transactions:
                written_tx_rows.append((current_row, tx))
                in_qty = float(tx.get("in_qty", 0.0))
                out_qty = float(tx.get("out_qty", 0.0))
                dist_or_exp = tx.get("exp") if is_raw_material else tx.get("distribution")

                row_data = [
                    (tx.get("no"), ALIGN_CENTER, None),
                    (tx.get("date_display", tx.get("date")), ALIGN_CENTER, None),
                    (tx.get("description"), ALIGN_LEFT_WRAP, None),
                    (dist_or_exp or "-", ALIGN_LEFT_WRAP, None),
                    (tx.get("batch_no") or "-", ALIGN_CENTER, None),
                    (in_qty if in_qty > 0 else "-", ALIGN_RIGHT, None),
                    (out_qty if out_qty > 0 else "-", ALIGN_RIGHT, None),
                ]

                for col_idx, (val, align, _) in enumerate(row_data, start=1):
                    cell = ws.cell(row=current_row, column=col_idx, value=val)
                    cell.font = FONT_BODY
                    cell.border = CELL_BORDER
                    cell.alignment = align
                    if col_idx == 1:
                        cell.number_format = NUMBER_FORMAT_NO
                    elif isinstance(val, (int, float)):
                        cell.number_format = get_qty_number_format(val)

                ws.row_dimensions[current_row].height = 20
                current_row += 1

            # Total Summary Row for 7 Columns
            total_row = current_row
            ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=5)
            total_lbl_cell = ws.cell(row=total_row, column=1, value="Total Masuk & Keluar :")
            total_lbl_cell.font = FONT_BODY_BOLD
            total_lbl_cell.alignment = ALIGN_RIGHT

            for c in range(1, 6):
                cell = ws.cell(row=total_row, column=c)
                cell.fill = FILL_TOTAL
                cell.border = TOTAL_BORDER

            sum_in_cell = ws.cell(row=total_row, column=6)
            if transactions:
                sum_in_cell.value = f"=SUM(F6:F{total_row - 1})"
            else:
                sum_in_cell.value = 0.0
            sum_in_cell.font = FONT_BODY_BOLD
            sum_in_cell.alignment = ALIGN_RIGHT
            sum_in_cell.fill = FILL_TOTAL
            sum_in_cell.border = TOTAL_BORDER
            sum_in_cell.number_format = card_total_format

            sum_out_cell = ws.cell(row=total_row, column=7)
            if transactions:
                sum_out_cell.value = f"=SUM(G6:G{total_row - 1})"
            else:
                sum_out_cell.value = 0.0
            sum_out_cell.font = FONT_BODY_BOLD
            sum_out_cell.alignment = ALIGN_RIGHT
            sum_out_cell.fill = FILL_TOTAL
            sum_out_cell.border = TOTAL_BORDER
            sum_out_cell.number_format = card_total_format

            ws.row_dimensions[total_row].height = 22

            column_widths = {
                "A": 5.5,   # No
                "B": 12.0,  # Tanggal
                "C": 30.0,  # Keterangan
                "D": 20.0,  # Distribusi / Exp
                "E": 14.0,  # No. Batch
                "F": 13.0,  # Masuk
                "G": 13.0,  # Keluar
            }
            for col_letter, width in column_widths.items():
                ws.column_dimensions[col_letter].width = width

    elif split_monthly and (is_annual or card.get("period_type") == "CUSTOM") and transactions:
        # ----------------------------------------------------------------------
        # 4. Monthly Partitioned Layout (for Annual or Custom Multi-Month Cards)
        # ----------------------------------------------------------------------
        txs_by_period: Dict[tuple, List[Dict[str, Any]]] = {}
        for tx in transactions:
            try:
                parts = tx["date"].split("-")
                y, m = int(parts[0]), int(parts[1])
            except Exception:
                y, m = card.get("year", 2026), 1
            txs_by_period.setdefault((y, m), []).append(tx)

        current_row = 6
        subtotal_rows: List[int] = []
        is_first_month = True

        for (y, m) in sorted(txs_by_period.keys()):
            month_txs = txs_by_period[(y, m)]
            m_name = MONTH_NAMES_FULL_ID.get(m, f"Bulan {m}")
            first_tx = month_txs[0]
            m_init_bal = float(first_tx["balance"]) - float(first_tx["in_qty"]) + float(first_tx["out_qty"])
            m_end_bal = float(month_txs[-1]["balance"])

            # 4.1 Month Section Header Banner
            ws.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=8)
            banner_cell = ws.cell(row=current_row, column=1, value=f"--- BULAN {m_name.upper()} {y} ---")
            banner_cell.font = FONT_MONTH_BANNER
            banner_cell.alignment = ALIGN_CENTER
            for c in range(1, 9):
                cell = ws.cell(row=current_row, column=c)
                cell.fill = FILL_MONTH_BANNER
                cell.border = CELL_BORDER
            ws.row_dimensions[current_row].height = 20
            current_row += 1

            # 4.2 Month Opening Balance Row
            if is_first_month and card.get("period_type") == "CUSTOM" and card.get("start_date"):
                first_date_str = format_date_id(card["start_date"])
                saldo_lbl = "Saldo awal periode"
            else:
                first_date_str = f"01-{m:02d}-{y}"
                saldo_lbl = f"Saldo awal bulan {m_name}"
            is_first_month = False

            m_initial_values = [
                ("-", ALIGN_CENTER, None),
                (first_date_str, ALIGN_CENTER, None),
                (saldo_lbl, ALIGN_LEFT, FONT_BODY_MUTED),
                ("-", ALIGN_CENTER, FONT_BODY_MUTED),
                ("-", ALIGN_CENTER, FONT_BODY_MUTED),
                ("-", ALIGN_RIGHT, FONT_BODY_MUTED),
                ("-", ALIGN_RIGHT, FONT_BODY_MUTED),
                (m_init_bal, ALIGN_RIGHT, FONT_BODY_BOLD),
            ]
            for col_idx, (val, align, custom_font) in enumerate(m_initial_values, start=1):
                cell = ws.cell(row=current_row, column=col_idx, value=val)
                cell.font = custom_font or FONT_BODY
                cell.border = CELL_BORDER
                cell.alignment = align
                if isinstance(val, (int, float)):
                    cell.number_format = get_qty_number_format(val)
            init_bal_row = current_row
            ws.row_dimensions[current_row].height = 20
            current_row += 1

            # 4.3 Transaction Data Rows for this Month
            start_tx_row = current_row
            for tx in month_txs:
                written_tx_rows.append((current_row, tx))
                in_qty = float(tx.get("in_qty", 0.0))
                out_qty = float(tx.get("out_qty", 0.0))
                dist_or_exp = tx.get("exp") if is_raw_material else tx.get("distribution")
                sisa_formula = f"=H{current_row - 1}+F{current_row}-G{current_row}"

                row_data = [
                    (tx.get("no"), ALIGN_CENTER, None),
                    (tx.get("date_display", tx.get("date")), ALIGN_CENTER, None),
                    (tx.get("description"), ALIGN_LEFT_WRAP, None),
                    (dist_or_exp or "-", ALIGN_LEFT_WRAP, None),
                    (tx.get("batch_no") or "-", ALIGN_CENTER, None),
                    (in_qty if in_qty > 0 else 0, ALIGN_RIGHT, None),
                    (out_qty if out_qty > 0 else 0, ALIGN_RIGHT, None),
                    (sisa_formula, ALIGN_RIGHT, None),
                ]

                for col_idx, (val, align, _) in enumerate(row_data, start=1):
                    cell = ws.cell(row=current_row, column=col_idx, value=val)
                    cell.font = FONT_BODY
                    cell.border = CELL_BORDER
                    cell.alignment = align
                    if col_idx == 1:
                        cell.number_format = NUMBER_FORMAT_NO
                    elif col_idx in (6, 7):
                        cell.number_format = NUMBER_FORMAT_QTY_DASH if val == 0 else get_qty_number_format(val)
                    elif col_idx == 8:
                        cell.number_format = get_qty_number_format(float(tx.get("balance", 0.0)))

                ws.row_dimensions[current_row].height = 20
                current_row += 1
            end_tx_row = current_row - 1

            # 4.4 Monthly Subtotal Row
            subtotal_row = current_row
            ws.merge_cells(start_row=subtotal_row, start_column=1, end_row=subtotal_row, end_column=5)
            sub_lbl = ws.cell(row=subtotal_row, column=1, value=f"Subtotal {m_name} :")
            sub_lbl.font = FONT_BODY_BOLD
            sub_lbl.alignment = ALIGN_RIGHT

            for c in range(1, 6):
                cell = ws.cell(row=subtotal_row, column=c)
                cell.fill = FILL_TOTAL
                cell.border = TOTAL_BORDER

            sum_in = ws.cell(row=subtotal_row, column=6)
            sum_in.value = f"=SUM(F{start_tx_row}:F{end_tx_row})"
            sum_in.font = FONT_BODY_BOLD
            sum_in.alignment = ALIGN_RIGHT
            sum_in.fill = FILL_TOTAL
            sum_in.border = TOTAL_BORDER
            sum_in.number_format = card_total_format

            sum_out = ws.cell(row=subtotal_row, column=7)
            sum_out.value = f"=SUM(G{start_tx_row}:G{end_tx_row})"
            sum_out.font = FONT_BODY_BOLD
            sum_out.alignment = ALIGN_RIGHT
            sum_out.fill = FILL_TOTAL
            sum_out.border = TOTAL_BORDER
            sum_out.number_format = card_total_format

            bal_cell = ws.cell(row=subtotal_row, column=8, value=f"=H{init_bal_row}+F{subtotal_row}-G{subtotal_row}")
            bal_cell.font = FONT_BODY_BOLD
            bal_cell.alignment = ALIGN_RIGHT
            bal_cell.fill = FILL_TOTAL
            bal_cell.border = TOTAL_BORDER
            bal_cell.number_format = get_qty_number_format(m_end_bal)

            ws.row_dimensions[subtotal_row].height = 22
            subtotal_rows.append(subtotal_row)
            current_row += 1

        # 4.5 Grand Total Row
        total_row = current_row
        ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=5)
        total_text = "Total Masuk & Keluar (Setahun) :" if is_annual else "Total Masuk & Keluar (Seluruh Periode) :"
        total_lbl_cell = ws.cell(row=total_row, column=1, value=total_text)
        total_lbl_cell.font = FONT_BODY_BOLD
        total_lbl_cell.alignment = ALIGN_RIGHT

        for c in range(1, 6):
            cell = ws.cell(row=total_row, column=c)
            cell.fill = FILL_TOTAL
            cell.border = TOTAL_BORDER

        sum_in_cell = ws.cell(row=total_row, column=6)
        sub_in_refs = ",".join(f"F{r}" for r in subtotal_rows)
        sum_in_cell.value = f"=SUM({sub_in_refs})"
        sum_in_cell.font = FONT_BODY_BOLD
        sum_in_cell.alignment = ALIGN_RIGHT
        sum_in_cell.fill = FILL_TOTAL
        sum_in_cell.border = TOTAL_BORDER
        sum_in_cell.number_format = card_total_format

        sum_out_cell = ws.cell(row=total_row, column=7)
        sub_out_refs = ",".join(f"G{r}" for r in subtotal_rows)
        sum_out_cell.value = f"=SUM({sub_out_refs})"
        sum_out_cell.font = FONT_BODY_BOLD
        sum_out_cell.alignment = ALIGN_RIGHT
        sum_out_cell.fill = FILL_TOTAL
        sum_out_cell.border = TOTAL_BORDER
        sum_out_cell.number_format = card_total_format

        ending_bal = float(card.get("ending_balance", init_bal))
        is_split = split_monthly and (is_annual or card.get("period_type") == "CUSTOM") and transactions
        bal_val = ending_bal if is_split else f"=H6+F{total_row}-G{total_row}"
        bal_cell = ws.cell(row=total_row, column=8, value=bal_val)
        bal_cell.font = FONT_BODY_BOLD
        bal_cell.alignment = ALIGN_RIGHT
        bal_cell.fill = FILL_TOTAL
        bal_cell.border = TOTAL_BORDER
        bal_cell.number_format = get_qty_number_format(ending_bal)

        ws.row_dimensions[total_row].height = 22

    else:
        # ----------------------------------------------------------------------
        # 4. Standard Continuous Layout
        # ----------------------------------------------------------------------
        if card.get("period_type") == "CUSTOM":
            first_date_str = format_date_id(card.get("start_date", ""))
            saldo_lbl = "Saldo awal periode"
        elif is_annual:
            first_date_str = f"01-01-{card.get('year', '')}"
            saldo_lbl = "Saldo awal tahun"
        else:
            first_date_str = f"01-{card.get('month', 1):02d}-{card.get('year', '')}"
            saldo_lbl = "Saldo awal bulan"

        initial_row_values = [
            ("-", ALIGN_CENTER, None),
            (first_date_str, ALIGN_CENTER, None),
            (saldo_lbl, ALIGN_LEFT, FONT_BODY_MUTED),
            ("-", ALIGN_CENTER, FONT_BODY_MUTED),
            ("-", ALIGN_CENTER, FONT_BODY_MUTED),
            ("-", ALIGN_RIGHT, FONT_BODY_MUTED),
            ("-", ALIGN_RIGHT, FONT_BODY_MUTED),
            (init_bal, ALIGN_RIGHT, FONT_BODY_BOLD),
        ]

        for col_idx, (val, align, custom_font) in enumerate(initial_row_values, start=1):
            cell = ws.cell(row=6, column=col_idx, value=val)
            cell.font = custom_font or FONT_BODY
            cell.border = CELL_BORDER
            cell.alignment = align
            if isinstance(val, (int, float)):
                cell.number_format = get_qty_number_format(val)

        ws.row_dimensions[6].height = 20

        # 5. Transactions Data Rows (Row 7..N)
        current_row = 7
        for tx in transactions:
            written_tx_rows.append((current_row, tx))
            in_qty = float(tx.get("in_qty", 0.0))
            out_qty = float(tx.get("out_qty", 0.0))
            dist_or_exp = tx.get("exp") if is_raw_material else tx.get("distribution")
            sisa_formula = f"=H{current_row - 1}+F{current_row}-G{current_row}"

            row_data = [
                (tx.get("no"), ALIGN_CENTER, None),
                (tx.get("date_display", tx.get("date")), ALIGN_CENTER, None),
                (tx.get("description"), ALIGN_LEFT_WRAP, None),
                (dist_or_exp or "-", ALIGN_LEFT_WRAP, None),
                (tx.get("batch_no") or "-", ALIGN_CENTER, None),
                (in_qty if in_qty > 0 else 0, ALIGN_RIGHT, None),
                (out_qty if out_qty > 0 else 0, ALIGN_RIGHT, None),
                (sisa_formula, ALIGN_RIGHT, None),
            ]

            for col_idx, (val, align, _) in enumerate(row_data, start=1):
                cell = ws.cell(row=current_row, column=col_idx, value=val)
                cell.font = FONT_BODY
                cell.border = CELL_BORDER
                cell.alignment = align
                if col_idx == 1:
                    cell.number_format = NUMBER_FORMAT_NO
                elif col_idx in (6, 7):
                    cell.number_format = NUMBER_FORMAT_QTY_DASH if val == 0 else get_qty_number_format(val)
                elif col_idx == 8:
                    cell.number_format = get_qty_number_format(float(tx.get("balance", 0.0)))

            ws.row_dimensions[current_row].height = 20
            current_row += 1

        # 6. Total Summary Row with Excel SUM Formulas
        total_row = current_row

        ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=5)
        total_lbl_cell = ws.cell(row=total_row, column=1, value="Total Masuk & Keluar :")
        total_lbl_cell.font = FONT_BODY_BOLD
        total_lbl_cell.alignment = ALIGN_RIGHT

        for c in range(1, 6):
            cell = ws.cell(row=total_row, column=c)
            cell.fill = FILL_TOTAL
            cell.border = TOTAL_BORDER

        sum_in_cell = ws.cell(row=total_row, column=6)
        if transactions:
            sum_in_cell.value = f"=SUM(F7:F{total_row - 1})"
        else:
            sum_in_cell.value = 0.0
        sum_in_cell.font = FONT_BODY_BOLD
        sum_in_cell.alignment = ALIGN_RIGHT
        sum_in_cell.fill = FILL_TOTAL
        sum_in_cell.border = TOTAL_BORDER
        sum_in_cell.number_format = card_total_format

        sum_out_cell = ws.cell(row=total_row, column=7)
        if transactions:
            sum_out_cell.value = f"=SUM(G7:G{total_row - 1})"
        else:
            sum_out_cell.value = 0.0
        sum_out_cell.font = FONT_BODY_BOLD
        sum_out_cell.alignment = ALIGN_RIGHT
        sum_out_cell.fill = FILL_TOTAL
        sum_out_cell.border = TOTAL_BORDER
        sum_out_cell.number_format = card_total_format

        ending_bal = float(card.get("ending_balance", init_bal))
        is_split = split_monthly and (is_annual or card.get("period_type") == "CUSTOM") and transactions
        bal_val = ending_bal if is_split else f"=H6+F{total_row}-G{total_row}"
        bal_cell = ws.cell(row=total_row, column=8, value=bal_val)
        bal_cell.font = FONT_BODY_BOLD
        bal_cell.alignment = ALIGN_RIGHT
        bal_cell.fill = FILL_TOTAL
        bal_cell.border = TOTAL_BORDER
        bal_cell.number_format = get_qty_number_format(ending_bal)

        ws.row_dimensions[total_row].height = 22

    # --------------------------------------------------------------------------
    # 7. Column Widths
    # --------------------------------------------------------------------------
    column_widths = {
        "A": 5.5,   # No
        "B": 12.0,  # Tanggal
        "C": 26.0,  # Keterangan
        "D": 18.0,  # Distribusi / Exp
        "E": 13.0,  # No. Batch
        "F": 11.0,  # Masuk
        "G": 11.0,  # Keluar
        "H": 12.0,  # Sisa
    }
    for col_letter, width in column_widths.items():
        ws.column_dimensions[col_letter].width = width

    if include_price:
        from openpyxl.utils import get_column_letter

        price_col = 8 if hide_bal else 9
        total_col = price_col + 1
        for col_i, h_text in [(price_col, "Harga Satuan (Rp)"), (total_col, "Total Harga (Rp)")]:
            h_cell = ws.cell(row=5, column=col_i, value=h_text)
            h_cell.font = FONT_HEADER
            h_cell.fill = FILL_PRICE_HEADER
            h_cell.border = HEADER_BORDER
            h_cell.alignment = ALIGN_RIGHT

        for r_idx, tx in written_tx_rows:
            u_p = float(tx.get("unit_price") or 0.0)
            t_p = float(tx.get("total_price") or 0.0)
            for col_i, val in [(price_col, u_p), (total_col, t_p)]:
                c = ws.cell(row=r_idx, column=col_i, value=val)
                c.font = FONT_BODY
                c.border = CELL_BORDER
                c.alignment = ALIGN_RIGHT
                c.fill = FILL_PRICE_CELL
                c.number_format = NUMBER_FORMAT_ACCOUNTING_RP

        ws.column_dimensions[get_column_letter(price_col)].width = 18.0
        ws.column_dimensions[get_column_letter(total_col)].width = 20.0

        if not hide_bal and not (split_monthly and (is_annual or card.get("period_type") == "CUSTOM") and transactions):
            last_tx_r = 6 + len(transactions)
            tot_r = last_tx_r + 1
            u_tot = ws.cell(row=tot_r, column=price_col, value="")
            u_tot.fill = FILL_TOTAL
            u_tot.border = TOTAL_BORDER
            val_exp = ws.cell(
                row=tot_r,
                column=total_col,
                value=f'=SUMIF(G7:G{last_tx_r}, ">0", J7:J{last_tx_r})' if last_tx_r >= 7 else 0.0,
            )
            val_exp.font = FONT_BODY_BOLD
            val_exp.alignment = ALIGN_RIGHT
            val_exp.fill = FILL_TOTAL
            val_exp.border = TOTAL_BORDER
            val_exp.number_format = NUMBER_FORMAT_ACCOUNTING_RP

        zero_cnt = int(card.get("zero_price_out_count", 0))
        if zero_cnt > 0:
            note_r = ws.max_row + 2
            note_c = ws.cell(
                row=note_r,
                column=1,
                value=f"* Catatan: Terdapat {zero_cnt} transaksi keluar dengan harga Rp 0.",
            )
            note_c.font = FONT_BODY


MONTH_ABBR_UPPER = {
    1: "JAN", 2: "FEB", 3: "MAR", 4: "APR", 5: "MEI", 6: "JUN",
    7: "JUL", 8: "AGU", 9: "SEP", 10: "OKT", 11: "NOV", 12: "DES",
}


def get_default_export_filename(
    period_type: str,  # "MONTHLY", "ANNUAL", or "CUSTOM"
    year: Optional[int] = None,
    month: Optional[int] = None,
    category_label: str = "PRODUK JADI",  # "PRODUK JADI" or "BAHAN BAKU"
    item_code: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    keyword: Optional[str] = None,
) -> str:
    """Generate standardized export file name in uppercase format.

    Examples:
        - Annual all: 2026-PRODUK JADI.xlsx
        - Annual single: 2026-PRODUK JADI-FG01.xlsx
        - Monthly all: 2026-DES-BAHAN BAKU.xlsx
        - Custom all: 2026-10-01_SD_2026-11-15-PRODUK JADI.xlsx
        - Keyword filter: 2026-PRODUK JADI-GALIH.xlsx
    """
    clean_cat = category_label.strip().upper()
    clean_code = re.sub(r"[\\/*?:\[\]\s]", "", item_code.strip().upper()) if item_code else None
    clean_kw = re.sub(r"[\\/*?:\[\];\s]+", "_", keyword.strip().upper()).strip("_") if keyword and keyword.strip() else None

    p_type = period_type.strip().upper()
    parts = []
    if p_type == "CUSTOM":
        s_str = start_date.strip() if start_date else "MULAI"
        e_str = end_date.strip() if end_date else "SELESAI"
        parts.append(f"{s_str}_SD_{e_str}")
    elif p_type == "ANNUAL":
        parts.append(str(year or 2026))
    else:
        y_val = year or 2026
        m_str = MONTH_ABBR_UPPER.get(month, f"{month:02d}") if month else "BULAN"
        parts.append(f"{y_val}-{m_str}")

    parts.append(clean_cat)
    if clean_code:
        parts.append(clean_code)
    if clean_kw:
        parts.append(clean_kw)

    return f"{'-'.join(parts)}.xlsx"


def generate_stock_card_workbook(
    cards: List[Dict[str, Any]],
    split_monthly: bool = False,
    include_summary: bool = False,
    only_summary: bool = False,
    include_price: bool = False,
) -> openpyxl.Workbook:
    """Generate an openpyxl Workbook with a formatted stock card sheet for each item."""
    wb = openpyxl.Workbook()
    existing_titles: Set[str] = set()

    if not cards:
        # If no cards provided, return a blank workbook with an empty placeholder sheet
        ws = wb.active
        ws.title = "Kartu Stok"
        ws["A1"] = "Tidak ada data kartu stok untuk periode ini."
        return wb

    if only_summary:
        include_summary = True

    # If summary sheet is requested, create it as the first sheet (index 0)
    if include_summary:
        ws_summary = wb.active
        ws_summary.title = "RINGKASAN"
        existing_titles.add("RINGKASAN")
        populate_summary_sheet(ws_summary, cards, include_price=include_price)
        if only_summary:
            return wb

    for idx, card in enumerate(cards):
        item = card["item"]
        # Prioritize item code for sheet title, fallback to item name if code is blank
        code_name = (item.get("code") or "").strip()
        target_name = code_name if code_name else item.get("name", "Item")
        sheet_title = sanitize_sheet_title(target_name, existing_titles)

        if idx == 0 and not include_summary:
            ws = wb.active
            ws.title = sheet_title
        else:
            ws = wb.create_sheet(title=sheet_title)

        populate_stock_card_sheet(ws, card, split_monthly=split_monthly, include_price=include_price)

    return wb


def export_stock_cards_to_excel(
    cards: Union[Dict[str, Any], List[Dict[str, Any]]],
    output_path: Union[str, Path],
    split_monthly: bool = False,
    include_summary: bool = False,
    only_summary: bool = False,
    include_price: bool = False,
) -> str:
    """Export single or multiple monthly stock cards to an Excel file (.xlsx).

    Returns:
        Absolute string path of the created Excel file.
    """
    card_list = [cards] if isinstance(cards, dict) else list(cards)
    wb = generate_stock_card_workbook(
        card_list,
        split_monthly=split_monthly,
        include_summary=include_summary,
        only_summary=only_summary,
        include_price=include_price,
    )

    target_path = Path(output_path).resolve()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(target_path))

    return str(target_path)
