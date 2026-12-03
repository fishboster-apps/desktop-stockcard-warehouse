"""Unit tests for TransactionDialog and EditTransactionDialog workflows."""

from unittest.mock import patch
import pytest
from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.ui.trans_dialog import (
    TransactionDialog,
    EditTransactionDialog,
    confirm_delete_transaction,
    confirm_delete_transactions,
)


@pytest.fixture
def sample_item(db_conn):
    item_svc = ItemService(db_conn)
    return item_svc.create_item("FINISHED_GOODS", "K-01", "Kecap Manis", "Botol")


def test_transaction_dialog_record_in(tk_root, db_conn, sample_item):
    trans_svc = TransactionService(db_conn)
    success_ids = []

    dialog = TransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        item=sample_item,
        trans_type="IN",
        on_success=lambda tid: success_ids.append(tid),
    )

    dialog.date_widget.set("18-11-2026")
    dialog.desc_var.set("Saldo awal")
    dialog.qty_var.set("100")

    dialog._on_save()

    assert len(success_ids) == 1
    rows = trans_svc.get_all_with_running_balance(sample_item["id"])
    assert len(rows) == 1
    assert rows[0]["in_qty"] == 100.0
    assert rows[0]["balance"] == 100.0


def test_transaction_dialog_record_out_negative_warning_cancel(tk_root, db_conn, sample_item):
    trans_svc = TransactionService(db_conn)
    # Current balance is 0. Attempting to output 20 units triggers negative warning.
    success_ids = []

    dialog = TransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        item=sample_item,
        trans_type="OUT",
        on_success=lambda tid: success_ids.append(tid),
    )

    dialog.date_widget.set("18-11-2026")
    dialog.desc_var.set("Kirim Toko")
    dialog.qty_var.set("20")

    # Simulate user clicking "No / Batal" on warning prompt
    with patch("tkinter.messagebox.askyesno", return_value=False):
        dialog._on_save()

    # Should not save
    assert len(success_ids) == 0
    dialog.destroy()


def test_transaction_dialog_record_out_negative_warning_proceed(tk_root, db_conn, sample_item):
    trans_svc = TransactionService(db_conn)
    success_ids = []

    dialog = TransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        item=sample_item,
        trans_type="OUT",
        on_success=lambda tid: success_ids.append(tid),
    )

    dialog.date_widget.set("18-11-2026")
    dialog.desc_var.set("Kirim Toko Darurat")
    dialog.qty_var.set("20")

    # Simulate user clicking "Yes / Tetap Simpan"
    with patch("tkinter.messagebox.askyesno", return_value=True):
        dialog._on_save()

    # Should save even with negative balance
    assert len(success_ids) == 1
    rows = trans_svc.get_all_with_running_balance(sample_item["id"])
    assert len(rows) == 1
    assert rows[0]["out_qty"] == 20.0
    assert rows[0]["balance"] == -20.0


def test_edit_transaction_dialog(tk_root, db_conn, sample_item):
    trans_svc = TransactionService(db_conn)
    t_id = trans_svc.record_in(sample_item["id"], "2026-11-18", "Masuk Batch 1", qty=50)
    trans_data = trans_svc.get_transaction(t_id)

    updated_ids = []
    edit_dialog = EditTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        item=sample_item,
        trans_data=trans_data,
        on_success=lambda tid: updated_ids.append(tid),
    )

    # Modify quantity and description
    edit_dialog.desc_var.set("Masuk Batch 1 Revisi")
    edit_dialog.qty_var.set("65")

    edit_dialog._on_save()

    assert len(updated_ids) == 1
    updated = trans_svc.get_transaction(t_id)
    assert updated["description"] == "Masuk Batch 1 Revisi"
    assert updated["in_qty"] == 65.0


def test_transaction_dialog_raw_material_shows_exp(tk_root, db_conn):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    raw_item = item_svc.create_item("RAW_MATERIAL", "R-01", "Kacang Tanah", "Kg")

    success_ids = []
    dialog = TransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        item=raw_item,
        trans_type="IN",
        on_success=lambda tid: success_ids.append(tid),
    )

    # Verify exp entry is created for raw materials
    assert hasattr(dialog, "exp_entry")
    assert hasattr(dialog, "exp_var")

    dialog.date_widget.set("18-11-2026")
    dialog.desc_var.set("Beli Kacang")
    dialog.exp_var.set("Des 2027")
    dialog.batch_var.set("KC-01")
    dialog.qty_var.set("50")

    dialog._on_save()

    assert len(success_ids) == 1
    saved = trans_svc.get_transaction(success_ids[0])
    assert saved["exp"] == "Des 2027"
    assert saved["distribution"] is None

    # Test edit dialog for raw material
    edit_success = []
    edit_dialog = EditTransactionDialog(
        parent=tk_root,
        trans_service=trans_svc,
        item=raw_item,
        trans_data=saved,
        on_success=lambda tid: edit_success.append(tid),
    )
    assert edit_dialog.exp_var.get() == "Des 2027"
    edit_dialog.exp_var.set("Jan 2028")
    edit_dialog._on_save()

    assert len(edit_success) == 1
    updated = trans_svc.get_transaction(saved["id"])
    assert updated["exp"] == "Jan 2028"


def test_confirm_delete_transaction_single(tk_root, db_conn, sample_item):
    trans_svc = TransactionService(db_conn)
    tid = trans_svc.record_in(sample_item["id"], "2026-11-18", "Masuk Test", qty=10)

    called = []
    with patch("tkinter.messagebox.askyesno", return_value=True):
        res = confirm_delete_transaction(
            parent=tk_root,
            trans_service=trans_svc,
            trans_id=tid,
            on_deleted=lambda: called.append(True),
        )

    assert res is True
    assert len(called) == 1
    assert trans_svc.get_transaction(tid) is None


def test_confirm_delete_transactions_bulk(tk_root, db_conn, sample_item):
    trans_svc = TransactionService(db_conn)
    t1 = trans_svc.record_in(sample_item["id"], "2026-11-18", "Masuk 1", qty=10)
    t2 = trans_svc.record_in(sample_item["id"], "2026-11-18", "Masuk 2", qty=20)
    t3 = trans_svc.record_in(sample_item["id"], "2026-11-18", "Masuk 3", qty=30)

    called = []
    with patch("tkinter.messagebox.askyesno", return_value=True) as mock_ask:
        res = confirm_delete_transactions(
            parent=tk_root,
            trans_service=trans_svc,
            trans_ids=[t1, t2],
            on_deleted=lambda: called.append(True),
        )
        assert mock_ask.called
        # Check that warning icon and plural message were used
        args, kwargs = mock_ask.call_args
        assert "2 transaksi" in kwargs.get("message", "")
        assert kwargs.get("icon") == "warning"

    assert res is True
    assert len(called) == 1
    assert trans_svc.get_transaction(t1) is None
    assert trans_svc.get_transaction(t2) is None
    assert trans_svc.get_transaction(t3) is not None


def test_confirm_delete_transactions_cancelled(tk_root, db_conn, sample_item):
    trans_svc = TransactionService(db_conn)
    t1 = trans_svc.record_in(sample_item["id"], "2026-11-18", "Masuk 1", qty=10)

    called = []
    with patch("tkinter.messagebox.askyesno", return_value=False):
        res = confirm_delete_transactions(
            parent=tk_root,
            trans_service=trans_svc,
            trans_ids=[t1],
            on_deleted=lambda: called.append(True),
        )

    assert res is False
    assert len(called) == 0
    assert trans_svc.get_transaction(t1) is not None
