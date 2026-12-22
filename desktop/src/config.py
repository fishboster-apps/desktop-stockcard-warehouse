"""Application configuration and environment path resolution."""

import os
import sys
from pathlib import Path

APP_NAME = "KartuStok"
APP_VERSION = "4.0.0"
DEFAULT_DB_FILENAME = "kartu_stok.db"


def get_base_dir() -> Path:
    """Return directory where executable resides (if bundled) or project root containing main.py."""
    if getattr(sys, "frozen", False):
        # Running as compiled binary (PyInstaller .exe)
        return Path(sys.executable).resolve().parent
    # Running from source code (src/config.py -> parent.parent is project root with main.py)
    return Path(__file__).resolve().parent.parent


def get_app_data_dir() -> Path:
    """Return the application base directory where database and data files reside.

    Ensures the directory exists.
    """
    target_dir = get_base_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    return target_dir


def get_db_path() -> Path:
    """Return the path to the SQLite database file.

    Can be overridden via the `STOCK_CARD_DB_PATH` environment variable (e.g. for testing).
    Defaults to the same folder as main.py (dev) or the .exe (production).
    """
    custom_path = os.getenv("STOCK_CARD_DB_PATH")
    if custom_path:
        db_path = Path(custom_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return db_path

    return get_base_dir() / DEFAULT_DB_FILENAME


def get_resource_path(relative_path: str) -> Path:
    """Get absolute path to bundled resource (works in dev and PyInstaller onefile)."""
    if hasattr(sys, "_MEIPASS"):
        # PyInstaller extracts bundled files to sys._MEIPASS
        return Path(sys._MEIPASS) / relative_path
    desktop_root = Path(__file__).resolve().parent.parent
    candidate = desktop_root / relative_path
    if candidate.exists():
        return candidate
    monorepo_candidate = desktop_root.parent / relative_path
    if monorepo_candidate.exists():
        return monorepo_candidate
    return candidate
