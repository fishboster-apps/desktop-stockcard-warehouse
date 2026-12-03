"""Unit tests for DashboardService calculations and aggregations."""

import pytest
from src.services.dashboard_service import DashboardService
from src.services.item_service import ItemService
from src.services.trans_service import TransactionService


@pytest.fixture
def dashboard_svc(db_conn):
    return DashboardService(db_conn)


def test_dashboard_empty_db(dashboard_svc):
    data = dashboard_svc.get_dashboard_data("FINISHED_GOODS", 2026, 11)
    assert data["item_type"] == "FINISHED_GOODS"
    assert data["kpis"]["total_skus"] == 0
    assert data["kpis"]["critical_items"] == 0
    assert data["kpis"]["minus_items"] == 0
    assert data["kpis"]["dead_stock"] == 0
    assert data["kpis"]["total_out_period"] == 0.0
    assert len(data["fast_moving"]) == 0
    assert len(data["top_distribution"]) == 0
    assert len(data["attention_items"]) == 0
    assert data["query_time_ms"] >= 0.0


def test_dashboard_kpis_and_fast_moving(db_conn, dashboard_svc):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)

    # 1. Normal Item
    i1 = item_svc.create_item("FINISHED_GOODS", "FG01", "Kripik Pedas", "Bungkus")
    trans_svc.record_in(i1["id"], "2026-11-01", "Produksi", qty=100)
    trans_svc.record_out(i1["id"], "2026-11-05", "Toko A", distribution="Surabaya", qty=40)
    trans_svc.record_out(i1["id"], "2026-11-10", "Toko B", distribution="Sidoarjo", qty=30)

    # 2. Minus Item (out > in)
    i2 = item_svc.create_item("FINISHED_GOODS", "FG02", "Kripik Asin", "Bungkus")
    trans_svc.record_out(i2["id"], "2026-11-02", "Penjualan cepat", distribution="Surabaya", qty=15)

    # 3. Habis Item (balance = 0)
    i3 = item_svc.create_item("FINISHED_GOODS", "FG03", "Kripik Manis", "Bungkus")
    trans_svc.record_in(i3["id"], "2026-11-01", "Produksi", qty=50)
    trans_svc.record_out(i3["id"], "2026-11-03", "Distributor Utama", distribution="Malang", qty=50)

    # 4. Dead Stock Item (has stock, but last out > 30 days ago relative to reference_date)
    i4 = item_svc.create_item("FINISHED_GOODS", "FG04", "Kripik Balado Super", "Bungkus")
    trans_svc.record_in(i4["id"], "2026-08-01", "Produksi Lama", qty=200)
    trans_svc.record_out(i4["id"], "2026-08-15", "Toko Lawas", distribution="Jakarta", qty=10)

    # Query for Nov 2026 with reference_date="2026-11-30"
    data = dashboard_svc.get_dashboard_data("FINISHED_GOODS", 2026, 11, reference_date="2026-11-30")

    kpis = data["kpis"]
    assert kpis["total_skus"] == 4
    # FG02 (minus 15) and FG03 (balance 0) are critical
    assert kpis["critical_items"] == 2
    assert kpis["minus_items"] == 1
    # FG04 has balance 190 and last out 2026-08-15 (>30 days before 2026-11-30)
    assert kpis["dead_stock"] == 1
    # Total out in Nov 2026: 40 + 30 + 15 + 50 = 135
    assert kpis["total_out_period"] == 135.0
    # Total in in Nov 2026: 100 + 50 = 150
    assert kpis["total_in_period"] == 150.0

    # Fast Moving
    fast_moving = data["fast_moving"]
    assert len(fast_moving) == 3
    # Top 1: FG01 (70 out)
    assert fast_moving[0]["code"] == "FG01"
    assert fast_moving[0]["total_out"] == 70.0
    # Top 2: FG03 (50 out)
    assert fast_moving[1]["code"] == "FG03"
    assert fast_moving[1]["total_out"] == 50.0
    # Top 3: FG02 (15 out)
    assert fast_moving[2]["code"] == "FG02"
    assert fast_moving[2]["total_out"] == 15.0

    # Top Distribution Channels (Finished Goods)
    dist = data["top_distribution"]
    assert len(dist) == 3
    # Surabaya had 40 (FG01) + 15 (FG02) = 55
    assert dist[0]["label"] == "Surabaya"
    assert dist[0]["total_qty"] == 55.0
    # Malang had 50
    assert dist[1]["label"] == "Malang"
    assert dist[1]["total_qty"] == 50.0
    # Sidoarjo had 30
    assert dist[2]["label"] == "Sidoarjo"
    assert dist[2]["total_qty"] == 30.0

    # Attention items: MINUS (FG02) first, HABIS (FG03) second, DEAD_STOCK (FG04) third
    att = data["attention_items"]
    assert len(att) == 3
    assert att[0]["code"] == "FG02"
    assert att[0]["status"] == "MINUS"
    assert att[1]["code"] == "FG03"
    assert att[1]["status"] == "HABIS"
    assert att[2]["code"] == "FG04"
    assert att[2]["status"] == "DEAD_STOCK"


