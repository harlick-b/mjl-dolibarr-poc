from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import Partner
from app.planning.core.service import (
    CONTEXT,
    clean,
    locked_mutation,
    principal,
)
from app.serializers.partners import PartnerUpdate, PartnerWrite, partner_item


def create_partner(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    body: PartnerWrite,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            permission="partner.manage",
            mutation=True,
        )
        now = auth.now(db)
        item = Partner(
            context_id=CONTEXT,
            name=clean(body.name, 200),
            description=body.description,
            active=True,
            creator_id=actor.id,
            created_at=now,
            updated_at=now,
        )
        db.add(item)
        db.flush()
        payload = partner_item(item, actor.role, permissions=permissions_for(db, actor))
        auth.business_audit(
            db,
            "partner.create",
            actor.id,
            item.id,
            {"context_id": CONTEXT, "after": payload},
        )
        return payload


def update_partner(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: PartnerUpdate,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            permission="partner.manage",
            mutation=True,
        )
        item = db.get(Partner, identifier, with_for_update=True)
        if not item or item.context_id != CONTEXT:
            raise AuthError(404, "partner_not_found")
        if (item.name, item.description) != (
            body.expected.name,
            body.expected.description,
        ):
            raise AuthError(409, "partner_stale")
        if (item.name, item.description) != (body.name, body.description):
            before = partner_item(
                item, actor.role, permissions=permissions_for(db, actor)
            )
            item.name, item.description = body.name, body.description
            item.updated_at = auth.now(db)
            after = partner_item(
                item, actor.role, permissions=permissions_for(db, actor)
            )
            auth.business_audit(
                db,
                "partner.update",
                actor.id,
                item.id,
                {"context_id": CONTEXT, "before": before, "after": after},
            )
        return partner_item(item, actor.role, permissions=permissions_for(db, actor))
