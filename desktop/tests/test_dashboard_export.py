"""Unit tests for Dashboard Excel export service and data aggregation."""

from pathlib import Path
import openpyxl
import pytest

from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.services.dashboard_service import DashboardService
from src.services.dashboard_export_service import DashboardExportService


@pytest.fixture
def populated_dashboard_db(db_conn):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)

    # 1. Finished Goods
    fg1 = item_svc.create_item("FINISHED_GOODS", "FG01", "INROFLOXS-25 (100 ml)", "Botol")
    fg2 = item_svc.create_item("FINISHED_GOODS", "FG02", "AERO2 (100 gr)", "Bag")
    fg3 = item_svc.create_item("FINISHED_GOODS", "FG03", "PROGOL (500 gr)", "Bag")
    fg4 = item_svc.create_item("FINISHED_GOODS", "FG04", "DEAD ITEM", "Botol")

    # Inflow and Outflow
    trans_svc.record_in(fg1["id"], "2026-11-01", "Produksi Batch 1", qty=1000)
    trans_svc.record_out(fg1["id"], "2026-11-05", "Bpk. Galih", distribution="Sidoarjo", qty=300)
    trans_svc.record_out(fg1["id"], "2026-11-10", "Bpk. Ipun", distribution="Pati", qty=200)

    # Negative stock on fg2
    trans_svc.record_out(fg2["id"], "2026-11-02", "Bpk. Galih", distribution="Surabaya", qty=50)

    # Healthy item fg3
    trans_svc.record_in(fg3["id"], "2026-11-01", "Produksi Batch 2", qty=500)
    trans_svc.record_out(fg3["id"], "2026-11-15", "CV. Vanamei", distribution="Bekasi", qty=100)

    # Dead stock fg4 (no transactions in period, initial in past)
    trans_svc.record_in(fg4["id"], "2026-08-01", "Saldo Awal", qty=10)

    # 2. Raw Material
    rm1 = item_svc.create_item("RAW_MATERIAL", "RM01", "Minyak Kelapa", "Liter")
    rm2 = item_svc.create_item("RAW_MATERIAL", "RM02", "Tepung Jagung", "Kg")

    trans_svc.record_in(rm1["id"], "2026-11-01", "Beli Supplier A", qty=200)
    trans_svc.record_out(rm1["id"], "2026-11-08", "Batch Produksi 101", qty=80)

    trans_svc.record_in(rm2["id"], "2026-11-01", "Beli Supplier B", qty=150)
    trans_svc.record_out(rm2["id"], "2026-11-12", "Batch Produksi 102", qty=50)

    return {
        "fg1": fg1, "fg2": fg2, "fg3": fg3, "fg4": fg4,
        "rm1": rm1, "rm2": rm2,
    }


def test_dashboard_service_get_export_data_finished_goods(db_conn, populated_dashboard_db):
    svc = DashboardService(conn=db_conn)
    data = svc.get_export_data("FINISHED_GOODS", 2026, 11)

    assert "export" in data
    exp = data["export"]

    # All Fast Moving contains all FG SKUs
    all_fm = exp["all_fast_moving"]
    assert len(all_fm) == 4
    # Highest out is INROFLOXS (300 + 200 = 500)
    assert all_fm[0]["code"] == "FG01"
    assert all_fm[0]["total_out"] == 500.0
    assert all_fm[0]["total_in"] == 1000.0

    # All Keterangan
    all_ket = exp["all_keterangan"]
    assert len(all_ket) >= 3
    # Bpk. Galih has 300 + 50 = 350
    galih = next((k for k in all_ket if k["label"] == "Bpk. Galih"), None)
    assert galih is not None
    assert galih["total_qty"] == 350.0
    assert galih["trans_count"] == 2

    # All Distribution (Sidoarjo, Pati, Bekasi, Surabaya)
    all_dist = exp["all_distribution"]
    assert len(all_dist) == 4
    dest_names = [d["label"] for d in all_dist]
    assert "Sidoarjo" in dest_names
    assert "Pati" in dest_names
    assert "Bekasi" in dest_names
    assert "Surabaya" in dest_names

    # Healthy Items (fg1: 500 balance, fg3: 400 balance)
    healthy = exp["healthy_items"]
    assert len(healthy) >= 2
    healthy_codes = [h["code"] for h in healthy]
    assert "FG01" in healthy_codes
    assert "FG03" in healthy_codes
    assert "FG02" not in healthy_codes  # FG02 is minus


def test_dashboard_service_get_export_data_raw_material(db_conn, populated_dashboard_db):
    svc = DashboardService(conn=db_conn)
    data = svc.get_export_data("RAW_MATERIAL", 2026, 11)

    assert "export" in data
    exp = data["export"]

    assert len(exp["all_fast_moving"]) == 2
    assert len(exp["all_keterangan"]) == 2
    # Raw material does NOT have distribution
    assert len(exp["all_distribution"]) == 0


