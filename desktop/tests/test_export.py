"""Unit tests for Excel stock card export generator."""

from pathlib import Path
import openpyxl
import pytest

from src.export.excel_export import (
    export_stock_cards_to_excel,
    generate_stock_card_workbook,
    populate_stock_card_sheet,
    sanitize_sheet_title,
)
from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.services.report_service import ReportService


def test_sanitize_sheet_title():
    # Invalid characters replacement
    title = sanitize_sheet_title("Item/Name:With*Bad?Chars[Test]")
    assert "/" not in title
    assert ":" not in title
    assert "*" not in title
    assert "?" not in title
    assert "[" not in title
    assert "]" not in title

    # Length truncation to 31 characters
    long_name = "A" * 50
    assert len(sanitize_sheet_title(long_name)) == 31

    # Empty name fallback
    assert sanitize_sheet_title("   ") == "Sheet"

    # Uniqueness with existing titles
    existing = set()
    t1 = sanitize_sheet_title("Kripik Balado", existing)
    t2 = sanitize_sheet_title("Kripik Balado", existing)
    t3 = sanitize_sheet_title("Kripik Balado", existing)
    assert t1 == "Kripik Balado"
    assert t2 == "Kripik Balado_2"
    assert t3 == "Kripik Balado_3"


def test_export_single_finished_goods_card(db_conn, tmp_path):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    # 1 Finished goods item
    fg = item_svc.create_item("FINISHED_GOODS", "FG-01", "Kripik Balado Pedas", "Bungkus")
    item_id = fg["id"]

    # Initial balance before Nov 2026: 100
    trans_svc.record_in(item_id, "2026-10-25", "Saldo awal", qty=100)

    # November transactions
    trans_svc.record_in(item_id, "2026-11-02", "Produksi Batch 1", distribution="Pabrik Utama", batch_no="B1", qty=50)
    trans_svc.record_out(item_id, "2026-11-05", "Kirim Toko A", distribution="Toko A Cabang", batch_no="B1", qty=30)
    trans_svc.record_out(item_id, "2026-11-10", "Kirim Toko B", distribution="Toko B Pusat", batch_no="B1", qty=20)

    card = rep_svc.get_monthly_stock_card(item_id, month=11, year=2026)

    output_file = tmp_path / "Kartu_Stok_FG.xlsx"
    res_path = export_stock_cards_to_excel(card, output_file)
    assert Path(res_path).exists()

    # Load and verify Excel contents
    wb = openpyxl.load_workbook(str(output_file))
    assert len(wb.sheetnames) == 1
    ws = wb.active

    # Verify Page Setup
    assert str(ws.page_setup.paperSize) == str(ws.PAPERSIZE_A4)
    assert ws.page_setup.orientation == ws.ORIENTATION_PORTRAIT
    assert ws.sheet_properties.pageSetUpPr.fitToPage is True
    assert ws.page_setup.fitToWidth == 1
    assert ws.print_title_rows in ("5:5", "$5:$5")

    # Verify Header
    assert ws["A1"].value == "KARTU STOK"
    assert ws["A3"].value == "Nama Barang : Kripik Balado Pedas"
    assert "[FG-01]" not in ws["A3"].value
    assert ws.title == "FG-01"  # Item code is used for sheet title
    assert "Periode : Nov 2026" in ws["F3"].value
    assert "Satuan          : Bungkus" in ws["A4"].value

    # Verify Table Headers (Row 5) - Column D should be "Distribusi"
    assert ws.cell(row=5, column=1).value == "No"
    assert ws.cell(row=5, column=2).value == "Tanggal"
    assert ws.cell(row=5, column=3).value == "Keterangan"
    assert ws.cell(row=5, column=4).value == "Distribusi"
    assert ws.cell(row=5, column=5).value == "No. Batch"
    assert ws.cell(row=5, column=6).value == "Masuk"
    assert ws.cell(row=5, column=7).value == "Keluar"
    assert ws.cell(row=5, column=8).value == "Sisa"

    # Verify Row 6 (Saldo Awal Bulan)
    assert ws.cell(row=6, column=3).value == "Saldo awal bulan"
    assert ws.cell(row=6, column=8).value == 100.0

    # Verify Transaction rows (Rows 7, 8, 9)
    assert ws.cell(row=7, column=3).value == "Produksi Batch 1"
    assert ws.cell(row=7, column=4).value == "Pabrik Utama"
    assert ws.cell(row=7, column=6).value == 50.0
    assert ws.cell(row=7, column=8).value == "=H6+F7-G7"

    assert ws.cell(row=8, column=3).value == "Kirim Toko A"
    assert ws.cell(row=8, column=4).value == "Toko A Cabang"
    assert ws.cell(row=8, column=7).value == 30.0
    assert ws.cell(row=8, column=8).value == "=H7+F8-G8"

    assert ws.cell(row=9, column=3).value == "Kirim Toko B"
    assert ws.cell(row=9, column=4).value == "Toko B Pusat"
    assert ws.cell(row=9, column=7).value == 20.0
    assert ws.cell(row=9, column=8).value == "=H8+F9-G9"

    # Verify Total Row (Row 10)
    assert ws.cell(row=10, column=1).value == "Total Masuk & Keluar :"
    assert ws.cell(row=10, column=6).value == "=SUM(F7:F9)"
    assert ws.cell(row=10, column=7).value == "=SUM(G7:G9)"
    assert ws.cell(row=10, column=8).value == "=H6+F10-G10"


