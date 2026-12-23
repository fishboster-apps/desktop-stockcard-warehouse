"""HTTP client for communicating with the StockCard Laravel API."""

from typing import Any, Dict, List, Optional
import requests


AUTO_SYNC_TIMEOUT_SECONDS = 10
MANUAL_SYNC_TIMEOUT_SECONDS = 15


class SyncClientError(Exception):
    """Raised when an API request fails due to network or HTTP error."""

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        code: str = "error",
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.retryable = retryable


class SyncClient:
    """Thin wrapper around requests.Session for StockCard v1 API endpoints."""

    def __init__(
        self,
        address: str,
        address_key: str,
        access_token: Optional[str] = None,
        timeout: int = 15,
    ) -> None:
        raw_url = address.strip().rstrip("/")
        if raw_url and "://" not in raw_url:
            raw_url = f"https://{raw_url}"
        self.base_url = raw_url
        self.address_key = address_key
        self.access_token = access_token
        self.timeout = timeout
        self.session = requests.Session()

    def _headers(self, include_auth: bool = False) -> Dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Address-Key": self.address_key,
        }
        if include_auth and self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        return headers

    def _request(
        self,
        method: str,
        path: str,
        *,
        include_auth: bool = False,
        json_body: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            resp = self.session.request(
                method=method,
                url=url,
                headers=self._headers(include_auth=include_auth),
                json=json_body,
                params=params,
                timeout=self.timeout,
            )
        except requests.Timeout as exc:
            raise SyncClientError(
                "Koneksi timeout. Periksa jaringan atau alamat server.",
                code="timeout",
                retryable=True,
            ) from exc
        except requests.ConnectionError as exc:
            raise SyncClientError(
                "Tidak dapat terhubung ke server. Periksa URL/IP atau koneksi internet.",
                code="network",
                retryable=True,
            ) from exc
        except requests.RequestException as exc:
            raise SyncClientError(
                f"Kesalahan jaringan: {exc}",
                code="network",
                retryable=True,
            ) from exc

        if resp.status_code >= 400:
            code, retryable = self._classify_http_status(resp.status_code)
            raise SyncClientError(
                self._format_http_error(resp),
                status_code=resp.status_code,
                code=code,
                retryable=retryable,
            )

        try:
            return resp.json()
        except ValueError as exc:
            raise SyncClientError(
                "Respons server bukan format JSON yang valid.",
                status_code=resp.status_code,
                code="invalid_response",
                retryable=False,
            ) from exc

    @staticmethod
    def _classify_http_status(status_code: int) -> tuple[str, bool]:
        if status_code in (401, 403):
            return ("auth", False)
        if status_code == 422:
            return ("validation", False)
        if status_code == 429:
            return ("rate_limit", True)
        if status_code >= 500:
            return ("server", True)
        return ("http", False)

    @staticmethod
    def _format_http_error(resp: requests.Response) -> str:
        detail = ""
        try:
            data = resp.json()
            if isinstance(data, dict):
                errors = data.get("errors")
                if isinstance(errors, dict) and errors:
                    first_key = next(iter(errors))
                    first_val = errors.get(first_key)
                    if isinstance(first_val, list) and first_val:
                        detail = f"{first_key}: {first_val[0]}"
                if not detail and data.get("message"):
                    detail = str(data["message"])
        except ValueError:
            pass

        if resp.status_code == 401:
            return detail or "Akses ditolak (401): Address Key atau Token tidak valid."
        if resp.status_code == 403:
            return detail or "Akses gudang ditolak (403): Warehouse atau Warehouse Key salah."
        if resp.status_code == 422:
            return detail or "Data tidak valid (422)."
        if resp.status_code == 429:
            return "Server sedang sibuk (429). Data yang sudah terkirim tetap aman; silakan klik Sync lagi beberapa saat untuk melanjutkan sisanya."
        return detail or f"Server mengembalikan error HTTP {resp.status_code}."

    def register(
        self,
        warehouse: str,
        warehouse_key: str,
        username: str,
        password: str,
    ) -> Dict[str, Any]:
        data = self._request(
            "POST",
            "/api/v1/auth/register",
            json_body={
                "warehouse": warehouse,
                "warehouse_key": warehouse_key,
                "username": username,
                "password": password,
            },
        )
        if data.get("access_token"):
            self.access_token = data["access_token"]
        return data

    def login(
        self,
        warehouse: str,
        warehouse_key: str,
        username: str,
        password: str,
    ) -> Dict[str, Any]:
        data = self._request(
            "POST",
            "/api/v1/auth/login",
            json_body={
                "warehouse": warehouse,
                "warehouse_key": warehouse_key,
                "username": username,
                "password": password,
            },
        )
        if data.get("access_token"):
            self.access_token = data["access_token"]
        return data

    def push_batch(
        self,
        items: Optional[List[Dict[str, Any]]] = None,
        transactions: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {}
        if items:
            payload["items"] = items
        if transactions:
            payload["transactions"] = transactions
        return self._request(
            "POST",
            "/api/v1/sync/push",
            include_auth=True,
            json_body=payload,
        )

    def pull_page(
        self,
        since: Optional[str] = None,
        items_page: int = 1,
        transactions_page: int = 1,
        per_page: int = 50,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "items_page": items_page,
            "transactions_page": transactions_page,
            "per_page": per_page,
        }
        if since:
            params["since"] = since
        return self._request(
            "GET",
            "/api/v1/sync/pull",
            include_auth=True,
            params=params,
        )

    def get_warehouse_logs(self, limit: int = 50) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/api/v1/warehouse/logs",
            include_auth=True,
            params={"limit": limit},
        )

    def get_warehouse_users(self) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/api/v1/warehouse/users",
            include_auth=True,
        )

    def get_warehouse_trash(self) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/api/v1/warehouse/trash",
            include_auth=True,
        )

    def restore_warehouse_record(self, record_type: str, record_uuid: str) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/warehouse/restore",
            include_auth=True,
            json_body={"type": record_type, "uuid": record_uuid},
        )

    def create_web_pairing_token(self) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/web-auth/pairing-token",
            include_auth=True,
        )

    def list_web_sessions(self) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/api/v1/web-auth/sessions",
            include_auth=True,
        )

    def revoke_web_session(self, session_id: int) -> Dict[str, Any]:
        return self._request(
            "DELETE",
            f"/api/v1/web-auth/sessions/{session_id}",
            include_auth=True,
        )

    def revoke_all_web_sessions(self) -> Dict[str, Any]:
        return self._request(
            "DELETE",
            "/api/v1/web-auth/sessions",
            include_auth=True,
        )
