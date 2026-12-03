"""High-performance analytics service for dashboard monitoring.

Designed to execute single-pass SQL aggregations on the SQLite C-engine,
achieving sub-50ms execution times and minimal memory footprint on low-spec laptops.
"""

import calendar
from datetime import datetime, date
import sqlite3
import time
from typing import Any, Dict, List, Optional

from src.db.connection import get_connection

MONTH_NAMES_ID = {
    1: "Januari",
    2: "Februari",
    3: "Maret",
    4: "April",
    5: "Mei",
    6: "Juni",
    7: "Juli",
    8: "Agustus",
    9: "September",
    10: "Oktober",
    11: "November",
    12: "Desember",
}


def _format_date_id(iso_date: Optional[str]) -> str:
    """Format YYYY-MM-DD to DD-MM-YYYY."""
    if not iso_date:
        return "-"
    try:
        dt = datetime.strptime(iso_date.strip(), "%Y-%m-%d")
        return dt.strftime("%d-%m-%Y")
    except Exception:
        return iso_date


class DashboardService:
    """High-performance analytics aggregator for stock health and velocity."""

    def __init__(self, conn: Optional[sqlite3.Connection] = None):
        self._conn = conn

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is not None:
            return self._conn
        return get_connection()

    def get_dashboard_data(
        self,
        item_type: str,
        year: int,
        month: Optional[int] = None,
        dead_stock_days: int = 30,
        reference_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Aggregate all dashboard metrics in optimized SQL queries.

        Args:
            item_type: 'FINISHED_GOODS' or 'RAW_MATERIAL'
            year: Year to filter (e.g. 2026)
            month: Month to filter (1 to 12), or None/0 for full year (annual)
            dead_stock_days: Inactivity threshold in days (default 30)
            reference_date: Optional reference ISO date 'YYYY-MM-DD' for inactivity.
                           Defaults to end of selected month or today.

        Returns:
            Dict containing kpis, fast_moving, top_distribution, attention_items, and query_time_ms.
        """
        start_time = time.perf_counter()

        clean_type = item_type.strip().upper() if item_type else "FINISHED_GOODS"
        if clean_type not in ("FINISHED_GOODS", "RAW_MATERIAL"):
            raise ValueError(f"Tipe item tidak valid: {item_type}")

        is_annual = (month is None or month == 0)

        # Compute period range
        if is_annual:
            period_start = f"{year:04d}-01-01"
            period_end = f"{year:04d}-12-31"
            period_label = f"Tahun {year}"
        else:
            if not (1 <= month <= 12):
                raise ValueError(f"Bulan harus antara 1-12, diterima: {month}")
            last_day = calendar.monthrange(year, month)[1]
            period_start = f"{year:04d}-{month:02d}-01"
            period_end = f"{year:04d}-{month:02d}-{last_day:02d}"
            period_label = f"{MONTH_NAMES_ID.get(month, '')} {year}".strip()

        # Reference date for dead-stock comparison
        if reference_date:
            ref_dt = datetime.strptime(reference_date, "%Y-%m-%d").date()
        else:
            today = date.today()
            if today.year == year and (is_annual or today.month == month):
                ref_dt = today
            elif is_annual:
                ref_dt = date(year, 12, 31)
            else:
                ref_dt = date(year, month, last_day)

        conn = self._get_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # ----------------------------------------------------------------------
        # Query 1: Master Items with Running Balance & Last In/Out Dates
        # Single-pass scan over items and transactions grouped by item_id
        # ----------------------------------------------------------------------
        cursor.execute(
            """
            SELECT 
                i.id,
                COALESCE(i.code, '') AS code,
                i.name,
                COALESCE(i.unit, '') AS unit,
                COALESCE(SUM(t.in_qty - t.out_qty), 0) AS current_balance,
                MAX(CASE WHEN t.out_qty > 0 THEN t.date ELSE NULL END) AS last_out_date,
                MAX(t.date) AS last_trans_date
            FROM items i
            LEFT JOIN transactions t ON i.id = t.item_id
            WHERE i.type = ?
            GROUP BY i.id
            ORDER BY i.name ASC;
            """,
            (clean_type,),
        )
        item_rows = cursor.fetchall()

        total_skus = len(item_rows)
        critical_count = 0
        minus_count = 0
        dead_stock_count = 0

        attention_items: List[Dict[str, Any]] = []
        healthy_items: List[Dict[str, Any]] = []

        for row in item_rows:
            balance = float(row["current_balance"])
            last_out_str = row["last_out_date"]

            days_inactive = None
            if last_out_str:
                try:
                    last_out_dt = datetime.strptime(last_out_str, "%Y-%m-%d").date()
                    days_inactive = (ref_dt - last_out_dt).days
                except Exception:
                    days_inactive = None

            is_dead_stock = False
            if balance > 0:
                # If never had an out transaction or last out > dead_stock_days
                if days_inactive is None or days_inactive >= dead_stock_days:
                    is_dead_stock = True
                    dead_stock_count += 1

            if balance < 0:
                critical_count += 1
                minus_count += 1
                attention_items.append({
                    "item_id": row["id"],
                    "code": row["code"],
                    "name": row["name"],
                    "unit": row["unit"],
                    "balance": balance,
                    "status": "MINUS",
                    "status_label": "🔴 Minus",
                    "last_out_date": _format_date_id(last_out_str),
                    "days_inactive": days_inactive,
                })
            elif balance == 0:
                critical_count += 1
                attention_items.append({
                    "item_id": row["id"],
                    "code": row["code"],
                    "name": row["name"],
                    "unit": row["unit"],
                    "balance": balance,
                    "status": "HABIS",
                    "status_label": "🟡 Habis",
                    "last_out_date": _format_date_id(last_out_str),
                    "days_inactive": days_inactive,
                })
            elif is_dead_stock:
                attention_items.append({
                    "item_id": row["id"],
                    "code": row["code"],
                    "name": row["name"],
                    "unit": row["unit"],
                    "balance": balance,
                    "status": "DEAD_STOCK",
                    "status_label": "⚪ Dead Stock",
                    "last_out_date": _format_date_id(last_out_str),
                    "days_inactive": days_inactive,
                })
            else:
                healthy_items.append({
                    "item_id": row["id"],
                    "code": row["code"],
                    "name": row["name"],
                    "unit": row["unit"],
                    "balance": balance,
                    "status": "AMAN",
                    "status_label": "🟢 Aman",
                    "last_out_date": _format_date_id(last_out_str),
                    "days_inactive": days_inactive,
                })

        # Sort attention items: MINUS first (lowest negative balance first), then HABIS, then DEAD_STOCK
        def attention_sort_key(item: Dict[str, Any]):
            status_order = {"MINUS": 0, "HABIS": 1, "DEAD_STOCK": 2}
            return (status_order.get(item["status"], 99), item["balance"], item["name"])

        attention_items.sort(key=attention_sort_key)
        healthy_items.sort(key=lambda x: (-x["balance"], x["name"]))

        # ----------------------------------------------------------------------
        # Query 2: Total Inflow and Outflow for Selected Period
        # ----------------------------------------------------------------------
        cursor.execute(
            """
            SELECT 
                COALESCE(SUM(t.in_qty), 0) AS period_in,
                COALESCE(SUM(t.out_qty), 0) AS period_out
            FROM transactions t
            JOIN items i ON t.item_id = i.id
            WHERE i.type = ?
              AND t.date >= ? 
              AND t.date <= ?;
            """,
            (clean_type, period_start, period_end),
        )
        flow_row = cursor.fetchone()
        total_in_period = float(flow_row[0]) if flow_row else 0.0
        total_out_period = float(flow_row[1]) if flow_row else 0.0

        # ----------------------------------------------------------------------
        # Query 3: Top 5 Fast-Moving Items in Selected Period
        # ----------------------------------------------------------------------
        cursor.execute(
            """
            SELECT 
                i.id,
                COALESCE(i.code, '') AS code,
                i.name,
                COALESCE(i.unit, '') AS unit,
                SUM(t.out_qty) AS total_out
            FROM transactions t
            JOIN items i ON t.item_id = i.id
            WHERE i.type = ? 
              AND t.date >= ? 
              AND t.date <= ? 
              AND t.out_qty > 0
            GROUP BY i.id
            ORDER BY total_out DESC
            LIMIT 5;
            """,
            (clean_type, period_start, period_end),
        )
        fast_moving_rows = cursor.fetchall()
        fast_moving: List[Dict[str, Any]] = [
            {
                "item_id": r["id"],
                "code": r["code"],
                "name": r["name"],
                "unit": r["unit"],
                "total_out": float(r["total_out"]),
            }
            for r in fast_moving_rows
        ]

        # ----------------------------------------------------------------------
        # Query 4: Top 5 Keterangan (Pelanggan / Keperluan Pemakaian)
        # ----------------------------------------------------------------------
        cursor.execute(
            """
            SELECT 
                TRIM(t.description) AS ket_label,
                SUM(t.out_qty) AS total_qty
            FROM transactions t
            JOIN items i ON t.item_id = i.id
            WHERE i.type = ?
              AND t.date >= ? 
              AND t.date <= ? 
              AND t.out_qty > 0
              AND t.description IS NOT NULL 
              AND TRIM(t.description) NOT IN ('', '-', 'Saldo awal', 'saldo awal')
            GROUP BY TRIM(t.description)
            ORDER BY total_qty DESC
            LIMIT 5;
            """,
            (clean_type, period_start, period_end),
        )
        ket_rows = cursor.fetchall()
        top_keterangan: List[Dict[str, Any]] = [
            {
                "label": r["ket_label"],
                "total_qty": float(r["total_qty"]),
            }
            for r in ket_rows
        ]

        # ----------------------------------------------------------------------
        # Query 5: Top 5 Distribution Channels (HANYA BERLAKU DI PRODUK JADI)
        # ----------------------------------------------------------------------
        top_distribution: List[Dict[str, Any]] = []
        if clean_type == "FINISHED_GOODS":
            cursor.execute(
                """
                SELECT 
                    TRIM(t.distribution) AS dest_label,
                    SUM(t.out_qty) AS total_qty
                FROM transactions t
                JOIN items i ON t.item_id = i.id
                WHERE i.type = 'FINISHED_GOODS'
                  AND t.date >= ? 
                  AND t.date <= ? 
                  AND t.out_qty > 0
                  AND t.distribution IS NOT NULL 
                  AND TRIM(t.distribution) NOT IN ('', '-', 'Retur', 'retur')
                GROUP BY TRIM(t.distribution)
                ORDER BY total_qty DESC
                LIMIT 5;
                """,
                (period_start, period_end),
            )
            dist_rows = cursor.fetchall()
            top_distribution = [
                {
                    "label": r["dest_label"],
                    "total_qty": float(r["total_qty"]),
                }
                for r in dist_rows
            ]

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

        return {
            "item_type": clean_type,
            "year": year,
            "month": month if not is_annual else 0,
            "is_annual": is_annual,
            "period_label": period_label,
            "period_start": period_start,
            "period_end": period_end,
            "kpis": {
                "total_skus": total_skus,
                "critical_items": critical_count,
                "minus_items": minus_count,
                "dead_stock": dead_stock_count,
                "total_out_period": total_out_period,
                "total_in_period": total_in_period,
            },
            "fast_moving": fast_moving,
            "top_keterangan": top_keterangan,
            "top_distribution": top_distribution,
            "attention_items": attention_items,
            "healthy_items": healthy_items,
            "query_time_ms": elapsed_ms,
        }

    def get_export_data(
        self,
        item_type: str,
        year: int,
        month: Optional[int] = None,
        dead_stock_days: int = 30,
        reference_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Aggregate all dashboard metrics plus comprehensive ranking data for Excel export."""
        data = self.get_dashboard_data(
            item_type=item_type,
            year=year,
            month=month,
            dead_stock_days=dead_stock_days,
            reference_date=reference_date,
        )

        clean_type = data["item_type"]
        period_start = data["period_start"]
        period_end = data["period_end"]

        conn = self._get_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # 1. All SKUs ranked by out_qty descending in period
        cursor.execute(
            """
            SELECT 
                i.id,
                COALESCE(i.code, '') AS code,
                i.name,
                COALESCE(i.unit, '') AS unit,
                COALESCE(SUM(CASE WHEN t.date >= ? AND t.date <= ? THEN t.out_qty ELSE 0 END), 0) AS period_out,
                COALESCE(SUM(CASE WHEN t.date >= ? AND t.date <= ? THEN t.in_qty ELSE 0 END), 0) AS period_in,
                COALESCE(SUM(t.in_qty - t.out_qty), 0) AS current_balance
            FROM items i
            LEFT JOIN transactions t ON i.id = t.item_id
            WHERE i.type = ?
            GROUP BY i.id
            ORDER BY period_out DESC, current_balance DESC, i.name ASC;
            """,
            (period_start, period_end, period_start, period_end, clean_type),
        )
        all_skus_rows = cursor.fetchall()
        all_fast_moving = [
            {
                "item_id": r["id"],
                "code": r["code"],
                "name": r["name"],
                "unit": r["unit"],
                "total_out": float(r["period_out"]),
                "total_in": float(r["period_in"]),
                "current_balance": float(r["current_balance"]),
            }
            for r in all_skus_rows
        ]

        # 2. All Keterangan (Pelanggan / Keperluan Pemakaian) without LIMIT
        cursor.execute(
            """
            SELECT 
                TRIM(t.description) AS ket_label,
                SUM(t.out_qty) AS total_qty,
                COUNT(t.id) AS trans_count
            FROM transactions t
            JOIN items i ON t.item_id = i.id
            WHERE i.type = ?
              AND t.date >= ? 
              AND t.date <= ? 
              AND t.out_qty > 0
              AND t.description IS NOT NULL 
              AND TRIM(t.description) NOT IN ('', '-', 'Saldo awal', 'saldo awal')
            GROUP BY TRIM(t.description)
            ORDER BY total_qty DESC, trans_count DESC;
            """,
            (clean_type, period_start, period_end),
        )
        all_keterangan_rows = cursor.fetchall()
        all_keterangan = [
            {
                "label": r["ket_label"],
                "total_qty": float(r["total_qty"]),
                "trans_count": int(r["trans_count"]),
            }
            for r in all_keterangan_rows
        ]

        # 3. All Distribution Channels (FINISHED_GOODS only) without LIMIT
        all_distribution = []
        if clean_type == "FINISHED_GOODS":
            cursor.execute(
                """
                SELECT 
                    TRIM(t.distribution) AS dest_label,
                    SUM(t.out_qty) AS total_qty,
                    COUNT(t.id) AS trans_count
                FROM transactions t
                JOIN items i ON t.item_id = i.id
                WHERE i.type = 'FINISHED_GOODS'
                  AND t.date >= ? 
                  AND t.date <= ? 
                  AND t.out_qty > 0
                  AND t.distribution IS NOT NULL 
                  AND TRIM(t.distribution) NOT IN ('', '-', 'Retur', 'retur')
                GROUP BY TRIM(t.distribution)
                ORDER BY total_qty DESC, trans_count DESC;
                """,
                (period_start, period_end),
            )
            all_dist_rows = cursor.fetchall()
            all_distribution = [
                {
                    "label": r["dest_label"],
                    "total_qty": float(r["total_qty"]),
                    "trans_count": int(r["trans_count"]),
                }
                for r in all_dist_rows
            ]

        data["export"] = {
            "all_fast_moving": all_fast_moving,
            "all_keterangan": all_keterangan,
            "all_distribution": all_distribution,
            "healthy_items": data.get("healthy_items", []),
        }

        return data
