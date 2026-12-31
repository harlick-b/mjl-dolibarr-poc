import asyncio
import base64
import traceback
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from starlette.requests import Request

from app.auth.client_address import client_address
from app.controllers.authentication import AuthService
from app.core.vm_runtime import open_vm_runtime
from app.core.vm_settings import load_vm_settings
from app.core.vm_vault import load_vm_settings_from_vault
from app.planning.operations.document_storage import (
    MinioActivityDocumentStore,
    MinioPartnerLogoStore,
    PostgresActivityDocumentStore,
    PostgresPartnerLogoStore,
)
from app.xlib.mail import SMTPMailer
from AppMain.asgi import create_app as build_app
from AppMain.vm import create_app, load_settings_from_vault


def settings_payload():
    # Disposable values, never a runtime configuration source.
    return {
        "environment": "vm-preprod",
        "database_url": "postgresql+psycopg://runtime:disposable@postgres:5432/mjl_test_settings?sslmode=disable",
        "app_base_url": "https://app.example.com",
        "auth_key": "a" * 64,
        "storage": {"backend": "postgres"},
        "smtp": {
            "host": "smtp.example.com",
            "port": 587,
            "security": "starttls",
            "username": "mailer",
            "password": "disposable-smtp-password",
            "sender": "SIGRE <noreply@example.com>",
        },
        "keycloak": {
            "client_id": "sigre_backend",
            "client_secret": "disposable-keycloak-secret",
            "realm": "Justice",
            "redirect_uri": "https://app.example.com/api/v1/auth/keycloak/callback",
            "url": "https://authenticate.justice.bj",
        },
    }


def test_vault_values_supply_existing_auth_and_smtp_policy(monkeypatch):
    monkeypatch.setenv("APP_BASE_URL", "https://ignored.example.com")
    monkeypatch.setenv("RESEND_API_KEY", "must-not-be-used")
    settings = load_vm_settings(settings_payload())
    policy = settings.auth_policy()

    assert policy.origin == "https://app.example.com"
    assert policy.secure and policy.recovery_enabled
    assert policy.standard_login_enabled is False
    assert policy.password_min == 12
    assert policy.login_limit == 10
    assert policy.smtp_host == "smtp.example.com"
    assert policy.smtp_port == 587
    assert policy.smtp_security == "starttls"
    assert policy.smtp_password == "disposable-smtp-password"
    assert policy.email_from == "SIGRE <noreply@example.com>"
    assert policy.mailbox is None and policy.resend_api_key is None
    assert policy.lifecycle_database == "mjl_test_settings"
    assert policy.trusted_proxy_address == "192.168.240.254"
    assert make_url(settings.database_url.get_secret_value()).query == {
        "sslmode": "disable"
    }
    assert settings.keycloak.client_id == "sigre_backend"
    assert settings.keycloak.realm == "Justice"
    assert (
        settings.keycloak.client_secret.get_secret_value()
        == "disposable-keycloak-secret"
    )
    request = Request(
        {
            "type": "http",
            "client": ("192.168.240.254", 1234),
            "headers": [(b"x-mjl-client-ip", b"192.0.2.10")],
        }
    )
    assert (
        client_address(request, policy.fixture, policy.trusted_proxy_address)
        == "192.0.2.10"
    )
    # Engine construction and mailer selection do not connect or send mail.
    engine = create_engine(settings.database_url.get_secret_value())
    try:
        auth = AuthService(engine, policy)
        assert isinstance(auth.mail, SMTPMailer)
        assert auth.mail.sender == "SIGRE <noreply@example.com>"
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "auth_key",
    [
        base64.b64encode(bytes(range(32))).decode("ascii"),
        base64.urlsafe_b64encode(bytes([255]) * 32).decode("ascii"),
    ],
)
def test_vm_auth_key_accepts_base64_with_at_least_256_bits(auth_key):
    payload = settings_payload()
    payload["auth_key"] = auth_key

    settings = load_vm_settings(payload)

    assert settings.auth_key.get_secret_value() == auth_key


def test_vm_base64_auth_key_signs_existing_planning_cursor():
    from app.planning.core.service import Cursor

    key_bytes = bytes(range(32))
    payload = settings_payload()
    payload["auth_key"] = base64.b64encode(key_bytes).decode("ascii")
    settings = load_vm_settings(payload)
    cursor = Cursor(
        SimpleNamespace(policy=settings.auth_policy()), "pta", "project", 60
    )

    token = cursor.encode("marker", "next")

    assert cursor.decode(token) == ("marker", "next")


