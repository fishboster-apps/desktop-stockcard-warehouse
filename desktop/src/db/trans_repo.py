"""Repository for CRUD operations on transactions table."""

import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union


def _normalize_str(val: Optional[str]) -> Optional[str]:
    """Strip whitespace and return None if empty."""
    if val is None:
        return None
    stripped = val.strip()
    return stripped if stripped else None


def create_transaction(
    conn: sqlite3.Connection,
    item_id: int,
    date: str,
    description: str,
    distribution: Optional[str] = None,
    exp: Optional[str] = None,
    batch_no: Optional[str] = None,
    notes: Optional[str] = None,
    in_qty: float = 0.0,
    out_qty: float = 0.0,
    unit_price: float = 0.0,
    total_price: Optional[float] = None,
) -> int:
    """Insert a new transaction and return its generated ID."""
    clean_date = date.strip()
    clean_desc = description.strip()
    clean_dist = _normalize_str(distribution)
    clean_exp = _normalize_str(exp)
    clean_batch = _normalize_str(batch_no)
    clean_notes = _normalize_str(notes)
    float_in = float(in_qty)
    float_out = float(out_qty)
    float_unit_price = float(unit_price or 0.0)
    float_total_price = float(total_price) if total_price is not None else (float_in + float_out) * float_unit_price

    if not clean_date:
        raise ValueError("Transaction date cannot be empty.")
    if not clean_desc:
        raise ValueError("Transaction description cannot be empty.")
    if (float_in > 0 and float_out > 0) or (float_in <= 0 and float_out <= 0):
        raise ValueError("Transaction must have either positive in_qty or positive out_qty, not both.")

    now_utc = datetime.now(timezone.utc).isoformat()
    trans_uuid = str(uuid.uuid4())

    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO transactions (
            item_id, date, description, distribution, exp, batch_no, notes, in_qty, out_qty,
            unit_price, total_price, uuid, sync_status, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
        """,
        (
            item_id, clean_date, clean_desc, clean_dist, clean_exp, clean_batch,
            clean_notes, float_in, float_out, float_unit_price, float_total_price, trans_uuid, now_utc,
        ),
    )
    conn.commit()
    return cursor.lastrowid  # type: ignore[return-value]


def create_transactions_bulk(
    conn: sqlite3.Connection,
    rows: List[Dict[str, Any]],
    bulk_group_uuid: Optional[str] = None,
    created_by_username: Optional[str] = None,
) -> List[int]:
    """Insert multiple transactions atomically in a single transaction block.

    Each dict in rows must contain:
        item_id, date, description, distribution, exp, batch_no, in_qty, out_qty (and optional notes)
    """
    if not rows:
        return []

    cursor = conn.cursor()
    created_ids: List[int] = []
    group_uuid = _normalize_str(bulk_group_uuid)
    clean_username = _normalize_str(created_by_username)

    with conn:
        for r in rows:
            clean_date = r["date"].strip()
            clean_desc = r["description"].strip()
            clean_dist = _normalize_str(r.get("distribution"))
            clean_exp = _normalize_str(r.get("exp"))
            clean_batch = _normalize_str(r.get("batch_no"))
            clean_notes = _normalize_str(r.get("notes"))
            float_in = float(r.get("in_qty", 0.0))
            float_out = float(r.get("out_qty", 0.0))
            float_unit_price = float(r.get("unit_price", 0.0) or 0.0)
            raw_total = r.get("total_price")
            float_total_price = float(raw_total) if raw_total is not None else (float_in + float_out) * float_unit_price
            row_group = _normalize_str(r.get("bulk_group_uuid")) or group_uuid
            row_username = _normalize_str(r.get("created_by_username")) or clean_username

            if not clean_date:
                raise ValueError("Transaction date cannot be empty.")
            if not clean_desc:
                raise ValueError("Transaction description cannot be empty.")
            if (float_in > 0 and float_out > 0) or (float_in <= 0 and float_out <= 0):
                raise ValueError("Transaction must have either positive in_qty or positive out_qty, not both.")

            now_utc = datetime.now(timezone.utc).isoformat()
            trans_uuid = str(uuid.uuid4())

            cursor.execute(
                """
                INSERT INTO transactions (
                    item_id, bulk_group_uuid, created_by_username, date, description, distribution,
                    exp, batch_no, notes, in_qty, out_qty,
                    unit_price, total_price, uuid, sync_status, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    r["item_id"], row_group, row_username, clean_date, clean_desc, clean_dist,
                    clean_exp, clean_batch, clean_notes, float_in, float_out,
                    float_unit_price, float_total_price, trans_uuid, now_utc,
                ),
            )
            created_ids.append(cursor.lastrowid)  # type: ignore[arg-type]

    return created_ids


