from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.partner_portal.access import partner_principal
from app.partner_portal.visibility import visible_pta
from app.planning.core.models import AnnualPTA, Project
from app.planning.core.presentation import annual_metrics_data
from app.planning.core.service import CONTEXT, cutoff_value, list_rows, locked_read
from app.serializers.partner_ptas import partner_pta_item


def list_partner_ptas(
    auth: AuthService,
    secret: str | None,
    project_id: str,
    limit: int,
    cursor: str | None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor, partner = partner_principal(db, auth, secret, permission="pta.read")
        project = db.get(Project, project_id)
        if (
            not project
            or project.context_id != CONTEXT
            or project.partner_id != partner.id
        ):
            raise AuthError(404, "portal_resource_not_found")
        rights = permissions_for(db, actor)
        cutoff = cutoff_value(db, None)
        return list_rows(
            db,
            auth,
            AnnualPTA,
            f"partner-portal/projects/{project.id}/ptas/",
            project.id,
            actor.role,
            limit,
            cursor,
            lambda item, _role: partner_pta_item(
                item,
                annual_metrics_data(
                    db,
                    item,
                    cutoff,
                    physical=rights.allows("execution.read"),
                    financial=rights.allows("expense.read"),
                ),
            ),
            where=(
                AnnualPTA.context_id == CONTEXT,
                AnnualPTA.project_id == project.id,
                visible_pta(AnnualPTA.id),
            ),
        )
