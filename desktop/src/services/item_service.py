"""Service for Item master management and validations."""

import sqlite3
from typing import Any, Dict, List, Optional

from src.db.connection import get_connection
import src.db.item_repo as item_repo


class ItemService:
    """Manages master items business rules and balances."""

    def __init__(self, conn: Optional[sqlite3.Connection] = None):
        self._conn = conn

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is not None:
            return self._conn
        return get_connection()

    def create_item(
        self,
        item_type: str,
        code: Optional[str],
        name: str,
        unit: Optional[str],
        notes: Optional[str] = None,
        latest_price: float = 0.0,
        category: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Validate and create a new master item."""
        clean_name = name.strip() if name else ""
        if not clean_name:
            raise ValueError("Nama item wajib diisi.")

        clean_type = item_type.strip().upper() if item_type else ""
        if clean_type not in ("FINISHED_GOODS", "RAW_MATERIAL"):
            raise ValueError(f"Tipe item tidak valid: {item_type}")

        conn = self._get_conn()
        effective_price = float(latest_price or 0.0) if clean_type == "RAW_MATERIAL" else 0.0
        item_id = item_repo.create_item(
            conn=conn,
            item_type=clean_type,
            code=code,
            name=clean_name,
            unit=unit,
            notes=notes,
            latest_price=effective_price,
            category=category,
        )
        item = item_repo.get_item_by_id(conn, item_id)
        assert item is not None
        item["current_balance"] = 0.0
        return item

    def update_item(
        self,
        item_id: int,
        code: Optional[str],
        name: str,
        unit: Optional[str],
        notes: Optional[str] = None,
        latest_price: Optional[float] = None,
        category: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Validate and update existing item."""
        clean_name = name.strip() if name else ""
        if not clean_name:
            raise ValueError("Nama item wajib diisi.")

        conn = self._get_conn()
        existing = item_repo.get_item_by_id(conn, item_id)
        if not existing:
            raise ValueError(f"Item dengan ID {item_id} tidak ditemukan.")

        effective_price = (
            (0.0 if existing.get("type") != "RAW_MATERIAL" else latest_price)
            if latest_price is not None
            else None
        )
        success = item_repo.update_item(
            conn, item_id, code=code, name=clean_name, unit=unit, notes=notes, latest_price=effective_price, category=category
        )
        if not success:
            raise RuntimeError(f"Gagal memperbarui item ID {item_id}.")

        updated = item_repo.get_item_by_id(conn, item_id)
        assert updated is not None
        return updated

    def delete_item(self, item_id: int) -> bool:
        """Delete item and cascade delete transactions."""
        conn = self._get_conn()
        return item_repo.delete_item(conn, item_id)

    def get_item(self, item_id: int) -> Optional[Dict[str, Any]]:
        """Get item by ID with its current running balance."""
        conn = self._get_conn()
        item = item_repo.get_item_by_id(conn, item_id)
        if not item:
            return None

        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT COALESCE(SUM(in_qty - out_qty), 0)
            FROM transactions
            WHERE item_id = ?
            """,
            (item_id,),
        )
        row = cursor.fetchone()
        item["current_balance"] = float(row[0]) if row else 0.0
        return item

    def get_items(
        self,
        item_type: str,
        search_query: str = "",
    ) -> List[Dict[str, Any]]:
        """Retrieve items with current balance attached."""
        conn = self._get_conn()
        items = item_repo.get_items_by_type(conn, item_type=item_type, search_query=search_query)

        # Attach current balance for each item in one query for efficiency
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT item_id, COALESCE(SUM(in_qty - out_qty), 0) AS balance
            FROM transactions
            GROUP BY item_id
            """
        )
        balance_map = {row["item_id"]: float(row["balance"]) for row in cursor.fetchall()}

        for it in items:
            it["current_balance"] = balance_map.get(it["id"], 0.0)

        return items

    def list_items_by_type(
        self,
        item_type: str,
        search_query: str = "",
    ) -> List[Dict[str, Any]]:
        """Alias for get_items."""
        return self.get_items(item_type, search_query)

    def get_delete_info(self, item_id: int) -> Dict[str, Any]:
        """Retrieve item details and transaction count for confirmation prompt."""
        conn = self._get_conn()
        item = item_repo.get_item_by_id(conn, item_id)
        if not item:
            raise ValueError(f"Item dengan ID {item_id} tidak ditemukan.")

        count = item_repo.count_transactions(conn, item_id)
        return {
            "item": item,
            "transaction_count": count,
        }
