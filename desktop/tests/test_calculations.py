"""Unit tests for business calculations, running balances, and monthly stock cards."""

import pytest
from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.services.report_service import ReportService


@pytest.fixture
def services(db_conn):
    return {
        "item": ItemService(db_conn),
        "trans": TransactionService(db_conn),
        "report": ReportService(db_conn),
    }


def test_running_balance_and_same_date(services):
    item_svc = services["item"]
    trans_svc = services["trans"]

    item = item_svc.create_item("FINISHED_GOODS", "P-01", "Kecap Manis 600ml", "Botol")
    item_id = item["id"]

    # Day 1: Saldo awal 100
    trans_svc.record_in(item_id, "2026-11-01", "Saldo awal", qty=100)

    # Day 2: Keluar 30
    trans_svc.record_out(item_id, "2026-11-02", "Penjualan", qty=30)

    # Day 3: Keluar 20 first, then Masuk 50 on same day
    trans_svc.record_out(item_id, "2026-11-03", "Kirim Toko A", qty=20)
    trans_svc.record_in(item_id, "2026-11-03", "Produksi Baru", qty=50)

    rows = trans_svc.get_all_with_running_balance(item_id)
    assert len(rows) == 4

    # Verification of balances and same-date ordering (Masuk prioritized over Keluar)
    # Row 0: 2026-11-01, in=100, balance=100
    assert rows[0]["date"] == "2026-11-01"
    assert rows[0]["balance"] == 100.0

    # Row 1: 2026-11-02, out=30, balance=70
    assert rows[1]["date"] == "2026-11-02"
    assert rows[1]["balance"] == 70.0

    # Row 2: 2026-11-03 IN must come before OUT on same date
    assert rows[2]["date"] == "2026-11-03"
    assert rows[2]["in_qty"] == 50.0
    assert rows[2]["balance"] == 120.0  # 70 + 50

    # Row 3: 2026-11-03 OUT
    assert rows[3]["date"] == "2026-11-03"
    assert rows[3]["out_qty"] == 20.0
    assert rows[3]["balance"] == 100.0  # 120 - 20

    # Current balance on item service must also be 100
    fetched_item = item_svc.get_item(item_id)
    assert fetched_item["current_balance"] == 100.0


def test_potential_negative_stock_warning(services):
    item_svc = services["item"]
    trans_svc = services["trans"]

    item = item_svc.create_item("RAW_MATERIAL", "R-01", "Tepung Terigu", "Kg")
    item_id = item["id"]

    # Saldo awal 50 kg on 2026-11-01
    trans_svc.record_in(item_id, "2026-11-01", "Saldo awal", qty=50)

    # Check safe out on 2026-11-02: out 30 kg
    check_safe = trans_svc.check_potential_negative(item_id, "2026-11-02", out_qty=30)
    assert check_safe["is_negative"] is False
    assert check_safe["projected_balance"] == 20.0

    # Check excessive out on 2026-11-02: out 60 kg (should warn)
    check_warn = trans_svc.check_potential_negative(item_id, "2026-11-02", out_qty=60)
    assert check_warn["is_negative"] is True
    assert check_warn["projected_balance"] == -10.0

    # Even with warning, transaction can still be recorded (F6)
    trans_id = trans_svc.record_out(item_id, "2026-11-02", "Pemakaian Darurat", qty=60)
    assert trans_id > 0

    fetched = item_svc.get_item(item_id)
    assert fetched["current_balance"] == -10.0


