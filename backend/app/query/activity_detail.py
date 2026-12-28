from sqlalchemy.orm import Session

from app.controllers.authentication import AuthService
from app.planning.core.service import activity_item, get_activity, principal


def retrieve_activity(
    auth: AuthService, session_id: str | None, identifier: str
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="business.read")
        item = get_activity(db, identifier, actor=actor, shared=True)
        return activity_item(db, item, actor.role, actor.id, presentation=True)
