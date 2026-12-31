from typing import Any

from sqlalchemy import Date, and_, func, or_, select
from sqlalchemy import cast as sql_cast
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError
from app.planning.core.models import (
    Activity,
    ActivityDocument,
    ActivityDocumentWithdrawal,
    ActivityRevision,
    AnnualPTA,
    Partner,
    Project,
)
from app.planning.core.service import CONTEXT
from app.planning.operations.document_visibility import published_document_condition


def visible_pta(pta_id: Any) -> Any:
    approved_start = sql_cast(
        select(ActivityRevision.snapshot["planned_start"].as_string())
        .where(ActivityRevision.id == Activity.approved_revision_id)
        .scalar_subquery(),
        Date,
    )
    approved_end = sql_cast(
        select(ActivityRevision.snapshot["planned_end"].as_string())
        .where(ActivityRevision.id == Activity.approved_revision_id)
        .scalar_subquery(),
        Date,
    )
    return (
        select(Activity.id)
        .select_from(Activity)
        .join(AnnualPTA, AnnualPTA.id == pta_id)
        .where(
            Activity.context_id == CONTEXT,
            or_(
                Activity.pta_id == pta_id,
                and_(
                    Activity.request_project_id == AnnualPTA.project_id,
                    approved_start <= func.make_date(AnnualPTA.year, 12, 31),
                    approved_end >= func.make_date(AnnualPTA.year, 1, 1),
                ),
            ),
            Activity.approved_revision_id.is_not(None),
            Activity.state != "withdrawn",
        )
        .exists()
    )


def visible_activity(
    db: Session, partner: Partner, activity_id: str
) -> tuple[Activity, AnnualPTA, Project]:
    activity = db.get(Activity, activity_id)
    pta = db.get(AnnualPTA, activity.pta_id) if activity else None
    project = db.get(Project, pta.project_id) if pta else None
    if (
        not activity
        or activity.context_id != CONTEXT
        or not activity.approved_revision_id
        or activity.state == "withdrawn"
        or not pta
        or pta.context_id != CONTEXT
        or not project
        or project.context_id != CONTEXT
        or project.partner_id != partner.id
    ):
        raise AuthError(404, "portal_resource_not_found")
    return activity, pta, project


def shared_document_conditions(activity_id: str) -> tuple[Any, ...]:
    return (
        ActivityDocument.context_id == CONTEXT,
        ActivityDocument.activity_id == activity_id,
        published_document_condition(approved=True),
        ~select(ActivityDocumentWithdrawal.document_id)
        .where(ActivityDocumentWithdrawal.document_id == ActivityDocument.id)
        .exists(),
    )
