# ruff: noqa: F401, F811
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.orm import Session

from tests.execution.test_virement import approved_disbursement
from tests.planning.test_planning import admin, planning


def test_predecessor_upgrade_preserves_financial_decisions(planning):
    activity, request = approved_disbursement(planning)
    engine = planning["auth"].engine
    query = text(
        "SELECT id, request_id, actor_id, actor_role, stage, outcome, decided_at "
        "FROM pta_disbursement_decision ORDER BY id"
    )
    with engine.connect() as db:
        before = db.execute(query).all()
    assert len(before) == 2
    config = Config("alembic.ini")
    command.downgrade(config, "0063_programming_permissions")
    command.upgrade(config, "head")
    with Session(engine) as db:
        planning["auth"].environment_verified(db)
        assert db.execute(query).all() == before
    response = planning["agent"].get(
        f"/api/v1/activities/{activity['id']}/disbursement-requests/{request['id']}/"
    )
    assert response.status_code == 200, response.text
    assert response.json()["state"] == "approved"
