from typing import Any

from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthService
from app.partner_portal.access import partner_principal
from app.partner_portal.presentation import activity_detail_data
from app.partner_portal.visibility import visible_activity
from app.planning.core.service import locked_read


def retrieve_partner_activity(
    auth: AuthService, secret: str | None, activity_id: str
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor, partner = partner_principal(db, auth, secret)
        activity, pta, project = visible_activity(db, partner, activity_id)
        return activity_detail_data(
            db, partner, activity, pta, project, rights=permissions_for(db, actor)
        )
