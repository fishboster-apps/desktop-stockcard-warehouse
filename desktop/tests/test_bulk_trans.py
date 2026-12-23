"""Unit tests for Bulk Input feature: Service layer and UI Dialog."""

from unittest.mock import patch
import pytest

from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.ui.bulk_trans_dialog import BulkTransactionDialog


@pytest.fixture
def setup_data(db_conn):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)

    # 2 Finished goods
    fg1 = item_svc.create_item("FINISHED_GOODS", "FG01", "Kripik Balado", "Bungkus")
    fg2 = item_svc.create_item("FINISHED_GOODS", "FG02", "Kripik Singkong", "Bungkus")

    # 2 Raw materials
    rm1 = item_svc.create_item("RAW_MATERIAL", "RM01", "Minyak Goreng", "Liter")
    rm2 = item_svc.create_item("RAW_MATERIAL", "RM02", "Garam Halus", "Kg")

    return {
        "item_svc": item_svc,
        "trans_svc": trans_svc,
        "fg1": fg1,
        "fg2": fg2,
        "rm1": rm1,
        "rm2": rm2,
    }


# ==============================================================================
# 1. Service Layer Tests
# ==============================================================================

def test_record_bulk_masuk_success(db_conn, setup_data):
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]
    fg2 = setup_data["fg2"]

    rows = [
        {
            "item_id": fg1["id"],
            "qty": 50.0,
            "batch_no": "BCH-01",
            "distribution": "Toko A",
        },
        {
            "item_id": fg2["id"],
            "qty": 30.0,
            "batch_no": "BCH-02",
            "distribution": "Toko B",
        },
    ]

    created_ids = trans_svc.record_bulk(
        trans_type="IN",
        date="2026-11-19",
        description="Penerimaan Pabrik SJ-101",
        items_data=rows,
    )

    assert len(created_ids) == 2

    # Check FG1
    fg1_history = trans_svc.get_all_with_running_balance(fg1["id"])
    assert len(fg1_history) == 1
    assert fg1_history[0]["in_qty"] == 50.0
    assert fg1_history[0]["out_qty"] == 0.0
    assert fg1_history[0]["balance"] == 50.0
    assert fg1_history[0]["distribution"] == "Toko A"
    assert fg1_history[0]["description"] == "Penerimaan Pabrik SJ-101"

    # Check FG2
    fg2_history = trans_svc.get_all_with_running_balance(fg2["id"])
    assert len(fg2_history) == 1
    assert fg2_history[0]["in_qty"] == 30.0
    assert fg2_history[0]["balance"] == 30.0
    assert fg2_history[0]["distribution"] == "Toko B"


def test_record_bulk_keluar_success(db_conn, setup_data):
    trans_svc = setup_data["trans_svc"]
    rm1 = setup_data["rm1"]
    rm2 = setup_data["rm2"]

    # Initial stock
    trans_svc.record_in(rm1["id"], "2026-11-10", "Stok Awal", qty=100.0)
    trans_svc.record_in(rm2["id"], "2026-11-10", "Stok Awal", qty=80.0)

    rows = [
        {
            "item_id": rm1["id"],
            "qty": 40.0,
            "batch_no": "RM-B1",
            "exp": "31-12-2027",
        },
        {
            "item_id": rm2["id"],
            "qty": 25.0,
            "batch_no": "RM-B2",
            "exp": "15-06-2028",
        },
    ]

    created_ids = trans_svc.record_bulk(
        trans_type="OUT",
        date="2026-11-19",
        description="Pemakaian Produksi Batch 99",
        items_data=rows,
    )

    assert len(created_ids) == 2

    # Verify balances: rm1 = 100 - 40 = 60, rm2 = 80 - 25 = 55
    rm1_history = trans_svc.get_all_with_running_balance(rm1["id"])
    assert rm1_history[-1]["balance"] == 60.0
    assert rm1_history[-1]["exp"] == "31-12-2027"
    assert rm1_history[-1]["distribution"] is None

    rm2_history = trans_svc.get_all_with_running_balance(rm2["id"])
    assert rm2_history[-1]["balance"] == 55.0
    assert rm2_history[-1]["exp"] == "15-06-2028"