def test_vm_auth_key_rejects_base64_with_less_than_256_bits():
    payload = settings_payload()
    payload["auth_key"] = base64.b64encode(bytes(range(31))).decode("ascii")

    with pytest.raises(ValueError, match="^Invalid VM settings from Vault$"):
        load_vm_settings(payload)


@pytest.mark.parametrize(
    "mail_tls,mail_port,expected_security",
    [
        ("starttls", 587, "starttls"),
        ("true", 587, "starttls"),
        ("ssl", 465, "ssl"),
        ("true", 465, None),
        ("false", 587, None),
    ],
)
@pytest.mark.parametrize("legacy_gateway", [None, "obsolete-gateway-host"])
def test_vault_loader_maps_keycloak_record_without_exposing_secret(
    monkeypatch, mail_tls, mail_port, expected_security, legacy_gateway
):
    class FakeVault:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read_kv(self, path):
            if path.endswith("/database"):
                return {
                    "DB_HOST": "postgres.example.com",
                    "DB_NAME": "mjl",
                    "DB_PASSWORD": "db-password",
                    "DB_PORT": 5432,
                    "DB_SCHEMA": "public",
                    "DB_SSLMODE": "disable",
                    "DB_USER": "mjl-runtime",
                }
            if path.endswith("/mail"):
                return {
                    "MAIL_FROM_ADDRESS": "SIGRE <noreply@example.com>",
                    "MAIL_HOST": "smtp.example.com",
                    "MAIL_PASSWORD": "mail-password",
                    "MAIL_PORT": mail_port,
                    "MAIL_USERNAME": "mailer",
                    "MAIL_USE_TLS": mail_tls,
                }
            if path.endswith("/minio"):
                return {
                    "MINIO_ACCESS_KEY": "minio-access",
                    "MINIO_BUCKET": "mjl-private",
                    "MINIO_ENDPOINT": "minio.example.com",
                    "MINIO_SECRET_KEY": "minio-secret",
                    "MINIO_SECURE": True,
                }
            if path.endswith("/application"):
                return {
                    "environment": "vm-preprod",
                    "app_base_url": "https://app.example.com",
                    "auth_key": "a" * 64,
                    **({"gateway_address": legacy_gateway} if legacy_gateway else {}),
                }
            if path.endswith("/keycloak"):
                return {
                    "KEYCLOAK_CLIENT_ID": "sigre_backend",
                    "KEYCLOAK_CLIENT_SECRET": "keycloak-secret",
                    "KEYCLOAK_REALM": "Justice",
                    "KEYCLOAK_REDIRECT_URI": "https://app.example.com/api/v1/auth/keycloak/callback",
                    "KEYCLOAK_URL": "https://authenticate.justice.bj",
                }
            raise AssertionError(path)

    monkeypatch.setattr(
        "app.core.vm_vault.read_bootstrap",
        lambda *_args: {
            "VAULT_ADDR": "https://vault.example.com",
            "VAULT_MOUNT": "secret",
            "VAULT_SECRET_PATH": "pprod/finex/env",
            "VAULT_ROLE_ID": "role-id",
            "VAULT_SECRET_ID": "secret-id",
        },
    )
    if expected_security is None:
        with pytest.raises(RuntimeError, match="VM Vault settings are unavailable"):
            load_vm_settings_from_vault(client_factory=lambda **_kwargs: FakeVault())
        return
    settings = load_vm_settings_from_vault(client_factory=lambda **_kwargs: FakeVault())
    assert settings.auth_policy().trusted_proxy_address == "192.168.240.254"
    assert settings.auth_policy().smtp_security == expected_security
    assert settings.keycloak.url == "https://authenticate.justice.bj"
    assert settings.keycloak.client_id == "sigre_backend"
    assert "keycloak-secret" not in repr(settings)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("database_url", "not-a-url-with-secret"),
        (
            "database_url",
            "postgresql+psycopg://runtime:secret@public.example.com:5432/db?sslmode=verify-full&sslrootcert=/run/secrets/mjl-postgres-ca.crt",
        ),
        ("app_base_url", "http://app.example.com"),
        ("app_base_url", "https://app.example.com:99999"),
        ("auth_key", "short-secret"),
        ("gateway_address", "127.0.0.1"),
        ("environment", "demo-staging"),
        ("resend_api_key", "forbidden-secret"),
    ],
)
def test_invalid_values_fail_without_echoing_inputs(field, value):
    payload = settings_payload()
    payload[field] = value
    with pytest.raises(ValueError, match="^Invalid VM settings from Vault$") as error:
        load_vm_settings(payload)
    assert value not in "".join(traceback.format_exception(error.value))


