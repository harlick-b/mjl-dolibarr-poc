from sqlalchemy.orm import Session

from app.controllers.authentication import AuthService
from app.partner_portal.access import partner_principal
from app.planning.core.models import Project
from app.planning.core.service import CONTEXT, list_rows, locked_read
from app.serializers.partner_projects import partner_project_item


def list_partner_projects(
    auth: AuthService,
    secret: str | None,
    limit: int,
    cursor: str | None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor, partner = partner_principal(db, auth, secret, permission="project.read")
        return list_rows(
            db,
            auth,
            Project,
            "partner-portal/projects/",
            partner.id,
            actor.role,
            limit,
            cursor,
            partner_project_item,
            where=(
                Project.context_id == CONTEXT,
                Project.partner_id == partner.id,
            ),
        )
