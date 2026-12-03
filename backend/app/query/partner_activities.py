from sqlalchemy import select
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.partner_portal.access import partner_principal
from app.partner_portal.visibility import visible_pta
from app.planning.core.models import Activity, ActivityRevision, AnnualPTA, Project
from app.planning.core.service import CONTEXT, activity_in_pta, cursor_page, locked_read
from app.serializers.partner_activities import partner_activity_item


def list_partner_activities(
    auth: AuthService,
    secret: str | None,
    pta_id: str,
    limit: int,
    token: str | None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        _actor, partner = partner_principal(db, auth, secret)
        pta = db.get(AnnualPTA, pta_id)
        project = db.get(Project, pta.project_id) if pta else None
        if (
            not pta
            or pta.context_id != CONTEXT
            or not project
            or project.partner_id != partner.id
            or not db.scalar(select(visible_pta(pta.id)))
        ):
            raise AuthError(404, "portal_resource_not_found")

        conditions = (
            Activity.context_id == CONTEXT,
            activity_in_pta(pta),
            Activity.approved_revision_id.is_not(None),
            Activity.state != "withdrawn",
        )
        rows, total, next_link, previous_link = cursor_page(
            db,
            auth,
            Activity,
            f"partner-portal/ptas/{pta.id}/activities/",
            pta.id,
            limit,
            token,
            conditions,
        )

        revision_ids = [row.approved_revision_id for row in rows]
        revisions = {
            row.id: row
            for row in db.execute(
                select(
                    ActivityRevision.id,
                    ActivityRevision.revision_number,
                    ActivityRevision.snapshot["name"].as_string().label("name"),
                    ActivityRevision.snapshot["planned_start"]
                    .as_string()
                    .label("planned_start"),
                    ActivityRevision.snapshot["planned_end"]
                    .as_string()
                    .label("planned_end"),
                    ActivityRevision.snapshot["allocation"]
                    .as_string()
                    .label("allocation"),
                ).where(ActivityRevision.id.in_(revision_ids))
            )
        }
        data: list[dict[str, object]] = []
        for row in rows:
            revision = revisions.get(row.approved_revision_id or "")
            if not revision:
                raise AuthError(409, "portal_projection_unavailable")
            data.append(partner_activity_item(row, revision))

        return {
            "object": "list",
            "count": total,
            "data": data,
            "next": next_link,
            "previous": previous_link,
        }