@pytest.mark.parametrize("field", ["url", "redirect_uri"])
def test_keycloak_rejects_insecure_url_without_echoing_secret(field):
    payload = settings_payload()
    payload["keycloak"][field] = "http://insecure.example.com"
    with pytest.raises(ValueError, match="^Invalid VM settings from Vault$") as error:
        load_vm_settings(payload)
    rendered = "".join(traceback.format_exception(error.value))
    assert "disposable-keycloak-secret" not in rendered
    assert "http://insecure.example.com" not in rendered


def test_missing_vault_values_do_not_fall_back_to_environment(monkeypatch):
    for name in ("DATABASE_URL", "APP_BASE_URL", "MJL_AUTH_KEY", "SMTP_HOST"):
        monkeypatch.setenv(name, "must-not-be-read")
    with pytest.raises(ValueError, match="Invalid VM settings from Vault"):
        load_vm_settings({})


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("security", "plain"),
        ("port", 65536),
        ("port", "587"),
        ("password", None),
        ("sender", "invalid-address"),
        ("host", "https://smtp.example.com"),
    ],
)
def test_invalid_smtp_settings_fail_before_mailer_creation(field, value):
    payload = settings_payload()
    payload["smtp"][field] = value
    with pytest.raises(ValueError, match="Invalid VM settings from Vault"):
        load_vm_settings(payload)


def test_settings_and_policy_representations_hide_secrets():
    payload = settings_payload()
    settings = load_vm_settings(payload)
    policy = settings.auth_policy()
    for value in (payload["auth_key"], "disposable", "disposable-smtp-password"):
        assert value not in repr(settings)
        assert value not in settings.model_dump_json()
        assert value not in repr(policy)


def test_minio_settings_are_validated_and_keep_credentials_secret():
    payload = settings_payload()
    payload["storage"] = {
        "backend": "minio",
        "endpoint": "https://minio.example.com",
        "bucket": "mjl-private",
        "access_key": "disposable-access",
        "secret_key": "disposable-secret",
        "connect_timeout_seconds": 4.0,
        "read_timeout_seconds": 20.0,
        "max_retries": 1,
    }
    settings = load_vm_settings(payload)
    adapter = settings.storage.minio_settings()
    assert adapter is not None
    assert adapter.endpoint == "https://minio.example.com"
    assert adapter.bucket == "mjl-private"
    assert adapter.connect_timeout_seconds == 4.0
    assert adapter.max_retries == 1
    assert "disposable-access" not in repr(settings)
    assert "disposable-secret" not in settings.model_dump_json()
    assert "disposable-access" not in repr(adapter)
    assert "disposable-secret" not in repr(adapter)


@pytest.mark.parametrize(
    "storage",
    [
        {},
        {"backend": "minio"},
        {
            "backend": "minio",
            "endpoint": "http://minio.example.com",
            "bucket": "mjl-private",
            "access_key": "access",
            "secret_key": "secret",
        },
        {
            "backend": "postgres",
            "endpoint": "https://minio.example.com",
        },
    ],
)
def test_invalid_storage_settings_fail_closed(storage):
    payload = settings_payload()
    payload["storage"] = storage
    with pytest.raises(ValueError, match="^Invalid VM settings from Vault$"):
        load_vm_settings(payload)


@pytest.mark.parametrize("field", ["access_key", "secret_key"])
def test_empty_minio_credentials_are_rejected(field):
    payload = settings_payload()
    payload["storage"] = {
        "backend": "minio",
        "endpoint": "https://minio.example.com",
        "bucket": "mjl-private",
        "access_key": "disposable-access",
        "secret_key": "disposable-secret",
    }
    payload["storage"][field] = ""
    with pytest.raises(ValueError, match="^Invalid VM settings from Vault$"):
        load_vm_settings(payload)


