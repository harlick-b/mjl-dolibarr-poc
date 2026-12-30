from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.partner_portal.access import partner_principal
from app.partner_portal.visibility import shared_document_conditions, visible_activity
from app.planning.core.models import ActivityDocument
from app.planning.core.service import locked_read


@dataclass(frozen=True)
class PartnerActivityDocumentArtifact:
    content: bytes
    media_type: str
    name: str


def read_partner_activity_document(
    auth: AuthService,
    secret: str | None,
    activity_id: str,
    document_id: str,
    *,
    inline: bool,
) -> PartnerActivityDocumentArtifact:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor, partner = partner_principal(
            db, auth, secret, permission="document.download"
        )
        visible_activity(db, partner, activity_id)
        item = db.scalar(
            select(ActivityDocument).where(
                *shared_document_conditions(activity_id),
                ActivityDocument.id == document_id,
            )
        )
        if not item:
            raise AuthError(404, "portal_resource_not_found")
        if inline and item.media_type not in {"image/jpeg", "image/png"}:
            raise AuthError(422, "document_preview_unsupported")
        auth.audit(
            db,
            "document.preview" if inline else "document.download",
            actor.id,
            item.id,
            details={"activity_id": activity_id, "role": actor.role},
        )
        return PartnerActivityDocumentArtifact(
            content=item.content,
            media_type=item.media_type,
            name=item.display_name,
        )
