from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.auth.models import AuthorizedUser
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import Partner
from app.planning.core.service import CONTEXT


def partner_principal(
    db: Session,
    auth: AuthService,
    secret: str | None,
    *,
    permission: str = "activity.read",
) -> tuple[AuthorizedUser, Partner]:
    actor = auth.principal(
        db,
        secret,
        roles={"PARTENAIRE"},
        forbidden="partner_required",
    )
    if not permissions_for(db, actor).allows(permission):
        raise AuthError(403, "partner_required")
    if not actor.partner_id:
        raise AuthError(403, "partner_required")
    auth.environment_verified(db)
    partner = db.get(Partner, actor.partner_id)
    if not partner or partner.context_id != CONTEXT or not partner.active:
        raise AuthError(403, "partner_required")
    return actor, partner