def test_export_single_raw_material_card(db_conn, tmp_path):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    # 1 Raw material item
    rm = item_svc.create_item("RAW_MATERIAL", "RM-01", "Minyak Goreng Sawit", "Liter")
    item_id = rm["id"]

    trans_svc.record_in(item_id, "2026-11-01", "Beli Supplier", exp="Des 2027", batch_no="MK-9", qty=200)
    trans_svc.record_out(item_id, "2026-11-03", "Pemakaian Masak", batch_no="MK-9", qty=45)

    card = rep_svc.get_monthly_stock_card(item_id, month=11, year=2026)

    output_file = tmp_path / "Kartu_Stok_RM.xlsx"
    export_stock_cards_to_excel(card, output_file)

    wb = openpyxl.load_workbook(str(output_file))
    ws = wb.active

    # Column 4 header must be "Exp" for Raw Material
    assert ws.cell(row=5, column=4).value == "Exp"

    # Transaction row 7
    assert ws.cell(row=7, column=4).value == "Des 2027"
    assert ws.cell(row=7, column=6).value == 200.0
    assert ws.cell(row=7, column=8).value == "=H6+F7-G7"

    # Total Row (Row 9)
    assert ws.cell(row=9, column=6).value == "=SUM(F7:F8)"
    assert ws.cell(row=9, column=7).value == "=SUM(G7:G8)"
    assert ws.cell(row=9, column=8).value == "=H6+F9-G9"


def test_export_multiple_cards(db_conn, tmp_path):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    it1 = item_svc.create_item("FINISHED_GOODS", "FG-01", "Barang Satu", "Pcs")
    it2 = item_svc.create_item("RAW_MATERIAL", "RM-01", "Barang Dua", "Kg")

    trans_svc.record_in(it1["id"], "2026-11-01", "Awal", qty=10)
    trans_svc.record_in(it2["id"], "2026-11-01", "Awal", exp="2027", qty=20)

    cards = rep_svc.get_multiple_monthly_stock_cards(month=11, year=2026)
    assert len(cards) == 2

    output_file = tmp_path / "Kartu_Stok_Semua.xlsx"
    export_stock_cards_to_excel(cards, output_file)

    wb = openpyxl.load_workbook(str(output_file))
    assert len(wb.sheetnames) == 2
    # Sheet names should prioritize item code as requested
    assert "FG-01" in wb.sheetnames
    assert "RM-01" in wb.sheetnames


def test_export_annual_stock_card(db_conn, tmp_path):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    item = item_svc.create_item("FINISHED_GOODS", "FG-ANN", "Barang Tahunan", "Dus")
    item_id = item["id"]

    # Initial balance before 2026: in 2025
    trans_svc.record_in(item_id, "2025-12-15", "Saldo 2025", qty=50)

    # Transactions throughout 2026
    trans_svc.record_in(item_id, "2026-02-10", "Mutasi Feb", qty=30)
    trans_svc.record_out(item_id, "2026-06-20", "Mutasi Jun", qty=15)
    trans_svc.record_in(item_id, "2026-11-05", "Mutasi Nov", qty=40)

    # 1 transaction in 2027 (should not be in 2026 card)
    trans_svc.record_out(item_id, "2027-01-10", "Mutasi 2027", qty=10)

    annual_card = rep_svc.get_annual_stock_card(item_id, year=2026)
    assert annual_card["initial_balance"] == 50.0
    assert len(annual_card["transactions"]) == 3
    assert annual_card["total_in"] == 70.0
    assert annual_card["total_out"] == 15.0
    assert annual_card["ending_balance"] == 105.0

    output_file = tmp_path / "2026-PRODUK JADI-FG-ANN.xlsx"
    export_stock_cards_to_excel(annual_card, output_file)

    wb = openpyxl.load_workbook(str(output_file))
    ws = wb.active
    assert ws.title == "FG-ANN"
    assert "Periode : Tahun 2026" in ws["F3"].value
    # Row 6: Initial balance row
    assert ws.cell(row=6, column=2).value == "01-01-2026"
    assert ws.cell(row=6, column=3).value == "Saldo awal tahun"
    assert ws.cell(row=6, column=8).value == 50.0


