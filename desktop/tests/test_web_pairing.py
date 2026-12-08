"""Unit tests for Desktop Web Pairing (SyncClient + ServerDialog + WebPairingDialog)."""

import sqlite3
import tkinter as tk
from unittest.mock import MagicMock

from src.db.connection import init_db
from src.db.profile_repo import create_profile, set_active_profile, update_profile_sync_state
from src.services.sync_client import SyncClient
from src.ui.server_dialog import ServerDialog, WebPairingDialog


def _mock_response(status_code: int, payload: dict) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload
    return resp


def test_sync_client_web_auth_endpoints() -> None:
    client = SyncClient("https://stok.example.com", "addr-key", access_token="tok-123")
    client.session.request = MagicMock(
        side_effect=[
            _mock_response(201, {"pairing_url": "https://stok.example.com/auth/qr/abc", "expires_at": "2026-12-08T12:15:00Z"}),
            _mock_response(200, {"sessions": [{"id": 7, "device_label": "Android Chrome", "last_active_at": "2026-12-08T12:00:00Z"}]}),
            _mock_response(200, {"message": "Session revoked."}),
            _mock_response(200, {"message": "All web sessions revoked.", "revoked_count": 1}),
        ]
    )

    pair = client.create_web_pairing_token()
    assert pair["pairing_url"].endswith("/auth/qr/abc")

    sessions = client.list_web_sessions()
    assert len(sessions["sessions"]) == 1
    assert sessions["sessions"][0]["id"] == 7

    rev_one = client.revoke_web_session(7)
    assert rev_one["message"] == "Session revoked."

    rev_all = client.revoke_all_web_sessions()
    assert rev_all["revoked_count"] == 1


def test_server_dialog_open_web_button_state_and_qr_render() -> None:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_db(conn)

    root = tk.Tk()
    root.withdraw()

    try:
        # 1. Profile without token -> btn_open_web disabled
        p1 = create_profile(conn, "Gudang A", "https://a.test", "k1", "WH-A", "wk1", "u1")
        set_active_profile(conn, p1)

        dlg = ServerDialog(root, conn)
        assert str(dlg.btn_open_web.cget("state")) == "disabled"
        assert str(dlg.btn_delete_profile.cget("state")) == "normal"
        dlg._on_new_profile()
        assert str(dlg.btn_delete_profile.cget("state")) == "disabled"
        dlg.destroy()

        # 2. Profile with token -> btn_open_web normal
        update_profile_sync_state(conn, p1, access_token="tok-abc")
        dlg2 = ServerDialog(root, conn)
        assert str(dlg2.btn_open_web.cget("state")) == "normal"

        # 3. WebPairingDialog renders QR image without error & disables session buttons when empty
        mock_client = MagicMock(spec=SyncClient)
        mock_client.create_web_pairing_token.return_value = {
            "pairing_url": "https://a.test/auth/qr/" + ("x" * 48),
            "expires_at": "2099-01-01T00:05:00+00:00",
        }
        mock_client.list_web_sessions.return_value = {"sessions": []}

        qr_dlg = WebPairingDialog(dlg2, mock_client, "WH-A")
        assert qr_dlg._qr_photo is not None
        assert qr_dlg.pairing_url.startswith("https://a.test/auth/qr/")
        assert str(qr_dlg.btn_revoke_one.cget("state")) == "disabled"
        assert str(qr_dlg.btn_revoke_all.cget("state")) == "disabled"
        qr_dlg._on_close()
        dlg2.destroy()
    finally:
        root.destroy()
        conn.close()
