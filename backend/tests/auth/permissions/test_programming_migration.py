# ruff: noqa: F401, F811
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.orm import Session

from tests.planning.test_amendments import approved_activity
from tests.planning.test_planning import admin, planning


def test_predecessor_upgrade_preserves_approved_programming_evidence(planning):
    activity, _ = approved_activity(planning)
    engine = planning["auth"].engine
    query = text(
        "SELECT id, revision_id, actor_id, actor_role, stage, outcome, decided_at "
        "FROM pta_activity_revision_decision ORDER BY id"
    )
    with engine.connect() as db:
        before = db.execute(query).all()
    assert len(before) == 2
    config = Config("alembic.ini")
    command.downgrade(config, "0062_permission_foundation")
    command.upgrade(config, "head")
    with Session(engine) as db:
        planning["auth"].environment_verified(db)
        assert db.execute(query).all() == before
    detail = planning["agent"].get(f"/api/v1/activities/{activity['id']}/")
    assert detail.status_code == 200, detail.text
    assert detail.json()["state"] == "approved"
