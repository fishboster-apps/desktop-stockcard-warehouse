"""Unit tests for Phase 3.3: price snapshot logic, ReportService expense metrics, and SyncService."""

from pathlib import Path
from unittest.mock import MagicMock

from src.db.connection import init_db
from src.db.profile_repo import create_profile
from src.services.item_service import ItemService
from src.services.report_service import ReportService
from src.services.sync_service import SyncService
from src.services.trans_service import TransactionService


def test_in_updates_latest_price_and_out_uses_snapshot(tmp_path: Path) -> None:
    conn = init_db(db_path=tmp_path / "svc_price.db")
    item_svc = ItemService(conn)
    trans_svc = TransactionService(conn)

    item = item_svc.create_item("RAW_MATERIAL", "RM-01", "Tepung", "kg")
    assert item["latest_price"] == 0.0

    # IN with explicit price updates latest_price
    t_in = trans_svc.record_in(item["id"], "2026-12-01", "Beli", qty=10.0, unit_price=12000.0)
    tr_in = trans_svc.get_transaction(t_in)
    assert tr_in is not None
    assert tr_in["unit_price"] == 12000.0
    assert tr_in["total_price"] == 120000.0
    assert item_svc.get_item(item["id"])["latest_price"] == 12000.0

    # OUT without explicit price auto-fills from latest_price
    t_out1 = trans_svc.record_out(item["id"], "2026-12-02", "Pakai", qty=3.0)
    tr_out1 = trans_svc.get_transaction(t_out1)
    assert tr_out1 is not None
    assert tr_out1["unit_price"] == 12000.0
    assert tr_out1["total_price"] == 36000.0

    # OUT with override price does NOT overwrite latest_price
    t_out2 = trans_svc.record_out(item["id"], "2026-12-03", "Opname", qty=1.0, unit_price=10000.0)
    tr_out2 = trans_svc.get_transaction(t_out2)
    assert tr_out2 is not None
    assert tr_out2["unit_price"] == 10000.0
    assert tr_out2["total_price"] == 10000.0
    assert item_svc.get_item(item["id"])["latest_price"] == 12000.0

    # Edit old transaction does NOT overwrite latest_price
    trans_svc.update_transaction(t_out1, "2026-12-02", "Pakai Revisi", out_qty=4.0, unit_price=11000.0)
    tr_out1_upd = trans_svc.get_transaction(t_out1)
    assert tr_out1_upd is not None
    assert tr_out1_upd["total_price"] == 44000.0
    assert item_svc.get_item(item["id"])["latest_price"] == 12000.0

    conn.close()


def test_report_service_calculates_expense_from_out_only(tmp_path: Path) -> None:
    conn = init_db(db_path=tmp_path / "rpt_price.db")
    item_svc = ItemService(conn)
    trans_svc = TransactionService(conn)
    report_svc = ReportService(conn)

    item = item_svc.create_item("RAW_MATERIAL", "RM-02", "Gula", "kg")
    trans_svc.record_in(item["id"], "2026-12-01", "Beli", qty=20.0, unit_price=15000.0)
    trans_svc.record_out(item["id"], "2026-12-02", "Pakai 1", qty=2.0)  # 30,000
    trans_svc.record_out(item["id"], "2026-12-03", "Pakai 2 (belum ada harga)", qty=1.0, unit_price=0.0)

    card = report_svc.get_monthly_stock_card(item["id"], 12, 2026)
    assert card["total_expense"] == 30000.0
    assert card["zero_price_out_count"] == 1

    conn.close()


def test_sync_service_pushes_and_pulls_prices_with_v2_fallback(tmp_path: Path) -> None:
    conn = init_db(db_path=tmp_path / "sync_price.db")
    profile_id = create_profile(
        conn,
        profile_name="Test",
        address="http://localhost",
        address_key="ak",
        warehouse="WH",
        warehouse_key="wk",
        username="u",
        access_token="tok",
    )
    item_svc = ItemService(conn)
    trans_svc = TransactionService(conn)

    item = item_svc.create_item("FINISHED_GOODS", "FG-01", "Produk", "Box", latest_price=25000.0)
    trans_svc.record_out(item["id"], "2026-12-05", "Kirim", qty=2.0)

    mock_client = MagicMock()
    mock_client.push_batch.return_value = {
        "synced_item_uuids": [],
        "synced_transaction_uuids": [],
    }
    mock_client.pull_page.return_value = {
            "items": [
                {
                    "uuid": "remote-item-1",
                    "type": "RAW_MATERIAL",
                    "code": "RM-99",
                    "name": "Dari Server v2",
                    "unit": "kg",
                    "updated_at": "2026-12-05T10:00:00Z",
                    # no latest_price -> fallback 0
                }
            ],
            "transactions": [],
            "server_time": "2026-12-05T10:00:00Z",
            "has_more": False,
    }

    sync_svc = SyncService(conn, mock_client, profile_id)
    res = sync_svc.sync()

    assert res.pulled_items == 1
    push_call_items = mock_client.push_batch.call_args_list[0].kwargs["items"]
    push_call_trans = mock_client.push_batch.call_args_list[1].kwargs["transactions"]
    assert push_call_items[0]["latest_price"] == 25000.0
    assert push_call_trans[0]["unit_price"] == 25000.0
    assert push_call_trans[0]["total_price"] == 50000.0

    pulled = conn.execute("SELECT latest_price FROM items WHERE uuid = 'remote-item-1'").fetchone()
    assert pulled is not None
    assert pulled["latest_price"] == 0.0

    conn.close()
