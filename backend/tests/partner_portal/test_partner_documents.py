def test_partner_document_migration_private_defaults_and_history_guard(monkeypatch):
    import os
    from uuid import uuid4

    import pytest
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url

    base = make_url(os.environ["TEST_DATABASE_URL"])
    assert (base.database or "").startswith("mjl_test_")
    database_name = "mjl_test_" + uuid4().hex
    admin_engine = create_engine(base, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as db:
        db.execute(text(f"CREATE DATABASE {database_name}"))
    url = base.set(database=database_name).render_as_string(hide_password=False)
    migration_engine = create_engine(url)
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config("alembic.ini")
    document_id = str(uuid4())
    try:
        command.upgrade(config, "0021_financial_returns")
        # The migration only reads this historical document row. Foreign resources
        # are deliberately absent so this fixture stays scoped to the schema seam.
        with migration_engine.begin() as db:
            db.execute(text("SET session_replication_role = replica"))
            db.execute(
                text(
                    "INSERT INTO pta_activity_document "
                    "(id, context_id, activity_id, display_name, media_type, "
                    "byte_size, sha256, content, uploaded_by_id, uploaded_at) "
                    "VALUES (:id, '001', :activity_id, 'preuve.png', 'image/png', "
                    "1, :sha256, :content, :user_id, now())"
                ),
                {
                    "id": document_id,
                    "activity_id": str(uuid4()),
                    "sha256": "a" * 64,
                    "content": b"x",
                    "user_id": str(uuid4()),
                },
            )
            db.execute(text("SET session_replication_role = origin"))

        command.upgrade(config, "0022_partner_documents")
        with migration_engine.connect() as db:
            row = db.execute(
                text(
                    "SELECT partner_shared, sharing_version "
                    "FROM pta_activity_document WHERE id=:id"
                ),
                {"id": document_id},
            ).one()
            assert row == (False, 0)

        # Deliberately create used sharing history to exercise the destructive
        # downgrade guard independently from current application eligibility.
        with migration_engine.begin() as db:
            db.execute(text("SET session_replication_role = replica"))
            db.execute(
                text("UPDATE pta_activity_document SET sharing_version=1 WHERE id=:id"),
                {"id": document_id},
            )
            db.execute(text("SET session_replication_role = origin"))
        with pytest.raises(
            RuntimeError, match="Refusing to discard attachment sharing history"
        ):
            command.downgrade(config, "0021_financial_returns")
        with migration_engine.connect() as db:
            assert db.scalar(text("SELECT version_num FROM alembic_version")) == (
                "0022_partner_documents"
            )
    finally:
        migration_engine.dispose()
        with admin_engine.connect() as db:
            db.execute(text(f"DROP DATABASE {database_name} WITH (FORCE)"))
        admin_engine.dispose()
