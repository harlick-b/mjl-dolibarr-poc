"""Small AppRole/KV v2 client used by the future VM settings loader.

This module deliberately does not read process environment, files or command
arguments, and it does not alter VM startup. Callers must provide the bootstrap
values in memory and decide how they are delivered.
"""

from __future__ import annotations

from collections.abc import Mapping
from contextlib import AbstractContextManager
from types import TracebackType
from typing import Any, Self
from urllib.parse import urlsplit

import httpx


class VaultClientError(RuntimeError):
    """Safe operator-facing error without Vault responses or credentials."""


class VaultAppRoleClient(AbstractContextManager["VaultAppRoleClient"]):
    """Authenticate once with AppRole and read a KV v2 record.

    The client keeps the token only in memory and performs no automatic retry.
    The injected HTTP client is a test seam; production callers should use the
    default client, which verifies TLS and follows no redirects.
    """

    def __init__(
        self,
        *,
        address: str,
        role_id: str,
        secret_id: str,
        auth_mount: str = "auth/approle",
        kv_mount: str = "secret",
        namespace: str | None = None,
        timeout: float = 10.0,
        max_response_bytes: int = 1_048_576,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = self._validate_address(address)
        self._role_id = self._required_value(role_id, "role_id")
        self._secret_id = self._required_value(secret_id, "secret_id")
        self._auth_mount = self._validate_path(auth_mount, "auth_mount")
        self._kv_mount = self._validate_path(kv_mount, "kv_mount")
        self._namespace = self._optional_header(namespace)
        if timeout <= 0 or timeout > 60:
            raise ValueError("Invalid Vault timeout")
        if max_response_bytes < 1 or max_response_bytes > 16 * 1024 * 1024:
            raise ValueError("Invalid Vault response limit")
        self._max_response_bytes = max_response_bytes
        self._client = client or httpx.Client(
            timeout=timeout,
            follow_redirects=False,
            trust_env=False,
        )
        self._owns_client = client is None
        self._token: str | None = None

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        """Close a client created by this adapter and discard its token."""
        self._token = None
        if self._owns_client:
            self._client.close()

    def read_kv(self, path: str) -> Mapping[str, Any]:
        """Authenticate and return the unwrapped KV v2 ``data.data`` mapping."""
        secret_path = self._validate_path(path, "secret_path")
        if self._token is None:
            self._authenticate()
        response = self._request(
            "GET",
            f"/v1/{self._kv_mount}/data/{secret_path}",
            headers={"X-Vault-Token": self._token or ""},
        )
        body = self._json_object(response)
        data = body.get("data")
        if not isinstance(data, Mapping) or not isinstance(data.get("data"), Mapping):
            raise VaultClientError("Vault returned an invalid secret response")
        return dict(data["data"])

    def _authenticate(self) -> None:
        response = self._request(
            "POST",
            f"/v1/{self._auth_mount}/login",
            json={"role_id": self._role_id, "secret_id": self._secret_id},
        )
        body = self._json_object(response)
        auth = body.get("auth")
        if not isinstance(auth, Mapping) or not isinstance(
            auth.get("client_token"), str
        ):
            raise VaultClientError("Vault returned an invalid authentication response")
        self._token = auth["client_token"]

    def _request(
        self,
        method: str,
        path: str,
        *,
        headers: Mapping[str, str] | None = None,
        json: Mapping[str, str] | None = None,
    ) -> httpx.Response:
        request_headers = {"Accept": "application/json", "Accept-Encoding": "identity"}
        if self._namespace:
            request_headers["X-Vault-Namespace"] = self._namespace
        if headers:
            request_headers.update(headers)
        try:
            with self._client.stream(
                method,
                f"{self._base_url}{path}",
                headers=request_headers,
                json=json,
                follow_redirects=False,
            ) as streamed:
                # Reject compression before HTTPX can expand a small wire payload
                # beyond the response budget during iteration.
                if (
                    streamed.headers.get("content-encoding", "identity").strip().lower()
                    != "identity"
                ):
                    raise VaultClientError(
                        "Vault returned unsupported content encoding"
                    )
                content_length = streamed.headers.get("content-length")
                if (
                    content_length is not None
                    and int(content_length) > self._max_response_bytes
                ):
                    raise VaultClientError(
                        "Vault response exceeded the configured limit"
                    )
                chunks: list[bytes] = []
                size = 0
                for chunk in streamed.iter_bytes():
                    size += len(chunk)
                    if size > self._max_response_bytes:
                        raise VaultClientError(
                            "Vault response exceeded the configured limit"
                        )
                    chunks.append(chunk)
                response = httpx.Response(
                    streamed.status_code,
                    content=b"".join(chunks),
                    request=streamed.request,
                )
            response.raise_for_status()
            return response
        except VaultClientError:
            raise
        except (httpx.HTTPError, ValueError, TypeError):
            raise VaultClientError("Vault request failed") from None

    def _json_object(self, response: httpx.Response) -> Mapping[str, Any]:
        try:
            body = response.json()
        except (ValueError, TypeError):
            raise VaultClientError("Vault returned invalid JSON") from None
        if not isinstance(body, Mapping):
            raise VaultClientError("Vault returned an invalid response")
        return body

    @staticmethod
    def _required_value(value: str, field: str) -> str:
        if not isinstance(value, str) or not value or any(c.isspace() for c in value):
            raise ValueError(f"Invalid Vault {field}")
        return value

    @staticmethod
    def _optional_header(value: str | None) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str) or not value or any(c.isspace() for c in value):
            raise ValueError("Invalid Vault namespace")
        return value

    @staticmethod
    def _validate_address(value: str) -> str:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or any(c.isspace() or ord(c) < 32 for c in value)
        ):
            raise ValueError("Vault address must be an HTTPS origin")
        return value.rstrip("/")

    @staticmethod
    def _validate_path(value: str, field: str) -> str:
        if (
            not isinstance(value, str)
            or not value
            or value.startswith("/")
            or value.endswith("/")
            or "//" in value
            or any(character in value for character in "?#%")
            or any(
                not part.replace("-", "").replace("_", "").replace(".", "").isalnum()
                for part in value.split("/")
            )
            or any(part in {".", ".."} for part in value.split("/"))
            or any(c.isspace() or ord(c) < 32 for c in value)
        ):
            raise ValueError(f"Invalid Vault {field}")
        return value
