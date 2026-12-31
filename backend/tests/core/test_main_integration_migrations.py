"""Preserve the published main schema and data through the shared integration."""
# ruff: noqa: F401, F811

from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.orm import Session

from tests.execution.test_documents import activity, png, submit_activity, upload
from tests.planning.test_planning import admin, planning
from tests.webapi.test_programming_permissions import grant


def test_main_upgrade_preserves_documents_publication_and_permissions(planning):
    item = activity(planning)
    document = upload(planning["agent"], item["id"]).json()
    submit_activity(planning, item)
    grant(planning, "agent", "document.withdraw_own", "deny")
    auth = planning["auth"]
    config = Config("alembic.ini")
    command.downgrade(config, "0068_user_permissions")
    tables = (
        "auth_user",
        "auth_role",
        "auth_role_permission",
        "auth_permission_exception",
        "pta_document_publication",
        "mjl_ownership_context",
    )
    with auth.engine.connect() as db:
        before = {
            table: db.execute(
                text(
                    f"SELECT row_to_json(t)::text FROM {table} t "
                    "ORDER BY row_to_json(t)::text"
                )
            )
            .scalars()
            .all()
            for table in tables
        }
        content = db.scalar(
            text("SELECT content FROM pta_activity_document WHERE id=:id"),
            {"id": document["id"]},
        )
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    with auth.engine.connect() as db:
        after = {
            table: db.execute(
                text(
                    f"SELECT row_to_json(t)::text FROM {table} t "
                    "ORDER BY row_to_json(t)::text"
                )
            )
            .scalars()
            .all()
            for table in tables
        }
        assert after == before
        assert db.execute(
            text(
                "SELECT storage_backend,content FROM pta_activity_document WHERE id=:id"
            ),
            {"id": document["id"]},
        ).one() == ("postgres", content)
    with Session(auth.engine) as db:
        auth.environment_verified(db)
    response = planning["agent"].get(
        f"/api/v1/activities/{item['id']}/documents/{document['id']}/download/"
    )
    assert response.status_code == 200
    assert response.content == png()


def test_following_additive_migration_preserves_account(auth_env, tmp_path):
    """Exercise a later migration without adding a fake production revision."""
    import shutil
    from pathlib import Path

    from sqlalchemy import create_engine

    scripts = tmp_path / "migrations"
    shutil.copytree(Path("migrations"), scripts)
    (scripts / "versions" / "test_future_column.py").write_text(
        "from alembic import op\n"
        "import sqlalchemy as sa\n"
        'revision = "test_future_column"\n'
        'down_revision = "0072_keycloak_sessions"\n'
        "def upgrade():\n"
        '    op.add_column("auth_user", sa.Column("future_note", sa.Text()))\n'
        "def downgrade():\n"
        '    op.drop_column("auth_user", "future_note")\n'
    )
    config = Config("alembic.ini")
    config.set_main_option("script_location", str(scripts))
    engine = create_engine(auth_env.url)
    try:
        with engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO auth_user(id,email,state,version) "
                    "VALUES ('future-account','future@example.test','pending',1)"
                )
            )
        command.upgrade(config, "head")
        command.upgrade(config, "head")
        with engine.connect() as db:
            assert db.execute(
                text(
                    "SELECT email,state,future_note FROM auth_user "
                    "WHERE id='future-account'"
                )
            ).one() == ("future@example.test", "pending", None)
        command.downgrade(config, "0072_keycloak_sessions")
        with engine.connect() as db:
            assert (
                db.scalar(text("SELECT email FROM auth_user WHERE id='future-account'"))
                == "future@example.test"
            )
    finally:
        engine.dispose()


def test_validation_reset_then_context_creates_no_accounts_or_mail(auth_env):
    from fastapi.testclient import TestClient

    from AppMain.asgi import create_app
    from tests.auth.test_auth import messages
    from tests.conftest import reset_database_to_revision

    # auth_env is a newly created, uniquely named disposable PostgreSQL database.
    reset_database_to_revision(auth_env.url, "head")
    with TestClient(create_app(auth_env.url)) as client:
        auth = client.app.state.auth
        auth.policy = auth.policy.model_copy(
            update={"lifecycle_database": auth.engine.url.database}
        )
        auth.provision_context("test-operator", "Rehearse empty validation cutover")
        auth.provision_context("test-operator", "Repeat without duplicate context")
        with auth.engine.connect() as db:
            assert db.scalar(text("SELECT count(*) FROM mjl_ownership_context")) == 1
            assert db.scalar(text("SELECT count(*) FROM auth_user")) == 0
            assert db.scalar(text("SELECT count(*) FROM auth_invitation")) == 0
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM auth_audit "
                        "WHERE action='ownership_context.provisioned'"
                    )
                )
                == 1
            )
        assert messages(auth_env.mailbox) == []
