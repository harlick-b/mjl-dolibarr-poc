import os
import secrets
import subprocess
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi import Request
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.database import get_session, make_engine
from AppMain.asgi import create_app
from AppMain.settings import database_url


@pytest.fixture
def isolated_url():
    value = os.environ.get("TEST_DATABASE_URL")
    if not value:
        pytest.fail(
            "Integration requires TEST_DATABASE_URL for a disposable mjl_test_ database"
        )
    url = database_url(value)
    assert url.database.startswith("mjl_test_"), "Refuse non-test database"
    return value


@pytest.mark.integration
def test_postgresql_readiness_and_session_rollback(isolated_url):
    app = create_app(isolated_url)
    with TestClient(app) as client:
        # Exercise the actual request dependency's rollback/release, not just Session.
        dependency = get_session(Request({"type": "http", "app": app}))
        session = next(dependency)
        try:
            session.execute(text("SET LOCAL application_name = 'mjl-uncommitted'"))
            assert session.scalar(text("SHOW application_name")) == "mjl-uncommitted"
        finally:
            dependency.close()
        assert app.state.engine.pool.checkedout() == 0
        with Session(app.state.engine) as session:
            assert session.scalar(text("SHOW application_name")) != "mjl-uncommitted"
            assert session.scalar(text("SELECT 1")) == 1
        response = client.get("/api/health/ready")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        assert response.headers["cache-control"] == "no-store"
        assert app.state.engine.pool.checkedout() == 0


@pytest.mark.integration
def test_alembic_repeatable_upgrade_to_head(isolated_url, monkeypatch, alembic_head):
    monkeypatch.setenv("DATABASE_URL", isolated_url)
    root = Path(__file__).resolve().parents[2]
    config = Config(str(root / "alembic.ini"))
    command.current(config)
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    command.current(config, check_heads=True)
    engine = make_engine(database_url(isolated_url))
    try:
        with engine.connect() as connection:
            assert (
                connection.scalar(text("SELECT version_num FROM alembic_version"))
                == alembic_head
            )
            assert set(inspect(connection).get_table_names()) == {
                "alembic_version",
                "auth_user",
                "auth_invitation",
                "auth_otp",
                "auth_context",
                "auth_audit",
                "auth_abuse",
                "auth_recovery",
                "mjl_ownership_context",
                "pta_partner",
                "pta_operation_type",
                "pta_project",
                "pta_annual",
                "pta_activity",
                "pta_operation",
                "pta_subtask",
                "pta_activity_agent_assignment",
                "pta_activity_contributor",
                "pta_activity_revision",
                "pta_activity_revision_decision",
                "pta_funding_request",
                "pta_funding_decision",
                "pta_disbursement_request",
                "pta_disbursement_decision",
                "pta_virement_request",
                "pta_virement_decision",
                "pta_virement_confirmation",
                "pta_reversement_declaration",
                "pta_activity_reminder",
                "pta_activity_assignment_notification",
                "pta_activity_workflow_notification",
                "pta_financial_workflow_notification",
                "pta_activity_document",
                "pta_activity_document_withdrawal",
                "pta_zero_spending_declaration",
                "pta_zero_spending_decision",
            }
            columns = {
                column["name"]
                for column in inspect(connection).get_columns("pta_activity")
            }
            assert {"transfer_id", "placement_year"} <= columns
            operation_columns = {
                column["name"]: column
                for column in inspect(connection).get_columns("pta_operation")
            }
            assert operation_columns["type_id"]["nullable"] is True
    finally:
        engine.dispose()


@pytest.mark.integration
def test_vm_runtime_role_preserves_migration_history(isolated_url, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", isolated_url)
    command.upgrade(Config("alembic.ini"), "head")
    owner_url = make_url(isolated_url)
    runtime_user = "mjl_test_runtime_" + uuid4().hex
    runtime_password = secrets.token_hex(24)
    probe_table = "mjl_runtime_probe_" + uuid4().hex
    command_args = ["psql", "--no-psqlrc", "--set=ON_ERROR_STOP=1"]
    if owner_url.host:
        command_args.extend(("--host", owner_url.host))
    if owner_url.port:
        command_args.extend(("--port", str(owner_url.port)))
    if owner_url.username:
        command_args.extend(("--username", owner_url.username))
    command_args.extend(
        (
            "--dbname",
            owner_url.database or "",
            f"--set=owner_user={owner_url.username}",
            f"--set=database_name={owner_url.database}",
            f"--set=runtime_user={runtime_user}",
            f"--set=runtime_password={runtime_password}",
            "--file=../deploy/vm/provision-runtime-role.sql",
        )
    )
    owner_engine = make_engine(isolated_url)
    runtime_engine = make_engine(
        owner_url.set(username=runtime_user, password=runtime_password)
    )
    try:
        result = subprocess.run(
            command_args,
            cwd=Path(__file__).resolve().parents[2],
            env={**os.environ, "PGPASSWORD": owner_url.password or ""},
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        with owner_engine.begin() as connection:
            connection.execute(text(f'CREATE TABLE "{probe_table}" (id integer)'))

        with runtime_engine.begin() as connection:
            assert connection.scalar(text("SELECT version_num FROM alembic_version"))
            connection.execute(text(f'INSERT INTO "{probe_table}" VALUES (1)'))
            connection.execute(text(f'UPDATE "{probe_table}" SET id=2 WHERE id=1'))
            connection.execute(text(f'DELETE FROM "{probe_table}" WHERE id=2'))

        for statement in (
            "INSERT INTO alembic_version(version_num) VALUES ('forbidden')",
            "UPDATE alembic_version SET version_num=version_num",
            "DELETE FROM alembic_version",
        ):
            with runtime_engine.connect() as connection:
                transaction = connection.begin()
                try:
                    with pytest.raises(DBAPIError) as denied:
                        connection.execute(text(statement))
                finally:
                    transaction.rollback()
            assert denied.value.orig.sqlstate == "42501"
    finally:
        runtime_engine.dispose()
        with owner_engine.begin() as connection:
            connection.execute(text(f'DROP TABLE IF EXISTS "{probe_table}"'))
            role_exists = connection.scalar(
                text("SELECT 1 FROM pg_roles WHERE rolname=:name"),
                {"name": runtime_user},
            )
            if role_exists:
                connection.execute(text(f'DROP OWNED BY "{runtime_user}"'))
                connection.execute(text(f'DROP ROLE "{runtime_user}"'))
        owner_engine.dispose()
