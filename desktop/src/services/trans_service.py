"""Service for transaction handling, validation, and running balance calculation."""

from datetime import datetime
import sqlite3
import uuid
from typing import Any, Dict, List, Optional

from src.db.connection import get_connection
import src.db.trans_repo as trans_repo
import src.db.item_repo as item_repo


class TransactionService:
    """Handles transactions, negative stock checks, and running balances."""

    def __init__(self, conn: Optional[sqlite3.Connection] = None):
        self._conn = conn

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is not None:
            return self._conn
        return get_connection()

    @staticmethod
    def validate_date(date_str: str) -> str:
        """Validate date string has ISO format YYYY-MM-DD."""
        clean = date_str.strip() if date_str else ""
        if not clean:
            raise ValueError("Tanggal transaksi wajib diisi.")
        try:
            parsed = datetime.strptime(clean, "%Y-%m-%d")
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            raise ValueError(f"Format tanggal harus YYYY-MM-DD, diterima: '{clean}'")

    @staticmethod
    def validate_qty(qty: float) -> float:
        """Validate quantity is a positive number."""
        try:
            val = float(qty)
        except (TypeError, ValueError):
            raise ValueError("Jumlah harus berupa angka.")
        if val <= 0:
            raise ValueError("Jumlah transaksi harus lebih besar dari 0.")
        return val

    @staticmethod
    def _resolve_unit_price(item: Dict[str, Any], unit_price: Optional[float]) -> float:
        """Return explicit unit_price (>= 0) or fallback to latest_price; always 0 for FINISHED_GOODS."""
        if item.get("type") != "RAW_MATERIAL":
            return 0.0
        if unit_price is None:
            return float(item.get("latest_price") or 0.0)
        try:
            val = float(unit_price)
        except (TypeError, ValueError):
            raise ValueError("Harga satuan harus berupa angka.")
        if val < 0:
            raise ValueError("Harga satuan tidak boleh negatif.")
        return val

    def record_in(
        self,
        item_id: int,
        date: str,
        description: str,
        distribution: Optional[str] = None,
        exp: Optional[str] = None,
        batch_no: Optional[str] = None,
        qty: float = 0.0,
        notes: Optional[str] = None,
        unit_price: Optional[float] = None,
    ) -> int:
        """Record an incoming (Masuk) transaction."""
        conn = self._get_conn()
        valid_date = self.validate_date(date)
        valid_qty = self.validate_qty(qty)
        clean_desc = description.strip() if description else ""
        if not clean_desc:
            raise ValueError("Keterangan transaksi wajib diisi.")

        item = item_repo.get_item_by_id(conn, item_id)
        if not item:
            raise ValueError(f"Item dengan ID {item_id} tidak ditemukan.")

        final_dist = distribution if item.get("type") == "FINISHED_GOODS" else None
        final_exp = exp if item.get("type") == "RAW_MATERIAL" else None
        resolved_price = self._resolve_unit_price(item, unit_price)
        total_price = valid_qty * resolved_price

        trans_id = trans_repo.create_transaction(
            conn=conn,
            item_id=item_id,
            date=valid_date,
            description=clean_desc,
            distribution=final_dist,
            exp=final_exp,
            batch_no=batch_no,
            notes=notes,
            in_qty=valid_qty,
            out_qty=0.0,
            unit_price=resolved_price,
            total_price=total_price,
        )
        if unit_price is not None and item.get("type") == "RAW_MATERIAL" and resolved_price != float(item.get("latest_price") or 0.0):
            item_repo.update_item(
                conn=conn,
                item_id=item_id,
                code=item.get("code"),
                name=item["name"],
                unit=item.get("unit"),
                notes=item.get("notes"),
                latest_price=resolved_price,
            )
        return trans_id

    def record_out(
        self,
        item_id: int,
        date: str,
        description: str,
        distribution: Optional[str] = None,
        exp: Optional[str] = None,
        batch_no: Optional[str] = None,
        qty: float = 0.0,
        notes: Optional[str] = None,
        unit_price: Optional[float] = None,
    ) -> int:
        """Record an outgoing (Keluar) transaction."""
        conn = self._get_conn()
        valid_date = self.validate_date(date)
        valid_qty = self.validate_qty(qty)
        clean_desc = description.strip() if description else ""
        if not clean_desc:
            raise ValueError("Keterangan transaksi wajib diisi.")

        item = item_repo.get_item_by_id(conn, item_id)
        if not item:
            raise ValueError(f"Item dengan ID {item_id} tidak ditemukan.")

        final_dist = distribution if item.get("type") == "FINISHED_GOODS" else None
        final_exp = exp if item.get("type") == "RAW_MATERIAL" else None
        resolved_price = self._resolve_unit_price(item, unit_price)
        total_price = valid_qty * resolved_price

        return trans_repo.create_transaction(
            conn=conn,
            item_id=item_id,
            date=valid_date,
            description=clean_desc,
            distribution=final_dist,
            exp=final_exp,
            batch_no=batch_no,
            notes=notes,
            in_qty=0.0,
            out_qty=valid_qty,
            unit_price=resolved_price,
            total_price=total_price,
        )

    def update_transaction(
        self,
        trans_id: int,
        date: str,
        description: str,
        distribution: Optional[str] = None,
        exp: Optional[str] = None,
        batch_no: Optional[str] = None,
        in_qty: float = 0.0,
        out_qty: float = 0.0,
        notes: Optional[str] = None,
        unit_price: Optional[float] = None,
    ) -> bool:
        """Update an existing transaction."""
        conn = self._get_conn()
        valid_date = self.validate_date(date)
        clean_desc = description.strip() if description else ""
        if not clean_desc:
            raise ValueError("Keterangan transaksi wajib diisi.")

        float_in = float(in_qty) if in_qty else 0.0
        float_out = float(out_qty) if out_qty else 0.0

        if (float_in > 0 and float_out > 0) or (float_in <= 0 and float_out <= 0):
            raise ValueError("Transaksi harus memiliki salah satu dari Masuk atau Keluar bernilai > 0.")

        existing = trans_repo.get_transaction_by_id(conn, trans_id)
        if not existing:
            raise ValueError(f"Transaksi dengan ID {trans_id} tidak ditemukan.")

        item = item_repo.get_item_by_id(conn, existing["item_id"])
        item_type = item.get("type") if item else None

        final_dist = distribution if item_type == "FINISHED_GOODS" else None
        final_exp = exp if item_type == "RAW_MATERIAL" else None
        validated_price = (
            self._resolve_unit_price(item or {}, unit_price)
            if unit_price is not None and item_type == "RAW_MATERIAL"
            else (0.0 if item_type != "RAW_MATERIAL" else None)
        )

        return trans_repo.update_transaction(
            conn=conn,
            trans_id=trans_id,
            date=valid_date,
            description=clean_desc,
            distribution=final_dist,
            exp=final_exp,
            batch_no=batch_no,
            notes=notes,
            in_qty=float_in,
            out_qty=float_out,
            unit_price=validated_price,
        )

    def delete_transaction(self, trans_id: int) -> bool:
        """Delete a transaction by ID."""
        conn = self._get_conn()
        return trans_repo.delete_transaction(conn, trans_id)

    def delete_transactions(self, trans_ids: List[int]) -> int:
        """Delete multiple transactions by their IDs in a single transaction.

        Returns the count of deleted records.
        """
        if not trans_ids:
            return 0
        conn = self._get_conn()
        return trans_repo.delete_transactions(conn, trans_ids)

    def get_transaction(self, trans_id: int) -> Optional[Dict[str, Any]]:
        """Get transaction by ID."""
        conn = self._get_conn()
        return trans_repo.get_transaction_by_id(conn, trans_id)

    def check_potential_negative(
        self,
        item_id: int,
        date: str,
        out_qty: float,
        exclude_trans_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Check if an outgoing quantity would cause stock to drop below 0 at the given date.

        Returns:
            dict with:
                is_negative (bool)
                current_balance_at_date (float)
                projected_balance (float)
        """
        conn = self._get_conn()
        valid_date = self.validate_date(date)
        qty = self.validate_qty(out_qty)

        cursor = conn.cursor()
        # Sum transactions up to given date (including incoming transactions on that date)
        if exclude_trans_id:
            cursor.execute(
                """
                SELECT COALESCE(SUM(in_qty - out_qty), 0)
                FROM transactions
                WHERE item_id = ? AND id != ?
                  AND (date < ? OR (date = ? AND in_qty > 0))
                """,
                (item_id, exclude_trans_id, valid_date, valid_date),
            )
        else:
            cursor.execute(
                """
                SELECT COALESCE(SUM(in_qty - out_qty), 0)
                FROM transactions
                WHERE item_id = ?
                  AND (date < ? OR (date = ? AND in_qty > 0))
                """,
                (item_id, valid_date, valid_date),
            )
        row = cursor.fetchone()
        balance_at_date = float(row[0]) if row else 0.0
        projected = balance_at_date - qty

        return {
            "is_negative": projected < 0,
            "current_balance_at_date": balance_at_date,
            "projected_balance": projected,
        }

    def get_all_with_running_balance(self, item_id: int) -> List[Dict[str, Any]]:
        """Fetch all transactions in chronological order with running balance."""
        conn = self._get_conn()
        rows = trans_repo.get_all_transactions_ordered(conn, item_id)
        balance = 0.0
        for r in rows:
            balance += float(r["in_qty"]) - float(r["out_qty"])
            r["balance"] = balance
        return rows

    def get_recent_with_running_balance(
        self,
        item_id: int,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Fetch the most recent N transactions with accurate running balances."""
        all_rows = self.get_all_with_running_balance(item_id)
        if len(all_rows) <= limit:
            return all_rows
        return all_rows[-limit:]

    def check_bulk_potential_negative(
        self,
        date: str,
        items_data: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Check potential negative stock for bulk outgoing transactions.

        Aggregates total requested quantity per item_id and checks against
        current stock at date.

        Returns:
            List of dicts for items with projected negative balance:
                [
                    {
                        "item_id": int,
                        "code": str,
                        "name": str,
                        "current_balance": float,
                        "requested_qty": float,
                        "projected_balance": float,
                    },
                    ...
                ]
        """
        conn = self._get_conn()
        valid_date = self.validate_date(date)

        # Aggregate quantities by item_id
        aggregated: Dict[int, float] = {}
        for row in items_data:
            item_id = row.get("item_id")
            if not item_id:
                continue
            qty = float(row.get("qty", 0.0))
            if qty > 0:
                aggregated[item_id] = aggregated.get(item_id, 0.0) + qty

        negatives: List[Dict[str, Any]] = []
        cursor = conn.cursor()

        for item_id, total_qty in aggregated.items():
            cursor.execute(
                """
                SELECT COALESCE(SUM(in_qty - out_qty), 0)
                FROM transactions
                WHERE item_id = ?
                  AND (date < ? OR (date = ? AND in_qty > 0))
                """,
                (item_id, valid_date, valid_date),
            )
            res = cursor.fetchone()
            balance_at_date = float(res[0]) if res else 0.0
            projected = balance_at_date - total_qty

            if projected < 0:
                item = item_repo.get_item_by_id(conn, item_id)
                negatives.append({
                    "item_id": item_id,
                    "code": item.get("code", "") if item else "",
                    "name": item.get("name", "") if item else f"Item #{item_id}",
                    "current_balance": balance_at_date,
                    "requested_qty": total_qty,
                    "projected_balance": projected,
                })

        return negatives

    def record_bulk(
        self,
        trans_type: str,
        date: str,
        description: str,
        items_data: List[Dict[str, Any]],
        bulk_group_uuid: Optional[str] = None,
        created_by_username: Optional[str] = None,
    ) -> List[int]:
        """Record multiple transactions atomically in a single batch.

        Args:
            trans_type: 'IN' or 'OUT'
            date: Transaction date (YYYY-MM-DD)
            description: Shared transaction note
            items_data: List of dicts with:
                - item_id (int, required)
                - qty (float, > 0)
                - batch_no (str, optional)
                - distribution (str, optional for FINISHED_GOODS)
                - exp (str, optional for RAW_MATERIAL)

        Returns:
            List of generated transaction IDs.
        """
        if trans_type not in ("IN", "OUT"):
            raise ValueError(f"Tipe transaksi harus 'IN' atau 'OUT', diterima: '{trans_type}'")

        conn = self._get_conn()
        valid_date = self.validate_date(date)
        clean_desc = description.strip() if description else ""
        if not clean_desc:
            raise ValueError("Keterangan transaksi wajib diisi.")

        valid_rows: List[Dict[str, Any]] = []
        for idx, row in enumerate(items_data, start=1):
            item_id = row.get("item_id")
            if not item_id:
                continue
            raw_qty = row.get("qty", 0.0)
            valid_qty = self.validate_qty(raw_qty)

            item = item_repo.get_item_by_id(conn, item_id)
            if not item:
                raise ValueError(f"Item pada baris ke-{idx} (ID: {item_id}) tidak ditemukan.")

            item_type = item.get("type")
            final_dist = row.get("distribution") if item_type == "FINISHED_GOODS" else None
            final_exp = row.get("exp") if item_type == "RAW_MATERIAL" else None

            in_qty = valid_qty if trans_type == "IN" else 0.0
            out_qty = valid_qty if trans_type == "OUT" else 0.0
            raw_price = row.get("unit_price")
            resolved_price = self._resolve_unit_price(item, raw_price)
            total_price = valid_qty * resolved_price

            valid_rows.append({
                "item_id": item_id,
                "date": valid_date,
                "description": clean_desc,
                "distribution": final_dist,
                "exp": final_exp,
                "batch_no": row.get("batch_no"),
                "notes": row.get("notes"),
                "in_qty": in_qty,
                "out_qty": out_qty,
                "unit_price": resolved_price,
                "total_price": total_price,
                "_raw_price": raw_price,
                "_item": item,
            })

        if not valid_rows:
            raise ValueError("Tidak ada baris transaksi valid untuk disimpan.")

        group_uuid = bulk_group_uuid or str(uuid.uuid4())
        created_ids = trans_repo.create_transactions_bulk(
            conn,
            valid_rows,
            bulk_group_uuid=group_uuid,
            created_by_username=created_by_username,
        )
        if trans_type == "IN":
            for r in valid_rows:
                if r["_raw_price"] is not None:
                    it = r["_item"]
                    if it.get("type") == "RAW_MATERIAL" and r["unit_price"] != float(it.get("latest_price") or 0.0):
                        item_repo.update_item(
                            conn=conn,
                            item_id=r["item_id"],
                            code=it.get("code"),
                            name=it["name"],
                            unit=it.get("unit"),
                            notes=it.get("notes"),
                            latest_price=r["unit_price"],
                        )
        return created_ids

    def list_bulk_groups(
        self,
        item_type: Optional[str] = None,
        direction: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """List active bulk transaction groups with summary counts and totals."""
        return trans_repo.list_bulk_groups(
            self._get_conn(),
            item_type=item_type,
            direction=direction,
            date_from=date_from,
            date_to=date_to,
        )

    def get_bulk_group_items(self, bulk_group_uuid: str) -> List[Dict[str, Any]]:
        """Get all active rows belonging to a bulk transaction group."""
        return trans_repo.get_bulk_group_items(self._get_conn(), bulk_group_uuid)

    def soft_delete_bulk_group(self, bulk_group_uuid: str) -> int:
        """Atomically delete/soft-delete all active rows in a bulk transaction group."""
        return trans_repo.soft_delete_bulk_group(self._get_conn(), bulk_group_uuid)
