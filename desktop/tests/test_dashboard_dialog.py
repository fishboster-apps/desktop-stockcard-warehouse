"""Unit tests for DashboardDialog UI components, asynchronous loading, and category switching."""

from pathlib import Path
import time
import tkinter as tk
from tkinter import ttk
import pytest

from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.ui.dashboard_dialog import DashboardDialog
from src.ui.main_window import MainWindow


@pytest.fixture
def populated_db(db_conn):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)

    fg1 = item_svc.create_item("FINISHED_GOODS", "FG01", "AMINO LIQUID (1 lt)", "Botol")
    fg2 = item_svc.create_item("FINISHED_GOODS", "FG02", "AERO2 (100 gr)", "Bag")
    rm1 = item_svc.create_item("RAW_MATERIAL", "RM01", "Minyak Kelapa", "Liter")

    # Inflow and Outflow
    trans_svc.record_in(fg1["id"], "2026-11-01", "Produksi Batch 1", qty=200)
    trans_svc.record_out(fg1["id"], "2026-11-05", "Bpk. Galih", distribution="Sidoarjo", qty=50)

    # Negative stock on fg2
    trans_svc.record_out(fg2["id"], "2026-11-02", "Bpk. Hasan", distribution="Surabaya", qty=10)

    return {"fg1": fg1, "fg2": fg2, "rm1": rm1}


def test_main_window_has_dashboard_button(tk_root, db_conn, populated_db):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)
    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)
    assert hasattr(win, "btn_dashboard")
    assert win.btn_dashboard.cget("text") == "📊 Dashboard Analisis"


def test_dashboard_dialog_init(tk_root, db_conn, populated_db):
    dialog = DashboardDialog(tk_root, active_category="FINISHED_GOODS", conn=db_conn)
    tk_root.update()

    assert dialog.active_category == "FINISHED_GOODS"
    assert dialog.cat_combo_var.get() == "Produk Jadi"
    assert hasattr(dialog, "btn_export_img")

    # Wait briefly for worker thread to finish
    max_wait = 4.0
    start = time.time()
    while dialog._is_loading and (time.time() - start) < max_wait:
        tk_root.update()
        time.sleep(0.05)

    assert not dialog._is_loading
    # Verify KPI labels were updated
    assert dialog.kpi_labels["total_skus"]["val"].cget("text") == "2 Item"
    assert dialog.kpi_labels["critical_items"]["val"].cget("text") == "1 Item"  # FG02 is minus

    # Verify attention table has items
    children = dialog.tree.get_children()
    assert len(children) >= 1

    dialog._on_close()


def test_dashboard_dialog_category_switch(tk_root, db_conn, populated_db):
    dialog = DashboardDialog(tk_root, active_category="FINISHED_GOODS", conn=db_conn)
    tk_root.update()

    # Wait for initial load to finish before switching
    max_wait = 4.0
    start = time.time()
    while dialog._is_loading and (time.time() - start) < max_wait:
        tk_root.update()
        time.sleep(0.05)

    # Switch to RAW_MATERIAL via dropdown
    dialog.cat_combo_var.set("Bahan Baku")
    dialog._on_category_dropdown_selected()
    assert dialog.active_category == "RAW_MATERIAL"

    # Wait for reload
    start = time.time()
    while dialog._is_loading and (time.time() - start) < max_wait:
        tk_root.update()
        time.sleep(0.05)

    assert not dialog._is_loading
    assert dialog.kpi_labels["total_skus"]["val"].cget("text") == "1 Item"

    dialog._on_close()


def test_dashboard_dialog_annual_period_select(tk_root, db_conn, populated_db):
    dialog = DashboardDialog(tk_root, active_category="FINISHED_GOODS", conn=db_conn)
    tk_root.update()

    # Wait for initial load
    max_wait = 8.0
    start = time.time()
    while dialog._is_loading and (time.time() - start) < max_wait:
        tk_root.update()
        time.sleep(0.05)

    assert not dialog._is_loading, "Initial load timed out"

    # Select "📅 Setahun Penuh"
    dialog.month_combo_var.set("📅 Setahun Penuh")
    dialog._on_period_change()
    assert dialog.selected_month == 0

    # Wait for reload
    start = time.time()
    while dialog._is_loading and (time.time() - start) < max_wait:
        tk_root.update()
        time.sleep(0.05)

    assert not dialog._is_loading
    assert "Tahun Ini" in dialog.kpi_cards["total_out_period"].cget("text")

    dialog._on_close()


def test_dashboard_dialog_render_empty_bars(tk_root, db_conn):
    dialog = DashboardDialog(tk_root, active_category="FINISHED_GOODS", conn=db_conn)
    dialog.update_idletasks()

    # Test rendering empty bars directly
    dialog._render_horizontal_bars(
        canvas=dialog.fast_moving_canvas,
        items=[],
        val_key="total_out",
        bar_color="#1b6ec2",
        empty_msg="Kosong",
    )
    # Check that text element was created on canvas
    items = dialog.fast_moving_canvas.find_all()
    assert len(items) == 1

    dialog._on_close()


