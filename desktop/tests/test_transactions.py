"""Unit tests for Transaction repository operations."""

import pytest
from src.db.item_repo import create_item
from src.db.trans_repo import (
    create_transaction,
    update_transaction,
    delete_transaction,
    delete_transactions,
    get_transaction_by_id,
    get_all_transactions_ordered,
    get_recent_transactions,
    get_balance_before_date,
    get_transactions_in_period,
)


@pytest.fixture
def sample_item_id(db_conn):
    return create_item(
        db_conn,
        item_type="FINISHED_GOODS",
        code="PRD-01",
        name="Kopi Bubuk 250g",
        unit="Pouch",
    )


def test_create_and_get_transaction(db_conn, sample_item_id):
    t_id = create_transaction(
        db_conn,
        item_id=sample_item_id,
        date="2026-11-01",
        description="Saldo awal",
        distribution=None,
        batch_no="BATCH-001",
        in_qty=100.0,
        out_qty=0.0,
    )
    assert t_id > 0

    trans = get_transaction_by_id(db_conn, t_id)
    assert trans is not None
    assert trans["item_id"] == sample_item_id
    assert trans["date"] == "2026-11-01"
    assert trans["description"] == "Saldo awal"
    assert trans["batch_no"] == "BATCH-001"
    assert trans["in_qty"] == 100.0
    assert trans["out_qty"] == 0.0


def test_create_transaction_validation(db_conn, sample_item_id):
    # Both in_qty and out_qty 0 should fail
    with pytest.raises(ValueError):
        create_transaction(db_conn, sample_item_id, "2026-11-01", "Invalid", in_qty=0, out_qty=0)

    # Both positive should fail
    with pytest.raises(ValueError):
        create_transaction(db_conn, sample_item_id, "2026-11-01", "Invalid", in_qty=10, out_qty=5)

    # Empty date should fail
    with pytest.raises(ValueError):
        create_transaction(db_conn, sample_item_id, "   ", "Invalid", in_qty=10)

    # Empty description should fail
    with pytest.raises(ValueError):
        create_transaction(db_conn, sample_item_id, "2026-11-01", "   ", in_qty=10)


def test_update_and_delete_transaction(db_conn, sample_item_id):
    t_id = create_transaction(db_conn, sample_item_id, "2026-11-01", "Masuk Produksi", in_qty=50)

    # Update
    updated = update_transaction(
        db_conn,
        t_id,
        date="2026-11-02",
        description="Masuk Produksi Revisi",
        distribution="Pabrik Utama",
        batch_no="B-99",
        in_qty=60,
    )
    assert updated is True

    trans = get_transaction_by_id(db_conn, t_id)
    assert trans["date"] == "2026-11-02"
    assert trans["description"] == "Masuk Produksi Revisi"
    assert trans["in_qty"] == 60

    # Delete
    deleted = delete_transaction(db_conn, t_id)
    assert deleted is True
    assert get_transaction_by_id(db_conn, t_id) is None


def test_delete_transactions_bulk(db_conn, sample_item_id):
    t1 = create_transaction(db_conn, sample_item_id, "2026-11-01", "T1", in_qty=10)
    t2 = create_transaction(db_conn, sample_item_id, "2026-11-02", "T2", in_qty=20)
    t3 = create_transaction(db_conn, sample_item_id, "2026-11-03", "T3", in_qty=30)

    # Empty list
    assert delete_transactions(db_conn, []) == 0

    # Delete 2 items
    deleted_count = delete_transactions(db_conn, [t1, t2])
    assert deleted_count == 2
    assert get_transaction_by_id(db_conn, t1) is None
    assert get_transaction_by_id(db_conn, t2) is None
    assert get_transaction_by_id(db_conn, t3) is not None

    # Delete remaining item via service
    from src.services.trans_service import TransactionService
    trans_svc = TransactionService(db_conn)
    assert trans_svc.delete_transactions([t3]) == 1
    assert get_transaction_by_id(db_conn, t3) is None


