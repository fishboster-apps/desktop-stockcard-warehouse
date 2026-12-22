"""Unit tests for MainWindow GUI interactions and state."""

import pytest
from unittest.mock import patch
from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.ui.main_window import MainWindow


@pytest.fixture
def populated_services(db_conn):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)

    # 2 Finished goods
    f1 = item_svc.create_item("FINISHED_GOODS", "F01", "Kripik Balado", "Bungkus")
    f2 = item_svc.create_item("FINISHED_GOODS", "F02", "Kripik Singkong", "Bungkus")

    # 1 Raw material
    r1 = item_svc.create_item("RAW_MATERIAL", "R01", "Minyak Kelapa", "Liter")

    # Add transaction to F01
    trans_svc.record_in(f1["id"], "2026-11-01", "Saldo awal", qty=100)
    trans_svc.record_out(f1["id"], "2026-11-02", "Penjualan Toko", qty=30)

    return {
        "item_svc": item_svc,
        "trans_svc": trans_svc,
        "f1": f1,
        "f2": f2,
        "r1": r1,
    }


def test_main_window_init_and_tabs(tk_root, db_conn, populated_services):
    item_svc = populated_services["item_svc"]
    trans_svc = populated_services["trans_svc"]

    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)

    # By default, active tab is FINISHED_GOODS (2 items)
    assert win.active_tab == "FINISHED_GOODS"
    assert len(win.items_tree.get_children()) == 2

    # Switch to RAW_MATERIAL (1 item)
    win._switch_tab("RAW_MATERIAL")
    assert win.active_tab == "RAW_MATERIAL"
    assert len(win.items_tree.get_children()) == 1


def test_main_window_search_filter(tk_root, db_conn, populated_services):
    item_svc = populated_services["item_svc"]
    trans_svc = populated_services["trans_svc"]

    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)
    assert len(win.items_tree.get_children()) == 2

    # Search for "Singkong"
    win.search_var.set("Singkong")
    assert len(win.items_tree.get_children()) == 1

    # Clear search
    win.search_var.set("")
    assert len(win.items_tree.get_children()) == 2


def test_main_window_select_item_and_transactions(tk_root, db_conn, populated_services):
    item_svc = populated_services["item_svc"]
    trans_svc = populated_services["trans_svc"]
    f1 = populated_services["f1"]

    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)

    # Initial state: no item selected, action buttons disabled
    assert str(win.btn_in["state"]) == "disabled"
    assert str(win.btn_out["state"]) == "disabled"

    # Select F01 in items tree
    f1_iid = str(f1["id"])
    win.items_tree.selection_set(f1_iid)
    win._on_item_selected()

    # Buttons should now be enabled
    assert str(win.btn_in["state"]) == "normal"
    assert str(win.btn_out["state"]) == "normal"
    assert str(win.edit_item_btn["state"]) == "normal"

    # Transactions should be loaded (2 transactions recorded for F01)
    trans_rows = win.trans_tree.get_children()
    assert len(trans_rows) == 2

    # Verify column heading for Finished Goods
    assert win.trans_tree.heading("dist")["text"] == "Distribusi"

    # Verify header contains item name and balance (100 - 30 = 70)
    assert win.item_info_lbl["text"] == "Kripik Balado"
    assert "Sisa Stok: 70" in win.item_sub_lbl["text"]

    # Now switch to RAW_MATERIAL
    win._switch_tab("RAW_MATERIAL")
    assert win.trans_tree.heading("dist")["text"] == "Exp"

    # Add transaction with exp to r1
    r1 = populated_services["r1"]
    trans_svc.record_in(r1["id"], "2026-11-05", "Beli Minyak", exp="Des 2027", qty=40)

    # Select r1
    r1_iid = str(r1["id"])
    win.items_tree.selection_set(r1_iid)
    win._on_item_selected()

    assert win.trans_tree.heading("dist")["text"] == "Exp"
    r1_trans_rows = win.trans_tree.get_children()
    assert len(r1_trans_rows) == 1
    # Check row values: index 2 should be the exp value "Des 2027", index 4 is notes
    row_values = win.trans_tree.item(r1_trans_rows[0])["values"]
    assert row_values[2] == "Des 2027"
    assert "notes" in win.items_tree["columns"]
    assert "notes" in win.trans_tree["columns"]


def test_main_window_bulk_button_and_refresh(tk_root, db_conn, populated_services):
    item_svc = populated_services["item_svc"]
    trans_svc = populated_services["trans_svc"]
    f1 = populated_services["f1"]

    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)

    # Verify new toolbar buttons and labels
    assert win.btn_in["text"] in ("🟢 Masuk", "Masuk (1)")
    assert win.btn_out["text"] in ("🔴 Keluar", "Keluar (1)")
    assert win.btn_bulk_in["text"] in ("📥 Masuk", "Masuk")
    assert win.btn_bulk_out["text"] in ("📤 Keluar", "Keluar")
    assert str(win.btn_bulk_in["state"]) == "normal"
    assert str(win.btn_bulk_out["state"]) == "normal"

    # btn_bulk should be normal since there are finished goods items
    assert str(win.btn_bulk["state"]) == "normal"

    # Select F01
    win.items_tree.selection_set(str(f1["id"]))
    win._on_item_selected()

    # Call _after_bulk_trans_change simulating bulk save
    win._after_bulk_trans_change([998, 999])

    # Status label should be updated
    assert "2 transaksi massal" in win.status_lbl["text"]


