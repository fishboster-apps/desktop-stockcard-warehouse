"""Unit tests for config module and path resolutions."""

import os
from pathlib import Path
from src.config import get_base_dir, get_db_path, get_resource_path, get_app_data_dir


def test_get_base_dir():
    base = get_base_dir()
    assert base.exists()
    assert (base / "main.py").exists()


def test_get_db_path_default(monkeypatch):
    monkeypatch.delenv("STOCK_CARD_DB_PATH", raising=False)
    db_path = get_db_path()
    assert db_path.parent == get_base_dir()
    assert db_path.name == "kartu_stok.db"


def test_get_db_path_custom(tmp_path, monkeypatch):
    custom = tmp_path / "custom.db"
    monkeypatch.setenv("STOCK_CARD_DB_PATH", str(custom))
    assert get_db_path() == custom


def test_get_resource_path():
    schema_path = get_resource_path("src/db/schema.sql")
    assert schema_path.exists()

    icon_path = get_resource_path("docs/app_icon.ico")
    assert icon_path.exists()
