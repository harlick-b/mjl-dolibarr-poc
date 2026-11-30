from typing import Any

from sqlalchemy.orm import Session

from app.auth.service import AuthService
from app.planning.core.service import get_activity, principal
from app.planning.operations.execution import execution_detail


def retrieve_activity_execution(
    auth: AuthService, session_id: str | None, identifier: str
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id)
        item = get_activity(db, identifier, actor=actor, shared=True)
        return execution_detail(db, item, actor.role, actor.id)
