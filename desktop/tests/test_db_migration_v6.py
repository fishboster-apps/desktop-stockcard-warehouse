"""Unit tests for Phase 6.2: v5 -> v6 SQLite migration (bulk_group_uuid, created_by_username, username_backfilled)."""

import sqlite3
from pathlib import Path

from src.db.connection import _get_table_columns, init_db
from src.db.profile_repo import create_profile, get_profile_by_id


def test_fresh_db_has_v6_columns_and_index(tmp_path: Path) -> None:
    db_file = tmp_path / "fresh_v6.db"
    conn = init_db(db_path=db_file)
    try:
        trans_cols = _get_table_columns(conn, "transactions")
        profile_cols = _get_table_columns(conn, "server_profiles")

        assert "bulk_group_uuid" in trans_cols
        assert "created_by_username" in trans_cols
        assert "username_backfilled" in profile_cols

        indexes = [
            row[1]
            for row in conn.execute("PRAGMA index_list(transactions);").fetchall()
        ]
        assert "idx_transactions_bulk_group" in indexes

        pid = create_profile(
            conn,
            profile_name="Main",
            address="https://api.example.com",
            address_key="ak",
            warehouse="WH-1",
            warehouse_key="wk",
            username="u1",
            is_active=True,
        )
        assert get_profile_by_id(conn, pid)["username_backfilled"] == 0
    finally:
        conn.close()


def test_v5_db_migrates_to_v6_with_backup_and_is_idempotent(tmp_path: Path) -> None:
    db_file = tmp_path / "legacy_v5.db"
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
            category TEXT,
            latest_price REAL NOT NULL DEFAULT 0,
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
            unit_price REAL NOT NULL DEFAULT 0,
            total_price REAL NOT NULL DEFAULT 0,
            uuid TEXT,
            sync_status TEXT NOT NULL DEFAULT 'pending',
            updated_at TEXT,
            deleted_at TEXT
        );
        CREATE TABLE server_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_name TEXT UNIQUE NOT NULL,
            address TEXT NOT NULL,
            address_key TEXT NOT NULL,
            warehouse TEXT NOT NULL,
            warehouse_key TEXT NOT NULL,
            username TEXT NOT NULL,
            access_token TEXT,
            is_active INTEGER NOT NULL DEFAULT 0,
            auto_sync_on_save INTEGER NOT NULL DEFAULT 0,
            last_sync_at TEXT,
            updated_at TEXT NOT NULL
        );
        """
    )
    raw_conn.commit()
    raw_conn.close()

    conn = init_db(db_path=db_file)
    try:
        assert (tmp_path / "legacy_v5.db.v4_1.bak").exists()
        assert "bulk_group_uuid" in _get_table_columns(conn, "transactions")
        assert "created_by_username" in _get_table_columns(conn, "transactions")
        assert "username_backfilled" in _get_table_columns(conn, "server_profiles")

        # Idempotent re-run
        conn.close()
        conn = init_db(db_path=db_file)
        assert "bulk_group_uuid" in _get_table_columns(conn, "transactions")
    finally:
        conn.close()
