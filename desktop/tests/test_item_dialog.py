"""Unit tests for ItemDialog and item deletion workflow."""

import tkinter as tk
import pytest
from src.services.item_service import ItemService
from src.ui.item_dialog import ItemDialog


def test_item_dialog_create_item(tk_root, db_conn):
    item_svc = ItemService(db_conn)
    created_items = []

    def handle_success(item):
        created_items.append(item)

    dialog = ItemDialog(
        parent=tk_root,
        item_service=item_svc,
        item_type="FINISHED_GOODS",
        on_success=handle_success,
    )

    # Simulate entering data
    dialog.code_var.set("PRD-10")
    dialog.name_var.set("Kecap Asin 600ml")
    dialog.unit_var.set("Botol")

    # Trigger save
    dialog._on_save()

    assert len(created_items) == 1
    assert created_items[0]["code"] == "PRD-10"
    assert created_items[0]["name"] == "Kecap Asin 600ml"
    assert created_items[0]["unit"] == "Botol"


def test_item_dialog_validation_empty_name(tk_root, db_conn):
    item_svc = ItemService(db_conn)
    created_items = []

    dialog = ItemDialog(
        parent=tk_root,
        item_service=item_svc,
        item_type="FINISHED_GOODS",
        on_success=lambda it: created_items.append(it),
    )

    dialog.code_var.set("PRD-11")
    dialog.name_var.set("   ")  # Empty name

    dialog._on_save()

    assert len(created_items) == 0
    assert "wajib diisi" in dialog.error_var.get()
    dialog.destroy()


def test_item_dialog_edit_item(tk_root, db_conn):
    item_svc = ItemService(db_conn)
    initial_item = item_svc.create_item("RAW_MATERIAL", "R-10", "Gula Pasir", "Kg")

    updated_items = []
    dialog = ItemDialog(
        parent=tk_root,
        item_service=item_svc,
        item_type="RAW_MATERIAL",
        item_data=initial_item,
        on_success=lambda it: updated_items.append(it),
    )

    assert dialog.is_edit is True
    assert dialog.name_var.get() == "Gula Pasir"

    dialog.name_var.set("Gula Pasir Halus")
    dialog._on_save()

    assert len(updated_items) == 1
    assert updated_items[0]["name"] == "Gula Pasir Halus"
