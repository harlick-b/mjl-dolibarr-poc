import json
import os
import secrets
import subprocess
import uuid
from pathlib import Path
from typing import NamedTuple

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url


class AuthEnvironment(NamedTuple):
    url: str
    mailbox: Path
    config: dict

    def __repr__(self):
        return "AuthEnvironment(<isolated credentials redacted>)"


def reset_database_to_revision(url: str, revision: str) -> None:
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))
        command.upgrade(Config("alembic.ini"), revision)
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def alembic_head() -> str:
    return ScriptDirectory.from_config(Config("alembic.ini")).get_current_head()


@pytest.fixture
def auth_env(monkeypatch, tmp_path):
    base = make_url(os.environ["TEST_DATABASE_URL"])
    assert (base.database or "").startswith("mjl_test_")
    name = "mjl_test_" + uuid.uuid4().hex
    admin = create_engine(base, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"CREATE DATABASE {name}"))
    url = base.set(database=name).render_as_string(hide_password=False)
    mailbox = Path("/tmp/mjl-a1-mail-" + uuid.uuid4().hex)
    config = {
        "fixture": "a1-synthetic-v1",
        "password_min": 12,
        "invitation_seconds": 604800,
        "otp_seconds": 600,
        "otp_attempts": 5,
        "otp_lock_seconds": 600,
        "resend_seconds": 60,
        "resend_max": 3,
        "context_seconds": 900,
        "login_window_seconds": 900,
        "login_limit": 10,
        "ip_window_seconds": 60,
        "ip_limit": 120,
        "concurrent_sessions": "independent-test-only",
        "origin": "http://localhost",
        "key": secrets.token_hex(32),
        "mailbox": str(mailbox),
        "recovery_fixture": "TEST_ONLY",
        "recovery_seconds": 600,
        "recovery_email_window_seconds": 600,
        "recovery_email_limit": 3,
        "recovery_ip_window_seconds": 60,
        "recovery_ip_limit": 20,
        "planning_lifecycle_fixture": "SYNTHETIC_EXECUTION_TEST_ONLY",
    }
    policy_file = tmp_path / "policy.json"
    policy_file.write_text(json.dumps(config))
    monkeypatch.setenv("MJL_AUTH_MODE", "synthetic")
    monkeypatch.setenv("MJL_ENVIRONMENT", "isolated-test")
    monkeypatch.setenv("MJL_AUTH_POLICY_FILE", str(policy_file))
    monkeypatch.setenv("DATABASE_URL", url)
    runtime_user = None
    try:
        command.upgrade(Config("alembic.ini"), "head")
        application_url = url
        if os.environ.get("MJL_TEST_DATABASE_ROLE") == "runtime":
            runtime_user = "mjl_test_runtime_" + uuid.uuid4().hex
            runtime_password = secrets.token_hex(24)
            command_args = ["psql", "--no-psqlrc", "--set=ON_ERROR_STOP=1"]
            if base.host:
                command_args.extend(("--host", base.host))
            if base.port:
                command_args.extend(("--port", str(base.port)))
            if base.username:
                command_args.extend(("--username", base.username))
            command_args.extend(
                (
                    "--dbname",
                    name,
                    f"--set=owner_user={base.username}",
                    f"--set=database_name={name}",
                    f"--set=runtime_user={runtime_user}",
                    f"--set=runtime_password={runtime_password}",
                    "--file=../deploy/vm/provision-runtime-role.sql",
                )
            )
            result = subprocess.run(
                command_args,
                cwd=Path(__file__).resolve().parents[1],
                env={**os.environ, "PGPASSWORD": base.password or ""},
                capture_output=True,
                text=True,
                check=False,
            )
            assert result.returncode == 0, result.stderr
            application_url = base.set(
                database=name,
                username=runtime_user,
                password=runtime_password,
            ).render_as_string(hide_password=False)
            monkeypatch.setenv("DATABASE_URL", application_url)
        yield AuthEnvironment(application_url, mailbox, config)
    finally:
        import shutil

        shutil.rmtree(mailbox, ignore_errors=True)
        if runtime_user:
            owner = create_engine(url)
            with owner.begin() as connection:
                role_exists = connection.scalar(
                    text("SELECT 1 FROM pg_roles WHERE rolname=:name"),
                    {"name": runtime_user},
                )
                if role_exists:
                    connection.execute(text(f'DROP OWNED BY "{runtime_user}"'))
            owner.dispose()
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
            if runtime_user:
                connection.execute(text(f'DROP ROLE IF EXISTS "{runtime_user}"'))
        admin.dispose()