def test_record_bulk_atomic_rollback(db_conn, setup_data):
    """Simulate failure midway: ensure all transactions are rolled back."""
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]

    rows = [
        {"item_id": fg1["id"], "qty": 20.0},
        {"item_id": 999999, "qty": 10.0},  # Non-existent item ID!
    ]

    with pytest.raises(ValueError, match="tidak ditemukan"):
        trans_svc.record_bulk(
            trans_type="IN",
            date="2026-11-19",
            description="Test Rollback",
            items_data=rows,
        )

    # Check that fg1 still has 0 transactions
    fg1_history = trans_svc.get_all_with_running_balance(fg1["id"])
    assert len(fg1_history) == 0


def test_check_bulk_potential_negative_aggregation(db_conn, setup_data):
    """Ensure multi-row quantities for the same item are aggregated accurately."""
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]
    fg2 = setup_data["fg2"]

    # fg1 stock = 50, fg2 stock = 20
    trans_svc.record_in(fg1["id"], "2026-11-10", "Stok Awal", qty=50.0)
    trans_svc.record_in(fg2["id"], "2026-11-10", "Stok Awal", qty=20.0)

    # Test rows:
    # fg1 requested total = 30 (50 - 30 = 20, positive)
    # fg2 requested row 1 = 15, row 2 = 10 (total 25, 20 - 25 = -5, negative!)
    rows = [
        {"item_id": fg1["id"], "qty": 30.0},
        {"item_id": fg2["id"], "qty": 15.0},
        {"item_id": fg2["id"], "qty": 10.0},
    ]

    negatives = trans_svc.check_bulk_potential_negative("2026-11-19", rows)
    assert len(negatives) == 1
    neg = negatives[0]
    assert neg["item_id"] == fg2["id"]
    assert neg["code"] == "FG02"
    assert neg["current_balance"] == 20.0
    assert neg["requested_qty"] == 25.0
    assert neg["projected_balance"] == -5.0


def test_record_bulk_validation_errors(db_conn, setup_data):
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]

    # Invalid trans_type
    with pytest.raises(ValueError, match="Tipe transaksi"):
        trans_svc.record_bulk("INVALID", "2026-11-19", "Desc", [{"item_id": fg1["id"], "qty": 10}])

    # Empty description
    with pytest.raises(ValueError, match="Keterangan"):
        trans_svc.record_bulk("IN", "2026-11-19", "", [{"item_id": fg1["id"], "qty": 10}])

    # Empty items
    with pytest.raises(ValueError, match="Tidak ada baris transaksi valid"):
        trans_svc.record_bulk("IN", "2026-11-19", "Valid Desc", [])


# ==============================================================================
# 2. UI Dialog Tests
# ==============================================================================

def test_bulk_dialog_init(tk_root, db_conn, setup_data):
    trans_svc = setup_data["trans_svc"]
    items = [setup_data["fg1"], setup_data["fg2"]]

    dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="FINISHED_GOODS",
        items=items,
        initial_type="IN",
    )

    assert "Produk Jadi" in dialog.title()
    assert len(dialog.row_widgets) == 3
    assert dialog.trans_type == "IN"
    dialog.destroy()


def test_bulk_dialog_add_and_remove_row(tk_root, db_conn, setup_data):
    trans_svc = setup_data["trans_svc"]
    items = [setup_data["fg1"], setup_data["fg2"]]

    dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="FINISHED_GOODS",
        items=items,
    )

    # Initial 3 rows
    assert len(dialog.row_widgets) == 3

    # Add 1 row -> 4 rows
    dialog._add_row()
    assert len(dialog.row_widgets) == 4
    assert dialog.row_widgets[-1]["no_lbl"]["text"] == "4"

    # Remove second row -> 3 rows, renumbered 1, 2, 3
    second_frame = dialog.row_widgets[1]["frame"]
    dialog._remove_row(second_frame)
    assert len(dialog.row_widgets) == 3
    assert [r["no_lbl"]["text"] for r in dialog.row_widgets] == ["1", "2", "3"]

    dialog.destroy()


