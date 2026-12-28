"""Admission migration preserves predecessor data and refuses lossy downgrade."""

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from tests.conftest import reset_database_to_revision


def test_predecessor_upgrade_preserves_accounts_and_guards_waiting_state(auth_env):
    reset_database_to_revision(auth_env.url, "0063_keycloak_sessions")
    engine = create_engine(auth_env.url)
    try:
        with engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO auth_user(id,email,role,state,password_hash,"
                    "version,auth_type) "
                    "VALUES ('standard','local@example.test','AGENT_SAISIE',"
                    "'active','retained',7,'standard')"
                )
            )
            before = dict(db.execute(text("SELECT * FROM auth_user")).mappings().one())
        command.upgrade(Config("alembic.ini"), "head")
        with engine.connect() as db:
            after = dict(db.execute(text("SELECT * FROM auth_user")).mappings().one())
            assert after.pop("application_access") is True
            assert after == before
        command.downgrade(Config("alembic.ini"), "0063_keycloak_sessions")
        with engine.connect() as db:
            assert (
                dict(db.execute(text("SELECT * FROM auth_user")).mappings().one())
                == before
            )
        command.upgrade(Config("alembic.ini"), "head")
        with engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO auth_user(id,email,role,state,version,auth_type) "
                    "VALUES ('waiting','sso@example.test',NULL,'active',1,'keycloak')"
                )
            )
        with pytest.raises(IntegrityError), engine.begin() as db:
            db.execute(
                text(
                    "UPDATE auth_user SET password_hash='forbidden' WHERE id='waiting'"
                )
            )
        with pytest.raises(
            RuntimeError, match="Refusing to discard application access"
        ):
            command.downgrade(Config("alembic.ini"), "0063_keycloak_sessions")
        with engine.connect() as db:
            assert db.execute(
                text("SELECT role,password_hash FROM auth_user WHERE id='waiting'")
            ).one() == (None, None)
            assert (
                db.scalar(text("SELECT version_num FROM alembic_version"))
                == "0065_vm_attachment_limit"
            )
    finally:
        engine.dispose()
