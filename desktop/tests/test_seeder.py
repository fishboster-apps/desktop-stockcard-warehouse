"""Unit tests for Produk Jadi database seeder."""

from pathlib import Path
import sqlite3
import pytest
import openpyxl

from src.db.connection import init_db
from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from scripts.seed_produk_jadi import (
    normalize_batch,
    format_date,
    parse_sheet_data,
    import_sheet_data,
    seed,
)

EXCEL_FILE = Path(__file__).resolve().parent.parent.parent / "docs" / ".hide" / "PRODUK-JADI.xlsx"


@pytest.fixture
def memory_db():
    """Create an in-memory SQLite database initialized with schema."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    init_db(conn)
    yield conn
    conn.close()


def test_normalize_batch():
    assert normalize_batch(None) is None
    assert normalize_batch("") is None
    assert normalize_batch("   ") is None
    assert normalize_batch(1024.0) == "1024"
    assert normalize_batch(1024.5) == "1024.5"
    assert normalize_batch("B-099") == "B-099"


def test_format_date():
    import datetime
    dt = datetime.datetime(2026, 7, 15, 0, 0)
    assert format_date(dt) == "2026-07-15"
    assert format_date("2026-08-01") == "2026-08-01"
    assert format_date("15/07/2026") == "2026-07-15"
    assert format_date(None) is None


def test_parse_sheet_data():
    wb = openpyxl.load_workbook(str(EXCEL_FILE), data_only=True)
    ws = wb["AERO2-100GR"]

    data = parse_sheet_data(ws, default_unit="Bag")

    assert data["item"]["type"] == "FINISHED_GOODS"
    assert data["item"]["code"] == "AERO2-100GR"
    assert data["item"]["name"] == "AERO2 (100 gr)"
    assert data["item"]["unit"] == "Bag"

    # There are 27 transactions in AERO2-100GR
    assert len(data["transactions"]) == 27
    assert len(data["skipped_rows"]) == 0
    assert data["last_excel_sisa"] == -1679.0

    # First row check (saldo awal)
    first_trans = data["transactions"][0]
    assert first_trans["date"] == "2026-07-01"
    assert first_trans["description"] == "Sisa Juni '26"
    assert first_trans["in_qty"] == 781.0
    assert first_trans["out_qty"] == 0.0

    # Last row check
    last_trans = data["transactions"][-1]
    assert last_trans["date"] == "2026-11-16"
    assert last_trans["description"] == "CV. Vanamei Airshintu"
    assert last_trans["distribution"] == "Mataram"
    assert last_trans["in_qty"] == 0.0
    assert last_trans["out_qty"] == 2000.0


def test_import_sheet_data_dry_run(memory_db):
    wb = openpyxl.load_workbook(str(EXCEL_FILE), data_only=True)
    ws = wb["AERO2-100GR"]
    data = parse_sheet_data(ws, default_unit="Bag")

    res = import_sheet_data(memory_db, data, dry_run=True)
    assert res["status"] == "dry_run"
    assert res["transactions_count"] == 27
    assert res["final_balance"] == -1679.0

    # Check nothing was actually inserted
    c = memory_db.cursor()
    c.execute("SELECT COUNT(*) FROM items")
    assert c.fetchone()[0] == 0
    c.execute("SELECT COUNT(*) FROM transactions")
    assert c.fetchone()[0] == 0


def test_import_sheet_data_lifecycle(memory_db):
    wb = openpyxl.load_workbook(str(EXCEL_FILE), data_only=True)
    ws = wb["AERO2-100GR"]
    data = parse_sheet_data(ws, default_unit="Bag")

    # 1. First import
    res1 = import_sheet_data(memory_db, data, replace=False)
    assert res1["status"] == "imported"
    assert res1["action"] == "created"
    assert res1["unit"] == "Bag"
    assert res1["final_balance"] == -1679.0

    item_svc = ItemService(memory_db)
    trans_svc = TransactionService(memory_db)

    item = item_svc.get_item(res1["item_id"])
    assert item is not None
    assert item["code"] == "AERO2-100GR"
    assert item["name"] == "AERO2 (100 gr)"
    assert item["unit"] == "Bag"
    assert item["current_balance"] == -1679.0

    tx_list = trans_svc.get_all_with_running_balance(res1["item_id"])
    assert len(tx_list) == 27
    assert tx_list[-1]["balance"] == -1679.0

    # 2. Duplicate import without replace should raise ValueError
    with pytest.raises(ValueError, match="sudah ada"):
        import_sheet_data(memory_db, data, replace=False)

    # 3. Duplicate import WITH replace=True should succeed and replace
    res2 = import_sheet_data(memory_db, data, replace=True)
    assert res2["action"] == "replaced"
    assert res2["item_id"] == res1["item_id"]

    # Transactions count remains 27 (not duplicated to 54)
    tx_list_after = trans_svc.get_all_with_running_balance(res1["item_id"])
    assert len(tx_list_after) == 27
    assert tx_list_after[-1]["balance"] == -1679.0


    # 4. Duplicate import WITH append=True should not duplicate existing transactions
    res3 = import_sheet_data(memory_db, data, append=True)
    assert "appended" in res3["action"]
    assert res3["transactions_count"] == 0  # 0 new transactions because all 27 already exist

    tx_list_append = trans_svc.get_all_with_running_balance(res1["item_id"])
    assert len(tx_list_append) == 27
    assert tx_list_append[-1]["balance"] == -1679.0


def test_seed_code_matching(tmp_path):
    db_file = tmp_path / "test_kartu_code.db"
    results = seed(
        excel_path=EXCEL_FILE,
        code="A.ENZYM-500GR",
        unit="Bag",
        db_path=db_file,
        replace=False,
    )
    assert len(results) == 1
    assert results[0]["code"] == "A.ENZYM-500GR"
    assert results[0]["transactions_count"] == 179
    assert results[0]["final_balance"] == -3414.0


def test_seed_function_end_to_end(tmp_path):
    db_file = tmp_path / "test_kartu.db"
    results = seed(
        excel_path=EXCEL_FILE,
        sheet_name="AERO2-100GR",
        unit="Bag",
        db_path=db_file,
        replace=False,
    )

    assert len(results) == 1
    r = results[0]
    assert r["code"] == "AERO2-100GR"
    assert r["unit"] == "Bag"
    assert r["transactions_count"] == 27
    assert r["final_balance"] == -1679.0