def test_bulk_dialog_live_counter_and_save(tk_root, db_conn, setup_data):
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]
    fg2 = setup_data["fg2"]
    items = [fg1, fg2]

    saved_ids = []

    dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="FINISHED_GOODS",
        items=items,
        on_success=lambda ids: saved_ids.extend(ids),
    )

    dialog.date_widget.set("19-11-2026")
    dialog.desc_var.set("Input Massal Masuk Batch 1")

    # Set row 0: fg1, qty 40
    dialog.row_widgets[0]["item_combo"].set(f"[{fg1['code']}] {fg1['name']}")
    dialog.row_widgets[0]["qty_entry"].insert(0, "40")

    # Set row 1: fg2, qty 60
    dialog.row_widgets[1]["item_combo"].set(f"[{fg2['code']}] {fg2['name']}")
    dialog.row_widgets[1]["qty_entry"].insert(0, "60")

    # Row 2 left empty
    dialog._update_summary()

    assert "2 baris valid" in dialog.summary_lbl["text"]
    assert "100" in dialog.summary_lbl["text"]

    with patch("src.ui.bulk_trans_dialog.messagebox.showinfo"):
        dialog._on_save()

    assert len(saved_ids) == 2

    # Check that database has the records
    h1 = trans_svc.get_all_with_running_balance(fg1["id"])
    assert len(h1) == 1
    assert h1[0]["in_qty"] == 40.0

    h2 = trans_svc.get_all_with_running_balance(fg2["id"])
    assert len(h2) == 1
    assert h2[0]["in_qty"] == 60.0


def test_bulk_dialog_negative_stock_warning(tk_root, db_conn, setup_data):
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]
    items = [fg1]

    # Current stock of fg1 is 0. Attempting to output 15 will trigger negative warning.
    saved_ids = []

    dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="FINISHED_GOODS",
        items=items,
        initial_type="OUT",
        on_success=lambda ids: saved_ids.extend(ids),
    )

    dialog.date_widget.set("19-11-2026")
    dialog.desc_var.set("Pengeluaran Melebihi Stok")
    dialog.row_widgets[0]["item_combo"].set(f"[{fg1['code']}] {fg1['name']}")
    dialog.row_widgets[0]["qty_entry"].insert(0, "15")

    # Case 1: User clicks "No" (batal simpan)
    with patch("src.ui.bulk_trans_dialog.messagebox.askyesno", return_value=False):
        dialog._on_save()
        assert len(saved_ids) == 0

    # Case 2: User clicks "Yes" (lanjutkan simpan stok minus)
    with patch("src.ui.bulk_trans_dialog.messagebox.askyesno", return_value=True), \
         patch("src.ui.bulk_trans_dialog.messagebox.showinfo"):
        dialog._on_save()
        assert len(saved_ids) == 1

    h = trans_svc.get_all_with_running_balance(fg1["id"])
    assert len(h) == 1
    assert h[0]["out_qty"] == 15.0
    assert h[0]["balance"] == -15.0


def test_bulk_dialog_display_options_names_only(tk_root, db_conn, setup_data):
    """Ensure dropdown options only contain item names without code prefix."""
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]
    fg2 = setup_data["fg2"]
    items = [fg1, fg2]

    dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="FINISHED_GOODS",
        items=items,
    )

    # item_display_options must only have names, no "[CODE]"
    assert dialog.item_display_options == [fg1["name"], fg2["name"]]
    assert all("[" not in opt for opt in dialog.item_display_options)

    # Test SearchableCombobox live filtering
    combo = dialog.row_widgets[0]["item_combo"]
    assert combo["values"] == (fg1["name"], fg2["name"])

    # Simulate typing 'balado'
    combo.delete(0, "end")
    combo.insert(0, "balado")
    combo._on_keyrelease(type("Event", (), {"keysym": "o"})())
    assert list(combo["values"]) == [fg1["name"]]

    # Empty search restores all values
    combo.delete(0, "end")
    combo._on_keyrelease(type("Event", (), {"keysym": "BackSpace"})())
    assert list(combo["values"]) == [fg1["name"], fg2["name"]]

    dialog.destroy()


def test_bulk_dialog_save_using_item_name_only(tk_root, db_conn, setup_data):
    """Verify that selecting or typing just the item name saves properly."""
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]
    items = [fg1]

    saved_ids = []
    dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="FINISHED_GOODS",
        items=items,
        initial_type="IN",
        on_success=lambda ids: saved_ids.extend(ids),
    )

    dialog.date_widget.set("19-11-2026")
    dialog.desc_var.set("Test Name Only")
    # Set only name, no code
    dialog.row_widgets[0]["item_combo"].set(fg1["name"])
    dialog.row_widgets[0]["qty_entry"].insert(0, "25")

    with patch("src.ui.bulk_trans_dialog.messagebox.showinfo"):
        dialog._on_save()

    assert len(saved_ids) == 1
    h = trans_svc.get_all_with_running_balance(fg1["id"])
    assert len(h) == 1
    assert h[0]["in_qty"] == 25.0
    dialog.destroy()


