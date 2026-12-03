"""Unit tests for ExportDialog user interface and options."""

import pytest
from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.services.report_service import ReportService
from src.ui.export_dialog import ExportDialog


@pytest.fixture
def populated_report_service(db_conn):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    rep_svc = ReportService(db_conn)

    fg = item_svc.create_item("FINISHED_GOODS", "FG-01", "Kripik Singkong", "Bungkus")
    rm = item_svc.create_item("RAW_MATERIAL", "RM-01", "Minyak Kelapa", "Liter")

    trans_svc.record_in(fg["id"], "2026-11-01", "Saldo awal", qty=100)
    trans_svc.record_in(rm["id"], "2026-11-01", "Beli Bahan", exp="2027", qty=50)

    return {
        "item_svc": item_svc,
        "trans_svc": trans_svc,
        "rep_svc": rep_svc,
        "fg": fg,
        "rm": rm,
    }


def test_export_dialog_init_with_selected_item(tk_root, populated_report_service):
    rep_svc = populated_report_service["rep_svc"]
    fg = populated_report_service["fg"]

    dialog = ExportDialog(
        parent=tk_root,
        report_service=rep_svc,
        selected_item=fg,
        active_tab="FINISHED_GOODS",
    )

    # By default, when an item is selected, scope should default to SELECTED
    assert dialog.scope_var.get() == "SELECTED"
    assert dialog.period_type_var.get() == "MONTHLY"
    assert str(dialog.month_cb["state"]) == "readonly"
    assert dialog.split_monthly_var.get() is True
    assert dialog.include_summary_var.get() is True
    assert str(dialog.split_monthly_cb["state"]) == "disabled"

    # Switch to ANNUAL
    dialog.period_type_var.set("ANNUAL")
    dialog._on_period_type_changed()
    assert str(dialog.month_cb["state"]) == "disabled"
    assert str(dialog.split_monthly_cb["state"]) == "normal"

    # Switch back to MONTHLY
    dialog.period_type_var.set("MONTHLY")
    dialog._on_period_type_changed()
    assert str(dialog.month_cb["state"]) == "readonly"
    assert str(dialog.split_monthly_cb["state"]) == "disabled"

    dialog.destroy()


def test_export_dialog_init_without_selected_item(tk_root, populated_report_service):
    rep_svc = populated_report_service["rep_svc"]

    # Active tab RAW_MATERIAL with no item selected
    dialog = ExportDialog(
        parent=tk_root,
        report_service=rep_svc,
        selected_item=None,
        active_tab="RAW_MATERIAL",
    )

    # Scope defaults to RAW_MATERIAL
    assert dialog.scope_var.get() == "RAW_MATERIAL"
    assert dialog.skip_empty_var.get() is True

    dialog.destroy()


def test_export_execution_thread_safety(tk_root, populated_report_service, tmp_path):
    """Test that running the export in a worker thread executes without SQLite threading errors."""
    from unittest.mock import patch
    import time

    rep_svc = populated_report_service["rep_svc"]
    fg = populated_report_service["fg"]
    out_file = tmp_path / "test_export.xlsx"

    dialog = ExportDialog(
        parent=tk_root,
        report_service=rep_svc,
        selected_item=fg,
        active_tab="FINISHED_GOODS",
    )

    errors_caught = []
    with patch("src.ui.export_dialog.filedialog.asksaveasfilename", return_value=str(out_file)), \
         patch("src.ui.export_dialog.messagebox.askyesno", return_value=False), \
         patch("src.ui.export_dialog.messagebox.showerror", side_effect=lambda title, msg, **kw: errors_caught.append(msg)):

        dialog._on_start_export()

        # Process Tkinter event queue for up to 3 seconds until file is written
        start_t = time.time()
        while time.time() - start_t < 3.0:
            tk_root.update()
            if out_file.exists():
                break
            time.sleep(0.05)

    assert errors_caught == [], f"Export failed with error: {errors_caught}"
    assert out_file.exists(), "Export file should be created successfully"