def test_default_export_filename():
    from src.export.excel_export import get_default_export_filename

    # Annual all
    f1 = get_default_export_filename(period_type="ANNUAL", year=2026, category_label="PRODUK JADI")
    assert f1 == "2026-PRODUK JADI.xlsx"

    # Annual single item
    f2 = get_default_export_filename(period_type="ANNUAL", year=2026, category_label="BAHAN BAKU", item_code="RM-01")
    assert f2 == "2026-BAHAN BAKU-RM-01.xlsx"

    # Monthly all
    f3 = get_default_export_filename(period_type="MONTHLY", year=2026, month=12, category_label="PRODUK JADI")
    assert f3 == "2026-DES-PRODUK JADI.xlsx"

    # Monthly single item
    f4 = get_default_export_filename(period_type="MONTHLY", year=2026, month=11, category_label="BAHAN BAKU", item_code="BB-X")
    assert f4 == "2026-NOV-BAHAN BAKU-BB-X.xlsx"


def test_sheet_title_code_fallback_to_name(db_conn, tmp_path):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    # Item without code
    it_no_code = item_svc.create_item("FINISHED_GOODS", code=None, name="Bolu Gulung Cokelat", unit="Box")
    trans_svc.record_in(it_no_code["id"], "2026-11-01", "Awal", qty=5)

    card = rep_svc.get_monthly_stock_card(it_no_code["id"], month=11, year=2026)
    out_file = tmp_path / "test_no_code.xlsx"
    export_stock_cards_to_excel(card, out_file)

    wb = openpyxl.load_workbook(str(out_file))
    ws = wb.active
    # Fallback to item name
    assert ws.title == "Bolu Gulung Cokelat"


def test_populate_summary_sheet_annual(db_conn, tmp_path):
    """Test annual summary sheet (RINGKASAN) with 8 columns and grand total."""
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    it1 = item_svc.create_item("FINISHED_GOODS", "FG-01", "Kripik Balado", "Bungkus")
    it2 = item_svc.create_item("FINISHED_GOODS", "FG-02", "Kripik Singkong", "Bungkus")

    # Initial balance before 2026
    trans_svc.record_in(it1["id"], "2025-12-15", "Saldo 2025", qty=100)
    trans_svc.record_in(it2["id"], "2025-12-15", "Saldo 2025", qty=50)

    # 2026 transactions
    trans_svc.record_in(it1["id"], "2026-02-10", "Produksi", qty=40)
    trans_svc.record_out(it1["id"], "2026-03-15", "Penjualan", qty=30)
    trans_svc.record_in(it2["id"], "2026-05-20", "Produksi", qty=60)
    trans_svc.record_out(it2["id"], "2026-06-25", "Penjualan", qty=20)

    cards = rep_svc.get_multiple_annual_stock_cards(year=2026, item_type="FINISHED_GOODS")
    assert len(cards) == 2

    out_file = tmp_path / "2026-PRODUK_JADI_SUMMARY.xlsx"
    export_stock_cards_to_excel(cards, out_file, include_summary=True)

    wb = openpyxl.load_workbook(str(out_file))
    assert wb.sheetnames[0] == "RINGKASAN"
    assert wb.sheetnames[1] == "FG-01"
    assert wb.sheetnames[2] == "FG-02"

    ws = wb["RINGKASAN"]
    assert ws.page_setup.orientation == ws.ORIENTATION_LANDSCAPE
    assert ws["A1"].value == "RINGKASAN REKAPITULASI KARTU STOK"
    assert "Tahun 2026" in ws["A3"].value

    # Check 8 Headers
    expected_headers = [
        "No", "Kode Barang", "Nama Barang", "Satuan",
        "Saldo Awal", "Total Masuk", "Total Keluar", "Saldo Akhir",
    ]
    for col_idx, expected in enumerate(expected_headers, start=1):
        assert ws.cell(row=5, column=col_idx).value == expected

    # Data Rows (Row 6 and Row 7)
    # Item 1: FG-01
    assert ws.cell(row=6, column=1).value == 1
    assert ws.cell(row=6, column=2).value == "FG-01"
    assert ws.cell(row=6, column=3).value == "Kripik Balado"
    assert ws.cell(row=6, column=4).value == "Bungkus"
    assert ws.cell(row=6, column=5).value == 100.0  # Saldo Awal
    assert ws.cell(row=6, column=6).value == 40.0   # Masuk
    assert ws.cell(row=6, column=7).value == 30.0   # Keluar
    assert ws.cell(row=6, column=8).value == 110.0  # Saldo Akhir

    # Item 2: FG-02
    assert ws.cell(row=7, column=1).value == 2
    assert ws.cell(row=7, column=2).value == "FG-02"
    assert ws.cell(row=7, column=5).value == 50.0
    assert ws.cell(row=7, column=6).value == 60.0
    assert ws.cell(row=7, column=7).value == 20.0
    assert ws.cell(row=7, column=8).value == 90.0

    # Grand Total Row (Row 8)
    assert ws.cell(row=8, column=1).value == "TOTAL KESELURUHAN :"
    assert ws.cell(row=8, column=5).value == "=SUM(E6:E7)"
    assert ws.cell(row=8, column=6).value == "=SUM(F6:F7)"
    assert ws.cell(row=8, column=7).value == "=SUM(G6:G7)"
    assert ws.cell(row=8, column=8).value == "=SUM(H6:H7)"