def test_bulk_dialog_keyboard_shortcuts(tk_root, db_conn, setup_data):
    """Test Enter on qty entry navigation and Ctrl+S saving."""
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]
    items = [fg1]

    saved_ids = []
    dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="FINISHED_GOODS",
        items=items,
        initial_type="IN",
        on_success=lambda ids: saved_ids.extend(ids),
    )

    # Initial 3 rows
    assert len(dialog.row_widgets) == 3

    # Enter on row 0 moves to row 1 (does not add new row)
    res0 = dialog._on_qty_enter(0)
    assert res0 == "break"
    assert len(dialog.row_widgets) == 3

    # Enter on last row (row 2) adds row 3 (len becomes 4)
    res2 = dialog._on_qty_enter(2)
    assert res2 == "break"
    assert len(dialog.row_widgets) == 4

    # Test Ctrl+S shortcut saves
    dialog.date_widget.set("19-11-2026")
    dialog.desc_var.set("Test Ctrl+S Save")
    dialog.row_widgets[0]["item_combo"].set(fg1["name"])
    dialog.row_widgets[0]["qty_entry"].insert(0, "10")

    with patch("src.ui.bulk_trans_dialog.messagebox.showinfo"):
        res_ctrl_s = dialog._on_ctrl_s()
        assert res_ctrl_s == "break"

    assert len(saved_ids) == 1
    dialog.destroy()


def test_autocomplete_entry_dual_field_search_and_keyboard(tk_root, db_conn, setup_data):
    """Test AutocompleteEntry dual-field search by name and code, and keyboard flow."""
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]  # code: FG01, name: Kripik Balado
    fg2 = setup_data["fg2"]  # code: FG02, name: Kripik Singkong
    items = [fg1, fg2]

    dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="FINISHED_GOODS",
        items=items,
    )

    auto_entry = dialog.row_widgets[0]["item_combo"]
    batch_entry = dialog.row_widgets[0]["batch_entry"]

    # 1. Search by Code: typing 'fg02' matches fg2
    auto_entry.delete(0, "end")
    auto_entry.insert(0, "fg02")
    auto_entry._on_keyrelease(type("Event", (), {"keysym": "2"})())
    assert auto_entry.popup is not None
    assert auto_entry.popup.winfo_exists()
    assert len(auto_entry.current_matches) == 1
    assert auto_entry.current_matches[0][1] == fg2["name"]

    # 2. Down navigation in popup
    res_down = auto_entry._on_down(type("Event", (), {"keysym": "Down"})())
    assert res_down == "break"

    # 3. Enter key selects the item and moves focus to batch_entry
    res_return = auto_entry._on_return(type("Event", (), {"keysym": "Return"})())
    assert res_return == "break"
    assert auto_entry.get() == fg2["name"]
    # Popup must be withdrawn
    assert not auto_entry.popup.winfo_viewable()

    # 4. Search by Name substring: typing 'balado' matches fg1
    auto_entry.delete(0, "end")
    auto_entry.insert(0, "balado")
    auto_entry._on_keyrelease(type("Event", (), {"keysym": "o"})())
    assert len(auto_entry.current_matches) == 1
    assert auto_entry.current_matches[0][1] == fg1["name"]

    # 5. Escape key dismisses popup
    auto_entry._on_down(type("Event", (), {"keysym": "Escape"})())
    auto_entry._hide_popup()
    assert not auto_entry.popup.winfo_viewable()

    # 6. Click selection
    auto_entry.delete(0, "end")
    auto_entry.insert(0, "singkong")
    auto_entry._on_keyrelease(type("Event", (), {"keysym": "g"})())
    auto_entry._choose_item(0)
    assert auto_entry.get() == fg2["name"]

    dialog.destroy()


