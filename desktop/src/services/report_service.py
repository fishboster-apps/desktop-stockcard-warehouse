"""Service for generating stock cards, monthly aggregations, and balances."""

import calendar
from datetime import datetime
import sqlite3
from typing import Any, Dict, List, Optional, Union

from src.db.connection import get_connection
import src.db.item_repo as item_repo
import src.db.trans_repo as trans_repo

MONTH_NAMES_ID = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "Mei",
    6: "Jun",
    7: "Jul",
    8: "Agu",
    9: "Sep",
    10: "Okt",
    11: "Nov",
    12: "Des",
}


def format_date_id(iso_date: str) -> str:
    """Convert ISO date 'YYYY-MM-DD' to Indonesian format 'dd-mm-yyyy'."""
    if not iso_date:
        return ""
    try:
        dt = datetime.strptime(iso_date.strip(), "%Y-%m-%d")
        return dt.strftime("%d-%m-%Y")
    except ValueError:
        return iso_date


def normalize_keyword(keyword: Optional[Union[str, List[str]]]) -> Optional[str]:
    """Normalize keyword string or list. Returns clean '; '-joined string or None."""
    if not keyword:
        return None
    if isinstance(keyword, str):
        parts = [k.strip() for k in keyword.split(";") if k.strip()]
    else:
        parts = [str(k).strip() for k in keyword if str(k).strip()]
    if not parts:
        return None
    return "; ".join(parts)


