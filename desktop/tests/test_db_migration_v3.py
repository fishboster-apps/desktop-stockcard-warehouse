"""Unit tests for Phase 3.1: v1/v2 -> v3 SQLite schema migration, auto-backup, and repo defaults."""

import sqlite3
from pathlib import Path

from src.db.connection import _get_table_columns, get_connection, init_db
from src.db.item_repo import create_item, get_item_by_id, update_item
from src.db.trans_repo import (
    create_transaction,
    create_transactions_bulk,
    get_transaction_by_id,
    update_transaction,
)


def test_fresh_db_has_v3_price_columns_with_default_zero(tmp_path: Path) -> None:
    db_file = tmp_path / "fresh_v3.db"
    conn = init_db(db_path=db_file)

    items_cols = _get_table_columns(conn, "items")
    trans_cols = _get_table_columns(conn, "transactions")

    assert "latest_price" in items_cols
    assert "unit_price" in trans_cols
    assert "total_price" in trans_cols

    item_id = create_item(conn, "RAW_MATERIAL", "RM-01", "Tepung", "kg")
    item = get_item_by_id(conn, item_id)
    assert item is not None
    assert item["latest_price"] == 0.0

    trans_id = create_transaction(conn, item_id, "2026-12-05", "Stok Awal", in_qty=10.0)
    trans = get_transaction_by_id(conn, trans_id)
    assert trans is not None
    assert trans["unit_price"] == 0.0
    assert trans["total_price"] == 0.0

    conn.close()


def test_v1_db_migrates_to_v3_without_data_loss(tmp_path: Path) -> None:
    db_file = tmp_path / "legacy_v1.db"
    raw_conn = sqlite3.connect(str(db_file))
    raw_conn.executescript(
        """
        CREATE TABLE items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            code TEXT,
            name TEXT NOT NULL,
            unit TEXT
        );
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            description TEXT NOT NULL,
            distribution TEXT,
            batch_no TEXT,
            in_qty REAL NOT NULL DEFAULT 0,
            out_qty REAL NOT NULL DEFAULT 0
        );
        INSERT INTO items (type, code, name, unit) VALUES ('RAW_MATERIAL', 'GULA-1', 'Gula Pasir', 'kg');
        INSERT INTO transactions (item_id, date, description, in_qty, out_qty)
        VALUES (1, '2026-01-10', 'Saldo Awal', 25.0, 0.0);
        """
    )
    raw_conn.commit()
    raw_conn.close()

    conn = init_db(db_path=db_file)
    assert (tmp_path / "legacy_v1.db.v1.bak").exists()

    items_cols = _get_table_columns(conn, "items")
    trans_cols = _get_table_columns(conn, "transactions")
    assert "uuid" in items_cols
    assert "latest_price" in items_cols
    assert "uuid" in trans_cols
    assert "unit_price" in trans_cols
    assert "total_price" in trans_cols

    item = get_item_by_id(conn, 1)
    assert item is not None
    assert item["name"] == "Gula Pasir"
    assert item["latest_price"] == 0.0

    trans = get_transaction_by_id(conn, 1)
    assert trans is not None
    assert trans["in_qty"] == 25.0
    assert trans["unit_price"] == 0.0
    assert trans["total_price"] == 0.0

    conn.close()


def test_v2_db_migrates_to_v3_with_v2_backup(tmp_path: Path) -> None:
    db_file = tmp_path / "sync_v2.db"
    raw_conn = sqlite3.connect(str(db_file))
    raw_conn.executescript(
        """
        CREATE TABLE items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            code TEXT,
            name TEXT NOT NULL,
            unit TEXT,
            notes TEXT,
            uuid TEXT,
            sync_status TEXT NOT NULL DEFAULT 'pending',
            updated_at TEXT,
            deleted_at TEXT
        );
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            description TEXT NOT NULL,
            distribution TEXT,
            exp TEXT,
            batch_no TEXT,
            notes TEXT,
            in_qty REAL NOT NULL DEFAULT 0,
            out_qty REAL NOT NULL DEFAULT 0,
            uuid TEXT,
            sync_status TEXT NOT NULL DEFAULT 'pending',
            updated_at TEXT,
            deleted_at TEXT
        );
        INSERT INTO items (type, code, name, unit, uuid, sync_status, updated_at)
        VALUES ('FINISHED_GOODS', 'FG-01', 'Produk A', 'Box', 'u-1', 'synced', '2026-12-01T00:00:00Z');
        INSERT INTO transactions (item_id, date, description, in_qty, out_qty, uuid, sync_status, updated_at)
        VALUES (1, '2026-12-01', 'Masuk', 10.0, 0.0, 't-1', 'synced', '2026-12-01T00:00:00Z');
        """
    )
    raw_conn.commit()
    raw_conn.close()

    conn = init_db(db_path=db_file)
    assert (tmp_path / "sync_v2.db.v2.bak").exists()

    item = get_item_by_id(conn, 1)
    assert item is not None
    assert item["latest_price"] == 0.0

    trans = get_transaction_by_id(conn, 1)
    assert trans is not None
    assert trans["unit_price"] == 0.0
    assert trans["total_price"] == 0.0

    conn.close()


def test_repo_crud_with_explicit_prices(tmp_path: Path) -> None:
    db_file = tmp_path / "crud_v3.db"
    conn = init_db(db_path=db_file)

    item_id = create_item(conn, "RAW_MATERIAL", "RM-02", "Garam", "kg", latest_price=12500.0)
    item = get_item_by_id(conn, item_id)
    assert item is not None
    assert item["latest_price"] == 12500.0

    update_item(conn, item_id, "RM-02", "Garam Halus", "kg", latest_price=13000.0)
    updated_item = get_item_by_id(conn, item_id)
    assert updated_item is not None
    assert updated_item["latest_price"] == 13000.0

    t1 = create_transaction(conn, item_id, "2026-12-05", "Beli", in_qty=4.0, unit_price=13000.0)
    row1 = get_transaction_by_id(conn, t1)
    assert row1 is not None
    assert row1["unit_price"] == 13000.0
    assert row1["total_price"] == 52000.0

    bulk_ids = create_transactions_bulk(
        conn,
        [{"item_id": item_id, "date": "2026-12-05", "description": "Pakai", "out_qty": 2.0, "unit_price": 13000.0}],
    )
    row2 = get_transaction_by_id(conn, bulk_ids[0])
    assert row2 is not None
    assert row2["total_price"] == 26000.0

    update_transaction(conn, bulk_ids[0], "2026-12-05", "Pakai Revisi", out_qty=3.0, unit_price=14000.0)
    row2_upd = get_transaction_by_id(conn, bulk_ids[0])
    assert row2_upd is not None
    assert row2_upd["unit_price"] == 14000.0
    assert row2_upd["total_price"] == 42000.0

    conn.close()