def test_bulk_dialog_global_distribution_and_numeric_validation(tk_root, db_conn, setup_data):
    """Test global distribution for Finished Goods, exp text input, and numeric validation."""
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]
    rm1 = setup_data["rm1"]

    # 1. Test Finished Goods has global distribution
    saved_fg_ids = []
    fg_dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="FINISHED_GOODS",
        items=[fg1],
        on_success=lambda ids: saved_fg_ids.extend(ids),
    )
    assert fg_dialog.dist_entry is not None
    fg_dialog.date_widget.set("19-11-2026")
    fg_dialog.desc_var.set("Kirim Gudang Cabang")
    fg_dialog.dist_var.set("Cabang Bandung")

    fg_dialog.row_widgets[0]["item_combo"].set(fg1["name"])
    fg_dialog.row_widgets[0]["batch_entry"].insert(0, "BATCH-FG-01")
    assert fg_dialog.row_widgets[0]["exp_entry"] is None  # Exp is hidden for Finished Goods
    assert fg_dialog.row_widgets[0]["notes_entry"] is not None

    # Verify Catatan is to the RIGHT of Jumlah in the UI layout
    fg_qty_col = int(fg_dialog.row_widgets[0]["qty_entry"].grid_info()["column"])
    fg_notes_col = int(fg_dialog.row_widgets[0]["notes_entry"].grid_info()["column"])
    assert fg_notes_col > fg_qty_col, "Catatan harus berada di sebelah kanan Jumlah"

    fg_dialog.row_widgets[0]["notes_entry"].insert(0, "Catatan Pengiriman FG")
    fg_dialog.row_widgets[0]["qty_entry"].insert(0, "75")

    with patch("src.ui.bulk_trans_dialog.messagebox.showinfo"):
        fg_dialog._on_save()

    assert len(saved_fg_ids) == 1
    fg_rows = trans_svc.get_all_with_running_balance(fg1["id"])
    assert len(fg_rows) == 1
    assert fg_rows[0]["distribution"] == "Cabang Bandung"
    assert fg_rows[0]["exp"] is None  # Business rule: exp is isolated to RAW_MATERIAL
    assert fg_rows[0]["notes"] == "Catatan Pengiriman FG"
    assert fg_rows[0]["batch_no"] == "BATCH-FG-01"
    fg_dialog.destroy()

    # 2. Test Raw Material has NO global distribution (distribution is None), has exp and notes
    saved_rm_ids = []
    rm_dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="RAW_MATERIAL",
        items=[rm1],
        on_success=lambda ids: saved_rm_ids.extend(ids),
    )
    assert rm_dialog.dist_entry is None
    rm_dialog.date_widget.set("19-11-2026")
    rm_dialog.desc_var.set("Bahan Baku Masuk")

    rm_dialog.row_widgets[0]["item_combo"].set(rm1["name"])
    assert rm_dialog.row_widgets[0]["exp_entry"] is not None
    assert rm_dialog.row_widgets[0]["notes_entry"] is not None

    # Verify Catatan is to the RIGHT of Jumlah in the UI layout for Raw Material
    rm_qty_col = int(rm_dialog.row_widgets[0]["qty_entry"].grid_info()["column"])
    rm_notes_col = int(rm_dialog.row_widgets[0]["notes_entry"].grid_info()["column"])
    assert rm_notes_col > rm_qty_col, "Catatan harus berada di sebelah kanan Jumlah"

    rm_dialog.row_widgets[0]["exp_entry"].insert(0, "31-12-2028")
    rm_dialog.row_widgets[0]["notes_entry"].insert(0, "Catatan Masuk RM")
    rm_dialog.row_widgets[0]["qty_entry"].insert(0, "150")

    with patch("src.ui.bulk_trans_dialog.messagebox.showinfo"):
        rm_dialog._on_save()

    assert len(saved_rm_ids) == 1
    rm_rows = trans_svc.get_all_with_running_balance(rm1["id"])
    assert len(rm_rows) == 1
    assert rm_rows[0]["distribution"] is None
    assert rm_rows[0]["exp"] == "31-12-2028"
    assert rm_rows[0]["notes"] == "Catatan Masuk RM"
    rm_dialog.destroy()


