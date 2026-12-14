"""Explicit VM entry point; Vault retrieval is supplied by the client adapter."""

import sys

from fastapi import FastAPI

from app.core.vm_settings import VMSettings
from AppMain.asgi import create_app as build_app


def load_settings_from_vault() -> VMSettings:
    """Fail closed until the client's Vault bootstrap adapter is configured."""
    raise RuntimeError("VM configuration unavailable: Vault adapter is not configured")


def create_app() -> FastAPI:
    """Uvicorn factory for the VM image; never falls back to environment settings."""
    return build_app(vm_settings=load_settings_from_vault())


def main() -> int:
    """Fail before opening a listener until the client Vault adapter is ready."""
    try:
        load_settings_from_vault()
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
