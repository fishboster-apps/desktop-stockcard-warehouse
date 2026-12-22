"""Tests for Mumble-style server_profiles repository."""

import pytest

from src.db.connection import init_db
from src.db.profile_repo import (
    create_profile,
    delete_profile,
    get_active_profile,
    get_profile_by_id,
    list_profiles,
    set_active_profile,
    update_profile,
    update_profile_auto_sync,
    update_profile_sync_state,
)


def test_profile_crud_and_active_switching(tmp_path):
    conn = init_db(db_path=tmp_path / "profiles.db")
    try:
        p1 = create_profile(
            conn,
            profile_name="Gudang Utama",
            address="https://api.tokoku.com/",
            address_key="addr-secret-1",
            warehouse="WH-01",
            warehouse_key="wh-secret-1",
            username="admin1",
            is_active=True,
        )
        p2 = create_profile(
            conn,
            profile_name="Gudang Cabang (LAN)",
            address="http://192.168.1.10:8000",
            address_key="addr-secret-2",
            warehouse="WH-02",
            warehouse_key="wh-secret-2",
            username="staff2",
        )

        # Trailing slash stripped on address
        prof1 = get_profile_by_id(conn, p1)
        assert prof1 is not None
        assert prof1["address"] == "https://api.tokoku.com"
        assert prof1["is_active"] == 1

        active = get_active_profile(conn)
        assert active is not None
        assert active["id"] == p1

        # Switch active profile to p2
        assert set_active_profile(conn, p2) is True
        active = get_active_profile(conn)
        assert active is not None
        assert active["id"] == p2
        assert get_profile_by_id(conn, p1)["is_active"] == 0

        # Update sync state
        assert update_profile_sync_state(
            conn, p2, access_token="tok-123", last_sync_at="2026-12-02T08:00:00+00:00"
        ) is True
        prof2 = get_profile_by_id(conn, p2)
        assert prof2["access_token"] == "tok-123"
        assert prof2["last_sync_at"] == "2026-12-02T08:00:00+00:00"

        # Update profile details
        assert update_profile(
            conn,
            p2,
            profile_name="Gudang Cabang Updated",
            address="http://192.168.1.20:8000",
            address_key="addr-secret-2",
            warehouse="WH-02",
            warehouse_key="wh-secret-2",
            username="staff2",
        ) is True
        assert len(list_profiles(conn)) == 2

        # Delete profile
        assert delete_profile(conn, p1) is True
        assert len(list_profiles(conn)) == 1
    finally:
        conn.close()


def test_profile_validation_rejects_empty_fields(tmp_path):
    conn = init_db(db_path=tmp_path / "profiles_val.db")
    try:
        with pytest.raises(ValueError):
            create_profile(
                conn,
                profile_name="   ",
                address="http://localhost:8000",
                address_key="k",
                warehouse="WH-1",
                warehouse_key="wk",
                username="u",
            )
    finally:
        conn.close()


def test_profile_auto_sync_on_save_toggle_persists(tmp_path):
    conn = init_db(db_path=tmp_path / "profiles_autosync.db")
    try:
        pid = create_profile(
            conn,
            profile_name="Gudang Auto",
            address="https://api.tokoku.com",
            address_key="ak",
            warehouse="WH-01",
            warehouse_key="wk",
            username="admin",
            access_token="tok-1",
            is_active=True,
            auto_sync_on_save=False,
        )
        assert get_profile_by_id(conn, pid)["auto_sync_on_save"] == 0

        assert update_profile_auto_sync(conn, pid, True) is True
        assert get_profile_by_id(conn, pid)["auto_sync_on_save"] == 1

        assert update_profile(
            conn,
            pid,
            profile_name="Gudang Auto Renamed",
            address="https://api.tokoku.com",
            address_key="ak",
            warehouse="WH-01",
            warehouse_key="wk",
            username="admin",
            auto_sync_on_save=False,
        ) is True
        assert get_profile_by_id(conn, pid)["auto_sync_on_save"] == 0
    finally:
        conn.close()
