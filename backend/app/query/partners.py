from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import Partner, Project
from app.planning.core.service import CONTEXT, list_rows, principal
from app.serializers.partners import partner_item


def list_partners(
    auth: AuthService, session_id: str | None, limit: int, cursor: str | None
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(
            db,
            auth,
            session_id,
            roles={
                "ADMIN_PLATEFORME",
                "GARDE_DES_SCEAUX",
                "OBSERVATEUR",
                "AGENT_SAISIE",
                "AGENT_VERIFICATEUR",
                "VALIDATEUR_DEFINITIF",
            },
        )
        permissions = permissions_for(db, actor)
        if actor.role != "ADMIN_PLATEFORME" and not permissions.allows("business.read"):
            raise AuthError(403, "business_forbidden")
        result = list_rows(
            db,
            auth,
            Partner,
            "partners/",
            CONTEXT,
            actor.role,
            limit,
            cursor,
            where=(Partner.context_id == CONTEXT,),
            serializer=lambda item, role: partner_item(
                item, role, include_logo_metadata=True, permissions=permissions
            ),
        )
        rows = result["data"]
        assert isinstance(rows, list)
        ids = [row["id"] for row in rows]
        counts = dict(
            db.execute(
                select(Project.partner_id, func.count())
                .where(Project.partner_id.in_(ids), Project.context_id == CONTEXT)
                .group_by(Project.partner_id)
            ).all()
        )
        for row in rows:
            row["project_count"] = counts.get(row["id"], 0)
        return result
