import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text


def test_user_permissions_upgrade_preserves_identity_and_guards_downgrade(auth_env):
    config = Config("alembic.ini")
    command.downgrade(config, "0067_role_administration")
    engine = create_engine(auth_env.url)
    try:
        with engine.begin() as db:
            db.execute(
                text("""INSERT INTO auth_user
                (id,email,role,state,version,application_access,identity_source)
                VALUES ('migration-user','migration@example.test','AGENT_SAISIE',
                'pending',7,false,'standard')""")
            )
        command.upgrade(config, "head")
        with engine.connect() as db:
            assert db.execute(
                text(
                    "SELECT role,version,permissions_version,application_access,state "
                    "FROM auth_user WHERE id='migration-user'"
                )
            ).one() == ("AGENT_SAISIE", 7, 1, False, "pending")
        command.downgrade(config, "0067_role_administration")
        command.upgrade(config, "head")
        with engine.begin() as db:
            db.execute(
                text(
                    "UPDATE auth_user SET permissions_version=2 "
                    "WHERE id='migration-user'"
                )
            )
        with pytest.raises(RuntimeError, match="Cannot discard"):
            command.downgrade(config, "0067_role_administration")
        with engine.connect() as db:
            assert (
                db.scalar(
                    text(
                        "SELECT permissions_version FROM auth_user "
                        "WHERE id='migration-user'"
                    )
                )
                == 2
            )
            assert (
                db.scalar(text("SELECT version_num FROM alembic_version"))
                == "0072_keycloak_sessions"
            )
    finally:
        engine.dispose()