class ReportService:
    """Prepares structured monthly stock cards and balance summaries."""

    def __init__(self, conn: Optional[sqlite3.Connection] = None):
        self._conn = conn

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is not None:
            return self._conn
        return get_connection()

    def get_monthly_stock_card(
        self,
        item_id: int,
        month: int,
        year: int,
        keyword: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate monthly stock card data for a single item.

        Returns:
            dict containing:
                item (dict)
                month (int)
                year (int)
                period_label (str, e.g. 'Nov 2026')
                initial_balance (float)
                transactions (list of dict with running balances and row numbers)
                total_in (float)
                total_out (float)
                ending_balance (float)
                keyword (str or None)
                hide_balance_column (bool)
        """
        if not (1 <= month <= 12):
            raise ValueError(f"Bulan harus antara 1 sampai 12, diterima: {month}")
        if year < 2000 or year > 2100:
            raise ValueError(f"Tahun tidak valid: {year}")

        conn = self._get_conn()
        item = item_repo.get_item_by_id(conn, item_id)
        if not item:
            raise ValueError(f"Item dengan ID {item_id} tidak ditemukan.")

        # Determine date range for target month
        start_date = f"{year:04d}-{month:02d}-01"
        last_day = calendar.monthrange(year, month)[1]
        end_date = f"{year:04d}-{month:02d}-{last_day:02d}"

        # Calculate initial balance from all transactions before start_date
        balance_info = trans_repo.get_balance_before_date(conn, item_id, start_date)
        initial_balance = balance_info["balance"]

        clean_kw = normalize_keyword(keyword)
        hide_bal = bool(clean_kw)

        # Fetch all transactions during the target month (optionally filtered by keyword)
        raw_rows = trans_repo.get_transactions_in_period(conn, item_id, start_date, end_date, keyword=clean_kw)

        running_balance = initial_balance
        total_in = 0.0
        total_out = 0.0
        formatted_transactions = []

        for idx, row in enumerate(raw_rows, start=1):
            in_q = float(row["in_qty"])
            out_q = float(row["out_qty"])
            running_balance += in_q - out_q
            total_in += in_q
            total_out += out_q

            formatted_transactions.append({
                "no": idx,
                "id": row["id"],
                "item_id": row["item_id"],
                "date": row["date"],
                "date_display": format_date_id(row["date"]),
                "description": row["description"],
                "distribution": row["distribution"] or "",
                "exp": row.get("exp") or "",
                "batch_no": row["batch_no"] or "",
                "notes": row.get("notes") or "",
                "in_qty": in_q,
                "out_qty": out_q,
                "balance": running_balance,
            })

        period_label = f"{MONTH_NAMES_ID.get(month, str(month))} {year}"

        return {
            "item": item,
            "period_type": "MONTHLY",
            "month": month,
            "year": year,
            "period_label": period_label,
            "initial_balance": initial_balance,
            "transactions": formatted_transactions,
            "total_in": total_in,
            "total_out": total_out,
            "ending_balance": running_balance,
            "keyword": clean_kw,
            "hide_balance_column": hide_bal,
        }

    def get_annual_stock_card(
        self,
        item_id: int,
        year: int,
        keyword: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate annual stock card data for a single item (Jan 1 to Dec 31)."""
        if year < 2000 or year > 2100:
            raise ValueError(f"Tahun tidak valid: {year}")

        conn = self._get_conn()
        item = item_repo.get_item_by_id(conn, item_id)
        if not item:
            raise ValueError(f"Item dengan ID {item_id} tidak ditemukan.")

        start_date = f"{year:04d}-01-01"
        end_date = f"{year:04d}-12-31"

        balance_info = trans_repo.get_balance_before_date(conn, item_id, start_date)
        initial_balance = balance_info["balance"]

        clean_kw = normalize_keyword(keyword)
        hide_bal = bool(clean_kw)

        raw_rows = trans_repo.get_transactions_in_period(conn, item_id, start_date, end_date, keyword=clean_kw)

        running_balance = initial_balance
        total_in = 0.0
        total_out = 0.0
        formatted_transactions = []

        for idx, row in enumerate(raw_rows, start=1):
            in_q = float(row["in_qty"])
            out_q = float(row["out_qty"])
            running_balance += in_q - out_q
            total_in += in_q
            total_out += out_q

            formatted_transactions.append({
                "no": idx,
                "id": row["id"],
                "item_id": row["item_id"],
                "date": row["date"],
                "date_display": format_date_id(row["date"]),
                "description": row["description"],
                "distribution": row["distribution"] or "",
                "exp": row.get("exp") or "",
                "batch_no": row["batch_no"] or "",
                "notes": row.get("notes") or "",
                "in_qty": in_q,
                "out_qty": out_q,
                "balance": running_balance,
            })

        period_label = f"Tahun {year}"

        return {
            "item": item,
            "period_type": "ANNUAL",
            "month": None,
            "year": year,
            "period_label": period_label,
            "initial_balance": initial_balance,
            "transactions": formatted_transactions,
            "total_in": total_in,
            "total_out": total_out,
            "ending_balance": running_balance,
            "keyword": clean_kw,
            "hide_balance_column": hide_bal,
        }

    def get_custom_period_stock_card(
        self,
        item_id: int,
        start_date: str,
        end_date: str,
        keyword: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate custom period stock card data for a single item (between start_date and end_date)."""
        clean_start = start_date.strip()
        clean_end = end_date.strip()
        try:
            dt_start = datetime.strptime(clean_start, "%Y-%m-%d")
            dt_end = datetime.strptime(clean_end, "%Y-%m-%d")
        except ValueError as e:
            raise ValueError(f"Format tanggal harus YYYY-MM-DD: {e}")
        if dt_start > dt_end:
            raise ValueError(f"Tanggal mulai ({clean_start}) tidak boleh lebih besar dari tanggal akhir ({clean_end}).")

        conn = self._get_conn()
        item = item_repo.get_item_by_id(conn, item_id)
        if not item:
            raise ValueError(f"Item dengan ID {item_id} tidak ditemukan.")

        balance_info = trans_repo.get_balance_before_date(conn, item_id, clean_start)
        initial_balance = balance_info["balance"]

        clean_kw = normalize_keyword(keyword)
        hide_bal = bool(clean_kw)

        raw_rows = trans_repo.get_transactions_in_period(conn, item_id, clean_start, clean_end, keyword=clean_kw)

        running_balance = initial_balance
        total_in = 0.0
        total_out = 0.0
        formatted_transactions = []

        for idx, row in enumerate(raw_rows, start=1):
            in_q = float(row["in_qty"])
            out_q = float(row["out_qty"])
            running_balance += in_q - out_q
            total_in += in_q
            total_out += out_q

            formatted_transactions.append({
                "no": idx,
                "id": row["id"],
                "item_id": row["item_id"],
                "date": row["date"],
                "date_display": format_date_id(row["date"]),
                "description": row["description"],
                "distribution": row["distribution"] or "",
                "exp": row.get("exp") or "",
                "batch_no": row["batch_no"] or "",
                "notes": row.get("notes") or "",
                "in_qty": in_q,
                "out_qty": out_q,
                "balance": running_balance,
            })

        period_label = f"{format_date_id(clean_start)} s/d {format_date_id(clean_end)}"

        return {
            "item": item,
            "period_type": "CUSTOM",
            "start_date": clean_start,
            "end_date": clean_end,
            "month": None,
            "year": dt_start.year,
            "period_label": period_label,
            "initial_balance": initial_balance,
            "transactions": formatted_transactions,
            "total_in": total_in,
            "total_out": total_out,
            "ending_balance": running_balance,
            "keyword": clean_kw,
            "hide_balance_column": hide_bal,
        }

    def get_multiple_monthly_stock_cards(
        self,
        month: int,
        year: int,
        item_type: Optional[str] = None,
        skip_empty: bool = False,
        keyword: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Generate monthly stock cards for all items, or filtered by item type.

        If skip_empty is True, items without activity are omitted.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        if item_type:
            clean_type = item_type.strip().upper()
            cursor.execute(
                "SELECT id FROM items WHERE type = ? ORDER BY name ASC, id ASC",
                (clean_type,),
            )
        else:
            cursor.execute("SELECT id FROM items ORDER BY type ASC, name ASC, id ASC")

        item_ids = [row[0] for row in cursor.fetchall()]
        cards = []

        clean_kw = normalize_keyword(keyword)
        hide_bal = bool(clean_kw)

        for item_id in item_ids:
            card = self.get_monthly_stock_card(item_id, month, year, keyword=clean_kw)
            if skip_empty:
                if hide_bal and len(card["transactions"]) == 0:
                    continue
                elif not hide_bal and card["initial_balance"] == 0 and len(card["transactions"]) == 0:
                    continue
            cards.append(card)

        return cards

    def get_multiple_annual_stock_cards(
        self,
        year: int,
        item_type: Optional[str] = None,
        skip_empty: bool = False,
        keyword: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Generate annual stock cards for all items, or filtered by item type.

        If skip_empty is True, items without activity are omitted.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        if item_type:
            clean_type = item_type.strip().upper()
            cursor.execute(
                "SELECT id FROM items WHERE type = ? ORDER BY name ASC, id ASC",
                (clean_type,),
            )
        else:
            cursor.execute("SELECT id FROM items ORDER BY type ASC, name ASC, id ASC")

        item_ids = [row[0] for row in cursor.fetchall()]
        cards = []

        clean_kw = normalize_keyword(keyword)
        hide_bal = bool(clean_kw)

        for item_id in item_ids:
            card = self.get_annual_stock_card(item_id, year, keyword=clean_kw)
            if skip_empty:
                if hide_bal and len(card["transactions"]) == 0:
                    continue
                elif not hide_bal and card["initial_balance"] == 0 and len(card["transactions"]) == 0:
                    continue
            cards.append(card)

        return cards

    def get_multiple_custom_stock_cards(
        self,
        start_date: str,
        end_date: str,
        item_type: Optional[str] = None,
        skip_empty: bool = False,
        keyword: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Generate custom period stock cards for all items, or filtered by item type.

        If skip_empty is True, items without activity are omitted.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        if item_type:
            clean_type = item_type.strip().upper()
            cursor.execute(
                "SELECT id FROM items WHERE type = ? ORDER BY name ASC, id ASC",
                (clean_type,),
            )
        else:
            cursor.execute("SELECT id FROM items ORDER BY type ASC, name ASC, id ASC")

        item_ids = [row[0] for row in cursor.fetchall()]
        cards = []

        clean_kw = normalize_keyword(keyword)
        hide_bal = bool(clean_kw)

        for item_id in item_ids:
            card = self.get_custom_period_stock_card(item_id, start_date, end_date, keyword=clean_kw)
            if skip_empty:
                if hide_bal and len(card["transactions"]) == 0:
                    continue
                elif not hide_bal and card["initial_balance"] == 0 and len(card["transactions"]) == 0:
                    continue
            cards.append(card)

        return cards