def test_bulk_dialog_keyboard_navigation_finished_goods(tk_root, db_conn, setup_data):
    """Test full Option 1 linear Enter flow, Up/Down arrow navigation, and Delete shortcut on Finished Goods."""
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]
    fg2 = setup_data["fg2"]
    items = [fg1, fg2]

    dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="FINISHED_GOODS",
        items=items,
    )

    # Starts with 3 rows
    assert len(dialog.row_widgets) == 3

    # 1. Forward Enter sequence on row 0:
    # Item -> Batch
    res = dialog._on_field_enter(0, "item_combo")
    assert res == "break"
    assert dialog.last_focused_widget == dialog.row_widgets[0]["batch_entry"]

    # Batch -> Qty
    res = dialog._on_field_enter(0, "batch_entry")
    assert res == "break"
    assert dialog.last_focused_widget == dialog.row_widgets[0]["qty_entry"]

    # Qty -> Notes
    res = dialog._on_field_enter(0, "qty_entry")
    assert res == "break"
    assert dialog.last_focused_widget == dialog.row_widgets[0]["notes_entry"]

    # Notes on row 0 -> Item on row 1 (not last row)
    res = dialog._on_field_enter(0, "notes_entry")
    assert res == "break"
    assert dialog.last_focused_widget == dialog.row_widgets[1]["item_combo"]

    # 2. Enter on last row (row 2) adds new row (row 3)
    res_last = dialog._on_field_enter(2, "notes_entry")
    assert res_last == "break"
    assert len(dialog.row_widgets) == 4
    assert dialog.last_focused_widget == dialog.row_widgets[3]["item_combo"]

    # 3. Backward Shift+Enter sequence on row 1:
    res = dialog._on_field_prev(1, "notes_entry")
    assert res == "break"
    assert dialog.last_focused_widget == dialog.row_widgets[1]["qty_entry"]

    res = dialog._on_field_prev(1, "qty_entry")
    assert res == "break"
    assert dialog.last_focused_widget == dialog.row_widgets[1]["batch_entry"]

    res = dialog._on_field_prev(1, "batch_entry")
    assert res == "break"
    assert dialog.last_focused_widget == dialog.row_widgets[1]["item_combo"]

    # 4. Vertical Up/Down Navigation:
    dialog._focus_widget(dialog.row_widgets[0]["qty_entry"])
    assert dialog.last_focused_widget == dialog.row_widgets[0]["qty_entry"]

    # Down from row 0 Qty -> row 1 Qty
    res = dialog._on_field_down(0, "qty_entry")
    assert res == "break"
    assert dialog.last_focused_widget == dialog.row_widgets[1]["qty_entry"]

    # Up from row 1 Qty -> row 0 Qty
    res = dialog._on_field_up(1, "qty_entry")
    assert res == "break"
    assert dialog.last_focused_widget == dialog.row_widgets[0]["qty_entry"]

    # 5. Delete row shortcut (Ctrl+Delete):
    # Currently 4 rows. Delete row 1 -> 3 rows remaining
    res = dialog._on_delete_row_shortcut(1, "qty_entry")
    assert res == "break"
    assert len(dialog.row_widgets) == 3
    assert dialog.row_widgets[0]["no_lbl"]["text"] == "1"
    assert dialog.row_widgets[1]["no_lbl"]["text"] == "2"
    assert dialog.row_widgets[2]["no_lbl"]["text"] == "3"

    dialog.destroy()


def test_bulk_dialog_keyboard_navigation_raw_material(tk_root, db_conn, setup_data):
    """Test full Enter sequence on Raw Material including exp_entry."""
    trans_svc = setup_data["trans_svc"]
    rm1 = setup_data["rm1"]
    items = [rm1]

    dialog = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="RAW_MATERIAL",
        items=items,
    )

    # Sequence on Raw Material: item -> batch -> exp -> qty -> notes -> next
    dialog._on_field_enter(0, "item_combo")
    assert dialog.last_focused_widget == dialog.row_widgets[0]["batch_entry"]

    dialog._on_field_enter(0, "batch_entry")
    assert dialog.last_focused_widget == dialog.row_widgets[0]["exp_entry"]

    dialog._on_field_enter(0, "exp_entry")
    assert dialog.last_focused_widget == dialog.row_widgets[0]["qty_entry"]

    dialog._on_field_enter(0, "qty_entry")
    assert dialog.last_focused_widget == dialog.row_widgets[0]["notes_entry"]

    # Test single-row delete shortcut clears fields rather than leaving 0 rows
    dialog.row_widgets[0]["batch_entry"].insert(0, "BATCH-RM-99")
    dialog.row_widgets[0]["qty_entry"].insert(0, "123")
    while len(dialog.row_widgets) > 1:
        dialog._remove_row(dialog.row_widgets[-1]["frame"])
    assert len(dialog.row_widgets) == 1

    dialog._on_delete_row_shortcut(0, "qty_entry")
    assert len(dialog.row_widgets) == 1
    assert dialog.row_widgets[0]["batch_entry"].get() == ""
    assert dialog.row_widgets[0]["qty_entry"].get() == ""

    dialog.destroy()