def update_transaction(
    conn: sqlite3.Connection,
    trans_id: int,
    date: str,
    description: str,
    distribution: Optional[str] = None,
    exp: Optional[str] = None,
    batch_no: Optional[str] = None,
    notes: Optional[str] = None,
    in_qty: float = 0.0,
    out_qty: float = 0.0,
    unit_price: Optional[float] = None,
    total_price: Optional[float] = None,
) -> bool:
    """Update an existing transaction. Returns True if row was updated."""
    clean_date = date.strip()
    clean_desc = description.strip()
    clean_dist = _normalize_str(distribution)
    clean_exp = _normalize_str(exp)
    clean_batch = _normalize_str(batch_no)
    clean_notes = _normalize_str(notes)
    float_in = float(in_qty)
    float_out = float(out_qty)
    float_unit_price = float(unit_price or 0.0)
    float_total_price = float(total_price) if total_price is not None else (float_in + float_out) * float_unit_price

    if not clean_date:
        raise ValueError("Transaction date cannot be empty.")
    if not clean_desc:
        raise ValueError("Transaction description cannot be empty.")
    if (float_in > 0 and float_out > 0) or (float_in <= 0 and float_out <= 0):
        raise ValueError("Transaction must have either positive in_qty or positive out_qty, not both.")

    now_utc = datetime.now(timezone.utc).isoformat()
    cursor = conn.cursor()
    if unit_price is not None:
        float_unit_price = float(unit_price)
        float_total_price = float(total_price) if total_price is not None else (float_in + float_out) * float_unit_price
        cursor.execute(
            """
            UPDATE transactions
            SET date = ?, description = ?, distribution = ?, exp = ?, batch_no = ?, notes = ?,
                in_qty = ?, out_qty = ?, unit_price = ?, total_price = ?, updated_at = ?, sync_status = 'pending'
            WHERE id = ? AND deleted_at IS NULL
            """,
            (
                clean_date, clean_desc, clean_dist, clean_exp, clean_batch, clean_notes,
                float_in, float_out, float_unit_price, float_total_price, now_utc, trans_id,
            ),
        )
        conn.commit()
        return cursor.rowcount > 0
    cursor.execute(
        """
        UPDATE transactions
        SET date = ?, description = ?, distribution = ?, exp = ?, batch_no = ?, notes = ?,
            in_qty = ?, out_qty = ?, updated_at = ?, sync_status = 'pending'
        WHERE id = ? AND deleted_at IS NULL
        """,
        (
            clean_date, clean_desc, clean_dist, clean_exp, clean_batch, clean_notes,
            float_in, float_out, now_utc, trans_id,
        ),
    )
    conn.commit()
    return cursor.rowcount > 0


def delete_transaction(conn: sqlite3.Connection, trans_id: int) -> bool:
    """Delete a transaction by ID (soft-delete if already synced, physical delete if pending)."""
    return delete_transactions(conn, [trans_id]) > 0


def delete_transactions(conn: sqlite3.Connection, trans_ids: List[int]) -> int:
    """Delete multiple transactions by their IDs in a single atomic transaction.

    Synced transactions are soft-deleted (deleted_at set, sync_status='pending');
    pending transactions are physically deleted.
    """
    if not trans_ids:
        return 0
    total_deleted = 0
    now_utc = datetime.now(timezone.utc).isoformat()
    cursor = conn.cursor()
    chunk_size = 500
    with conn:
        for i in range(0, len(trans_ids), chunk_size):
            chunk = trans_ids[i : i + chunk_size]
            placeholders = ",".join("?" for _ in chunk)
            cursor.execute(
                f"UPDATE transactions SET deleted_at = ?, updated_at = ?, sync_status = 'pending' "
                f"WHERE id IN ({placeholders}) AND sync_status = 'synced' AND deleted_at IS NULL",
                (now_utc, now_utc, *chunk),
            )
            total_deleted += cursor.rowcount
            cursor.execute(
                f"DELETE FROM transactions WHERE id IN ({placeholders}) AND sync_status = 'pending' AND deleted_at IS NULL",
                tuple(chunk),
            )
            total_deleted += cursor.rowcount
    return total_deleted


