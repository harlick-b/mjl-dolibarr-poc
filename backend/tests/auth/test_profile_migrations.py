import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from tests.conftest import reset_database_to_revision


def test_profile_migration_round_trip_without_names(auth_env):
    cfg = Config("alembic.ini")
    reset_database_to_revision(auth_env.url, "0024_budget_funding")
    command.upgrade(cfg, "0025_profile_names")
    command.downgrade(cfg, "0024_budget_funding")
    command.upgrade(cfg, "head")


def test_profile_migration_refuses_loss_of_structured_names(auth_env):
    reset_database_to_revision(auth_env.url, "0025_profile_names")
    engine = create_engine(auth_env.url)
    try:
        with engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO auth_user "
                    "(id,email,role,state,first_name,last_name,full_name,version) "
                    "VALUES ('profile','profile@example.test','AGENT_SAISIE',"
                    "'pending','Jean','de Souza','Jean de Souza',1)"
                )
            )
        with pytest.raises(RuntimeError, match="Structured profile names"):
            command.downgrade(Config("alembic.ini"), "0024_budget_funding")
        with engine.connect() as db:
            assert db.execute(
                text("SELECT first_name,last_name FROM auth_user")
            ).one() == ("Jean", "de Souza")
    finally:
        engine.dispose()
