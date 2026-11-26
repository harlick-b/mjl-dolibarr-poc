import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from tests.auth.test_access import admin as admin_fixture

admin = admin_fixture


def test_profile_migration_round_trip_without_names(auth_env):
    cfg = Config("alembic.ini")
    command.downgrade(cfg, "0024_budget_funding")
    command.upgrade(cfg, "head")


def test_profile_migration_refuses_loss_of_structured_names(admin):
    with admin.app.state.auth.engine.begin() as db:
        db.execute(
            text(
                "UPDATE auth_user SET first_name='Jean', last_name='de Souza', "
                "full_name='Jean de Souza'"
            )
        )
    with pytest.raises(RuntimeError, match="Structured profile names"):
        command.downgrade(Config("alembic.ini"), "0024_budget_funding")
