"""Explicit VM entry point; Vault retrieval is supplied by the client adapter."""

import sys

from fastapi import FastAPI

from app.core.vm_settings import VMSettings
from app.core.vm_vault import load_vm_settings_from_vault as load_vault_settings
from AppMain.asgi import create_app as build_app


def load_settings_from_vault() -> VMSettings:
    """Load the complete VM configuration from the protected Vault bootstrap."""
    try:
        return load_vault_settings()
    except RuntimeError:
        raise RuntimeError(
            "VM configuration unavailable: Vault settings could not be loaded"
        ) from None


def create_app() -> FastAPI:
    """Uvicorn factory for the VM image; never falls back to environment settings."""
    settings = load_settings_from_vault()
    storage = settings.storage.minio_settings()
    if storage is None:
        raise ValueError("VM settings require MinIO storage")
    return build_app(
        settings.database_url.get_secret_value(),
        storage_settings=storage,
        auth_policy=settings.auth_policy(),
        keycloak_settings=settings.keycloak,
    )


def main() -> int:
    """Validate Vault configuration without starting a server or provisioning data."""
    try:
        load_settings_from_vault()
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