def test_dashboard_export_service_excel_generation_finished_goods(tmp_path, db_conn, populated_dashboard_db):
    svc = DashboardService(conn=db_conn)
    data = svc.get_export_data("FINISHED_GOODS", 2026, 11)

    out_file = tmp_path / "test_export_fg.xlsx"
    DashboardExportService.generate_excel(data, out_file)

    assert out_file.exists()
    assert out_file.stat().st_size > 1000

    # Load generated workbook and check sheet names
    wb = openpyxl.load_workbook(str(out_file), data_only=True)
    sheet_names = wb.sheetnames
    assert sheet_names == [
        "Ringkasan Eksekutif",
        "Peringkat Keluar",
        "Pelanggan & Mitra",
        "Distribusi Wilayah",
        "Kondisi Inventaris",
    ]

    # Verify Sheet 1: Ringkasan Eksekutif
    ws1 = wb["Ringkasan Eksekutif"]
    assert "RINGKASAN EKSEKUTIF" in str(ws1["A1"].value)
    # Check that KPI values are written
    assert ws1["B5"].value == "Nilai"

    # Verify Sheet 2: Peringkat Keluar
    ws2 = wb["Peringkat Keluar"]
    assert "PERINGKAT PERPUTARAN BARANG KELUAR" in str(ws2["A1"].value)
    assert ws2["C3"].value == "INROFLOXS-25 (100 ml)"
    assert ws2["E3"].value == 500.0
    # Whole numbers must use integer format without trailing commas
    assert ws2["E3"].number_format == "#,##0"

    # Verify Sheet 3: Pelanggan & Mitra
    ws3 = wb["Pelanggan & Mitra"]
    assert "PELANGGAN / MITRA" in str(ws3["A1"].value)
    assert ws3["B3"].value == "Bpk. Galih"

    # Verify Sheet 4: Distribusi Wilayah
    ws4 = wb["Distribusi Wilayah"]
    assert "DISTRIBUSI WILAYAH" in str(ws4["A1"].value)

    # Verify Sheet 5: Kondisi Inventaris (Dual Table)
    ws5 = wb["Kondisi Inventaris"]
    assert "MONITORING KESEHATAN INVENTARIS" in str(ws5["A1"].value)
    # Attention header
    assert "DAFTAR STOK MEMERLUKAN PERHATIAN" in str(ws5["A2"].value)
    # Must have minus item FG02
    found_fg02 = False
    for r in range(4, ws5.max_row + 1):
        if ws5.cell(row=r, column=2).value == "FG02":
            found_fg02 = True
            break
    assert found_fg02, "FG02 should be in attention table"

    # Must also have healthy header
    found_healthy_hdr = False
    for r in range(4, ws5.max_row + 1):
        val = str(ws5.cell(row=r, column=1).value or "")
        if "DAFTAR STOK AMAN & AKTIF" in val:
            found_healthy_hdr = True
            break
    assert found_healthy_hdr, "Should contain healthy items section"


def test_dashboard_export_service_excel_generation_raw_material(tmp_path, db_conn, populated_dashboard_db):
    svc = DashboardService(conn=db_conn)
    data = svc.get_export_data("RAW_MATERIAL", 2026, 11)

    out_file = tmp_path / "test_export_rm.xlsx"
    DashboardExportService.generate_excel(data, out_file)

    wb = openpyxl.load_workbook(str(out_file), data_only=True)
    sheet_names = wb.sheetnames

    # Raw Material must NOT have 'Distribusi Wilayah'
    assert sheet_names == [
        "Ringkasan Eksekutif",
        "Peringkat Keluar",
        "Keperluan Pemakaian",
        "Kondisi Inventaris",
    ]
    assert "Distribusi Wilayah" not in sheet_names


def test_dashboard_export_get_qty_number_format():
    from src.services.dashboard_export_service import get_qty_number_format, FMT_INT, FMT_QTY
    assert get_qty_number_format(1244) == FMT_INT
    assert get_qty_number_format(1244.0) == FMT_INT
    assert get_qty_number_format(0) == FMT_INT
    assert get_qty_number_format(1244.5) == FMT_QTY
    assert get_qty_number_format(0.25) == FMT_QTY


def test_dashboard_dialog_has_export_excel_button(tk_root, db_conn, populated_dashboard_db):
    from src.ui.dashboard_dialog import DashboardDialog
    dialog = DashboardDialog(tk_root, active_category="FINISHED_GOODS", conn=db_conn)
    tk_root.update()

    assert hasattr(dialog, "btn_export_excel")
    assert dialog.btn_export_excel.cget("text") == "📊 Ekspor Analisis (Excel)"
    assert dialog.btn_export_excel.winfo_ismapped() == 1

    dialog._on_close()
