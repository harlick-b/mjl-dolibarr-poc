"""Manage a VM command's runtime from already retrieved Vault settings."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.engine import make_url

from app.controllers.authentication import AuthService
from app.core.database import make_engine
from app.core.vm_settings import VMSettings


@contextmanager
def open_vm_runtime(settings: VMSettings) -> Iterator[AuthService]:
    """Open the database runtime without reading process environment values."""
    engine = make_engine(make_url(settings.database_url.get_secret_value()))
    try:
        yield AuthService(engine, settings.auth_policy())
    finally:
        engine.dispose()