def test_populate_summary_sheet_monthly(db_conn, tmp_path):
    """Test monthly summary sheet (RINGKASAN) with adjusted 6 columns (no, kode, nama, satuan, masuk, keluar)."""
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    it1 = item_svc.create_item("FINISHED_GOODS", "FG-01", "Kripik Balado", "Bungkus")
    it2 = item_svc.create_item("FINISHED_GOODS", "FG-02", "Kripik Singkong", "Bungkus")

    trans_svc.record_in(it1["id"], "2026-11-05", "Produksi", qty=50)
    trans_svc.record_out(it1["id"], "2026-11-10", "Penjualan", qty=20)
    trans_svc.record_in(it2["id"], "2026-11-06", "Produksi", qty=30)
    trans_svc.record_out(it2["id"], "2026-11-12", "Penjualan", qty=15)

    cards = rep_svc.get_multiple_monthly_stock_cards(month=11, year=2026, item_type="FINISHED_GOODS")
    out_file = tmp_path / "2026-NOV-SUMMARY.xlsx"
    export_stock_cards_to_excel(cards, out_file, include_summary=True)

    wb = openpyxl.load_workbook(str(out_file))
    assert wb.sheetnames[0] == "RINGKASAN"
    ws = wb["RINGKASAN"]

    # Check exactly 6 Headers
    expected_headers = ["No", "Kode Barang", "Nama Barang", "Satuan", "Total Masuk", "Total Keluar"]
    for col_idx, expected in enumerate(expected_headers, start=1):
        assert ws.cell(row=5, column=col_idx).value == expected
    # Column 7 should be None (not used)
    assert ws.cell(row=5, column=7).value is None

    # Data Rows
    assert ws.cell(row=6, column=2).value == "FG-01"
    assert ws.cell(row=6, column=5).value == 50.0  # Total Masuk
    assert ws.cell(row=6, column=6).value == 20.0  # Total Keluar

    assert ws.cell(row=7, column=2).value == "FG-02"
    assert ws.cell(row=7, column=5).value == 30.0  # Total Masuk
    assert ws.cell(row=7, column=6).value == 15.0  # Total Keluar

    # Grand Total Row (Row 8)
    assert ws.cell(row=8, column=1).value == "TOTAL KESELURUHAN :"
    assert ws.cell(row=8, column=5).value == "=SUM(E6:E7)"
    assert ws.cell(row=8, column=6).value == "=SUM(F6:F7)"


def test_annual_export_with_split_monthly(db_conn, tmp_path):
    """Test annual card export with split_monthly=True partitioning into monthly tables."""
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    fg = item_svc.create_item("FINISHED_GOODS", "FG-SPLIT", "Kerupuk Bawang", "Pack")
    item_id = fg["id"]

    # Initial balance before 2026: 20
    trans_svc.record_in(item_id, "2025-12-01", "Saldo 2025", qty=20)

    # January 2026 transactions: +30, -10 -> ends at 40
    trans_svc.record_in(item_id, "2026-01-10", "Produksi Jan", qty=30)
    trans_svc.record_out(item_id, "2026-01-20", "Jual Jan", qty=10)

    # March 2026 transactions: +50, -25 -> ends at 65
    trans_svc.record_in(item_id, "2026-03-05", "Produksi Mar", qty=50)
    trans_svc.record_out(item_id, "2026-03-15", "Jual Mar", qty=25)

    card = rep_svc.get_annual_stock_card(item_id, year=2026)
    out_file = tmp_path / "split_monthly_test.xlsx"
    export_stock_cards_to_excel(card, out_file, split_monthly=True)

    wb = openpyxl.load_workbook(str(out_file))
    ws = wb.active

    # Row 6: January Section Banner
    assert ws.cell(row=6, column=1).value == "--- BULAN JANUARI 2026 ---"

    # Row 7: January Opening Balance (20.0)
    assert ws.cell(row=7, column=2).value == "01-01-2026"
    assert ws.cell(row=7, column=3).value == "Saldo awal bulan Januari"
    assert ws.cell(row=7, column=8).value == 20.0

    # Row 8 & 9: Jan transactions
    assert ws.cell(row=8, column=6).value == 30.0  # Masuk
    assert ws.cell(row=9, column=7).value == 10.0  # Keluar

    # Row 10: Subtotal Januari
    assert ws.cell(row=10, column=1).value == "Subtotal Januari :"
    assert ws.cell(row=10, column=6).value == "=SUM(F8:F9)"
    assert ws.cell(row=10, column=7).value == "=SUM(G8:G9)"
    assert ws.cell(row=10, column=8).value == "=H7+F10-G10"  # Ending balance of Jan

    # Row 11: March Section Banner
    assert ws.cell(row=11, column=1).value == "--- BULAN MARET 2026 ---"

    # Row 12: March Opening Balance (40.0 - rolled from Jan!)
    assert ws.cell(row=12, column=2).value == "01-03-2026"
    assert ws.cell(row=12, column=3).value == "Saldo awal bulan Maret"
    assert ws.cell(row=12, column=8).value == 40.0

    # Row 13 & 14: Mar transactions
    assert ws.cell(row=13, column=6).value == 50.0
    assert ws.cell(row=14, column=7).value == 25.0

    # Row 15: Subtotal Maret
    assert ws.cell(row=15, column=1).value == "Subtotal Maret :"
    assert ws.cell(row=15, column=6).value == "=SUM(F13:F14)"
    assert ws.cell(row=15, column=7).value == "=SUM(G13:G14)"
    assert ws.cell(row=15, column=8).value == "=H12+F15-G15"

    # Row 16: Annual Grand Total Row
    assert ws.cell(row=16, column=1).value == "Total Masuk & Keluar (Setahun) :"
    assert ws.cell(row=16, column=6).value == "=SUM(F10,F15)"
    assert ws.cell(row=16, column=7).value == "=SUM(G10,G15)"
    assert ws.cell(row=16, column=8).value == 65.0


