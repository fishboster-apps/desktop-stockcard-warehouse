"""UI tests for Phase 3.4: Progressive Disclosure price inputs, ExportDialog state matrix, and MainWindow filter."""

from unittest.mock import patch

from src.services.item_service import ItemService
from src.services.report_service import ReportService
from src.services.trans_service import TransactionService
from src.ui.bulk_trans_dialog import BulkTransactionDialog
from src.ui.export_dialog import ExportDialog
from src.ui.main_window import MainWindow
from src.ui.trans_dialog import EditTransactionDialog, TransactionDialog


def test_trans_and_edit_dialog_autofill_price(tk_root, db_conn) -> None:
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    item = item_svc.create_item("RAW_MATERIAL", "RM-1", "Tepung", "kg", latest_price=15000.0)
    trans_svc.record_in(item["id"], "2026-12-01", "Saldo Awal", qty=10.0, unit_price=15000.0)
    item = item_svc.get_item(item["id"])
    assert item is not None

    dlg = TransactionDialog(tk_root, trans_svc, item, "OUT")
    assert dlg.price_var.get() == "15.000"
    dlg.desc_var.set("Pakai")
    dlg.qty_var.set("2")
    with patch("tkinter.messagebox.askyesno", return_value=True):
        dlg._on_save()

    rows = trans_svc.get_all_with_running_balance(item["id"])
    assert len(rows) == 2
    out_row = rows[1]
    assert out_row["unit_price"] == 15000.0
    assert out_row["total_price"] == 30000.0

    edit_dlg = EditTransactionDialog(tk_root, trans_svc, item, out_row)
    assert edit_dlg.price_var.get() == "15.000"
    edit_dlg.price_var.set("16000")
    with patch("tkinter.messagebox.askyesno", return_value=True):
        edit_dlg._on_save()

    updated = trans_svc.get_transaction(out_row["id"])
    assert updated is not None
    assert updated["unit_price"] == 16000.0
    assert updated["total_price"] == 32000.0


def test_export_dialog_state_matrix(tk_root, db_conn) -> None:
    report_svc = ReportService(db_conn)
    item = {"id": 1, "code": "A1", "name": "Item A", "type": "RAW_MATERIAL"}

    dlg = ExportDialog(tk_root, report_svc, selected_item=item, active_tab="RAW_MATERIAL")
    # Default scope is SELECTED -> only_summary must be disabled and False
    assert dlg.only_summary_var.get() is False
    assert str(dlg.only_summary_cb.cget("state")) == "disabled"

    # Switch to RAW_MATERIAL & ANNUAL -> only_summary enabled
    dlg.scope_var.set("RAW_MATERIAL")
    dlg.period_type_var.set("ANNUAL")
    dlg._on_period_type_changed()
    assert str(dlg.only_summary_cb.cget("state")) == "normal"
    assert str(dlg.split_monthly_cb.cget("state")) == "normal"

    # Enable only_summary -> locks include_summary ON & disables split_monthly
    dlg.only_summary_var.set(True)
    dlg._update_export_options_state()
    assert dlg.include_summary_var.get() is True
    assert str(dlg.include_summary_cb.cget("state")) == "disabled"
    assert str(dlg.split_monthly_cb.cget("state")) == "disabled"

    dlg.destroy()


def test_main_window_filter_and_optional_price_columns(tk_root, db_conn) -> None:
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    item = item_svc.create_item("RAW_MATERIAL", "RM-1", "Gula", "kg", latest_price=12000.0)
    trans_svc.record_in(item["id"], "2026-12-01", "Beli", qty=10.0, unit_price=12000.0)
    trans_svc.record_out(item["id"], "2026-12-02", "Pakai", qty=3.0)

    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)
    win.selected_item_id = item["id"]
    win.selected_item = item_svc.get_item(item["id"])
    win.reload_transactions()

    # Default: both Masuk & Keluar ON, Sisa visible, price columns hidden
    cols = win.trans_tree["displaycolumns"]
    assert "balance" in cols
    assert "unit_price" not in cols
    assert "total_price" not in cols
    assert len(win._all_item_trans) == 2

    # Filter Keluar only -> Sisa hidden, only 1 row
    win._filter_in_var.set(False)
    win._on_filter_toggled("in")
    cols = win.trans_tree["displaycolumns"]
    assert "balance" not in cols
    assert len(win._all_item_trans) == 1

    # Prevent both Masuk & Keluar from being OFF
    win._filter_out_var.set(False)
    win._on_filter_toggled("out")
    assert win._filter_in_var.get() is True

    # Toggle price columns ON
    win._show_unit_price_var.set(True)
    win._show_total_price_var.set(True)
    win._apply_trans_tree_columns()
    cols = win.trans_tree["displaycolumns"]
    assert "unit_price" in cols
    assert "total_price" in cols

    win.destroy()


def test_bulk_dialog_toggle_price_shows_all_rows_and_autofills(tk_root, db_conn) -> None:
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    item = item_svc.create_item("RAW_MATERIAL", "RM-1", "AERO2 (100 gr)", "Bag", latest_price=12000.0)

    dlg = BulkTransactionDialog(tk_root, trans_svc, "RAW_MATERIAL", [item], "OUT")
    assert len(dlg.row_widgets) == 3

    for r in dlg.row_widgets:
        r["item_combo"].set(item["name"])

    dlg.show_price_var.set(True)
    dlg._toggle_price_column()

    for r in dlg.row_widgets:
        assert r["price_entry"].winfo_manager() == "grid"
        assert r["price_entry"].get() == "12.000"

    dlg.destroy()