def test_transaction_ordering_same_date(db_conn, sample_item_id):
    # Insert OUT transaction first, then IN transaction on the exact same date
    out_id = create_transaction(
        db_conn, sample_item_id, "2026-11-10", "Keluar Penjualan", out_qty=15
    )
    in_id = create_transaction(
        db_conn, sample_item_id, "2026-11-10", "Masuk Tambahan", in_qty=50
    )

    transactions = get_all_transactions_ordered(db_conn, sample_item_id)
    assert len(transactions) == 2
    # IN transaction must come before OUT transaction even though out_id was created first
    assert transactions[0]["id"] == in_id
    assert transactions[0]["in_qty"] == 50
    assert transactions[1]["id"] == out_id
    assert transactions[1]["out_qty"] == 15


def test_balance_before_date_and_period(db_conn, sample_item_id):
    # October transactions
    create_transaction(db_conn, sample_item_id, "2026-10-15", "Masuk Okt", in_qty=100)
    create_transaction(db_conn, sample_item_id, "2026-10-20", "Keluar Okt", out_qty=30)

    # November transactions
    create_transaction(db_conn, sample_item_id, "2026-11-05", "Masuk Nov", in_qty=50)
    create_transaction(db_conn, sample_item_id, "2026-11-15", "Keluar Nov", out_qty=20)

    # Balance before 2026-11-01 should be 100 - 30 = 70
    balance_before_nov = get_balance_before_date(db_conn, sample_item_id, "2026-11-01")
    assert balance_before_nov["total_in"] == 100.0
    assert balance_before_nov["total_out"] == 30.0
    assert balance_before_nov["balance"] == 70.0

    # Period transactions for November
    nov_trans = get_transactions_in_period(
        db_conn, sample_item_id, "2026-11-01", "2026-11-30"
    )
    assert len(nov_trans) == 2
    assert nov_trans[0]["date"] == "2026-11-05"
    assert nov_trans[1]["date"] == "2026-11-15"


def test_transaction_with_exp_field(db_conn, sample_item_id):
    t_id = create_transaction(
        db_conn,
        item_id=sample_item_id,
        date="2026-11-01",
        description="Beli Bahan Baku",
        distribution=None,
        exp="Des 2027",
        batch_no="BATCH-X",
        in_qty=50.0,
    )
    trans = get_transaction_by_id(db_conn, t_id)
    assert trans["exp"] == "Des 2027"

    # Update exp
    update_transaction(
        db_conn,
        trans_id=t_id,
        date="2026-11-01",
        description="Beli Bahan Baku Revisi",
        exp="Jan 2028",
        in_qty=50.0,
    )
    trans_updated = get_transaction_by_id(db_conn, t_id)
    assert trans_updated["exp"] == "Jan 2028"


def test_migration_adds_exp_column(tmp_path):
    import sqlite3
    from src.db.connection import _migrate_db

    db_file = tmp_path / "legacy.db"
    conn = sqlite3.connect(str(db_file))
    conn.row_factory = sqlite3.Row
    # Create legacy table without 'exp' column
    conn.execute(
        """
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            description TEXT NOT NULL,
            distribution TEXT,
            batch_no TEXT,
            in_qty REAL NOT NULL DEFAULT 0,
            out_qty REAL NOT NULL DEFAULT 0
        );
        """
    )
    conn.commit()

    # Run migration
    _migrate_db(conn)

    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(transactions);")
    cols = [r["name"] for r in cursor.fetchall()]
    assert "exp" in cols
    assert "notes" in cols
    conn.close()


def test_transaction_with_notes_field(db_conn, sample_item_id):
    """Test creating and updating transaction with notes."""
    t_id = create_transaction(
        db_conn,
        item_id=sample_item_id,
        date="2026-11-05",
        description="Pengiriman Khusus",
        notes="Catatan packing kayu",
        in_qty=20.0,
        out_qty=0.0,
    )
    t = get_transaction_by_id(db_conn, t_id)
    assert t["notes"] == "Catatan packing kayu"

    update_transaction(
        db_conn,
        trans_id=t_id,
        date="2026-11-05",
        description="Pengiriman Khusus Revisi",
        notes="Catatan diubah ke bubble wrap",
        in_qty=20.0,
    )
    t2 = get_transaction_by_id(db_conn, t_id)
    assert t2["notes"] == "Catatan diubah ke bubble wrap"

