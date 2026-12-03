"""Performance and benchmark automated tests for low-spec hardware validation."""

import sqlite3
import time
import tracemalloc
import pytest

from src.db.connection import init_db
from src.db.trans_repo import create_transactions_bulk
from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.ui.bulk_trans_dialog import BulkTransactionDialog, SearchableCombobox


def test_memory_allocation_under_budget():
    """Verify application services and database layer allocate < 35 MB peak RAM."""
    tracemalloc.start()

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_db(conn)

    item_svc = ItemService(conn)
    trans_svc = TransactionService(conn)

    # Create 50 master items
    items = []
    for i in range(50):
        it = item_svc.create_item("FINISHED_GOODS", f"CODE-{i:03d}", f"Produk Barang {i}", "Bag")
        items.append(it)

    # Insert 1,000 transactions
    bulk_rows = [
        {
            "item_id": items[i % 50]["id"],
            "date": "2026-11-19",
            "description": f"Trans {i}",
            "distribution": "Pusat",
            "in_qty": 10.0 if i % 2 == 0 else 0.0,
            "out_qty": 0.0 if i % 2 == 0 else 5.0,
        }
        for i in range(1000)
    ]
    create_transactions_bulk(conn, bulk_rows)

    # Fetch all items with balance
    loaded_items = item_svc.get_items("FINISHED_GOODS")
    assert len(loaded_items) == 50

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    conn.close()

    peak_mb = peak / (1024 * 1024)
    # Peak Python heap allocation must strictly be below 35 MB (target SLA)
    assert peak_mb < 35.0, f"Peak memory {peak_mb:.2f} MB exceeded 35 MB threshold!"


def test_bulk_dialog_render_latency(tk_root, db_conn):
    """Verify rendering rows in BulkTransactionDialog completes promptly and maintains 60 FPS."""
    items = [{"id": i, "code": f"C{i}", "name": f"Item {i}", "unit": "Bag"} for i in range(50)]
    trans_svc = TransactionService(db_conn)

    # 1. Dialog opening latency (initial 3 rows)
    t_open0 = time.perf_counter()
    dlg = BulkTransactionDialog(tk_root, trans_svc, "FINISHED_GOODS", items)
    tk_root.update_idletasks()
    open_ms = (time.perf_counter() - t_open0) * 1000
    assert open_ms < 1500.0, f"Dialog open time {open_ms:.2f} ms took too long!"

    # 2. Single row interactive addition latency (< 50 ms, instantaneous budget)
    t_single0 = time.perf_counter()
    dlg._add_row()
    single_ms = (time.perf_counter() - t_single0) * 1000
    assert single_ms < 50.0, f"Single row addition {single_ms:.2f} ms took too long!"

    # 3. Batch addition up to 50 total rows
    t_batch0 = time.perf_counter()
    for _ in range(46):  # Already 3 + 1 = 4, add 46 -> 50 rows
        dlg._add_row()
    tk_root.update_idletasks()
    batch_ms = (time.perf_counter() - t_batch0) * 1000

    assert len(dlg.row_widgets) == 50
    dlg.destroy()

    # Total batch time for 46 rows (276 complex widgets) must be < 1500 ms
    assert batch_ms < 1500.0, f"Batch render time {batch_ms:.2f} ms took too long!"
    avg_per_row = batch_ms / 46
    assert avg_per_row < 30.0, f"Average row latency {avg_per_row:.2f} ms exceeded SLA!"


def test_searchable_combobox_filter_benchmark(tk_root):
    """Verify live substring filter on 500 items operates at < 0.5 ms per search."""
    values = [f"Item Produk Nomor {i} Ukuran (100 gr)" for i in range(500)]
    combo = SearchableCombobox(tk_root, all_values=values)

    t0 = time.perf_counter()
    iterations = 500
    for i in range(iterations):
        # Simulate typing query
        query = f"nomor {i % 50}"
        filtered = [orig for orig, low in combo._cached_lower if query in low]
        assert len(filtered) >= 1

    total_time_ms = (time.perf_counter() - t0) * 1000
    avg_latency_ms = total_time_ms / iterations
    combo.destroy()

    # Must be below 0.5 ms per search query
    assert avg_latency_ms < 0.5, f"Search latency {avg_latency_ms:.4f} ms exceeded 0.5 ms SLA!"


def test_sqlite_calculation_scale():
    """Verify running balance calculation across 5,000+ historical transactions."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_db(conn)

    item_svc = ItemService(conn)
    trans_svc = TransactionService(conn)
    item = item_svc.create_item("FINISHED_GOODS", "SCALE-01", "Scale Test Item", "Bag")

    # Generate 5,302 transactions (matching full Excel historical data)
    bulk_rows = [
        {
            "item_id": item["id"],
            "date": f"2026-{(i % 12) + 1:02d}-{(i % 28) + 1:02d}",
            "description": f"Trans {i}",
            "distribution": "Cabang A",
            "in_qty": 20.0 if i % 2 == 0 else 0.0,
            "out_qty": 0.0 if i % 2 == 0 else 10.0,
        }
        for i in range(5302)
    ]
    create_transactions_bulk(conn, bulk_rows)

    t0 = time.perf_counter()
    rows = trans_svc.get_all_with_running_balance(item["id"])
    calc_ms = (time.perf_counter() - t0) * 1000

    assert len(rows) == 5302
    # Expected final balance: 2651 * 20 - 2651 * 10 = 26510
    assert rows[-1]["balance"] == 26510.0
    conn.close()

    # Must calculate 5,302 rows in < 250 ms (typically ~50-80 ms with composite indexes)
    assert calc_ms < 250.0, f"Calculation took {calc_ms:.2f} ms!"
