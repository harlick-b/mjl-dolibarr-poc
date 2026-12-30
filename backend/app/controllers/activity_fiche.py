import hashlib
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.service import get_activity, locked_read, principal
from app.planning.reports.activity_fiche_xlsx import (
    XLSX_MEDIA_TYPE,
    workbook_artifact,
)
from app.query import activity_fiche


@dataclass(frozen=True)
class ActivityFiche:
    content: bytes
    reference: str
    media_type: str
    extension: str


def build_activity_fiche(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
) -> ActivityFiche:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id, permission="activity.export")
        rights = permissions_for(db, actor)
        if not all(
            rights.allows(key)
            for key in ("execution.read", "expense.read", "finance.read")
        ):
            raise AuthError(403, "business_forbidden")
        activity = get_activity(db, identifier, actor=actor, shared=True)
        if not activity.approved_revision_id:
            raise AuthError(409, "fiche_unavailable")
        projection = activity_fiche.projection(
            db,
            activity,
            auth.now(db),
            submitted_only=actor.role_profile in {"GARDE_DES_SCEAUX", "OBSERVATEUR"},
            include_documents=permissions_for(db, actor).allows("document.read"),
        )
        template = activity_fiche.template_projection(projection)
        document = activity_fiche.render_fiche(projection)
        auth.audit(
            db,
            "activity.fiche_generated",
            actor.id,
            activity.id,
            details={
                "role": actor.role,
                "version": activity.version,
                "format": "pdf",
                "byte_size": len(document),
                "sha256": hashlib.sha256(document).hexdigest(),
                "revision_id": projection["revision"].id,
                "row_count": len(projection["operations"]),
                "document_ids": [
                    row.id
                    for row in projection["documents"]
                    if row.id not in projection["document_withdrawals"]
                ],
                "request_count": len(template["requests"]),
                "event_count": len(template["events"]),
                "signatory_count": sum(
                    bool(value) for value in template["signatories"].values()
                ),
                "signatory_ids": template["signatory_ids"],
                "request_ids": [
                    str(row.get("id")) for row in template["requests"] if row.get("id")
                ],
                "event_ids": [
                    str(row.get("id")) for row in template["events"] if row.get("id")
                ],
                "generated_at": str(template["generated_at"]),
            },
        )
        return ActivityFiche(document, activity.reference, "application/pdf", "pdf")


def build_activity_fiche_xlsx(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
) -> ActivityFiche:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id, permission="activity.export")
        rights = permissions_for(db, actor)
        if not all(
            rights.allows(key)
            for key in ("execution.read", "expense.read", "finance.read")
        ):
            raise AuthError(403, "business_forbidden")
        activity = get_activity(db, identifier, actor=actor, shared=True)
        if not activity.approved_revision_id:
            raise AuthError(409, "fiche_unavailable")
        projection = activity_fiche.projection(
            db,
            activity,
            auth.now(db),
            submitted_only=actor.role_profile in {"GARDE_DES_SCEAUX", "OBSERVATEUR"},
            include_documents=permissions_for(db, actor).allows("document.read"),
        )
        template = activity_fiche.template_projection(projection)
        document = workbook_artifact(template)
        auth.audit(
            db,
            "activity.fiche_generated",
            actor.id,
            activity.id,
            details={
                "role": actor.role,
                "version": activity.version,
                "format": "xlsx",
                "byte_size": len(document),
                "sha256": hashlib.sha256(document).hexdigest(),
                "revision_id": projection["revision"].id,
                "row_count": len(projection["operations"]),
                "document_ids": [
                    row.id
                    for row in projection["documents"]
                    if row.id not in projection["document_withdrawals"]
                ],
                "request_count": len(template["requests"]),
                "event_count": len(template["events"]),
                "signatory_count": sum(
                    bool(value) for value in template["signatories"].values()
                ),
                "signatory_ids": template["signatory_ids"],
                "request_ids": [
                    str(row.get("id")) for row in template["requests"] if row.get("id")
                ],
                "event_ids": [
                    str(row.get("id")) for row in template["events"] if row.get("id")
                ],
                "generated_at": str(template["generated_at"]),
            },
        )
        return ActivityFiche(document, activity.reference, XLSX_MEDIA_TYPE, "xlsx")