def test_application_selects_shared_minio_storage_without_changing_default(monkeypatch):
    monkeypatch.setenv("MJL_AUTH_MODE", "off")
    monkeypatch.delenv("MJL_FRONTEND_DIRECTORY", raising=False)
    payload = settings_payload()
    payload["storage"] = {
        "backend": "minio",
        "endpoint": "https://minio.example.com",
        "bucket": "mjl-private",
        "access_key": "disposable-access",
        "secret_key": "disposable-secret",
    }
    settings = load_vm_settings(payload)
    app = build_app(
        database_url=settings.database_url.get_secret_value(),
        storage_settings=settings.storage.minio_settings(),
    )
    # Startup constructs clients but neither connects to storage nor queries the DB.
    with TestClient(app):
        documents = app.dependency_overrides[PostgresActivityDocumentStore]()
        logos = app.dependency_overrides[PostgresPartnerLogoStore]()
        assert isinstance(documents, MinioActivityDocumentStore)
        assert isinstance(logos, MinioPartnerLogoStore)
        assert documents.objects is logos.objects
    assert PostgresActivityDocumentStore not in app.dependency_overrides
    assert PostgresPartnerLogoStore not in app.dependency_overrides
    default = build_app(database_url=settings.database_url.get_secret_value())
    with TestClient(default):
        assert PostgresActivityDocumentStore not in default.dependency_overrides
        assert PostgresPartnerLogoStore not in default.dependency_overrides


def test_vm_factory_uses_explicit_settings_and_never_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://wrong:wrong@wrong/db")
    monkeypatch.setenv("MJL_FRONTEND_DIRECTORY", "/must-not-be-mounted")
    monkeypatch.setenv("MJL_SECURITY_LOG_MAX_PER_MINUTE", "invalid")
    payload = settings_payload()
    payload["storage"] = {
        "backend": "minio",
        "endpoint": "https://minio.example.com",
        "bucket": "mjl-private",
        "access_key": "disposable-access",
        "secret_key": "disposable-secret",
    }
    settings = load_vm_settings(payload)

    def reject_frontend_environment(*_args, **_kwargs):
        raise AssertionError("VM factory read frontend environment")

    monkeypatch.setattr("AppMain.asgi.FrontendFiles", reject_frontend_environment)
    monkeypatch.setattr("AppMain.vm.load_settings_from_vault", lambda: settings)
    app = create_app()

    async def exercise_lifespan():
        async with app.router.lifespan_context(app):
            documents = app.dependency_overrides[PostgresActivityDocumentStore]()
            assert isinstance(documents, MinioActivityDocumentStore)
            auth = app.state.auth
            assert auth.engine.url == make_url(settings.database_url.get_secret_value())
            assert auth.policy.origin == "https://app.example.com"
            assert isinstance(auth.mail, SMTPMailer)
            assert auth.mail.host == "smtp.example.com"
            assert auth.security_log.limit == 120
            assert auth.sso.available
            assert auth.sso.resolve_identity is not None
            assert app.state.keycloak.client_id == "sigre_backend"
            assert app.state.keycloak.url == "https://authenticate.justice.bj"

    asyncio.run(exercise_lifespan())
    assert PostgresActivityDocumentStore not in app.dependency_overrides
    with pytest.raises(RuntimeError, match="Vault settings could not be loaded"):
        load_settings_from_vault()


def test_vm_factory_rejects_postgres_file_storage(monkeypatch):
    settings = load_vm_settings(settings_payload())
    monkeypatch.setattr("AppMain.vm.load_settings_from_vault", lambda: settings)
    with pytest.raises(ValueError, match="VM settings require MinIO storage"):
        create_app()


def test_vm_runtime_ignores_security_log_environment(monkeypatch):
    monkeypatch.setenv("MJL_SECURITY_LOG_MAX_PER_MINUTE", "invalid")
    with open_vm_runtime(load_vm_settings(settings_payload())) as auth:
        assert auth.security_log.limit == 120
        assert isinstance(auth.mail, SMTPMailer)


def test_unauthenticated_tls_relay_and_production_use_existing_policy():
    payload = settings_payload()
    payload["environment"] = "vm-production"
    payload["smtp"].update(security="ssl", port=465, username=None, password=None)
    policy = load_vm_settings(payload).auth_policy()
    assert policy.fixture == "vm-v1"
    assert policy.smtp_username is None and policy.smtp_password is None
    assert policy.smtp_security == "ssl" and policy.smtp_port == 465