def get_transaction_by_id(
    conn: sqlite3.Connection,
    trans_id: int,
) -> Optional[Dict[str, Any]]:
    """Retrieve single transaction by ID as dictionary, or None if not found."""
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, item_id, bulk_group_uuid, created_by_username, date, description, distribution, exp, batch_no, notes, in_qty, out_qty, unit_price, total_price
        FROM transactions
        WHERE id = ?
        """,
        (trans_id,),
    )
    row = cursor.fetchone()
    return dict(row) if row else None


def get_all_transactions_ordered(
    conn: sqlite3.Connection,
    item_id: int,
) -> List[Dict[str, Any]]:
    """Retrieve all transactions for an item in chronological order.

    Order priority: date ASC, in_qty first (in_qty > 0 before out_qty), then id ASC.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, item_id, bulk_group_uuid, created_by_username, date, description, distribution, exp, batch_no, notes, in_qty, out_qty, unit_price, total_price
        FROM transactions
        WHERE item_id = ?
        ORDER BY date ASC, CASE WHEN in_qty > 0 THEN 0 ELSE 1 END ASC, id ASC
        """,
        (item_id,),
    )
    return [dict(row) for row in cursor.fetchall()]


def get_recent_transactions(
    conn: sqlite3.Connection,
    item_id: int,
    limit: int = 50,
) -> List[Dict[str, Any]]:
    """Retrieve the most recent transactions for an item, ordered chronologically.

    Fetches the latest N rows and presents them in chronological sequence.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, item_id, bulk_group_uuid, created_by_username, date, description, distribution, exp, batch_no, notes, in_qty, out_qty, unit_price, total_price
        FROM (
            SELECT id, item_id, bulk_group_uuid, created_by_username, date, description, distribution, exp, batch_no, notes, in_qty, out_qty, unit_price, total_price
            FROM transactions
            WHERE item_id = ?
            ORDER BY date DESC, CASE WHEN in_qty > 0 THEN 1 ELSE 0 END DESC, id DESC
            LIMIT ?
        )
        ORDER BY date ASC, CASE WHEN in_qty > 0 THEN 0 ELSE 1 END ASC, id ASC
        """,
        (item_id, limit),
    )
    return [dict(row) for row in cursor.fetchall()]


def get_balance_before_date(
    conn: sqlite3.Connection,
    item_id: int,
    before_date: str,
) -> Dict[str, float]:
    """Calculate cumulative in_qty, out_qty, and net balance strictly before before_date (YYYY-MM-DD)."""
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT 
            COALESCE(SUM(in_qty), 0) AS total_in,
            COALESCE(SUM(out_qty), 0) AS total_out
        FROM transactions
        WHERE item_id = ? AND date < ?
        """,
        (item_id, before_date.strip()),
    )
    row = cursor.fetchone()
    total_in = float(row[0]) if row else 0.0
    total_out = float(row[1]) if row else 0.0
    return {
        "total_in": total_in,
        "total_out": total_out,
        "balance": total_in - total_out,
    }


def get_transactions_in_period(
    conn: sqlite3.Connection,
    item_id: int,
    start_date: str,
    end_date: str,
    keyword: Optional[Union[str, List[str]]] = None,
) -> List[Dict[str, Any]]:
    """Retrieve all transactions within inclusive date range [start_date, end_date].
    
    If keyword is provided (string or list/tuple of strings), filters transactions
    where description LIKE any of the keywords (OR logic). Multiple keywords in a string
    can be separated by semicolon (';').
    """
    cursor = conn.cursor()
    keywords: List[str] = []
    if isinstance(keyword, str):
        keywords = [k.strip() for k in keyword.split(";") if k.strip()]
    elif isinstance(keyword, (list, tuple, set)):
        keywords = [str(k).strip() for k in keyword if str(k).strip()]

    if keywords:
        or_clauses = " OR ".join(["description LIKE ?" for _ in keywords])
        params = [item_id, start_date.strip(), end_date.strip()] + [f"%{k}%" for k in keywords]
        cursor.execute(
            f"""
            SELECT id, item_id, date, description, distribution, exp, batch_no, notes, in_qty, out_qty, unit_price, total_price
            FROM transactions
            WHERE item_id = ? AND date >= ? AND date <= ? AND ({or_clauses})
            ORDER BY date ASC, CASE WHEN in_qty > 0 THEN 0 ELSE 1 END ASC, id ASC
            """,
            params,
        )
    else:
        cursor.execute(
            """
            SELECT id, item_id, date, description, distribution, exp, batch_no, notes, in_qty, out_qty, unit_price, total_price
            FROM transactions
            WHERE item_id = ? AND date >= ? AND date <= ?
            ORDER BY date ASC, CASE WHEN in_qty > 0 THEN 0 ELSE 1 END ASC, id ASC
            """,
            (item_id, start_date.strip(), end_date.strip()),
        )
    return [dict(row) for row in cursor.fetchall()]


