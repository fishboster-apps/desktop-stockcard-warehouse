"""Unit tests for Phase 3.5: Excel export with only_summary and include_price options."""

from pathlib import Path
import openpyxl

from src.db.connection import init_db
from src.export.excel_export import export_stock_cards_to_excel
from src.services.item_service import ItemService
from src.services.report_service import ReportService
from src.services.trans_service import TransactionService


def _prepare_sample_cards(tmp_path: Path):
    conn = init_db(db_path=tmp_path / "exp_v3.db")
    item_svc = ItemService(conn)
    trans_svc = TransactionService(conn)
    report_svc = ReportService(conn)

    rm1 = item_svc.create_item("RAW_MATERIAL", "RM-01", "Tepung", "kg", latest_price=10000.0)
    trans_svc.record_in(rm1["id"], "2026-12-01", "Beli", qty=10.0, unit_price=10000.0)
    trans_svc.record_out(rm1["id"], "2026-12-02", "Pakai", qty=3.0)  # 30,000
    trans_svc.record_out(rm1["id"], "2026-12-03", "Opname", qty=1.0, unit_price=0.0)

    cards = report_svc.get_multiple_monthly_stock_cards(12, 2026, "RAW_MATERIAL")
    conn.close()
    return cards


def test_export_default_omits_price_columns(tmp_path: Path) -> None:
    cards = _prepare_sample_cards(tmp_path)
    out = tmp_path / "default.xlsx"
    export_stock_cards_to_excel(cards, out, include_summary=True, only_summary=False, include_price=False)

    wb = openpyxl.load_workbook(out)
    assert "RINGKASAN" in wb.sheetnames
    assert "RM-01" in wb.sheetnames

    ws_sum = wb["RINGKASAN"]
    sum_headers = [ws_sum.cell(row=5, column=c).value for c in range(1, ws_sum.max_column + 1)]
    assert "Total Pengeluaran (Rp)" not in sum_headers

    ws_item = wb["RM-01"]
    item_headers = [ws_item.cell(row=5, column=c).value for c in range(1, ws_item.max_column + 1)]
    assert "Harga Satuan (Rp)" not in item_headers
    assert "Total Harga (Rp)" not in item_headers


def test_export_include_price_shows_expense_and_zero_note(tmp_path: Path) -> None:
    cards = _prepare_sample_cards(tmp_path)
    out = tmp_path / "with_price.xlsx"
    export_stock_cards_to_excel(cards, out, include_summary=True, only_summary=False, include_price=True)

    wb = openpyxl.load_workbook(out)
    ws_sum = wb["RINGKASAN"]
    sum_headers = [ws_sum.cell(row=5, column=c).value for c in range(1, ws_sum.max_column + 1)]
    assert "Harga Satuan (Rp)" in sum_headers
    assert "Total Harga (Rp)" in sum_headers
    assert str(ws_sum.cell(row=6, column=7).value).startswith("=IF(")
    assert ws_sum.cell(row=6, column=8).value == 30000.0
    assert "Rp" in str(ws_sum.cell(row=6, column=8).number_format)

    ws_item = wb["RM-01"]
    item_headers = [ws_item.cell(row=5, column=c).value for c in range(1, ws_item.max_column + 1)]
    assert "Harga Satuan (Rp)" in item_headers
    assert "Total Harga (Rp)" in item_headers
    assert ws_item["H7"].value == "=H6+F7-G7"
    assert ws_item["I8"].value == 10000.0
    assert ws_item["J8"].value == 30000.0
    assert str(ws_item["J10"].value).startswith("=SUMIF(")

    all_texts = [
        str(ws_item.cell(row=r, column=1).value or "")
        for r in range(1, ws_item.max_row + 1)
    ]
    assert any("harga Rp 0" in t for t in all_texts)


def test_export_only_summary_creates_single_sheet(tmp_path: Path) -> None:
    cards = _prepare_sample_cards(tmp_path)
    out = tmp_path / "only_summary.xlsx"
    export_stock_cards_to_excel(cards, out, include_summary=True, only_summary=True, include_price=True)

    wb = openpyxl.load_workbook(out)
    assert wb.sheetnames == ["RINGKASAN"]
