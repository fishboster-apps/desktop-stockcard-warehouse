"""Repository for CRUD operations on Mumble-style server_profiles table."""

import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def _now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_non_empty(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} cannot be empty.")
    return cleaned


def create_profile(
    conn: sqlite3.Connection,
    profile_name: str,
    address: str,
    address_key: str,
    warehouse: str,
    warehouse_key: str,
    username: str,
    access_token: Optional[str] = None,
    is_active: bool = False,
    auto_sync_on_save: bool = False,
    password: Optional[str] = None,
) -> int:
    """Insert a new server profile and return its generated ID."""
    clean_name = _require_non_empty(profile_name, "Profile name")
    clean_addr = _require_non_empty(address, "Address").rstrip("/")
    clean_addr_key = _require_non_empty(address_key, "Address key")
    clean_wh = _require_non_empty(warehouse, "Warehouse")
    clean_wh_key = _require_non_empty(warehouse_key, "Warehouse key")
    clean_user = _require_non_empty(username, "Username")
    now_utc = _now_utc()

    with conn:
        if is_active:
            conn.execute("UPDATE server_profiles SET is_active = 0;")
        cursor = conn.execute(
            """
            INSERT INTO server_profiles (
                profile_name, address, address_key, warehouse, warehouse_key,
                username, password, access_token, is_active, auto_sync_on_save, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                clean_name,
                clean_addr,
                clean_addr_key,
                clean_wh,
                clean_wh_key,
                clean_user,
                password,
                access_token,
                1 if is_active else 0,
                1 if auto_sync_on_save else 0,
                now_utc,
            ),
        )
    return cursor.lastrowid  # type: ignore[return-value]


def update_profile(
    conn: sqlite3.Connection,
    profile_id: int,
    profile_name: str,
    address: str,
    address_key: str,
    warehouse: str,
    warehouse_key: str,
    username: str,
    auto_sync_on_save: Optional[bool] = None,
    password: Optional[str] = None,
) -> bool:
    """Update an existing server profile's connection fields."""
    clean_name = _require_non_empty(profile_name, "Profile name")
    clean_addr = _require_non_empty(address, "Address").rstrip("/")
    clean_addr_key = _require_non_empty(address_key, "Address key")
    clean_wh = _require_non_empty(warehouse, "Warehouse")
    clean_wh_key = _require_non_empty(warehouse_key, "Warehouse key")
    clean_user = _require_non_empty(username, "Username")
    now_utc = _now_utc()

    fields = [
        "profile_name = ?",
        "address = ?",
        "address_key = ?",
        "warehouse = ?",
        "warehouse_key = ?",
        "username = ?",
        "updated_at = ?",
    ]
    params: List[Any] = [
        clean_name,
        clean_addr,
        clean_addr_key,
        clean_wh,
        clean_wh_key,
        clean_user,
        now_utc,
    ]
    if auto_sync_on_save is not None:
        fields.append("auto_sync_on_save = ?")
        params.append(1 if auto_sync_on_save else 0)
    if password is not None:
        fields.append("password = ?")
        params.append(password)
    params.append(profile_id)

    with conn:
        cursor = conn.execute(
            f"UPDATE server_profiles SET {', '.join(fields)} WHERE id = ?",
            tuple(params),
        )
    return cursor.rowcount > 0


def update_profile_auto_sync(
    conn: sqlite3.Connection,
    profile_id: int,
    enabled: bool,
) -> bool:
    """Persist auto_sync_on_save flag for an existing profile."""
    with conn:
        cursor = conn.execute(
            "UPDATE server_profiles SET auto_sync_on_save = ?, updated_at = ? WHERE id = ?",
            (1 if enabled else 0, _now_utc(), profile_id),
        )
    return cursor.rowcount > 0


def delete_profile(conn: sqlite3.Connection, profile_id: int) -> bool:
    """Delete a server profile by ID."""
    with conn:
        cursor = conn.execute("DELETE FROM server_profiles WHERE id = ?", (profile_id,))
    return cursor.rowcount > 0


def list_profiles(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    """Return all saved server profiles ordered by active status then name."""
    rows = conn.execute(
        "SELECT * FROM server_profiles ORDER BY is_active DESC, profile_name ASC"
    ).fetchall()
    return [dict(r) for r in rows]


def get_profile_by_id(conn: sqlite3.Connection, profile_id: int) -> Optional[Dict[str, Any]]:
    """Return a single server profile by ID, or None if not found."""
    row = conn.execute(
        "SELECT * FROM server_profiles WHERE id = ?", (profile_id,)
    ).fetchone()
    return dict(row) if row else None


def get_active_profile(conn: sqlite3.Connection) -> Optional[Dict[str, Any]]:
    """Return the currently active server profile, or None if none is active."""
    row = conn.execute(
        "SELECT * FROM server_profiles WHERE is_active = 1 LIMIT 1"
    ).fetchone()
    return dict(row) if row else None


def set_active_profile(conn: sqlite3.Connection, profile_id: int) -> bool:
    """Set the specified profile as active and deactivate all others atomically."""
    with conn:
        exists = conn.execute(
            "SELECT 1 FROM server_profiles WHERE id = ?", (profile_id,)
        ).fetchone()
        if not exists:
            return False
        conn.execute("UPDATE server_profiles SET is_active = 0;")
        conn.execute(
            "UPDATE server_profiles SET is_active = 1, updated_at = ? WHERE id = ?",
            (_now_utc(), profile_id),
        )
    return True


def update_profile_sync_state(
    conn: sqlite3.Connection,
    profile_id: int,
    access_token: Optional[str] = None,
    last_sync_at: Optional[str] = None,
) -> bool:
    """Update access_token and/or last_sync_at for a profile."""
    fields: List[str] = ["updated_at = ?"]
    params: List[Any] = [_now_utc()]

    if access_token is not None:
        fields.append("access_token = ?")
        params.append(access_token)
    if last_sync_at is not None:
        fields.append("last_sync_at = ?")
        params.append(last_sync_at)

    params.append(profile_id)
    with conn:
        cursor = conn.execute(
            f"UPDATE server_profiles SET {', '.join(fields)} WHERE id = ?",
            tuple(params),
        )
    return cursor.rowcount > 0