def test_main_window_pagination_small(tk_root, db_conn, populated_services):
    item_svc = populated_services["item_svc"]
    trans_svc = populated_services["trans_svc"]
    f1 = populated_services["f1"]

    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)

    # Initial state: no item selected
    assert win.page_indicator_lbl["text"] == "1 / 1"
    assert str(win.btn_page_first["state"]) == "disabled"
    assert str(win.btn_page_prev["state"]) == "disabled"
    assert str(win.btn_page_next["state"]) == "disabled"
    assert str(win.btn_page_last["state"]) == "disabled"

    # Select F01 (has 2 transactions)
    win.items_tree.selection_set(str(f1["id"]))
    win._on_item_selected()

    # Total Mutasi should appear in item_sub_lbl
    assert "Total Mutasi: 2 data" in win.item_sub_lbl["text"]
    assert "Sisa Stok: 70" in win.item_sub_lbl["text"]

    # Since 2 <= 100, page is 1 / 1 and all buttons disabled
    assert win.page_indicator_lbl["text"] == "1 / 1"
    assert str(win.btn_page_first["state"]) == "disabled"
    assert str(win.btn_page_prev["state"]) == "disabled"
    assert str(win.btn_page_next["state"]) == "disabled"
    assert str(win.btn_page_last["state"]) == "disabled"


def test_main_window_pagination_large(tk_root, db_conn, populated_services):
    item_svc = populated_services["item_svc"]
    trans_svc = populated_services["trans_svc"]
    f2 = populated_services["f2"]

    # Create 250 transactions for f2
    for i in range(1, 251):
        trans_svc.record_in(f2["id"], "2026-11-01", f"Batch in {i}", qty=10)

    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)

    # Select F02
    win.items_tree.selection_set(str(f2["id"]))
    win._on_item_selected()

    # Total mutasi: 250 data
    assert "Total Mutasi: 250 data" in win.item_sub_lbl["text"]
    # 250 rows / 100 per page = 3 pages
    assert win.trans_total_pages == 3
    # Default page is last page (Page 3)
    assert win.trans_current_page == 3
    assert win.page_indicator_lbl["text"] == "3 / 3"
    # Page 3: 50 items (200 to 250)
    assert len(win.trans_tree.get_children()) == 50

    # Boundaries: << and < are normal, > and >> are disabled
    assert str(win.btn_page_first["state"]) == "normal"
    assert str(win.btn_page_prev["state"]) == "normal"
    assert str(win.btn_page_next["state"]) == "disabled"
    assert str(win.btn_page_last["state"]) == "disabled"

    # Click first page [<<]
    win._on_trans_first_page()
    assert win.trans_current_page == 1
    assert win.page_indicator_lbl["text"] == "1 / 3"
    assert len(win.trans_tree.get_children()) == 100
    assert str(win.btn_page_first["state"]) == "disabled"
    assert str(win.btn_page_prev["state"]) == "disabled"
    assert str(win.btn_page_next["state"]) == "normal"
    assert str(win.btn_page_last["state"]) == "normal"

    # Click next page [>]
    win._on_trans_next_page()
    assert win.trans_current_page == 2
    assert win.page_indicator_lbl["text"] == "2 / 3"
    assert len(win.trans_tree.get_children()) == 100
    assert str(win.btn_page_first["state"]) == "normal"
    assert str(win.btn_page_prev["state"]) == "normal"
    assert str(win.btn_page_next["state"]) == "normal"
    assert str(win.btn_page_last["state"]) == "normal"

    # Click prev page [<]
    win._on_trans_prev_page()
    assert win.trans_current_page == 1
    assert win.page_indicator_lbl["text"] == "1 / 3"

    # Click last page [>>]
    win._on_trans_last_page()
    assert win.trans_current_page == 3
    assert win.page_indicator_lbl["text"] == "3 / 3"


def test_create_app(tmp_path, monkeypatch, tk_root):
    import tkinter as tk
    test_db = tmp_path / "test_app.db"
    monkeypatch.setenv("STOCK_CARD_DB_PATH", str(test_db))
    from main import create_app

    top = tk.Toplevel(tk_root)
    app = create_app(root=top)
    assert app is not None
    assert test_db.exists()
    app.destroy()


