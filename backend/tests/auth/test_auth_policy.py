import pytest


def test_auth_cannot_enable_real_accounts(monkeypatch):
    from app.auth.policy import load_policy

    monkeypatch.setenv("MJL_AUTH_MODE", "synthetic")
    monkeypatch.setenv("MJL_ENVIRONMENT", "production")
    with pytest.raises(ValueError, match="isolated"):
        load_policy("postgresql+psycopg://mjl:secret@postgres/mjl_production")


def test_local_policy_requires_resend_and_loopback_app_configuration(monkeypatch):
    from app.auth.policy import load_policy

    monkeypatch.setenv("MJL_AUTH_MODE", "local")
    monkeypatch.setenv("MJL_ENVIRONMENT", "local-development")
    monkeypatch.setenv("APP_BASE_URL", "http://localhost:5173")
    monkeypatch.setenv("MJL_AUTH_KEY", "a" * 64)
    monkeypatch.setenv("RESEND_API_KEY", "resend-secret")
    monkeypatch.setenv("EMAIL_FROM", "SIGRE <mail@example.com>")
    policy = load_policy("postgresql+psycopg://mjl:secret@postgres/mjl_foundation")

    assert policy and policy.fixture == "local-v1"
    from app.auth.policy import password_valid

    assert not password_valid("Recovered!9", "Recovered!9", policy.password_min)
    assert password_valid("Recovered!94", "Recovered!94", policy.password_min)
    assert policy.mailbox is None
    assert policy.resend_api_key == "resend-secret"
    assert policy.lifecycle_database == "mjl_foundation"

    monkeypatch.setenv("APP_BASE_URL", "https://mjl.example.com")
    with pytest.raises(ValueError, match="local authentication"):
        load_policy("postgresql+psycopg://mjl:secret@postgres/mjl_foundation")

    monkeypatch.setenv("APP_BASE_URL", "http://localhost:5173")
    monkeypatch.setenv("EMAIL_FROM", "not-an-address")
    with pytest.raises(ValueError, match="local authentication"):
        load_policy("postgresql+psycopg://mjl:secret@postgres/mjl_foundation")


def test_staging_policy_requires_explicit_https_demo_configuration(monkeypatch):
    from app.auth.policy import load_policy

    monkeypatch.setenv("MJL_AUTH_MODE", "staging")
    monkeypatch.setenv("MJL_ENVIRONMENT", "demo-staging")
    monkeypatch.setenv("MJL_STAGING_ACK", "non-sensitive-demo-only")
    monkeypatch.setenv("APP_BASE_URL", "https://mjl-demo.onrender.com")
    monkeypatch.setenv("MJL_AUTH_KEY", "b" * 64)
    monkeypatch.setenv("RESEND_API_KEY", "resend-staging-secret")
    monkeypatch.setenv("EMAIL_FROM", "SIGRE Demo <demo@example.com>")

    policy = load_policy(
        "postgresql+psycopg://postgres:secret@pooler.example.com/postgres"
        "?sslmode=require"
    )

    assert policy and policy.fixture == "supabase-staging-v1"
    from app.auth.policy import password_valid

    assert not password_valid("Recovered!9", "Recovered!9", policy.password_min)
    assert password_valid("Recovered!94", "Recovered!94", policy.password_min)
    assert policy.origin == "https://mjl-demo.onrender.com"
    assert policy.secure
    assert policy.cookie_name == "__Host-mjl"
    assert policy.recovery_enabled
    assert policy.lifecycle_database == "postgres"

    monkeypatch.setenv("APP_BASE_URL", "http://mjl-demo.onrender.com")
    with pytest.raises(ValueError, match="staging authentication"):
        load_policy(
            "postgresql+psycopg://postgres:secret@pooler.example.com/postgres"
            "?sslmode=require"
        )

    monkeypatch.setenv("APP_BASE_URL", "https://mjl-demo.onrender.com")
    monkeypatch.delenv("MJL_STAGING_ACK")
    with pytest.raises(ValueError, match="staging authentication"):
        load_policy(
            "postgresql+psycopg://postgres:secret@pooler.example.com/postgres"
            "?sslmode=require"
        )

    monkeypatch.setenv("MJL_STAGING_ACK", "non-sensitive-demo-only")
    with pytest.raises(ValueError, match="staging authentication"):
        load_policy("postgresql+psycopg://postgres:secret@pooler.example.com/postgres")


def test_vm_rehearsal_policy_requires_https_disposable_mailbox_and_acknowledgment(
    monkeypatch,
):
    from app.auth.policy import load_policy

    monkeypatch.setenv("MJL_AUTH_MODE", "vm")
    monkeypatch.setenv("MJL_ENVIRONMENT", "vm-rehearsal")
    monkeypatch.setenv("MJL_VM_ACK", "disposable-rehearsal-only")
    monkeypatch.setenv("APP_BASE_URL", "https://localhost:8443")
    monkeypatch.setenv("MJL_AUTH_KEY", "c" * 64)
    monkeypatch.setenv("MJL_VM_MAILBOX", "/tmp/mjl-vm-mail-auth-policy")
    monkeypatch.setenv("MJL_VM_GATEWAY_IP", "192.168.240.254")

    policy = load_policy(
        "postgresql+psycopg://mjl:secret@postgres:5432/mjl_vm_rehearsal"
    )

    assert policy and policy.fixture == "vm-rehearsal-v1"
    assert policy.origin == "https://localhost:8443"
    assert policy.mailbox.as_posix() == "/tmp/mjl-vm-mail-auth-policy"
    assert policy.resend_api_key is None
    assert policy.lifecycle_database == "mjl_vm_rehearsal"
    assert policy.recovery_enabled
    assert policy.vm_gateway_address == "192.168.240.254"

    with pytest.raises(ValueError, match="VM authentication"):
        load_policy("postgresql+psycopg://mjl:secret@external.example:5432/remote_db")

    monkeypatch.setenv("RESEND_API_KEY", "must-not-be-used-in-rehearsal")
    monkeypatch.setenv("EMAIL_FROM", "MJL <mail@example.com>")
    with pytest.raises(ValueError, match="VM authentication"):
        load_policy("postgresql+psycopg://mjl:secret@postgres:5432/mjl_vm_rehearsal")
    monkeypatch.delenv("RESEND_API_KEY")
    monkeypatch.delenv("EMAIL_FROM")
    monkeypatch.setenv("EMAIL_REPLY_TO", "reply@example.com")
    with pytest.raises(ValueError, match="VM authentication"):
        load_policy("postgresql+psycopg://mjl:secret@postgres:5432/mjl_vm_rehearsal")
    monkeypatch.delenv("EMAIL_REPLY_TO")

    monkeypatch.delenv("MJL_VM_ACK")
    with pytest.raises(ValueError, match="VM authentication"):
        load_policy("postgresql+psycopg://mjl:secret@postgres:5432/mjl_vm_rehearsal")


