"""Tests for v2 SQLite schema migration (uuid, sync_status, updated_at, auto-backup)."""

import sqlite3
import uuid

from src.db.connection import get_connection, init_db


def test_v1_to_v2_migration_backfills_and_creates_backup(tmp_path):
    db_file = tmp_path / "stockcard.db"

    # Create a v1 database without uuid, sync_status, updated_at
    conn = sqlite3.connect(db_file)
    conn.executescript(
        """
        CREATE TABLE items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            code TEXT,
            name TEXT NOT NULL,
            unit TEXT,
            notes TEXT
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
            out_qty REAL NOT NULL DEFAULT 0
        );
        INSERT INTO items (type, code, name, unit) VALUES ('FINISHED_GOODS', 'FG-01', 'Item A', 'pcs');
        INSERT INTO transactions (item_id, date, description, in_qty, out_qty)
        VALUES (1, '2026-01-01', 'Initial stock', 10, 0);
        """
    )
    conn.close()

    # Run v2 init_db migration
    migrated_conn = init_db(db_path=db_file)
    try:
        backup_file = tmp_path / "stockcard.db.v1.bak"
        assert backup_file.exists(), "Expected .db.v1.bak backup before v2 migration"

        item_row = migrated_conn.execute(
            "SELECT uuid, sync_status, updated_at FROM items WHERE id = 1"
        ).fetchone()
        assert item_row["sync_status"] == "pending"
        assert item_row["updated_at"]
        assert str(uuid.UUID(item_row["uuid"])) == item_row["uuid"]

        trans_row = migrated_conn.execute(
            "SELECT uuid, sync_status, updated_at FROM transactions WHERE id = 1"
        ).fetchone()
        assert trans_row["sync_status"] == "pending"
        assert trans_row["updated_at"]
        assert str(uuid.UUID(trans_row["uuid"])) == trans_row["uuid"]

        # Verify idempotency: running init_db again preserves existing uuid
        original_uuid = item_row["uuid"]
        migrated_conn.close()
        migrated_conn = init_db(db_path=db_file)
        item_row_2 = migrated_conn.execute(
            "SELECT uuid FROM items WHERE id = 1"
        ).fetchone()
        assert item_row_2["uuid"] == original_uuid
    finally:
        migrated_conn.close()