def test_monthly_stock_card_transition(services):
    item_svc = services["item"]
    trans_svc = services["trans"]
    report_svc = services["report"]

    item = item_svc.create_item("FINISHED_GOODS", "F-01", "Biskuit Cokelat", "Kaleng")
    item_id = item["id"]

    # October transactions: Net balance = 80
    trans_svc.record_in(item_id, "2026-10-10", "Produksi Okt", qty=100)
    trans_svc.record_out(item_id, "2026-10-25", "Kirim Supermarket", qty=20)

    # November transactions:
    trans_svc.record_in(item_id, "2026-11-05", "Produksi Nov 1", qty=40)
    trans_svc.record_out(item_id, "2026-11-12", "Kirim Toko", qty=15)
    trans_svc.record_in(item_id, "2026-11-20", "Produksi Nov 2", qty=25)

    # December transaction:
    trans_svc.record_out(item_id, "2026-12-01", "Kirim Des", qty=10)

    # Fetch November stock card
    nov_card = report_svc.get_monthly_stock_card(item_id, month=11, year=2026)

    assert nov_card["month"] == 11
    assert nov_card["year"] == 2026
    assert nov_card["period_label"] == "Nov 2026"

    # Saldo awal bulan November must be October's net balance: 80
    assert nov_card["initial_balance"] == 80.0

    # November transactions only:
    assert len(nov_card["transactions"]) == 3
    assert nov_card["transactions"][0]["no"] == 1
    assert nov_card["transactions"][0]["date_display"] == "05-11-2026"
    assert nov_card["transactions"][0]["balance"] == 120.0  # 80 + 40

    assert nov_card["transactions"][1]["no"] == 2
    assert nov_card["transactions"][1]["balance"] == 105.0  # 120 - 15

    assert nov_card["transactions"][2]["no"] == 3
    assert nov_card["transactions"][2]["balance"] == 130.0  # 105 + 25

    # Total Masuk and Keluar for November only
    assert nov_card["total_in"] == 65.0   # 40 + 25
    assert nov_card["total_out"] == 15.0  # 15
    assert nov_card["ending_balance"] == 130.0

    # December stock card initial balance must be 130.0
    dec_card = report_svc.get_monthly_stock_card(item_id, month=12, year=2026)
    assert dec_card["initial_balance"] == 130.0
    assert len(dec_card["transactions"]) == 1
    assert dec_card["ending_balance"] == 120.0


def test_multiple_monthly_stock_cards_and_skip_empty(services):
    item_svc = services["item"]
    trans_svc = services["trans"]
    report_svc = services["report"]

    item1 = item_svc.create_item("FINISHED_GOODS", "A1", "Item Aktif", "Pcs")
    item2 = item_svc.create_item("FINISHED_GOODS", "A2", "Item Kosong", "Pcs")

    trans_svc.record_in(item1["id"], "2026-11-01", "Saldo awal", qty=10)

    # All cards
    all_cards = report_svc.get_multiple_monthly_stock_cards(month=11, year=2026, skip_empty=False)
    assert len(all_cards) == 2

    # Skip empty cards
    active_cards = report_svc.get_multiple_monthly_stock_cards(month=11, year=2026, skip_empty=True)
    assert len(active_cards) == 1
    assert active_cards[0]["item"]["id"] == item1["id"]


def test_business_rule_exp_and_distribution_isolation(services):
    item_svc = services["item"]
    trans_svc = services["trans"]
    report_svc = services["report"]

    raw_item = item_svc.create_item("RAW_MATERIAL", "RM-01", "Gula Pasir", "Kg")
    fg_item = item_svc.create_item("FINISHED_GOODS", "FG-01", "Sirup Manis", "Botol")

    # Record in Raw Material: exp should be saved, distribution should be ignored (None)
    t_raw_id = trans_svc.record_in(
        item_id=raw_item["id"],
        date="2026-11-01",
        description="Beli Gula Karung",
        distribution="Toko Sebelah",  # Should be stripped
        exp="12/2027",
        batch_no="B-01",
        qty=100,
    )
    t_raw = trans_svc.get_transaction(t_raw_id)
    assert t_raw["exp"] == "12/2027"
    assert t_raw["distribution"] is None

    # Record in Finished Goods: distribution should be saved, exp should be ignored (None)
    t_fg_id = trans_svc.record_in(
        item_id=fg_item["id"],
        date="2026-11-01",
        description="Selesai Masak Sirup",
        distribution="Gudang Retail",
        exp="10/2028",  # Should be stripped
        batch_no="B-02",
        qty=50,
    )
    t_fg = trans_svc.get_transaction(t_fg_id)
    assert t_fg["distribution"] == "Gudang Retail"
    assert t_fg["exp"] is None

    # Verify Report Service includes exp in transaction records
    card_raw = report_svc.get_monthly_stock_card(raw_item["id"], month=11, year=2026)
    assert len(card_raw["transactions"]) == 1
    assert card_raw["transactions"][0]["exp"] == "12/2027"