def test_export_custom_date_range_without_keyword(db_conn, tmp_path):
    """Test custom date range without keyword filter preserves 8 columns, opening balance, and running balance."""
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    fg = item_svc.create_item("FINISHED_GOODS", "FG-CUSTOM", "Kripik Pedas Level 5", "Pouch")
    item_id = fg["id"]

    # Transaction before range (before 2026-10-15): initial balance = 50
    trans_svc.record_in(item_id, "2026-10-01", "Produksi Awal", qty=50)

    # Transactions within range [2026-10-15 to 2026-11-15]
    trans_svc.record_in(item_id, "2026-10-20", "Produksi Lanjutan", qty=30)
    trans_svc.record_out(item_id, "2026-10-25", "Kirim Toko Mitra", qty=20)
    trans_svc.record_out(item_id, "2026-11-10", "Kirim Agen Pusat", qty=15)

    # Transaction after range (2026-11-20): should NOT be included
    trans_svc.record_out(item_id, "2026-11-20", "Kirim Akhir", qty=10)

    card = rep_svc.get_custom_period_stock_card(
        item_id, start_date="2026-10-15", end_date="2026-11-15"
    )
    assert card["period_type"] == "CUSTOM"
    assert card["initial_balance"] == 50.0
    assert len(card["transactions"]) == 3
    assert card["total_in"] == 30.0
    assert card["total_out"] == 35.0
    assert card["ending_balance"] == 45.0
    assert card["hide_balance_column"] is False

    out_file = tmp_path / "custom_range_normal.xlsx"
    export_stock_cards_to_excel(card, out_file)

    wb = openpyxl.load_workbook(str(out_file))
    ws = wb.active

    # Check title & metadata
    assert ws["A1"].value == "KARTU STOK"
    assert "15-10-2026 s/d 15-11-2026" in ws["F3"].value
    assert ws.cell(row=5, column=8).value == "Sisa"

    # Row 6: Initial balance row
    assert ws.cell(row=6, column=2).value == "15-10-2026"
    assert ws.cell(row=6, column=3).value == "Saldo awal periode"
    assert ws.cell(row=6, column=8).value == 50.0

    # Total row (Row 10)
    assert ws.cell(row=10, column=6).value == "=SUM(F7:F9)"
    assert ws.cell(row=10, column=7).value == "=SUM(G7:G9)"
    assert ws.cell(row=10, column=8).value == "=H6+F10-G10"