def test_export_dialog_custom_range_and_keyword(tk_root, populated_report_service, tmp_path):
    """Test ExportDialog interaction with custom date range and keyword filtering."""
    from unittest.mock import patch
    import time
    import openpyxl

    rep_svc = populated_report_service["rep_svc"]
    fg = populated_report_service["fg"]
    trans_svc = populated_report_service["trans_svc"]

    # Record some transactions
    trans_svc.record_out(fg["id"], "2026-10-10", "Kirim ke Mitra Galih", qty=15)
    trans_svc.record_out(fg["id"], "2026-10-20", "Kirim ke Toko Sejahtera", qty=30)

    out_file = tmp_path / "custom_dialog_export.xlsx"

    dialog = ExportDialog(
        parent=tk_root,
        report_service=rep_svc,
        selected_item=fg,
        active_tab="FINISHED_GOODS",
    )

    # Switch to CUSTOM
    dialog.period_type_var.set("CUSTOM")
    dialog._on_period_type_changed()

    assert str(dialog.start_date_entry["state"]) == "normal"
    assert str(dialog.end_date_entry["state"]) == "normal"
    assert str(dialog.month_cb["state"]) == "disabled"
    assert str(dialog.year_spin["state"]) == "disabled"

    # Check initial keyword entry and split_monthly state
    assert dialog.use_keyword_var.get() is False
    assert str(dialog.keyword_entry["state"]) == "disabled"
    assert str(dialog.split_monthly_cb["state"]) == "normal"  # Enabled for CUSTOM period!

    # Test empty keyword validation warning
    dialog.use_keyword_var.set(True)
    dialog._on_keyword_toggle()
    assert str(dialog.keyword_entry["state"]) == "normal"
    assert str(dialog.split_monthly_cb["state"]) == "normal"  # Remains enabled for CUSTOM/ANNUAL even when keyword filter is active!

    warnings_caught = []
    with patch("src.ui.export_dialog.messagebox.showwarning", side_effect=lambda title, msg, **kw: warnings_caught.append(msg)):
        dialog.keyword_var.set("   ")
        dialog._on_start_export()
    assert len(warnings_caught) == 1
    assert "masukkan kata kunci" in warnings_caught[0].lower()

    dialog.start_date_var.set("2026-10-01")
    dialog.end_date_var.set("2026-10-31")
    dialog.keyword_var.set("Galih")

    errors_caught = []
    with patch("src.ui.export_dialog.filedialog.asksaveasfilename", return_value=str(out_file)), \
         patch("src.ui.export_dialog.messagebox.askyesno", return_value=False), \
         patch("src.ui.export_dialog.messagebox.showerror", side_effect=lambda title, msg, **kw: errors_caught.append(msg)):

        dialog._on_start_export()

        start_t = time.time()
        while time.time() - start_t < 10.0:
            tk_root.update()
            if not dialog.winfo_exists() and out_file.exists() and out_file.stat().st_size > 500:
                break
            time.sleep(0.05)

    assert errors_caught == [], f"Export failed with error: {errors_caught}"
    assert out_file.exists()
    wb = openpyxl.load_workbook(str(out_file))
    assert "RINGKASAN" in wb.sheetnames
    assert "FG-01" in wb.sheetnames

    # 1. Verify Ringkasan sheet has 6 columns (no balance cols)
    ws_sum = wb["RINGKASAN"]
    assert ws_sum.cell(row=5, column=5).value == "Total Masuk"
    assert ws_sum.cell(row=5, column=6).value == "Total Keluar"
    assert ws_sum.cell(row=5, column=7).value is None
    assert ws_sum.cell(row=6, column=3).value == "Kripik Singkong"
    assert ws_sum.cell(row=6, column=6).value == 15.0

    # 2. Verify Item sheet has 7 columns (no Sisa col, partitioned by month)
    ws = wb["FG-01"]
    # Column 8 (Sisa) must be absent
    assert ws.cell(row=5, column=7).value == "Keluar"
    assert ws.cell(row=5, column=8).value is None
    # Row 6 is October Banner
    assert ws.cell(row=6, column=1).value == "--- BULAN OKTOBER 2026 ---"
    # Row 7 has the matching transaction
    assert ws.cell(row=7, column=3).value == "Kirim ke Mitra Galih"
    assert ws.cell(row=7, column=7).value == 15.0
    assert ws.cell(row=7, column=8).value is None
    # Row 8 is Subtotal Oktober
    assert ws.cell(row=8, column=1).value == "Subtotal Oktober :"
    assert ws.cell(row=8, column=7).value == "=SUM(G7:G7)"
    # Row 9 is Grand Total Row
    assert ws.cell(row=9, column=1).value == "Total Masuk & Keluar (Seluruh Periode) :"
    assert ws.cell(row=9, column=7).value == "=SUM(G8)"

