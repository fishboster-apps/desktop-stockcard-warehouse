"""Repository for CRUD operations on items table."""

import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def _normalize_str(val: Optional[str]) -> Optional[str]:
    """Strip whitespace and return None if empty."""
    if val is None:
        return None
    stripped = val.strip()
    return stripped if stripped else None


def create_item(
    conn: sqlite3.Connection,
    item_type: str,
    code: Optional[str],
    name: str,
    unit: Optional[str],
    notes: Optional[str] = None,
    latest_price: float = 0.0,
    category: Optional[str] = None,
) -> int:
    """Insert a new item and return its generated ID."""
    clean_type = item_type.strip().upper()
    clean_code = _normalize_str(code)
    clean_name = name.strip()
    clean_unit = _normalize_str(unit)
    clean_notes = _normalize_str(notes)
    clean_category = _normalize_str(category)
    float_price = float(latest_price or 0.0)

    if not clean_name:
        raise ValueError("Item name cannot be empty.")
    if clean_type not in ("FINISHED_GOODS", "RAW_MATERIAL"):
        raise ValueError(f"Invalid item type: {item_type}")

    now_utc = datetime.now(timezone.utc).isoformat()
    item_uuid = str(uuid.uuid4())

    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO items (type, code, name, unit, notes, category, latest_price, uuid, sync_status, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
        """,
        (clean_type, clean_code, clean_name, clean_unit, clean_notes, clean_category, float_price, item_uuid, now_utc),
    )
    conn.commit()
    return cursor.lastrowid  # type: ignore[return-value]


def update_item(
    conn: sqlite3.Connection,
    item_id: int,
    code: Optional[str],
    name: str,
    unit: Optional[str],
    notes: Optional[str] = None,
    latest_price: Optional[float] = None,
    category: Optional[str] = None,
) -> bool:
    """Update existing item attributes. Returns True if row was updated."""
    clean_code = _normalize_str(code)
    clean_name = name.strip()
    clean_unit = _normalize_str(unit)
    clean_notes = _normalize_str(notes)
    clean_category = _normalize_str(category)
    float_price = float(latest_price or 0.0)

    if not clean_name:
        raise ValueError("Item name cannot be empty.")

    now_utc = datetime.now(timezone.utc).isoformat()
    cursor = conn.cursor()
    if latest_price is not None:
        cursor.execute(
            """
            UPDATE items
            SET code = ?, name = ?, unit = ?, notes = ?, category = ?, latest_price = ?, sync_status = 'pending', updated_at = ?
            WHERE id = ?
            """,
            (clean_code, clean_name, clean_unit, clean_notes, clean_category, float(latest_price), now_utc, item_id),
        )
    else:
        cursor.execute(
            """
            UPDATE items
            SET code = ?, name = ?, unit = ?, notes = ?, category = ?, sync_status = 'pending', updated_at = ?
            WHERE id = ?
            """,
            (clean_code, clean_name, clean_unit, clean_notes, clean_category, now_utc, item_id),
        )
    conn.commit()
    return cursor.rowcount > 0


def delete_item(conn: sqlite3.Connection, item_id: int) -> bool:
    """Delete an item by ID (soft-delete if already synced, physical delete if pending)."""
    cursor = conn.cursor()
    row = cursor.execute(
        "SELECT sync_status FROM items WHERE id = ? AND deleted_at IS NULL",
        (item_id,),
    ).fetchone()
    if not row:
        return False

    if row["sync_status"] == "synced":
        now_utc = datetime.now(timezone.utc).isoformat()
        with conn:
            cursor.execute(
                "UPDATE items SET deleted_at = ?, updated_at = ?, sync_status = 'pending' WHERE id = ?",
                (now_utc, now_utc, item_id),
            )
            cursor.execute(
                "UPDATE transactions SET deleted_at = ?, updated_at = ?, sync_status = 'pending' WHERE item_id = ? AND deleted_at IS NULL",
                (now_utc, now_utc, item_id),
            )
        return True

    cursor.execute("DELETE FROM items WHERE id = ?", (item_id,))
    conn.commit()
    return cursor.rowcount > 0


def get_item_by_id(conn: sqlite3.Connection, item_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve single item by ID as dictionary, or None if not found."""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, type, code, name, unit, notes, category, latest_price FROM items WHERE id = ? AND deleted_at IS NULL",
        (item_id,),
    )
    row = cursor.fetchone()
    return dict(row) if row else None


def get_items_by_type(
    conn: sqlite3.Connection,
    item_type: str,
    search_query: str = "",
) -> List[Dict[str, Any]]:
    """Retrieve all items of given type, optionally filtered by keyword (code or name)."""
    clean_type = item_type.strip().upper()
    cursor = conn.cursor()

    trimmed_query = search_query.strip()
    if trimmed_query:
        pattern = f"%{trimmed_query}%"
        cursor.execute(
            """
            SELECT id, type, code, name, unit, notes, category, latest_price
            FROM items
            WHERE type = ? AND deleted_at IS NULL AND (name LIKE ? OR code LIKE ?)
            ORDER BY name ASC, id ASC
            """,
            (clean_type, pattern, pattern),
        )
    else:
        cursor.execute(
            """
            SELECT id, type, code, name, unit, notes, category, latest_price
            FROM items
            WHERE type = ? AND deleted_at IS NULL
            ORDER BY name ASC, id ASC
            """,
            (clean_type,),
        )

    return [dict(row) for row in cursor.fetchall()]


def count_transactions(conn: sqlite3.Connection, item_id: int) -> int:
    """Count the total number of transactions associated with an item."""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM transactions WHERE item_id = ? AND deleted_at IS NULL",
        (item_id,),
    )
    row = cursor.fetchone()
    return row[0] if row else 0
