"""Offline-first synchronization engine between local SQLite and Laravel API."""

import sqlite3
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional

from src.db.profile_repo import get_profile_by_id, update_profile_sync_state
from src.services.sync_client import SyncClient

ProgressCallback = Callable[[int, str], None]
SINCE_OVERLAP_SECONDS = 2


def shift_since_back(iso_str: Optional[str], seconds: int = SINCE_OVERLAP_SECONDS) -> Optional[str]:
    """Shift an ISO-8601 timestamp backwards to avoid missing same-second server updates."""
    if not iso_str:
        return None
    try:
        parsed = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return (parsed - timedelta(seconds=seconds)).astimezone(timezone.utc).isoformat()
    except ValueError:
        return iso_str


@dataclass
class SyncResult:
    pushed_items: int = 0
    pushed_transactions: int = 0
    pulled_items: int = 0
    pulled_transactions: int = 0
    server_time: Optional[str] = None


class SyncService:
    """Coordinates batched Push -> Pull synchronization with real progress reporting."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        client: SyncClient,
        profile_id: int,
        batch_size: int = 100,
        db_lock: Optional[threading.Lock] = None,
    ) -> None:
        self.conn = conn
        self.client = client
        self.profile_id = profile_id
        self.batch_size = max(1, min(batch_size, 100))
        self.db_lock = db_lock or threading.Lock()

    def sync(self, progress_callback: Optional[ProgressCallback] = None) -> SyncResult:
        """Execute full Push -> Pull sync and return summary counts."""
        result = SyncResult()
        self._report(progress_callback, 0, "Menyiapkan data sinkronisasi...")

        pending_items = self._get_pending_items()
        pending_trans = self._get_pending_transactions()

        item_batches = self._chunk(pending_items, self.batch_size)
        trans_batches = self._chunk(pending_trans, self.batch_size)
        total_push_batches = len(item_batches) + len(trans_batches)
        done_push = 0

        # 1. Push Items first (so item_uuid exists on server before transactions)
        for batch in item_batches:
            resp = self.client.push_batch(items=batch)
            synced_uuids = resp.get("synced_item_uuids", [])
            self._mark_synced("items", synced_uuids)
            result.pushed_items += len(synced_uuids)
            done_push += 1
            pct = int((done_push / max(1, total_push_batches)) * 50)
            self._report(progress_callback, pct, f"Mengirim barang ({done_push}/{total_push_batches})...")
            time.sleep(0.2)

        # 2. Push Transactions
        for batch in trans_batches:
            resp = self.client.push_batch(transactions=batch)
            synced_uuids = resp.get("synced_transaction_uuids", [])
            self._mark_synced("transactions", synced_uuids)
            result.pushed_transactions += len(synced_uuids)
            done_push += 1
            pct = int((done_push / max(1, total_push_batches)) * 50)
            self._report(progress_callback, pct, f"Mengirim transaksi ({done_push}/{total_push_batches})...")
            time.sleep(0.2)

        if total_push_batches == 0:
            self._report(progress_callback, 50, "Tidak ada data lokal baru. Mengambil pembaruan...")
        else:
            self._report(progress_callback, 50, "Mengambil pembaruan dari server...")

        # 3. Pull from server
        #    - Initial pull (last_sync_at empty) or one-time v6 username backfill: commit per page
        #    - Delta pull (normal sync): buffer all pages before atomic local apply
        profile = get_profile_by_id(self.conn, self.profile_id)
        last_sync_at = profile["last_sync_at"] if profile else None
        username_backfilled = int(profile.get("username_backfilled") or 0) if profile else 1
        needs_username_backfill = bool(profile) and username_backfilled == 0 and self._has_missing_synced_usernames()

        since = None if (not last_sync_at or needs_username_backfill) else shift_since_back(last_sync_at)
        commit_per_page = since is None
        page = 1
        first_server_time: Optional[str] = None
        all_server_items: List[Dict[str, Any]] = []
        all_server_trans: List[Dict[str, Any]] = []

        while True:
            pull_resp = self.client.pull_page(
                since=since,
                items_page=page,
                transactions_page=page,
                per_page=self.batch_size,
            )
            server_items = pull_resp.get("items", [])
            server_trans = pull_resp.get("transactions", [])
            if first_server_time is None and pull_resp.get("server_time"):
                first_server_time = pull_resp["server_time"]

            if commit_per_page:
                with self.db_lock:
                    applied_items, applied_trans = self._apply_pulled_batch(server_items, server_trans)
                    result.pulled_items += applied_items
                    result.pulled_transactions += applied_trans
            else:
                all_server_items.extend(server_items)
                all_server_trans.extend(server_trans)

            has_more = bool(pull_resp.get("has_more", False))
            pct = 90 if has_more else 95
            self._report(progress_callback, pct, f"Mengunduh halaman {page}...")
            if not has_more:
                break
            page += 1

        with self.db_lock:
            if not commit_per_page:
                applied_items, applied_trans = self._apply_pulled_batch(all_server_items, all_server_trans)
                result.pulled_items = applied_items
                result.pulled_transactions = applied_trans

            if first_server_time:
                update_profile_sync_state(self.conn, self.profile_id, last_sync_at=first_server_time)
                result.server_time = first_server_time

            if commit_per_page and profile:
                with self.conn:
                    self.conn.execute(
                        "UPDATE server_profiles SET username_backfilled = 1 WHERE id = ?",
                        (self.profile_id,),
                    )

        self._report(progress_callback, 100, "Sinkronisasi selesai.")
        return result

    def _has_missing_synced_usernames(self) -> bool:
        row = self.conn.execute(
            """
            SELECT 1 FROM transactions
            WHERE sync_status = 'synced'
              AND (created_by_username IS NULL OR created_by_username = '')
            LIMIT 1
            """
        ).fetchone()
        return row is not None

    def _get_pending_items(self) -> List[Dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT uuid, type, code, name, unit, notes, category, latest_price, updated_at, deleted_at
            FROM items
            WHERE sync_status = 'pending'
            ORDER BY id ASC
            """
        ).fetchall()
        return [dict(r) for r in rows]

    def _get_pending_transactions(self) -> List[Dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT t.uuid, i.uuid AS item_uuid, t.bulk_group_uuid, t.date, t.description,
                   t.distribution, t.exp, t.batch_no, t.notes,
                   t.in_qty, t.out_qty, t.unit_price, t.total_price, t.updated_at, t.deleted_at
            FROM transactions t
            JOIN items i ON i.id = t.item_id
            WHERE t.sync_status = 'pending'
            ORDER BY t.id ASC
            """
        ).fetchall()
        return [dict(r) for r in rows]

    def _mark_synced(self, table_name: str, uuids: List[str]) -> None:
        if not uuids:
            return
        placeholders = ",".join("?" for _ in uuids)
        with self.conn:
            self.conn.execute(
                f"UPDATE {table_name} SET sync_status = 'synced' WHERE uuid IN ({placeholders})",
                tuple(uuids),
            )

    def _apply_pulled_batch(
        self,
        items: List[Dict[str, Any]],
        transactions: List[Dict[str, Any]],
    ) -> tuple[int, int]:
        applied_items = 0
        applied_trans = 0

        with self.conn:
            for item in items:
                existing = self.conn.execute(
                    "SELECT id, updated_at FROM items WHERE uuid = ?",
                    (item["uuid"],),
                ).fetchone()

                if not existing:
                    self.conn.execute(
                        """
                        INSERT INTO items (type, code, name, unit, notes, category, latest_price, uuid, sync_status, updated_at, deleted_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'synced', ?, ?)
                        """,
                        (
                            item["type"],
                            item.get("code"),
                            item["name"],
                            item.get("unit"),
                            item.get("notes"),
                            item.get("category"),
                            float(item.get("latest_price") or 0.0),
                            item["uuid"],
                            item["updated_at"],
                            item.get("deleted_at"),
                        ),
                    )
                    applied_items += 1
                elif str(item["updated_at"]) > str(existing["updated_at"] or ""):
                    self.conn.execute(
                        """
                        UPDATE items
                        SET type = ?, code = ?, name = ?, unit = ?, notes = ?, category = ?, latest_price = ?,
                            sync_status = 'synced', updated_at = ?, deleted_at = ?
                        WHERE id = ?
                        """,
                        (
                            item["type"],
                            item.get("code"),
                            item["name"],
                            item.get("unit"),
                            item.get("notes"),
                            item.get("category"),
                            float(item.get("latest_price") or 0.0),
                            item["updated_at"],
                            item.get("deleted_at"),
                            existing["id"],
                        ),
                    )
                    applied_items += 1

            for tr in transactions:
                existing_tr = self.conn.execute(
                    "SELECT id, updated_at, sync_status, bulk_group_uuid, created_by_username FROM transactions WHERE uuid = ?",
                    (tr["uuid"],),
                ).fetchone()
                incoming_username = tr.get("username") or tr.get("created_by_username")
                if existing_tr:
                    if str(tr["updated_at"]) > str(existing_tr["updated_at"] or ""):
                        merged_bulk_uuid = (
                            tr["bulk_group_uuid"]
                            if "bulk_group_uuid" in tr
                            else existing_tr["bulk_group_uuid"]
                        )
                        merged_username = incoming_username or existing_tr["created_by_username"]
                        self.conn.execute(
                            """
                            UPDATE transactions
                            SET bulk_group_uuid = ?, created_by_username = ?,
                                date = ?, description = ?, distribution = ?, exp = ?, batch_no = ?,
                                notes = ?, in_qty = ?, out_qty = ?, unit_price = ?, total_price = ?,
                                sync_status = 'synced', updated_at = ?, deleted_at = ?
                            WHERE id = ?
                            """,
                            (
                                merged_bulk_uuid,
                                merged_username,
                                tr["date"],
                                tr["description"],
                                tr.get("distribution"),
                                tr.get("exp"),
                                tr.get("batch_no"),
                                tr.get("notes"),
                                float(tr.get("in_qty", 0.0)),
                                float(tr.get("out_qty", 0.0)),
                                float(tr.get("unit_price") or 0.0),
                                float(tr.get("total_price") or 0.0),
                                tr["updated_at"],
                                tr.get("deleted_at"),
                                existing_tr["id"],
                            ),
                        )
                        applied_trans += 1
                    elif (
                        existing_tr["sync_status"] == "synced"
                        and not existing_tr["created_by_username"]
                        and incoming_username
                    ):
                        # Read-only backfill for existing synced rows upgraded from older Desktop versions
                        self.conn.execute(
                            "UPDATE transactions SET created_by_username = ? WHERE id = ?",
                            (incoming_username, existing_tr["id"]),
                        )
                    continue

                item_row = self.conn.execute(
                    "SELECT id FROM items WHERE uuid = ?",
                    (tr["item_uuid"],),
                ).fetchone()
                if not item_row:
                    continue

                self.conn.execute(
                    """
                    INSERT INTO transactions (
                        item_id, bulk_group_uuid, created_by_username,
                        date, description, distribution, exp, batch_no,
                        notes, in_qty, out_qty, unit_price, total_price, uuid, sync_status, updated_at, deleted_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'synced', ?, ?)
                    """,
                    (
                        item_row["id"],
                        tr.get("bulk_group_uuid"),
                        incoming_username,
                        tr["date"],
                        tr["description"],
                        tr.get("distribution"),
                        tr.get("exp"),
                        tr.get("batch_no"),
                        tr.get("notes"),
                        float(tr.get("in_qty", 0.0)),
                        float(tr.get("out_qty", 0.0)),
                        float(tr.get("unit_price") or 0.0),
                        float(tr.get("total_price") or 0.0),
                        tr["uuid"],
                        tr["updated_at"],
                        tr.get("deleted_at"),
                    ),
                )
                applied_trans += 1

        return applied_items, applied_trans

    @staticmethod
    def _chunk(data: List[Dict[str, Any]], size: int) -> List[List[Dict[str, Any]]]:
        return [data[i : i + size] for i in range(0, len(data), size)]

    @staticmethod
    def _report(cb: Optional[ProgressCallback], pct: int, msg: str) -> None:
        if cb:
            cb(pct, msg)
