"""Load the VM application settings from the client's Vault records."""

from __future__ import annotations

import os
import stat
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from sqlalchemy.engine import URL

from app.core.vault_client import VaultAppRoleClient
from app.core.vm_settings import (
    VMSettings,
    load_vm_settings,
)

BOOTSTRAP_PATH = Path("/run/secrets/mjl-vault-bootstrap")
BOOTSTRAP_KEYS = frozenset(
    {
        "VAULT_ADDR",
        "VAULT_MOUNT",
        "VAULT_SECRET_PATH",
        "VAULT_ROLE_ID",
        "VAULT_SECRET_ID",
    }
)


class VMVaultConfigurationError(RuntimeError):
    """The VM configuration could not be safely loaded."""


def read_bootstrap(path: Path = BOOTSTRAP_PATH) -> dict[str, str]:
    """Read the owner-only bootstrap file as data, never as shell syntax."""
    try:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | os.O_NONBLOCK
        descriptor = os.open(path, flags)
        try:
            details = os.fstat(descriptor)
            if not stat.S_ISREG(details.st_mode) or details.st_uid != os.geteuid():
                raise ValueError
            if details.st_mode & 0o077:
                raise ValueError
            with os.fdopen(descriptor, encoding="utf-8", newline="") as stream:
                descriptor = -1
                content = stream.read(16_385)
        finally:
            if descriptor >= 0:
                os.close(descriptor)
        if len(content) > 16_384:
            raise ValueError
        values: dict[str, str] = {}
        for line in content.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if "=" not in stripped:
                raise ValueError
            key, value = (part.strip() for part in stripped.split("=", 1))
            if key not in BOOTSTRAP_KEYS or key in values or not value:
                raise ValueError
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            if not value or any(ord(char) < 32 for char in value):
                raise ValueError
            values[key] = value
        if set(values) != BOOTSTRAP_KEYS:
            raise ValueError
        return values
    except (OSError, UnicodeError, ValueError):
        raise VMVaultConfigurationError("VM Vault bootstrap is invalid") from None


def _text(record: Mapping[str, Any], key: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError
    return value


def _port(record: Mapping[str, Any], key: str) -> int:
    value = record.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError
    return value


def _database_url(record: Mapping[str, Any]) -> str:
    if _text(record, "DB_SCHEMA") != "public":
        raise ValueError
    sslmode = _text(record, "DB_SSLMODE").strip().lower()
    if sslmode != "disable":
        raise ValueError
    url = URL.create(
        "postgresql+psycopg",
        username=_text(record, "DB_USER"),
        password=_text(record, "DB_PASSWORD"),
        host=_text(record, "DB_HOST"),
        port=_port(record, "DB_PORT"),
        database=_text(record, "DB_NAME"),
        query={"sslmode": sslmode},
    )
    return url.render_as_string(hide_password=False)


def _smtp(record: Mapping[str, Any]) -> dict[str, object]:
    tls = _text(record, "MAIL_USE_TLS").strip().lower()
    port = _port(record, "MAIL_PORT")
    # Ministry boolean text on its submission port means STARTTLS, never plaintext.
    security = {"starttls": "starttls", "ssl": "ssl"}.get(tls)
    if tls == "true" and port == 587:
        security = "starttls"
    if security is None:
        raise ValueError
    return {
        "host": _text(record, "MAIL_HOST"),
        "port": port,
        "security": security,
        "username": _text(record, "MAIL_USERNAME"),
        "password": _text(record, "MAIL_PASSWORD"),
        "sender": _text(record, "MAIL_FROM_ADDRESS"),
    }


def _minio(record: Mapping[str, Any]) -> dict[str, object]:
    secure = record.get("MINIO_SECURE")
    if not isinstance(secure, bool) or not secure:
        raise ValueError
    endpoint = _text(record, "MINIO_ENDPOINT")
    if "://" not in endpoint:
        endpoint = "https://" + endpoint
    return {
        "backend": "minio",
        "endpoint": endpoint,
        "bucket": _text(record, "MINIO_BUCKET"),
        "access_key": _text(record, "MINIO_ACCESS_KEY"),
        "secret_key": _text(record, "MINIO_SECRET_KEY"),
        "secure": secure,
    }


def _application(record: Mapping[str, Any]) -> dict[str, object]:
    return {
        "environment": _text(record, "environment"),
        "app_base_url": _text(record, "app_base_url"),
        "auth_key": _text(record, "auth_key"),
    }


def _keycloak(record: Mapping[str, Any]) -> dict[str, object]:
    required = {
        "KEYCLOAK_CLIENT_ID": "client_id",
        "KEYCLOAK_CLIENT_SECRET": "client_secret",
        "KEYCLOAK_REALM": "realm",
        "KEYCLOAK_REDIRECT_URI": "redirect_uri",
        "KEYCLOAK_URL": "url",
    }
    return {target: _text(record, source) for source, target in required.items()}


def load_vm_settings_from_vault(
    bootstrap_path: Path = BOOTSTRAP_PATH,
    *,
    client_factory: Callable[..., VaultAppRoleClient] = VaultAppRoleClient,
) -> VMSettings:
    """Fetch fixed records once and return a fully validated VM settings object."""
    try:
        bootstrap = read_bootstrap(bootstrap_path)
        root = bootstrap["VAULT_SECRET_PATH"]
        with client_factory(
            address=bootstrap["VAULT_ADDR"],
            role_id=bootstrap["VAULT_ROLE_ID"],
            secret_id=bootstrap["VAULT_SECRET_ID"],
            kv_mount=bootstrap["VAULT_MOUNT"],
        ) as vault:
            database = vault.read_kv(root + "/database")
            mail = vault.read_kv(root + "/mail")
            minio = vault.read_kv(root + "/minio")
            keycloak = vault.read_kv(root + "/keycloak")
            application = vault.read_kv(root + "/application")
        return load_vm_settings(
            {
                **_application(application),
                "database_url": _database_url(database),
                "smtp": _smtp(mail),
                "storage": _minio(minio),
                "keycloak": _keycloak(keycloak),
            }
        )
    except VMVaultConfigurationError:
        raise
    except Exception:
        raise VMVaultConfigurationError("VM Vault settings are unavailable") from None