def test_bulk_dialog_mousewheel_and_single_row_header(tk_root, db_conn, setup_data):
    """Test mousewheel scrolling and single-row header styling without radio buttons."""
    trans_svc = setup_data["trans_svc"]
    fg1 = setup_data["fg1"]
    rm1 = setup_data["rm1"]
    items = [fg1]

    # Test IN mode
    dialog_in = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="FINISHED_GOODS",
        items=items,
        initial_type="IN",
    )
    assert "Barang Masuk (+)" in dialog_in.title()
    assert "Simpan Masuk" in dialog_in.save_btn["text"]
    assert dialog_in.dist_entry is not None

    # Test Mousewheel event handling
    event_scroll_down = type("Event", (), {"delta": -120})()
    res = dialog_in._on_mousewheel(event_scroll_down)
    assert res == "break"

    event_scroll_up = type("Event", (), {"delta": 120})()
    res_up = dialog_in._on_mousewheel(event_scroll_up)
    assert res_up == "break"

    dialog_in.destroy()

    # Test OUT mode
    dialog_out = BulkTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        category="RAW_MATERIAL",
        items=[rm1],
        initial_type="OUT",
    )
    assert "Barang Keluar (-)" in dialog_out.title()
    assert "Simpan Keluar" in dialog_out.save_btn["text"]
    assert dialog_out.dist_entry is None
    dialog_out.destroy()




def test_bulk_group_uuid_and_atomic_soft_delete(tmp_path):
    from src.db.connection import init_db
    from src.db.item_repo import create_item
    from src.services.trans_service import TransactionService

    conn = init_db(db_path=tmp_path / "bulk_group.db")
    try:
        i1 = create_item(conn, "RAW_MATERIAL", "RM-1", "Gula", "kg", latest_price=10000)
        i2 = create_item(conn, "RAW_MATERIAL", "RM-2", "Garam", "kg", latest_price=5000)
        svc = TransactionService(conn)

        created_ids = svc.record_bulk(
            trans_type="IN",
            date="2026-12-23",
            description="Pembelian Pagi",
            items_data=[
                {"item_id": i1, "qty": 2},
                {"item_id": i2, "qty": 3},
            ],
            created_by_username="budi",
        )
        assert len(created_ids) == 2

        t1 = svc.get_transaction(created_ids[0])
        t2 = svc.get_transaction(created_ids[1])
        assert t1["bulk_group_uuid"] is not None
        assert t1["bulk_group_uuid"] == t2["bulk_group_uuid"]
        assert t1["created_by_username"] == "budi"

        # Single transaction has bulk_group_uuid = None
        single_id = svc.record_in(i1, "2026-12-23", "Satuan", qty=1)
        assert svc.get_transaction(single_id)["bulk_group_uuid"] is None

        groups = svc.list_bulk_groups()
        assert len(groups) == 1
        assert groups[0]["item_count"] == 2
        assert groups[0]["total_value"] == 35000.0
        assert groups[0]["created_by_username"] == "budi"

        # Mark rows as synced, then soft-delete the whole group atomically
        conn.execute("UPDATE transactions SET sync_status = 'synced' WHERE id IN (?, ?)", tuple(created_ids))
        conn.commit()

        deleted_count = svc.soft_delete_bulk_group(t1["bulk_group_uuid"])
        assert deleted_count == 2
        assert len(svc.list_bulk_groups()) == 0
        for tid in created_ids:
            row = conn.execute("SELECT deleted_at, sync_status FROM transactions WHERE id = ?", (tid,)).fetchone()
            assert row["deleted_at"] is not None
            assert row["sync_status"] == "pending"
    finally:
        conn.close()