def list_bulk_groups(
    conn: sqlite3.Connection,
    item_type: Optional[str] = None,
    direction: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Return summary rows grouped by bulk_group_uuid for active bulk transactions."""
    where_clauses = ["t.bulk_group_uuid IS NOT NULL", "t.bulk_group_uuid != ''", "t.deleted_at IS NULL"]
    params: List[Any] = []

    if item_type in ("FINISHED_GOODS", "RAW_MATERIAL"):
        where_clauses.append("i.type = ?")
        params.append(item_type)
    if direction == "IN":
        where_clauses.append("t.in_qty > 0")
    elif direction == "OUT":
        where_clauses.append("t.out_qty > 0")
    if date_from:
        where_clauses.append("t.date >= ?")
        params.append(date_from.strip())
    if date_to:
        where_clauses.append("t.date <= ?")
        params.append(date_to.strip())

    where_sql = " AND ".join(where_clauses)
    rows = conn.execute(
        f"""
        SELECT
            t.bulk_group_uuid,
            MAX(t.date) AS date,
            CASE WHEN SUM(t.in_qty) > 0 THEN 'IN' ELSE 'OUT' END AS direction,
            MAX(i.type) AS item_type,
            MAX(t.description) AS description,
            MAX(t.distribution) AS distribution,
            COUNT(*) AS item_count,
            COALESCE(SUM(CASE WHEN i.type = 'RAW_MATERIAL' THEN t.total_price ELSE 0 END), 0) AS total_value,
            MAX(t.created_by_username) AS created_by_username,
            MAX(t.updated_at) AS updated_at
        FROM transactions t
        JOIN items i ON i.id = t.item_id
        WHERE {where_sql}
        GROUP BY t.bulk_group_uuid
        ORDER BY MAX(t.date) DESC, MAX(t.id) DESC
        """,
        tuple(params),
    ).fetchall()
    return [dict(r) for r in rows]


def get_bulk_group_items(
    conn: sqlite3.Connection,
    bulk_group_uuid: str,
) -> List[Dict[str, Any]]:
    """Return all active transaction rows belonging to a bulk_group_uuid with item info."""
    rows = conn.execute(
        """
        SELECT
            t.id, t.item_id, t.bulk_group_uuid, t.created_by_username,
            t.date, t.description, t.distribution, t.exp, t.batch_no, t.notes,
            t.in_qty, t.out_qty, t.unit_price, t.total_price, t.sync_status,
            i.code AS item_code, i.name AS item_name, i.unit AS item_unit, i.type AS item_type
        FROM transactions t
        JOIN items i ON i.id = t.item_id
        WHERE t.bulk_group_uuid = ? AND t.deleted_at IS NULL
        ORDER BY i.name ASC, t.id ASC
        """,
        (bulk_group_uuid,),
    ).fetchall()
    return [dict(r) for r in rows]


def soft_delete_bulk_group(
    conn: sqlite3.Connection,
    bulk_group_uuid: str,
) -> int:
    """Atomically delete/soft-delete all active rows in a bulk_group_uuid."""
    rows = conn.execute(
        "SELECT id FROM transactions WHERE bulk_group_uuid = ? AND deleted_at IS NULL",
        (bulk_group_uuid,),
    ).fetchall()
    ids = [int(r["id"]) for r in rows]
    if not ids:
        return 0
    return delete_transactions(conn, ids)