def test_dashboard_dialog_visual_panes_and_footer(tk_root, db_conn, populated_db):
    dialog = DashboardDialog(tk_root, active_category="FINISHED_GOODS", conn=db_conn)
    tk_root.update()

    # Wait for initial load
    max_wait = 8.0
    start = time.time()
    while dialog._is_loading and (time.time() - start) < max_wait:
        tk_root.update()
        time.sleep(0.05)

    assert not dialog._is_loading, "Initial load timed out"

    # For FINISHED_GOODS, all 3 panes must be mapped
    assert dialog.fast_moving_frame.winfo_ismapped() == 1
    assert dialog.keterangan_frame.winfo_ismapped() == 1
    assert dialog.dist_frame.winfo_ismapped() == 1
    assert "Pelanggan" in dialog.keterangan_frame.cget("text")
    assert "Destinasi" in dialog.dist_frame.cget("text")

    # Footer buttons must exist and be visible
    assert hasattr(dialog, "btn_close")
    assert hasattr(dialog, "btn_export_img")
    assert dialog.btn_close.winfo_ismapped() == 1
    assert dialog.btn_export_img.winfo_ismapped() == 1

    # Switch to RAW_MATERIAL
    dialog.cat_combo_var.set("Bahan Baku")
    dialog._on_category_dropdown_selected()
    start = time.time()
    max_wait = 8.0
    while dialog._is_loading and (time.time() - start) < max_wait:
        tk_root.update()
        time.sleep(0.05)

    assert not dialog._is_loading, "Reload timed out"
    # For RAW_MATERIAL, fast_moving & keterangan are mapped, dist_frame is hidden
    tk_root.update()
    dialog.update_idletasks()
    assert dialog.fast_moving_frame.winfo_ismapped() == 1
    assert dialog.keterangan_frame.winfo_ismapped() == 1
    assert dialog.dist_frame.winfo_ismapped() == 0
    assert "Keperluan Pemakaian" in dialog.keterangan_frame.cget("text")

    dialog._on_close()


def test_dashboard_dialog_export_image_prompt_opens_folder(tk_root, db_conn, monkeypatch, tmp_path):
    dialog = DashboardDialog(tk_root, active_category="FINISHED_GOODS", conn=db_conn)
    tk_root.update()

    fake_file = str(tmp_path / "dashboard_test.jpg")
    monkeypatch.setattr("tkinter.filedialog.asksaveasfilename", lambda **kw: fake_file)

    # Mock ImageGrab so screenshot succeeds
    class FakeImage:
        def convert(self, mode):
            return self
        def save(self, path, *args, **kwargs):
            Path(path).write_bytes(b"dummy image data")

    from PIL import ImageGrab
    monkeypatch.setattr(ImageGrab, "grab", lambda **kw: FakeImage())

    asked_questions = []
    def mock_askyesno(title, msg, **kw):
        asked_questions.append((title, msg))
        return True

    started_files = []
    monkeypatch.setattr("tkinter.messagebox.askyesno", mock_askyesno)
    monkeypatch.setattr("os.startfile", lambda p: started_files.append(p), raising=False)

    dialog._export_as_image()

    assert len(asked_questions) == 1
    title, msg = asked_questions[0]
    assert title == "Unduh Selesai"
    assert "folder lokasi file ini?" in msg
    assert len(started_files) == 1
    # Check that the parent folder was opened
    assert started_files[0] == str(tmp_path)

    dialog._on_close()


def test_dashboard_dialog_export_excel_prompt_opens_file(tk_root, db_conn, monkeypatch, tmp_path):
    dialog = DashboardDialog(tk_root, active_category="FINISHED_GOODS", conn=db_conn)
    tk_root.update()

    # Wait for initial load to finish before exporting
    max_wait = 4.0
    start = time.time()
    while dialog._is_loading and (time.time() - start) < max_wait:
        tk_root.update()
        time.sleep(0.05)

    fake_excel = str(tmp_path / "dashboard_test.xlsx")
    monkeypatch.setattr("tkinter.filedialog.asksaveasfilename", lambda **kw: fake_excel)

    # Mock export service so it writes a file
    monkeypatch.setattr(
        "src.services.dashboard_export_service.DashboardExportService.generate_excel",
        lambda data, path: Path(path).write_bytes(b"dummy excel"),
    )

    asked_questions = []
    def mock_askyesno(title, msg, **kw):
        asked_questions.append((title, msg))
        return True

    started_files = []
    monkeypatch.setattr("tkinter.messagebox.askyesno", mock_askyesno)
    monkeypatch.setattr("os.startfile", lambda p: started_files.append(p), raising=False)

    dialog._export_as_excel()

    # Wait for background thread to post success callback to main thread
    max_wait = 4.0
    start = time.time()
    while not asked_questions and (time.time() - start) < max_wait:
        tk_root.update()
        time.sleep(0.05)

    assert len(asked_questions) == 1
    title, msg = asked_questions[0]
    assert title == "Ekspor Selesai"
    assert "membuka file Excel ini?" in msg
    assert len(started_files) == 1
    assert started_files[0] == fake_excel

    dialog._on_close()

