"""Tests for v2 CRUD sync metadata (uuid, sync_status, updated_at) and append-only rules."""

import uuid

from src.db.connection import init_db
from src.db.item_repo import create_item, update_item
from src.db.trans_repo import (
    create_transaction,
    create_transactions_bulk,
    delete_transaction,
    delete_transactions,
    update_transaction,
)


def test_item_crud_generates_uuid_and_pending_status(tmp_path):
    conn = init_db(db_path=tmp_path / "test.db")
    try:
        item_id = create_item(conn, "FINISHED_GOODS", "FG-01", "Widget A", "pcs")
        row = conn.execute(
            "SELECT uuid, sync_status, updated_at FROM items WHERE id = ?",
            (item_id,),
        ).fetchone()
        assert row["sync_status"] == "pending"
        assert row["updated_at"]
        assert str(uuid.UUID(row["uuid"])) == row["uuid"]

        # Simulate synced state, then update item -> should reset to pending
        conn.execute("UPDATE items SET sync_status = 'synced' WHERE id = ?", (item_id,))
        conn.commit()

        assert update_item(conn, item_id, "FG-01", "Widget A v2", "pcs") is True
        updated = conn.execute(
            "SELECT uuid, sync_status FROM items WHERE id = ?",
            (item_id,),
        ).fetchone()
        assert updated["uuid"] == row["uuid"]
        assert updated["sync_status"] == "pending"
    finally:
        conn.close()


def test_transaction_crud_and_append_only_for_synced(tmp_path):
    conn = init_db(db_path=tmp_path / "test.db")
    try:
        item_id = create_item(conn, "RAW_MATERIAL", "RM-01", "Flour", "kg")
        t1 = create_transaction(conn, item_id, "2026-01-01", "Restock", in_qty=50)
        bulk_ids = create_transactions_bulk(
            conn,
            [
                {"item_id": item_id, "date": "2026-01-02", "description": "Use 1", "out_qty": 10},
                {"item_id": item_id, "date": "2026-01-03", "description": "Use 2", "out_qty": 5},
            ],
        )

        for tid in [t1, *bulk_ids]:
            row = conn.execute(
                "SELECT uuid, sync_status, updated_at FROM transactions WHERE id = ?",
                (tid,),
            ).fetchone()
            assert row["sync_status"] == "pending"
            assert row["updated_at"]
            assert str(uuid.UUID(row["uuid"])) == row["uuid"]

        # Mark t1 as synced -> update and delete are allowed (v2.5+ soft-delete/edit sync) and mark pending
        conn.execute("UPDATE transactions SET sync_status = 'synced' WHERE id = ?", (t1,))
        conn.commit()

        assert update_transaction(conn, t1, "2026-01-01", "Edited", in_qty=99) is True
        edited = conn.execute("SELECT sync_status FROM transactions WHERE id = ?", (t1,)).fetchone()
        assert edited["sync_status"] == "pending"

        # Mark t1 back as synced -> delete_transaction soft-deletes with deleted_at & marks pending
        conn.execute("UPDATE transactions SET sync_status = 'synced' WHERE id = ?", (t1,))
        conn.commit()
        assert delete_transaction(conn, t1) is True
        deleted = conn.execute(
            "SELECT sync_status, deleted_at FROM transactions WHERE id = ?", (t1,)
        ).fetchone()
        assert deleted["sync_status"] == "pending"
        assert deleted["deleted_at"] is not None

        # Deleting a pending row (bulk_ids[0]) removes it cleanly
        assert delete_transactions(conn, [bulk_ids[0]]) == 1
    finally:
        conn.close()