def test_export_keyword_filter_omits_sisa_column_and_opening_balance(db_conn, tmp_path):
    """Test that when keyword filter is used, column 'Sisa' and opening balance row are omitted."""
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    fg = item_svc.create_item("FINISHED_GOODS", "FG-KW", "Kacang Mete Original", "Toples")
    item_id = fg["id"]

    # Initial balance before period: 100
    trans_svc.record_in(item_id, "2026-10-01", "Stok Awal", qty=100)

    # Various transactions
    trans_svc.record_out(item_id, "2026-10-16", "Kirim Toko Bpk. Galih", qty=25)
    trans_svc.record_out(item_id, "2026-10-18", "Kirim Toko Makmur", qty=40)
    trans_svc.record_out(item_id, "2026-10-25", "Kirim Toko Bpk. Galih Cabang", qty=15)
    trans_svc.record_in(item_id, "2026-11-01", "Retur dari Bpk. Galih", qty=5)

    # Query with keyword "Galih"
    card = rep_svc.get_custom_period_stock_card(
        item_id, start_date="2026-10-15", end_date="2026-11-15", keyword="Galih"
    )
    assert card["keyword"] == "Galih"
    assert card["hide_balance_column"] is True
    # Only 3 transactions contain "Galih" (25 out, 15 out, 5 in)
    assert len(card["transactions"]) == 3
    assert card["total_in"] == 5.0
    assert card["total_out"] == 40.0

    out_file = tmp_path / "custom_range_keyword.xlsx"
    export_stock_cards_to_excel(card, out_file)

    wb = openpyxl.load_workbook(str(out_file))
    ws = wb.active

    # 1. Title & Metadata
    assert ws["A1"].value == "KARTU STOK"
    assert 'Filter Keterangan : "Galih"' in ws["E4"].value

    # 2. Table Column Headers (Row 5) - exactly 7 columns, NO "Sisa"!
    assert ws.cell(row=5, column=1).value == "No"
    assert ws.cell(row=5, column=2).value == "Tanggal"
    assert ws.cell(row=5, column=3).value == "Keterangan"
    assert ws.cell(row=5, column=4).value == "Distribusi"
    assert ws.cell(row=5, column=5).value == "No. Batch"
    assert ws.cell(row=5, column=6).value == "Masuk"
    assert ws.cell(row=5, column=7).value == "Keluar"
    assert ws.cell(row=5, column=8).value is None  # Column H (Sisa) is NOT present!

    # 3. Data rows start immediately at Row 6 (NO opening balance row!)
    assert ws.cell(row=6, column=1).value == 1
    assert "Bpk. Galih" in ws.cell(row=6, column=3).value
    assert ws.cell(row=6, column=7).value == 25.0
    assert ws.cell(row=6, column=8).value is None

    assert ws.cell(row=7, column=1).value == 2
    assert "Bpk. Galih" in ws.cell(row=7, column=3).value
    assert ws.cell(row=7, column=7).value == 15.0

    assert ws.cell(row=8, column=1).value == 3
    assert "Bpk. Galih" in ws.cell(row=8, column=3).value
    assert ws.cell(row=8, column=6).value == 5.0

    # 4. Total row at Row 9
    assert ws.cell(row=9, column=1).value == "Total Masuk & Keluar :"
    assert ws.cell(row=9, column=6).value == "=SUM(F6:F8)"
    assert ws.cell(row=9, column=7).value == "=SUM(G6:G8)"
    assert ws.cell(row=9, column=8).value is None  # No ending balance in col 8!


def test_export_keyword_with_summary_sheet(db_conn, tmp_path):
    """Test that summary sheet with keyword filter omits Saldo Awal and Saldo Akhir columns."""
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    fg1 = item_svc.create_item("FINISHED_GOODS", "FG-S1", "Item Satu", "Pcs")
    fg2 = item_svc.create_item("FINISHED_GOODS", "FG-S2", "Item Dua", "Pcs")

    trans_svc.record_out(fg1["id"], "2026-11-02", "Penjualan ke Mitra Jaya", qty=12)
    trans_svc.record_out(fg2["id"], "2026-11-03", "Kirim Mitra Jaya Grosir", qty=8)

    cards = rep_svc.get_multiple_monthly_stock_cards(
        month=11, year=2026, item_type="FINISHED_GOODS", keyword="Mitra Jaya"
    )
    assert len(cards) == 2
    for c in cards:
        assert c["hide_balance_column"] is True

    out_file = tmp_path / "summary_keyword.xlsx"
    export_stock_cards_to_excel(cards, out_file, include_summary=True)

    wb = openpyxl.load_workbook(str(out_file))
    assert "RINGKASAN" in wb.sheetnames
    ws_sum = wb["RINGKASAN"]

    # In summary sheet, header at Row 5 has 6 columns: No, Kode, Nama, Satuan, Total Masuk, Total Keluar
    assert ws_sum.cell(row=5, column=1).value == "No"
    assert ws_sum.cell(row=5, column=2).value == "Kode Barang"
    assert ws_sum.cell(row=5, column=3).value == "Nama Barang"
    assert ws_sum.cell(row=5, column=4).value == "Satuan"
    assert ws_sum.cell(row=5, column=5).value == "Total Masuk"
    assert ws_sum.cell(row=5, column=6).value == "Total Keluar"
    assert ws_sum.cell(row=5, column=7).value is None
    assert ws_sum.cell(row=5, column=8).value is None


