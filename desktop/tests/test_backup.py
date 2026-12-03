"""Unit tests for database backup service and workflows."""

from datetime import datetime
from pathlib import Path
import re
import sqlite3
from unittest.mock import patch
import pytest

from src.services.backup_service import (
    get_backup_filename,
    format_file_size,
    backup_database,
)
from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.ui.main_window import MainWindow


def test_get_backup_filename():
    dt = datetime(2026, 11, 19, 14, 30, 45)
    name = get_backup_filename(dt)
    assert name == "kartu_stok_backup_20261119_143045.db"

    # Default without parameter
    default_name = get_backup_filename()
    assert re.match(r"^kartu_stok_backup_\d{8}_\d{6}\.db$", default_name)


def test_format_file_size():
    assert format_file_size(500) == "500 B"
    assert format_file_size(2048) == "2.0 KB"
    assert format_file_size(1048576) == "1.00 MB"
    assert format_file_size(5242880) == "5.00 MB"


def test_backup_database_integrity(db_conn, tmp_path):
    # Populate items & transactions in source database
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)

    fg = item_svc.create_item("FINISHED_GOODS", "FG-01", "Kripik Balado", "Bungkus")
    rm = item_svc.create_item("RAW_MATERIAL", "RM-01", "Minyak Goreng", "Liter")

    trans_svc.record_in(fg["id"], "2026-11-01", "Saldo awal", qty=100)
    trans_svc.record_out(fg["id"], "2026-11-02", "Penjualan Toko", qty=25)
    trans_svc.record_in(rm["id"], "2026-11-01", "Beli Bahan", exp="12/2027", qty=60)

    # Execute backup
    backup_info = backup_database(db_conn, target_dir=tmp_path)

    assert backup_info["success"] is True
    backup_file = Path(backup_info["file_path"])
    assert backup_file.exists()
    assert backup_info["file_size"] > 0
    assert "KB" in backup_info["file_size_formatted"] or "B" in backup_info["file_size_formatted"]

    # Open the backup file independently and verify integrity & contents
    backup_conn = sqlite3.connect(str(backup_file))
    backup_conn.row_factory = sqlite3.Row

    # 1. Integrity check
    integrity = backup_conn.execute("PRAGMA integrity_check;").fetchone()[0]
    assert integrity == "ok"

    # 2. Check items table
    items = backup_conn.execute("SELECT * FROM items ORDER BY id ASC;").fetchall()
    assert len(items) == 2
    assert items[0]["name"] == "Kripik Balado"
    assert items[1]["name"] == "Minyak Goreng"

    # 3. Check transactions table
    trans = backup_conn.execute("SELECT * FROM transactions ORDER BY id ASC;").fetchall()
    assert len(trans) == 3
    assert trans[0]["description"] == "Saldo awal"
    assert trans[1]["out_qty"] == 25.0
    assert trans[2]["exp"] == "12/2027"

    backup_conn.close()


def test_main_window_backup_button_flow(tk_root, db_conn, tmp_path):
    item_svc = ItemService(db_conn)
    trans_svc = TransactionService(db_conn)

    win = MainWindow(tk_root, item_service=item_svc, trans_service=trans_svc)

    target_backup_dir = str(tmp_path)

    with patch("tkinter.filedialog.askdirectory", return_value=target_backup_dir), \
         patch("tkinter.messagebox.askyesno", return_value=False) as mock_msg:
        win._on_backup_click()
        assert mock_msg.called
        # Check files created in target directory
        backup_files = list(tmp_path.glob("kartu_stok_backup_*.db"))
        assert len(backup_files) == 1
