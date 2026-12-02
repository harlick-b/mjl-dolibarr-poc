from sqlalchemy import create_engine, text

from app.core.release_probe import probe_release


def test_release_probe_checks_expected_schema_through_runtime_queries(auth_env):
    engine = create_engine(auth_env.url)
    with engine.connect() as connection:
        expected = connection.scalar(text("SELECT version_num FROM alembic_version"))
        assert expected is not None
        assert probe_release(connection, expected_head=expected) == "ok"


def test_release_probe_rejects_a_different_schema_head(auth_env):
    engine = create_engine(auth_env.url)
    with engine.connect() as connection:
        assert (
            probe_release(connection, expected_head="future_head") == "schema_mismatch"
        )