def test_get_default_export_filename_custom_and_keyword():
    from src.export.excel_export import get_default_export_filename

    # Custom date range
    fn1 = get_default_export_filename(
        period_type="CUSTOM",
        category_label="PRODUK JADI",
        start_date="2026-10-01",
        end_date="2026-11-15",
    )
    assert fn1 == "2026-10-01_SD_2026-11-15-PRODUK JADI.xlsx"

    # Custom date range with keyword and item code
    fn2 = get_default_export_filename(
        period_type="CUSTOM",
        category_label="PRODUK JADI",
        item_code="FG01",
        start_date="2026-10-01",
        end_date="2026-11-15",
        keyword="Bpk Galih",
    )
    assert fn2 == "2026-10-01_SD_2026-11-15-PRODUK JADI-FG01-BPK_GALIH.xlsx"

    # Annual with keyword
    fn3 = get_default_export_filename(
        period_type="ANNUAL",
        year=2026,
        category_label="BAHAN BAKU",
        keyword="Supplier Makmur",
    )
    assert fn3 == "2026-BAHAN BAKU-SUPPLIER_MAKMUR.xlsx"

    # Multi-keyword with semicolon
    fn4 = get_default_export_filename(
        period_type="CUSTOM",
        category_label="PRODUK JADI",
        start_date="2026-10-01",
        end_date="2026-11-15",
        keyword="Galih; Toko Makmur",
    )
    assert fn4 == "2026-10-01_SD_2026-11-15-PRODUK JADI-GALIH_TOKO_MAKMUR.xlsx"


def test_export_multi_keyword_semicolon_or_logic(db_conn, tmp_path):
    """Test that multiple keywords separated by ';' use OR logic to include transactions matching any keyword."""
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    fg = item_svc.create_item("FINISHED_GOODS", "FG-MULTI-KW", "Kripik Jamur Crispy", "Bungkus")
    item_id = fg["id"]

    # Record transactions
    trans_svc.record_out(item_id, "2026-10-10", "Kirim ke Toko Galih", qty=20)
    trans_svc.record_out(item_id, "2026-10-15", "Kirim ke Agen Makmur Jaya", qty=30)
    trans_svc.record_out(item_id, "2026-10-20", "Kirim ke Minimarket Sejahtera", qty=50)  # Should NOT match
    trans_svc.record_in(item_id, "2026-11-01", "Retur dari Galih Pusat", qty=5)

    card = rep_svc.get_custom_period_stock_card(
        item_id,
        start_date="2026-10-01",
        end_date="2026-11-15",
        keyword="Galih ; Makmur",
    )
    assert card["keyword"] == "Galih; Makmur"
    assert card["hide_balance_column"] is True
    # Matches: Toko Galih (20), Makmur Jaya (30), Retur Galih (5) -> Total 3 transactions
    assert len(card["transactions"]) == 3
    assert card["total_in"] == 5.0
    assert card["total_out"] == 50.0

    out_file = tmp_path / "multi_kw_export.xlsx"
    export_stock_cards_to_excel(card, out_file)

    wb = openpyxl.load_workbook(str(out_file))
    ws = wb.active
    assert 'Filter Keterangan : "Galih; Makmur"' in ws["E4"].value
    assert ws.cell(row=5, column=8).value is None  # No Sisa column
    assert ws.cell(row=6, column=3).value == "Kirim ke Toko Galih"
    assert ws.cell(row=7, column=3).value == "Kirim ke Agen Makmur Jaya"
    assert ws.cell(row=8, column=3).value == "Retur dari Galih Pusat"


def test_export_custom_range_split_monthly_multi_month(db_conn, tmp_path):
    """Test custom date range spanning multiple months with split_monthly=True partitions by month."""
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    fg = item_svc.create_item("FINISHED_GOODS", "FG-SPLIT-CUSTOM", "Kacang Bawang Super", "Toples")
    item_id = fg["id"]

    # Initial balance before 2026-10-15: 100
    trans_svc.record_in(item_id, "2026-10-01", "Saldo Gudang", qty=100)

    # October transactions in range (Oct 15 - Oct 31): +40, -20 -> ends at 120
    trans_svc.record_in(item_id, "2026-10-18", "Produksi Batch Okt", qty=40)
    trans_svc.record_out(item_id, "2026-10-25", "Kirim Toko Okt", qty=20)

    # November transactions in range (Nov 01 - Nov 20): +60, -30 -> ends at 150
    trans_svc.record_in(item_id, "2026-11-05", "Produksi Batch Nov", qty=60)
    trans_svc.record_out(item_id, "2026-11-12", "Kirim Toko Nov", qty=30)

    card = rep_svc.get_custom_period_stock_card(
        item_id, start_date="2026-10-15", end_date="2026-11-20"
    )

    out_file = tmp_path / "custom_split_monthly.xlsx"
    export_stock_cards_to_excel(card, out_file, split_monthly=True)

    wb = openpyxl.load_workbook(str(out_file))
    ws = wb.active

    # Row 6: October banner
    assert ws.cell(row=6, column=1).value == "--- BULAN OKTOBER 2026 ---"
    # Row 7: Opening balance for first month displays start date
    assert ws.cell(row=7, column=2).value == "15-10-2026"
    assert ws.cell(row=7, column=3).value == "Saldo awal periode"
    assert ws.cell(row=7, column=8).value == 100.0

    # Row 8 & 9: October transactions
    assert ws.cell(row=8, column=6).value == 40.0
    assert ws.cell(row=9, column=7).value == 20.0

    # Row 10: Subtotal Oktober
    assert ws.cell(row=10, column=1).value == "Subtotal Oktober :"
    assert ws.cell(row=10, column=6).value == "=SUM(F8:F9)"
    assert ws.cell(row=10, column=7).value == "=SUM(G8:G9)"
    assert ws.cell(row=10, column=8).value == "=H7+F10-G10"

    # Row 11: November banner
    assert ws.cell(row=11, column=1).value == "--- BULAN NOVEMBER 2026 ---"
    # Row 12: November opening balance (rolled from October ending balance: 120.0)
    assert ws.cell(row=12, column=2).value == "01-11-2026"
    assert ws.cell(row=12, column=3).value == "Saldo awal bulan November"
    assert ws.cell(row=12, column=8).value == 120.0

    # Row 13 & 14: November transactions
    assert ws.cell(row=13, column=6).value == 60.0
    assert ws.cell(row=14, column=7).value == 30.0

    # Row 15: Subtotal November
    assert ws.cell(row=15, column=1).value == "Subtotal November :"
    assert ws.cell(row=15, column=6).value == "=SUM(F13:F14)"
    assert ws.cell(row=15, column=7).value == "=SUM(G13:G14)"
    assert ws.cell(row=15, column=8).value == "=H12+F15-G15"

    # Row 16: Grand Total Row
    assert ws.cell(row=16, column=1).value == "Total Masuk & Keluar (Seluruh Periode) :"
    assert ws.cell(row=16, column=6).value == "=SUM(F10,F15)"
    assert ws.cell(row=16, column=7).value == "=SUM(G10,G15)"
    assert ws.cell(row=16, column=8).value == 150.0