def test_dashboard_raw_material(db_conn, dashboard_svc):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)

    r1 = item_svc.create_item("RAW_MATERIAL", "RM01", "Minyak Goreng", "Liter")
    trans_svc.record_in(r1["id"], "2026-11-01", "Beli Supplier", qty=500)
    trans_svc.record_out(r1["id"], "2026-11-05", "Batch Penggorengan A", qty=120)
    trans_svc.record_out(r1["id"], "2026-11-10", "Batch Penggorengan B", qty=80)

    data = dashboard_svc.get_dashboard_data("RAW_MATERIAL", 2026, 11)
    assert data["item_type"] == "RAW_MATERIAL"
    assert data["kpis"]["total_skus"] == 1
    assert data["kpis"]["total_out_period"] == 200.0

    # Top Keterangan descriptions
    top_ket = data["top_keterangan"]
    assert len(top_ket) == 2
    assert top_ket[0]["label"] == "Batch Penggorengan A"
    assert top_ket[0]["total_qty"] == 120.0

    # Top distribution is empty for RAW_MATERIAL
    assert len(data["top_distribution"]) == 0


def test_dashboard_annual_aggregation(db_conn, dashboard_svc):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)

    i1 = item_svc.create_item("FINISHED_GOODS", "FG01", "Barang Tahunan", "Bungkus")
    # Mutasi di bulan berbeda dalam tahun 2026
    trans_svc.record_in(i1["id"], "2026-02-01", "Masuk Feb", qty=100)
    trans_svc.record_out(i1["id"], "2026-03-10", "Keluar Mar", distribution="Jakarta", qty=20)
    trans_svc.record_out(i1["id"], "2026-08-15", "Keluar Agu", distribution="Bandung", qty=30)
    trans_svc.record_out(i1["id"], "2026-11-20", "Keluar Nov", distribution="Surabaya", qty=40)

    # Uji periode setahun penuh (month=0 atau None)
    data = dashboard_svc.get_dashboard_data("FINISHED_GOODS", 2026, month=0)
    assert data["is_annual"] is True
    assert data["period_start"] == "2026-01-01"
    assert data["period_end"] == "2026-12-31"
    assert data["kpis"]["total_out_period"] == 90.0  # 20 + 30 + 40
    assert data["kpis"]["total_in_period"] == 100.0
    assert len(data["fast_moving"]) == 1
    assert data["fast_moving"][0]["total_out"] == 90.0


def test_dashboard_invalid_inputs(dashboard_svc):
    with pytest.raises(ValueError, match="Tipe item tidak valid"):
        dashboard_svc.get_dashboard_data("INVALID_TYPE", 2026, 11)

    with pytest.raises(ValueError, match="Bulan harus antara 1-12"):
        dashboard_svc.get_dashboard_data("FINISHED_GOODS", 2026, 13)