def test_main_window_trans_multi_selection_and_select_all(tk_root, db_conn, populated_services):
    item_svc = populated_services["item_svc"]
    trans_svc = populated_services["trans_svc"]
    f1 = populated_services["f1"]

    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)
    win.items_tree.selection_set(str(f1["id"]))
    win._on_item_selected()

    # Verify treeview selectmode is extended
    assert str(win.trans_tree.cget("selectmode")) == "extended"
    children = win.trans_tree.get_children()
    assert len(children) == 2

    # Initially none selected
    assert str(win.edit_trans_btn["state"]) == "disabled"
    assert str(win.del_trans_btn["state"]) == "disabled"
    assert win.btn_select_all["text"] == "Pilih Semua"

    # Select 1 row
    win.trans_tree.selection_set(children[0])
    win._on_trans_selected()
    assert str(win.edit_trans_btn["state"]) == "normal"
    assert str(win.del_trans_btn["state"]) == "normal"
    assert win.del_trans_btn["text"] == "🗑 Hapus Transaksi"
    assert win.btn_select_all["text"] == "Pilih Semua"

    # Select 2 rows
    win.trans_tree.selection_set(children[0], children[1])
    win._on_trans_selected()
    assert str(win.edit_trans_btn["state"]) == "disabled"
    assert str(win.del_trans_btn["state"]) == "normal"
    assert win.del_trans_btn["text"] == "🗑 Hapus (2 Transaksi)"
    assert win.btn_select_all["text"] == "Batal Pilih"

    # Click btn_select_all when all selected -> deselects
    win._on_select_all_trans()
    assert len(win.trans_tree.selection()) == 0
    assert win.btn_select_all["text"] == "Pilih Semua"
    assert str(win.del_trans_btn["state"]) == "disabled"

    # Click btn_select_all when none selected -> selects all
    win._on_select_all_trans()
    assert len(win.trans_tree.selection()) == 2
    assert win.btn_select_all["text"] == "Batal Pilih"
    assert win.del_trans_btn["text"] == "🗑 Hapus (2 Transaksi)"


def test_main_window_trans_bulk_delete(tk_root, db_conn, populated_services):
    item_svc = populated_services["item_svc"]
    trans_svc = populated_services["trans_svc"]
    f1 = populated_services["f1"]

    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)
    win.items_tree.selection_set(str(f1["id"]))
    win._on_item_selected()

    children = win.trans_tree.get_children()
    assert len(children) == 2

    # Select all transactions
    win.trans_tree.selection_set(*children)
    win._on_trans_selected()

    # Trigger delete with confirmation True
    with patch("tkinter.messagebox.askyesno", return_value=True):
        win._on_delete_trans()

    # Both transactions deleted, table should be empty
    assert len(win.trans_tree.get_children()) == 0
    remaining = trans_svc.get_all_with_running_balance(f1["id"])
    assert len(remaining) == 0


def test_main_window_tree_delete_key(tk_root, db_conn, populated_services):
    item_svc = populated_services["item_svc"]
    trans_svc = populated_services["trans_svc"]
    f1 = populated_services["f1"]

    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)
    win.items_tree.selection_set(str(f1["id"]))
    win._on_item_selected()

    children = win.trans_tree.get_children()

    # When no selection, delete key returns None
    assert win._on_tree_delete_key() is None

    # When selection exists, delete key returns "break" and triggers delete
    win.trans_tree.selection_set(children[0])
    win._on_trans_selected()
    with patch.object(win, "_on_delete_trans") as mock_del:
        res = win._on_tree_delete_key()
        assert res == "break"
        assert mock_del.called



def test_main_window_auto_sync_toggle_and_single_flight(tk_root, db_conn, populated_services):
    from unittest.mock import patch
    from src.db.profile_repo import create_profile, update_profile_auto_sync

    item_svc = populated_services["item_svc"]
    trans_svc = populated_services["trans_svc"]
    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)

    pid = create_profile(
        db_conn,
        profile_name="AutoTest",
        address="https://api.example.com",
        address_key="ak",
        warehouse="WH-01",
        warehouse_key="wk",
        username="u1",
        access_token="tok-1",
        is_active=True,
        auto_sync_on_save=False,
    )

    with patch.object(win, "_start_sync") as mock_start:
        win._after_trans_change()
        mock_start.assert_not_called()

        update_profile_auto_sync(db_conn, pid, True)
        win._after_trans_change()
        mock_start.assert_called_once_with(mode="auto")

    # Single-flight follow-up flag
    win._sync_running = True
    win._sync_followup_needed = False
    win._start_sync(mode="auto")
    assert win._sync_followup_needed is True


def test_main_window_close_guard_blocks_while_syncing(tk_root, db_conn, populated_services):
    from unittest.mock import patch

    item_svc = populated_services["item_svc"]
    trans_svc = populated_services["trans_svc"]
    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)

    win._sync_running = True
    with patch("src.ui.main_window.messagebox.showwarning") as mock_warn, patch.object(
        tk_root, "destroy"
    ) as mock_destroy:
        win._on_window_close()
        mock_warn.assert_called_once()
        mock_destroy.assert_not_called()

    win._sync_running = False
    with patch.object(tk_root, "destroy") as mock_destroy:
        win._on_window_close()
        mock_destroy.assert_called_once()
