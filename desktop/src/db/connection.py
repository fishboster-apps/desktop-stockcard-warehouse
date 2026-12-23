"""SQLite database connection and initialization manager."""

import shutil
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Union

from src.config import get_db_path, get_resource_path

def _get_schema_file() -> Path:
    res = get_resource_path("src/db/schema.sql")
    if res.exists():
        return res
    return Path(__file__).parent / "schema.sql"

SCHEMA_FILE = _get_schema_file()


def get_connection(
    db_path: Optional[Union[str, Path]] = None,
    check_same_thread: bool = False,
) -> sqlite3.Connection:
    """Create and return a configured SQLite connection.

    - Enables foreign key constraints
    - Enables WAL mode for on-disk databases
    - Sets row_factory to sqlite3.Row for dict-like row access
    - Disables check_same_thread by default for safe multi-threaded reporting
    """
    if db_path is None:
        target_path = str(get_db_path())
    else:
        target_path = str(db_path)

    conn = sqlite3.connect(target_path, check_same_thread=check_same_thread)
    conn.row_factory = sqlite3.Row

    # Always enforce foreign keys
    conn.execute("PRAGMA foreign_keys = ON;")

    # Optimization PRAGMAs for fast in-memory temp tables and cache
    conn.execute("PRAGMA temp_store = MEMORY;")
    conn.execute("PRAGMA cache_size = -2000;")  # 2 MB cache cap for low RAM footprint

    # Enable WAL mode and NORMAL synchronous for disk files (skip for in-memory databases)
    if target_path != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")

    return conn


def _migrate_db(conn: sqlite3.Connection) -> None:
    """Run lightweight schema migrations on existing tables."""
    cursor = conn.cursor()
    # 1. Migrate items table: add notes column
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='items';")
    if cursor.fetchone():
        cursor.execute("PRAGMA table_info(items);")
        columns = [row["name"] if isinstance(row, sqlite3.Row) else row[1] for row in cursor.fetchall()]
        if "notes" not in columns:
            cursor.execute("ALTER TABLE items ADD COLUMN notes TEXT;")
            conn.commit()

    # 2. Migrate transactions table: add exp and notes columns
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='transactions';")
    if cursor.fetchone():
        cursor.execute("PRAGMA table_info(transactions);")
        columns = [row["name"] if isinstance(row, sqlite3.Row) else row[1] for row in cursor.fetchall()]
        if "exp" not in columns:
            cursor.execute("ALTER TABLE transactions ADD COLUMN exp TEXT;")
            conn.commit()
        if "notes" not in columns:
            cursor.execute("ALTER TABLE transactions ADD COLUMN notes TEXT;")
            conn.commit()

    # 3. Create performance indexes for dashboard and date range filtering if tables exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='transactions';")
    if cursor.fetchone():
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions (date);")

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='items';")
    if cursor.fetchone():
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_items_type ON items (type);")
    conn.commit()

    # 4. Migrate v2 sync columns (uuid, sync_status, updated_at) and indexes
    _ensure_sync_columns(conn, "items")
    _ensure_sync_columns(conn, "transactions")

    # 5. Migrate v3 price columns (latest_price, unit_price, total_price)
    _ensure_price_columns(conn)

    # 6. Migrate v5 profile columns (auto_sync_on_save)
    _ensure_v5_profile_columns(conn)

    # 7. Migrate v6 columns (bulk_group_uuid, created_by_username, username_backfilled)
    _ensure_v6_columns(conn)


def _get_table_columns(conn: sqlite3.Connection, table_name: str) -> list[str]:
    """Return column names for the given table, or empty list if table does not exist."""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?;",
        (table_name,),
    )
    if not cursor.fetchone():
        return []
    cursor.execute(f"PRAGMA table_info({table_name});")
    return [row["name"] if isinstance(row, sqlite3.Row) else row[1] for row in cursor.fetchall()]


def _backup_db_before_migration(conn: sqlite3.Connection, db_path: Optional[Union[str, Path]]) -> None:
    """Create a one-time .v1.bak copy before adding v2 sync columns on an existing disk DB."""
    if db_path is None:
        target = get_db_path()
    else:
        target = Path(db_path)

    if str(db_path) == ":memory:" or not target.exists():
        return

    items_cols = _get_table_columns(conn, "items")
    trans_cols = _get_table_columns(conn, "transactions")
    needs_v2 = (items_cols and "uuid" not in items_cols) or (trans_cols and "uuid" not in trans_cols)
    if needs_v2:
        backup_path = target.with_suffix(".db.v1.bak")
        if not backup_path.exists():
            shutil.copy2(target, backup_path)
        return

    needs_v3 = (
        (items_cols and "latest_price" not in items_cols)
        or (trans_cols and ("unit_price" not in trans_cols or "total_price" not in trans_cols))
    )
    if needs_v3:
        backup_path = target.with_suffix(".db.v2.bak")
        if not backup_path.exists():
            shutil.copy2(target, backup_path)
        return

    profile_cols = _get_table_columns(conn, "server_profiles")
    needs_v5 = bool(profile_cols) and "auto_sync_on_save" not in profile_cols
    if needs_v5:
        backup_path = target.with_suffix(".db.v4.bak")
        if not backup_path.exists():
            shutil.copy2(target, backup_path)
        return

    needs_v6 = (
        (bool(trans_cols) and ("bulk_group_uuid" not in trans_cols or "created_by_username" not in trans_cols))
        or (bool(profile_cols) and "username_backfilled" not in profile_cols)
    )
    if needs_v6:
        backup_path = target.with_suffix(".db.v4_1.bak")
        if not backup_path.exists():
            shutil.copy2(target, backup_path)


