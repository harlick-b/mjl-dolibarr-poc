from uuid import uuid4

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, text

from app.auth.models import Base
from app.auth.permissions import CATALOGUE


def test_predecessor_upgrade_preserves_accounts_and_seeds_historical_defaults(auth_env):
    cfg = Config("alembic.ini")
    command.downgrade(cfg, "0061_application_access")
    engine = create_engine(auth_env.url)
    user_id = str(uuid4())
    try:
        with engine.begin() as db:
            db.execute(
                text("""INSERT INTO auth_user
                (id,email,role,state,version,application_access,identity_source)
                VALUES (:id,'permission-migration@example.test',
                        'AGENT_SAISIE','pending',4,false,'standard')"""),
                {"id": user_id},
            )
        command.upgrade(cfg, "head")
        with engine.connect() as db:
            assert tuple(
                db.execute(
                    text(
                        "SELECT role,version,application_access,state "
                        "FROM auth_user WHERE id=:id"
                    ),
                    {"id": user_id},
                ).one()
            ) == ("AGENT_SAISIE", 4, False, "pending")
            grants = set(
                db.scalars(
                    text(
                        "SELECT permission FROM auth_role_permission WHERE "
                        "role_id='AGENT_SAISIE'"
                    )
                )
            )
            assert {"partner.read", "planning.edit", "repayment.declare"} <= grants
            assert "planning.approve" not in grants
            assert "roles.manage" not in grants
            assert (
                db.scalar(text("SELECT count(*) FROM auth_permission_exception")) == 0
            )
            # Frozen migration data and the runtime catalogue must not drift.
            assert set(
                db.execute(text("SELECT role_id,permission FROM auth_role_permission"))
            ) == {
                (profile, key)
                for key, action in CATALOGUE.items()
                for profile in action.defaults
            }
            owned = {
                "auth_user",
                "auth_role",
                "auth_role_permission",
                "auth_permission_exception",
            }
            context = MigrationContext.configure(
                db,
                opts={
                    "include_object": lambda obj, name, kind, reflected, other: (
                        kind != "table" or name in owned
                    ),
                },
            )
            assert compare_metadata(context, Base.metadata) == []

        with engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO auth_permission_exception VALUES "
                    "(:id,'partner.read','deny')"
                ),
                {"id": user_id},
            )
        with pytest.raises(RuntimeError, match="individual permission decisions"):
            command.downgrade(cfg, "0061_application_access")
        with engine.begin() as db:
            db.execute(
                text("DELETE FROM auth_permission_exception WHERE user_id=:id"),
                {"id": user_id},
            )
            db.execute(
                text(
                    "DELETE FROM auth_role_permission WHERE role_id='AGENT_SAISIE' AND "
                    "permission='partner.read'"
                )
            )
        with pytest.raises(
            RuntimeError,
            match="role.*individual permission decisions|role permission decisions",
        ):
            command.downgrade(cfg, "0061_application_access")
    finally:
        engine.dispose()
