"""Unit tests for Phase 5.3: v4 -> v5 SQLite migration (auto_sync_on_save) and .db.v4.bak backup."""

import sqlite3
from pathlib import Path

from src.db.connection import _get_table_columns, init_db
from src.db.profile_repo import create_profile, get_profile_by_id


def test_fresh_db_has_auto_sync_on_save_default_zero(tmp_path: Path) -> None:
    db_file = tmp_path / "fresh_v5.db"
    conn = init_db(db_path=db_file)
    try:
        cols = _get_table_columns(conn, "server_profiles")
        assert "auto_sync_on_save" in cols

        pid = create_profile(
            conn,
            profile_name="Utama",
            address="https://api.example.com",
            address_key="ak",
            warehouse="WH-01",
            warehouse_key="wk",
            username="admin",
            is_active=True,
        )
        prof = get_profile_by_id(conn, pid)
        assert prof is not None
        assert prof["auto_sync_on_save"] == 0
    finally:
        conn.close()


def test_v4_db_migrates_to_v5_with_backup_and_is_idempotent(tmp_path: Path) -> None:
    db_file = tmp_path / "legacy_v4.db"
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
            last_sync_at TEXT,
            updated_at TEXT NOT NULL
        );
        INSERT INTO server_profiles (
            profile_name, address, address_key, warehouse, warehouse_key,
            username, access_token, is_active, updated_at
        )
        VALUES (
            'Gudang Lama', 'https://api.example.com', 'ak', 'WH-1', 'wk',
            'u1', 'tok-1', 1, '2026-12-01T00:00:00+00:00'
        );
        """
    )
    raw_conn.commit()
    raw_conn.close()

    conn = init_db(db_path=db_file)
    try:
        assert (tmp_path / "legacy_v4.db.v4.bak").exists()
        assert "auto_sync_on_save" in _get_table_columns(conn, "server_profiles")

        prof = get_profile_by_id(conn, 1)
        assert prof is not None
        assert prof["profile_name"] == "Gudang Lama"
        assert prof["auto_sync_on_save"] == 0

        # Calling init_db again must be idempotent
        conn.close()
        conn = init_db(db_path=db_file)
        prof_again = get_profile_by_id(conn, 1)
        assert prof_again is not None
        assert prof_again["auto_sync_on_save"] == 0
    finally:
        conn.close()
