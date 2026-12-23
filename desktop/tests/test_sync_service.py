"""Unit tests for SyncService (batched push/pull, LWW, append-only, progress)."""

import uuid
from unittest.mock import MagicMock

from src.db.connection import init_db
from src.db.item_repo import create_item
from src.db.profile_repo import create_profile, get_profile_by_id
from src.db.trans_repo import create_transaction
from src.services.sync_service import SyncService


def test_sync_service_pushes_pending_and_pulls_updates(tmp_path):
    conn = init_db(db_path=tmp_path / "sync.db")
    try:
        profile_id = create_profile(
            conn,
            profile_name="Main",
            address="https://api.example.com",
            address_key="ak",
            warehouse="WH-01",
            warehouse_key="wk",
            username="u1",
            access_token="tok-1",
            is_active=True,
        )
        item_id = create_item(conn, "FINISHED_GOODS", "FG-01", "Produk Lokal", "pcs")
        trans_id = create_transaction(conn, item_id, "2026-12-03", "Stok awal", in_qty=10)

        item_uuid = conn.execute("SELECT uuid FROM items WHERE id = ?", (item_id,)).fetchone()["uuid"]
        trans_uuid = conn.execute("SELECT uuid FROM transactions WHERE id = ?", (trans_id,)).fetchone()["uuid"]

        remote_item_uuid = str(uuid.uuid4())
        remote_trans_uuid = str(uuid.uuid4())

        mock_client = MagicMock()
        mock_client.push_batch.side_effect = [
            {"synced_item_uuids": [item_uuid], "synced_transaction_uuids": []},
            {"synced_item_uuids": [], "synced_transaction_uuids": [trans_uuid]},
        ]
        mock_client.pull_page.return_value = {
            "items": [
                {
                    "uuid": remote_item_uuid,
                    "type": "RAW_MATERIAL",
                    "code": "RM-99",
                    "name": "Bahan Remote",
                    "unit": "kg",
                    "notes": None,
                    "updated_at": "2026-12-03T12:00:00+00:00",
                }
            ],
            "transactions": [
                {
                    "uuid": remote_trans_uuid,
                    "item_uuid": remote_item_uuid,
                    "date": "2026-12-03",
                    "description": "Masuk dari server",
                    "in_qty": 50,
                    "out_qty": 0,
                    "updated_at": "2026-12-03T12:00:00+00:00",
                }
            ],
            "has_more": False,
            "server_time": "2026-12-03T12:05:00+00:00",
        }

        progress_events = []
        svc = SyncService(conn, mock_client, profile_id, batch_size=50)
        res = svc.sync(progress_callback=lambda pct, msg: progress_events.append((pct, msg)))

        assert res.pushed_items == 1
        assert res.pushed_transactions == 1
        assert res.pulled_items == 1
        assert res.pulled_transactions == 1
        assert res.server_time == "2026-12-03T12:05:00+00:00"

        # Local records marked synced
        assert conn.execute("SELECT sync_status FROM items WHERE id = ?", (item_id,)).fetchone()["sync_status"] == "synced"
        assert conn.execute("SELECT sync_status FROM transactions WHERE id = ?", (trans_id,)).fetchone()["sync_status"] == "synced"

        # Remote records inserted as synced
        remote_item = conn.execute("SELECT name, sync_status FROM items WHERE uuid = ?", (remote_item_uuid,)).fetchone()
        assert remote_item["name"] == "Bahan Remote"
        assert remote_item["sync_status"] == "synced"

        # Profile last_sync_at updated
        assert get_profile_by_id(conn, profile_id)["last_sync_at"] == "2026-12-03T12:05:00+00:00"
        assert progress_events[0][0] == 0
        assert progress_events[-1][0] == 100
    finally:
        conn.close()