def test_vm_production_policy_requires_https_and_live_resend_configuration(monkeypatch):
    from app.auth.policy import load_policy

    monkeypatch.setenv("MJL_AUTH_MODE", "vm")
    monkeypatch.setenv("MJL_ENVIRONMENT", "vm-production")
    monkeypatch.setenv("APP_BASE_URL", "https://mjl.example.bj")
    monkeypatch.setenv("MJL_AUTH_KEY", "d" * 64)
    monkeypatch.setenv("RESEND_API_KEY", "resend-production-secret")
    monkeypatch.setenv("EMAIL_FROM", "MJL <connexion@example.bj>")
    monkeypatch.delenv("MJL_VM_MAILBOX", raising=False)
    monkeypatch.setenv("MJL_VM_GATEWAY_IP", "192.168.240.254")

    policy = load_policy("postgresql+psycopg://mjl:secret@postgres:5432/mjl_production")

    assert policy and policy.fixture == "vm-v1"
    assert policy.origin == "https://mjl.example.bj"
    assert policy.mailbox is None
    assert policy.resend_api_key == "resend-production-secret"
    assert policy.email_from == "MJL <connexion@example.bj>"
    assert policy.lifecycle_database == "mjl_production"
    assert policy.recovery_enabled

    monkeypatch.setenv("MJL_ENVIRONMENT", "vm-preprod")
    preprod = load_policy("postgresql+psycopg://mjl:secret@postgres:5432/mjl_preprod")
    assert preprod and preprod.fixture == "vm-v1"
    assert preprod.lifecycle_database == "mjl_preprod"

    monkeypatch.setenv("MJL_ENVIRONMENT", "vm-production")
    monkeypatch.setenv("MJL_VM_MAILBOX", "/tmp/mjl-vm-mail-forbidden")
    with pytest.raises(ValueError, match="VM authentication"):
        load_policy("postgresql+psycopg://mjl:secret@postgres:5432/mjl_production")
    monkeypatch.delenv("MJL_VM_MAILBOX")
    monkeypatch.setenv("MJL_VM_ACK", "disposable-rehearsal-only")
    with pytest.raises(ValueError, match="VM authentication"):
        load_policy("postgresql+psycopg://mjl:secret@postgres:5432/mjl_production")
    monkeypatch.delenv("MJL_VM_ACK")

    monkeypatch.delenv("RESEND_API_KEY")
    with pytest.raises(ValueError, match="VM authentication"):
        load_policy("postgresql+psycopg://mjl:secret@postgres:5432/mjl_production")


def test_synthetic_password_unicode_categories_match_browser():
    from app.auth.policy import password_valid

    assert password_valid("ÉtéLong!2345", "ÉtéLong!2345", 12)
    assert not password_valid("Été!2345678", "Été!2345678", 12)
    assert not password_valid("Ⅷabcdef!234", "Ⅷabcdef!234", 12)
    assert not password_valid("ABCDEFGHI!23", "ABCDEFGHI!23", 12)


def test_real_identity_is_accepted_and_blocks_lossy_downgrade(auth_env):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, text

    from tests.conftest import reset_database_to_revision

    reset_database_to_revision(auth_env.url, "0023_real_mail_accounts")
    engine = create_engine(auth_env.url)
    try:
        with engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO auth_user (id,email,role,state,version) VALUES "
                    "('real-local','person@example.com',"
                    "'ADMIN_PLATEFORME','pending',1)"
                )
            )
        with engine.connect() as db:
            assert (
                db.scalar(text("SELECT email FROM auth_user WHERE id='real-local'"))
                == "person@example.com"
            )
        with pytest.raises(
            RuntimeError, match="Refusing to discard real-account identity data"
        ):
            command.downgrade(Config("alembic.ini"), "0022_partner_documents")
    finally:
        engine.dispose()


def test_account_migration_preserves_existing_unnamed_fixture(auth_env):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, text

    from tests.conftest import reset_database_to_revision

    config = Config("alembic.ini")
    reset_database_to_revision(auth_env.url, "0022_partner_documents")
    engine = create_engine(auth_env.url)
    try:
        with engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO auth_user (id,email,role,state,version) VALUES "
                    "('existing','existing@example.test',"
                    "'AGENT_SAISIE','pending',1)"
                )
            )
        command.upgrade(config, "head")
        with engine.connect() as db:
            row = db.execute(
                text("SELECT email,full_name FROM auth_user WHERE id='existing'")
            ).one()
            assert row == ("existing@example.test", None)
    finally:
        engine.dispose()