def _ensure_sync_columns(conn: sqlite3.Connection, table_name: str) -> None:
    """Add uuid, sync_status, updated_at columns, backfill missing values, and create indexes."""
    columns = _get_table_columns(conn, table_name)
    if not columns:
        return

    with conn:
        if "uuid" not in columns:
            conn.execute(f"ALTER TABLE {table_name} ADD COLUMN uuid TEXT;")
        if "sync_status" not in columns:
            conn.execute(
                f"ALTER TABLE {table_name} ADD COLUMN sync_status TEXT NOT NULL DEFAULT 'pending';"
            )
        if "updated_at" not in columns:
            conn.execute(f"ALTER TABLE {table_name} ADD COLUMN updated_at TEXT;")
        if "deleted_at" not in columns:
            conn.execute(f"ALTER TABLE {table_name} ADD COLUMN deleted_at TEXT;")

        now_utc = datetime.now(timezone.utc).isoformat()
        rows = conn.execute(
            f"SELECT id, uuid, updated_at FROM {table_name} "
            "WHERE uuid IS NULL OR uuid = '' OR updated_at IS NULL OR updated_at = '';"
        ).fetchall()

        for row in rows:
            row_id = row["id"] if isinstance(row, sqlite3.Row) else row[0]
            row_uuid = row["uuid"] if isinstance(row, sqlite3.Row) else row[1]
            row_updated = row["updated_at"] if isinstance(row, sqlite3.Row) else row[2]

            new_uuid = row_uuid if row_uuid else str(uuid.uuid4())
            new_updated = row_updated if row_updated else now_utc
            conn.execute(
                f"UPDATE {table_name} SET uuid = ?, updated_at = ? WHERE id = ?;",
                (new_uuid, new_updated, row_id),
            )

        conn.execute(
            f"CREATE UNIQUE INDEX IF NOT EXISTS idx_{table_name}_uuid ON {table_name} (uuid);"
        )
        conn.execute(
            f"CREATE INDEX IF NOT EXISTS idx_{table_name}_sync_status ON {table_name} (sync_status);"
        )


def _ensure_price_columns(conn: sqlite3.Connection) -> None:
    """Add v3 price columns (latest_price, unit_price, total_price) with default 0 if missing."""
    items_cols = _get_table_columns(conn, "items")
    trans_cols = _get_table_columns(conn, "transactions")

    with conn:
        if items_cols and "latest_price" not in items_cols:
            conn.execute("ALTER TABLE items ADD COLUMN latest_price REAL NOT NULL DEFAULT 0;")
        if items_cols and "category" not in items_cols:
            conn.execute("ALTER TABLE items ADD COLUMN category TEXT;")
        if trans_cols:
            if "unit_price" not in trans_cols:
                conn.execute("ALTER TABLE transactions ADD COLUMN unit_price REAL NOT NULL DEFAULT 0;")
            if "total_price" not in trans_cols:
                conn.execute("ALTER TABLE transactions ADD COLUMN total_price REAL NOT NULL DEFAULT 0;")


def _ensure_v5_profile_columns(conn: sqlite3.Connection) -> None:
    """Add v5 auto_sync_on_save column (default 0) to server_profiles if missing."""
    profile_cols = _get_table_columns(conn, "server_profiles")
    if not profile_cols or "auto_sync_on_save" in profile_cols:
        return

    with conn:
        conn.execute(
            "ALTER TABLE server_profiles ADD COLUMN auto_sync_on_save INTEGER NOT NULL DEFAULT 0;"
        )


def _ensure_v6_columns(conn: sqlite3.Connection) -> None:
    """Add v6 bulk_group_uuid, created_by_username, index, and username_backfilled if missing."""
    trans_cols = _get_table_columns(conn, "transactions")
    profile_cols = _get_table_columns(conn, "server_profiles")

    with conn:
        if trans_cols:
            if "bulk_group_uuid" not in trans_cols:
                conn.execute("ALTER TABLE transactions ADD COLUMN bulk_group_uuid TEXT;")
            if "created_by_username" not in trans_cols:
                conn.execute("ALTER TABLE transactions ADD COLUMN created_by_username TEXT;")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_transactions_bulk_group ON transactions (bulk_group_uuid);"
            )
        if profile_cols:
            if "username_backfilled" not in profile_cols:
                conn.execute(
                    "ALTER TABLE server_profiles ADD COLUMN username_backfilled INTEGER NOT NULL DEFAULT 0;"
                )
            if "password" not in profile_cols:
                conn.execute("ALTER TABLE server_profiles ADD COLUMN password TEXT;")


def init_db(
    conn: Optional[sqlite3.Connection] = None,
    db_path: Optional[Union[str, Path]] = None,
) -> sqlite3.Connection:
    """Initialize database tables and indexes from schema.sql.

    Can accept an existing connection or create a new one.
    Returns the initialized connection.
    """
    if conn is None:
        conn = get_connection(db_path)

    _backup_db_before_migration(conn, db_path)

    with open(SCHEMA_FILE, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    with conn:
        conn.executescript(schema_sql)

    _migrate_db(conn)

    return conn