def test_sync_service_shifts_since_and_uses_first_server_time(tmp_path):
    from src.db.profile_repo import update_profile_sync_state

    conn = init_db(db_path=tmp_path / "sync_overlap.db")
    try:
        profile_id = create_profile(
            conn,
            profile_name="Overlap",
            address="https://api.example.com",
            address_key="ak",
            warehouse="WH-01",
            warehouse_key="wk",
            username="u1",
            access_token="tok-1",
            is_active=True,
        )
        update_profile_sync_state(conn, profile_id, last_sync_at="2026-12-03T12:00:10+00:00")

        mock_client = MagicMock()
        mock_client.pull_page.side_effect = [
            {
                "items": [],
                "transactions": [],
                "has_more": True,
                "server_time": "2026-12-03T12:05:00+00:00",
            },
            {
                "items": [],
                "transactions": [],
                "has_more": False,
                "server_time": "2026-12-03T12:09:59+00:00",
            },
        ]

        svc = SyncService(conn, mock_client, profile_id, batch_size=50)
        res = svc.sync()

        # since shifted back by 2 seconds
        first_call_since = mock_client.pull_page.call_args_list[0].kwargs["since"]
        assert first_call_since == "2026-12-03T12:00:08+00:00"

        # server_time taken from FIRST pull response, not last
        assert res.server_time == "2026-12-03T12:05:00+00:00"
        assert get_profile_by_id(conn, profile_id)["last_sync_at"] == "2026-12-03T12:05:00+00:00"
    finally:
        conn.close()


def test_sync_service_backfills_missing_usernames_once_without_changing_sync_status(tmp_path):
    from src.db.profile_repo import update_profile_sync_state

    conn = init_db(db_path=tmp_path / "sync_backfill.db")
    try:
        profile_id = create_profile(
            conn,
            profile_name="UpgradeV5",
            address="https://api.example.com",
            address_key="ak",
            warehouse="WH-01",
            warehouse_key="wk",
            username="admin",
            access_token="tok-1",
            is_active=True,
        )
        update_profile_sync_state(conn, profile_id, last_sync_at="2026-12-20T00:00:00+00:00")

        item_id = create_item(conn, "FINISHED_GOODS", "FG-1", "Produk Lama", "pcs")
        trans_id = create_transaction(conn, item_id, "2026-12-10", "Trans Lama", in_qty=5)
        item_uuid = conn.execute("SELECT uuid FROM items WHERE id = ?", (item_id,)).fetchone()["uuid"]
        trans_uuid = conn.execute("SELECT uuid FROM transactions WHERE id = ?", (trans_id,)).fetchone()["uuid"]
        conn.execute("UPDATE items SET sync_status = 'synced' WHERE id = ?", (item_id,))
        conn.execute(
            "UPDATE transactions SET sync_status = 'synced', updated_at = '2026-12-10T00:00:00+00:00', created_by_username = NULL WHERE id = ?",
            (trans_id,),
        )
        conn.commit()

        mock_client = MagicMock()
        mock_client.pull_page.return_value = {
            "items": [],
            "transactions": [
                {
                    "uuid": trans_uuid,
                    "item_uuid": item_uuid,
                    "bulk_group_uuid": "11111111-1111-4111-8111-111111111111",
                    "username": "sari",
                    "date": "2026-12-10",
                    "description": "Trans Lama",
                    "in_qty": 5,
                    "out_qty": 0,
                    "updated_at": "2026-12-10T00:00:00+00:00",
                }
            ],
            "has_more": False,
            "server_time": "2026-12-23T10:00:00+00:00",
        }

        svc = SyncService(conn, mock_client, profile_id)
        svc.sync()

        # First sync after upgrade pulled with since=None for backfill
        assert mock_client.pull_page.call_args.kwargs["since"] is None
        row = conn.execute(
            "SELECT created_by_username, sync_status FROM transactions WHERE id = ?",
            (trans_id,),
        ).fetchone()
        assert row["created_by_username"] == "sari"
        assert row["sync_status"] == "synced"
        assert get_profile_by_id(conn, profile_id)["username_backfilled"] == 1

        # Second sync uses incremental since again
        mock_client.pull_page.reset_mock()
        mock_client.pull_page.return_value = {
            "items": [],
            "transactions": [],
            "has_more": False,
            "server_time": "2026-12-23T10:05:00+00:00",
        }
        svc.sync()
        assert mock_client.pull_page.call_args.kwargs["since"] is not None
    finally:
        conn.close()
