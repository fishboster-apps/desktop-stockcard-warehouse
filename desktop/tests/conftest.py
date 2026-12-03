"""Pytest fixtures for testing with SQLite in-memory database and Tkinter UI."""

import os
import sys
import sqlite3
import pytest

# Ensure Tcl/Tk library paths are set for embedded/portable Python environments
base_prefix = sys.base_prefix
tcl_dir = os.path.join(base_prefix, "tcl", "tcl8.6")
tk_dir = os.path.join(base_prefix, "tcl", "tk8.6")
if os.path.exists(tcl_dir) and "TCL_LIBRARY" not in os.environ:
    os.environ["TCL_LIBRARY"] = tcl_dir
if os.path.exists(tk_dir) and "TK_LIBRARY" not in os.environ:
    os.environ["TK_LIBRARY"] = tk_dir

from src.db.connection import init_db


@pytest.fixture
def db_conn():
    """Provide a fresh in-memory SQLite database connection with schema initialized."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    init_db(conn=conn)
    yield conn
    conn.close()


@pytest.fixture(scope="session")
def tk_root():
    """Provide a single hidden Tkinter root window for the entire test session."""
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    yield root
    try:
        root.destroy()
    except Exception:
        pass
