"""Unit tests for Item repository operations."""

import sqlite3
import pytest
from src.db.item_repo import (
    create_item,
    update_item,
    delete_item,
    get_item_by_id,
    get_items_by_type,
    count_transactions,
)
from src.db.trans_repo import create_transaction


def test_create_and_get_item(db_conn):
    item_id = create_item(
        db_conn,
        item_type="FINISHED_GOODS",
        code="PRD-001",
        name="Sirup Jeruk 500ml",
        unit="Botol",
    )
    assert item_id > 0

    item = get_item_by_id(db_conn, item_id)
    assert item is not None
    assert item["type"] == "FINISHED_GOODS"
    assert item["code"] == "PRD-001"
    assert item["name"] == "Sirup Jeruk 500ml"
    assert item["unit"] == "Botol"


def test_create_item_validation(db_conn):
    # Empty name should fail
    with pytest.raises(ValueError, match="Item name cannot be empty"):
        create_item(db_conn, item_type="FINISHED_GOODS", code="X", name="   ", unit="Pcs")

    # Invalid type should fail
    with pytest.raises(ValueError, match="Invalid item type"):
        create_item(db_conn, item_type="INVALID_TYPE", code="X", name="Item A", unit="Pcs")


def test_unique_code_per_type(db_conn):
    create_item(db_conn, "FINISHED_GOODS", "CODE-1", "Product 1", "Pcs")

    # Same code in same type should fail
    with pytest.raises(sqlite3.IntegrityError):
        create_item(db_conn, "FINISHED_GOODS", "CODE-1", "Product 2", "Pcs")

    # Same code in different type is allowed
    raw_id = create_item(db_conn, "RAW_MATERIAL", "CODE-1", "Material 1", "Kg")
    assert raw_id > 0

    # Multiple items with empty/None code are allowed
    id2 = create_item(db_conn, "FINISHED_GOODS", None, "No Code 1", "Pcs")
    id3 = create_item(db_conn, "FINISHED_GOODS", "", "No Code 2", "Pcs")
    assert id2 > 0 and id3 > 0


def test_update_item(db_conn):
    item_id = create_item(db_conn, "RAW_MATERIAL", "RAW-01", "Gula Pasir", "Kg")
    success = update_item(db_conn, item_id, code="RAW-01-A", name="Gula Pasir Kristal", unit="Kg")
    assert success is True

    updated = get_item_by_id(db_conn, item_id)
    assert updated["code"] == "RAW-01-A"
    assert updated["name"] == "Gula Pasir Kristal"


def test_get_items_by_type_and_search(db_conn):
    create_item(db_conn, "FINISHED_GOODS", "A01", "Kripik Singkong", "Bungkus")
    create_item(db_conn, "FINISHED_GOODS", "A02", "Kripik Pisang", "Bungkus")
    create_item(db_conn, "RAW_MATERIAL", "B01", "Minyak Goreng", "Liter")

    # Get finished goods
    finished = get_items_by_type(db_conn, "FINISHED_GOODS")
    assert len(finished) == 2

    # Search keyword
    searched = get_items_by_type(db_conn, "FINISHED_GOODS", search_query="pisang")
    assert len(searched) == 1
    assert searched[0]["code"] == "A02"

    # Search by code
    searched_code = get_items_by_type(db_conn, "FINISHED_GOODS", search_query="A01")
    assert len(searched_code) == 1
    assert searched_code[0]["name"] == "Kripik Singkong"


def test_delete_item_cascade(db_conn):
    item_id = create_item(db_conn, "FINISHED_GOODS", "P1", "Product 1", "Box")

    # Add 2 transactions
    create_transaction(db_conn, item_id, "2026-11-01", "Saldo awal", None, None, in_qty=50)
    create_transaction(db_conn, item_id, "2026-11-02", "Kirim toko", "Toko ABC", None, out_qty=10)

    assert count_transactions(db_conn, item_id) == 2

    # Delete item
    deleted = delete_item(db_conn, item_id)
    assert deleted is True

    # Item must be gone
    assert get_item_by_id(db_conn, item_id) is None

    # Transactions must be cascaded and gone
    assert count_transactions(db_conn, item_id) == 0


def test_create_and_update_item_with_notes(db_conn):
    """Test that notes field is persisted and updated properly on master items."""
    item_id = create_item(
        db_conn,
        item_type="FINISHED_GOODS",
        code="FG-NOTE-1",
        name="Produk Catatan",
        unit="Pcs",
        notes="Catatan spesifikasi produk",
    )
    it = get_item_by_id(db_conn, item_id)
    assert it["notes"] == "Catatan spesifikasi produk"

    # Update notes
    update_item(
        db_conn,
        item_id,
        code="FG-NOTE-1",
        name="Produk Catatan Revisi",
        unit="Pcs",
        notes="Catatan spesifikasi direvisi",
    )
    it_updated = get_item_by_id(db_conn, item_id)
    assert it_updated["name"] == "Produk Catatan Revisi"
    assert it_updated["notes"] == "Catatan spesifikasi direvisi"

