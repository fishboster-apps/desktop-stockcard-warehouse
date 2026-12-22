"""Unit tests for SyncClient HTTP wrapper."""

from unittest.mock import MagicMock, patch
import pytest
import requests

from src.services.sync_client import SyncClient, SyncClientError


def _mock_response(status_code: int, json_data: dict) -> MagicMock:
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data
    return resp


def test_register_and_login_set_access_token():
    client = SyncClient("https://api.example.com/", "addr-key")

    with patch.object(
        client.session,
        "request",
        return_value=_mock_response(201, {"access_token": "tok-reg", "user": {"username": "budi"}}),
    ) as mock_req:
        res = client.register("WH-01", "wh-key", "budi", "secret123")
        assert res["access_token"] == "tok-reg"
        assert client.access_token == "tok-reg"
        assert mock_req.call_args.kwargs["url"] == "https://api.example.com/api/v1/auth/register"

    with patch.object(
        client.session,
        "request",
        return_value=_mock_response(200, {"access_token": "tok-login"}),
    ):
        res = client.login("WH-01", "wh-key", "budi", "secret123")
        assert res["access_token"] == "tok-login"
        assert client.access_token == "tok-login"


def test_push_and_pull_send_auth_and_address_headers():
    client = SyncClient("http://192.168.1.10:8000", "addr-key", access_token="tok-1")

    with patch.object(
        client.session,
        "request",
        return_value=_mock_response(200, {"synced_item_uuids": ["u1"], "synced_transaction_uuids": []}),
    ) as mock_req:
        res = client.push_batch(items=[{"uuid": "u1"}])
        assert res["synced_item_uuids"] == ["u1"]
        headers = mock_req.call_args.kwargs["headers"]
        assert headers["X-Address-Key"] == "addr-key"
        assert headers["Authorization"] == "Bearer tok-1"

    with patch.object(
        client.session,
        "request",
        return_value=_mock_response(200, {"items": [], "transactions": [], "has_more": False}),
    ) as mock_req:
        res = client.pull_page(since="2026-12-03T00:00:00Z", per_page=50)
        assert res["has_more"] is False
        assert mock_req.call_args.kwargs["params"]["since"] == "2026-12-03T00:00:00Z"


def test_http_and_network_errors_raise_sync_client_error():
    client = SyncClient("http://localhost:8000", "bad-key")

    with patch.object(
        client.session,
        "request",
        return_value=_mock_response(401, {"message": "Invalid or missing address key."}),
    ):
        with pytest.raises(SyncClientError) as exc_info:
            client.login("WH-01", "wk", "u", "p")
        assert exc_info.value.status_code == 401

    with patch.object(client.session, "request", side_effect=requests.Timeout("timed out")):
        with pytest.raises(SyncClientError, match="timeout"):
            client.pull_page()


def test_timeout_constants_and_error_classification():
    from src.services.sync_client import AUTO_SYNC_TIMEOUT_SECONDS, MANUAL_SYNC_TIMEOUT_SECONDS

    assert AUTO_SYNC_TIMEOUT_SECONDS == 10
    assert MANUAL_SYNC_TIMEOUT_SECONDS == 15

    client = SyncClient("http://localhost:8000", "ak", access_token="tok", timeout=AUTO_SYNC_TIMEOUT_SECONDS)
    with patch.object(
        client.session,
        "request",
        return_value=_mock_response(200, {"items": [], "transactions": [], "has_more": False}),
    ) as mock_req:
        client.pull_page()
        assert mock_req.call_args.kwargs["timeout"] == 10

    with patch.object(
        client.session,
        "request",
        return_value=_mock_response(422, {"message": "Invalid", "errors": {"items.0.name": ["Required."]}}),
    ):
        with pytest.raises(SyncClientError) as exc_info:
            client.push_batch(items=[{"uuid": "u1"}])
        assert exc_info.value.code == "validation"
        assert exc_info.value.retryable is False
        assert "items.0.name" in str(exc_info.value)

    with patch.object(
        client.session,
        "request",
        return_value=_mock_response(429, {"message": "Too many requests"}),
    ):
        with pytest.raises(SyncClientError) as exc_info:
            client.pull_page()
        assert exc_info.value.code == "rate_limit"
        assert exc_info.value.retryable is True

    with patch.object(client.session, "request", side_effect=requests.Timeout("timed out")):
        with pytest.raises(SyncClientError) as exc_info:
            client.pull_page()
        assert exc_info.value.code == "timeout"
        assert exc_info.value.retryable is True
