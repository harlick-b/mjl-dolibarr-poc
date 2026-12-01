from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError
from app.planning.core.models import (
    Activity,
    ActivityDocument,
    ActivityDocumentWithdrawal,
    AnnualPTA,
    Partner,
    Project,
)
from app.planning.core.service import CONTEXT


def visible_pta(pta_id: Any) -> Any:
    return (
        select(Activity.id)
        .where(
            Activity.context_id == CONTEXT,
            Activity.pta_id == pta_id,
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
        ActivityDocument.partner_shared.is_(True),
        ~select(ActivityDocumentWithdrawal.document_id)
        .where(ActivityDocumentWithdrawal.document_id == ActivityDocument.id)
        .exists(),
    )
