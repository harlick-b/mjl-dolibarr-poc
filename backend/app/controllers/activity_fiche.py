from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.planning.core.service import get_activity, locked_read, principal
from app.query import activity_fiche


@dataclass(frozen=True)
class ActivityFiche:
    content: bytes
    reference: str


def build_activity_fiche(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
) -> ActivityFiche:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id)
        activity = get_activity(db, identifier, actor=actor, shared=True)
        if not activity.approved_revision_id:
            raise AuthError(409, "fiche_unavailable")
        document = activity_fiche.render_fiche(
            activity_fiche.projection(db, activity, auth.now(db))
        )
        auth.audit(
            db,
            "activity.fiche_generated",
            actor.id,
            activity.id,
            details={"role": actor.role, "version": activity.version},
        )
        return ActivityFiche(document, activity.reference)