def test_export_keyword_with_split_monthly(db_conn, tmp_path):
    """Test that keyword filter combined with split_monthly outputs 7-column partitioned layout."""
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    fg = item_svc.create_item("FINISHED_GOODS", "FG-KW-SPLIT", "Keripik Usus", "Bungkus")
    item_id = fg["id"]

    # October transactions: 1 matching "Galih", 1 other
    trans_svc.record_out(item_id, "2026-10-10", "Kirim ke Toko Galih", qty=25)
    trans_svc.record_out(item_id, "2026-10-12", "Kirim Toko Lain", qty=10)

    # November transactions: 1 matching "Galih", 1 other
    trans_svc.record_in(item_id, "2026-11-05", "Retur dari Toko Galih", qty=5)
    trans_svc.record_out(item_id, "2026-11-15", "Kirim Toko Lain", qty=15)

    card = rep_svc.get_custom_period_stock_card(
        item_id, start_date="2026-10-01", end_date="2026-11-30", keyword="Galih"
    )

    out_file = tmp_path / "kw_split_monthly.xlsx"
    export_stock_cards_to_excel(card, out_file, split_monthly=True)

    wb = openpyxl.load_workbook(str(out_file))
    ws = wb.active

    # Check 7-column layout (Column 8 is None)
    assert ws.cell(row=5, column=7).value == "Keluar"
    assert ws.cell(row=5, column=8).value is None

    # Row 6: October banner (merged cols 1..7)
    assert ws.cell(row=6, column=1).value == "--- BULAN OKTOBER 2026 ---"
    # Row 7: October matching transaction
    assert ws.cell(row=7, column=3).value == "Kirim ke Toko Galih"
    assert ws.cell(row=7, column=7).value == 25.0
    assert ws.cell(row=7, column=8).value is None
    # Row 8: Subtotal Oktober
    assert ws.cell(row=8, column=1).value == "Subtotal Oktober :"
    assert ws.cell(row=8, column=6).value == "=SUM(F7:F7)"
    assert ws.cell(row=8, column=7).value == "=SUM(G7:G7)"
    assert ws.cell(row=8, column=8).value is None

    # Row 9: November banner
    assert ws.cell(row=9, column=1).value == "--- BULAN NOVEMBER 2026 ---"
    # Row 10: November matching transaction
    assert ws.cell(row=10, column=3).value == "Retur dari Toko Galih"
    assert ws.cell(row=10, column=6).value == 5.0
    # Row 11: Subtotal November
    assert ws.cell(row=11, column=1).value == "Subtotal November :"
    assert ws.cell(row=11, column=6).value == "=SUM(F10:F10)"
    assert ws.cell(row=11, column=7).value == "=SUM(G10:G10)"
    assert ws.cell(row=11, column=8).value is None

    # Row 12: Grand Total Row
    assert ws.cell(row=12, column=1).value == "Total Masuk & Keluar (Seluruh Periode) :"
    assert ws.cell(row=12, column=6).value == "=SUM(F8,F11)"
    assert ws.cell(row=12, column=7).value == "=SUM(G8,G11)"
    assert ws.cell(row=12, column=8).value is None

