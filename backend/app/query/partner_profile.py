from sqlalchemy.orm import Session

from app.controllers.authentication import AuthService
from app.partner_portal.access import partner_principal
from app.planning.core.service import locked_read


def retrieve_partner_profile(auth: AuthService, secret: str | None) -> dict[str, str]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        _actor, partner = partner_principal(db, auth, secret, permission="partner.read")
        return {"id": partner.id, "name": partner.name}
