"""Unit tests for UI helper formatters and parsers."""

import pytest
import tkinter as tk
from tkinter import ttk
from src.ui.helpers import (
    format_number_id,
    parse_number_id,
    format_date_id,
    parse_date_to_iso,
    validate_numeric_input,
    make_numeric_entry,
)


def test_format_number_id():
    assert format_number_id(0) == "0"
    assert format_number_id(0.0) == "0"
    assert format_number_id(1000) == "1.000"
    assert format_number_id(1250000) == "1.250.000"
    assert format_number_id(1250.5) == "1.250,5"
    assert format_number_id(1250.75) == "1.250,75"
    assert format_number_id(-50) == "-50"
    assert format_number_id(-1250.5) == "-1.250,5"


def test_parse_number_id():
    # Indonesian formats
    assert parse_number_id("1.000") == 1000.0
    assert parse_number_id("1.250,5") == 1250.5
    assert parse_number_id("1.000.000") == 1000000.0
    assert parse_number_id("1250,5") == 1250.5
    assert parse_number_id("50") == 50.0
    assert parse_number_id("0") == 0.0

    # Standard formats
    assert parse_number_id("1250.5") == 1250.5
    assert parse_number_id("100") == 100.0

    # Negative values
    assert parse_number_id("-1.250,5") == -1250.5

    # Invalid input
    with pytest.raises(ValueError):
        parse_number_id("")

    with pytest.raises(ValueError):
        parse_number_id("abc")


def test_format_date_id():
    assert format_date_id("2026-11-18") == "18-11-2026"
    assert format_date_id("2026-01-05") == "05-01-2026"
    assert format_date_id("") == ""


def test_parse_date_to_iso():
    assert parse_date_to_iso("18-11-2026") == "2026-11-18"
    assert parse_date_to_iso("18/11/2026") == "2026-11-18"
    assert parse_date_to_iso("2026-11-18") == "2026-11-18"
    assert parse_date_to_iso("5-1-2026") == "2026-01-05"

    with pytest.raises(ValueError):
        parse_date_to_iso("")

    with pytest.raises(ValueError):
        parse_date_to_iso("invalid-date")


def test_validate_numeric_input():
    # Valid non-negative numbers
    assert validate_numeric_input("") is True
    assert validate_numeric_input("0") is True
    assert validate_numeric_input("123") is True
    assert validate_numeric_input("123.5") is True
    assert validate_numeric_input("123,5") is True
    assert validate_numeric_input("123.") is True
    assert validate_numeric_input(".5") is True
    assert validate_numeric_input(",5") is True

    # Invalid non-numeric characters
    assert validate_numeric_input("abc") is False
    assert validate_numeric_input("12a") is False
    assert validate_numeric_input("-5") is False
    assert validate_numeric_input("1.2.3") is False
    assert validate_numeric_input(" ") is False


def test_make_numeric_entry(tk_root):
    entry = ttk.Entry(tk_root)
    make_numeric_entry(entry)
    entry.pack()

    # Valid insertion
    entry.insert(0, "45.75")
    assert entry.get() == "45.75"

    entry.destroy()

