from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text


def test_split_preserves_explicit_choices_and_does_not_grant_unselected_actions(
    auth_env,
):
    config = Config("alembic.ini")
    command.downgrade(config, "0065_protected_documents")
    engine = create_engine(auth_env.url)
    identifier = str(uuid4())
    try:
        with engine.begin() as db:
            db.execute(
                text("""INSERT INTO auth_user
                (id,email,role,state,version,application_access,identity_source)
                VALUES (:id,'split@example.test','AGENT_SAISIE',
                        'pending',7,false,'standard')
                """),
                {"id": identifier},
            )
            db.execute(
                text("""INSERT INTO auth_permission_exception VALUES
                (:id,'business.read','allow'), (:id,'document.read','deny'),
                (:id,'expense.record','allow')"""),
                {"id": identifier},
            )
            db.execute(
                text(
                    "DELETE FROM auth_role_permission WHERE "
                    "role_id='AGENT_SAISIE' AND "
                    "permission='expense.record'"
                )
            )
        command.upgrade(config, "0066_action_permissions")
        with engine.connect() as db:
            decisions = dict(
                db.execute(
                    text(
                        "SELECT permission,effect FROM "
                        "auth_permission_exception WHERE user_id=:id"
                    ),
                    {"id": identifier},
                ).all()
            )
            assert decisions["finance.read"] == "allow"
            assert decisions["activity.read"] == "allow"
            assert decisions["document.download"] == "deny"
            assert decisions["document.read"] == "deny"
            assert (
                decisions["expense.record"] == decisions["expense.correct"] == "allow"
            )
            assert "business.read" not in decisions
            assert db.execute(
                text(
                    "SELECT version,application_access,state FROM "
                    "auth_user WHERE id=:id"
                ),
                {"id": identifier},
            ).one() == (7, False, "pending")
            assert not db.scalar(
                text(
                    "SELECT count(*) FROM auth_role_permission WHERE "
                    "role_id='AGENT_SAISIE' AND permission IN "
                    "('expense.record','expense.correct')"
                )
            )
        with engine.begin() as db:
            db.execute(
                text(
                    "UPDATE auth_permission_exception SET effect='deny' "
                    "WHERE user_id=:id AND permission='expense.correct'"
                ),
                {"id": identifier},
            )
        with pytest.raises(RuntimeError, match="Refusing to discard split"):
            command.downgrade(config, "0065_protected_documents")
        with engine.connect() as db:
            assert (
                db.scalar(text("SELECT version_num FROM alembic_version"))
                == "0066_action_permissions"
            )
            assert (
                db.scalar(
                    text(
                        "SELECT effect FROM auth_permission_exception "
                        "WHERE user_id=:id AND permission='expense.correct'"
                    ),
                    {"id": identifier},
                )
                == "deny"
            )
    finally:
        engine.dispose()
