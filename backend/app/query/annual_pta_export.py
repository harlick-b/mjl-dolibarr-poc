from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError
from app.planning.core.models import (
    Activity,
    ActivityRevision,
    AnnualPTA,
    Operation,
    Partner,
    Project,
    ReversementDeclaration,
    VirementConfirmation,
    ZeroSpendingDeclaration,
)
from app.planning.core.presentation import annual_metrics_data
from app.planning.core.service import CONTEXT, activity_in_pta, cutoff_value

STATE_LABELS = {
    "amendment_draft": "Modification en préparation",
    "submitted": "Soumise",
    "prevalidated": "Prévalidée",
    "returned_supervisor": "Retournée par le superviseur",
    "returned_validator": "Retournée par le validateur",
    "approved": "Approuvée",
    "closed": "Clôturée",
}
MAX_EXPORT_ROWS = 10_000


@dataclass(frozen=True)
class AnnualPTAExportData:
    pta: AnnualPTA
    project: Project
    partner: Partner
    metrics: dict[str, Any]
    rows: list[dict[str, Any]]


def annual_pta_export_data(
    db: Session, identifier: str, *, submitted_only: bool = False
) -> AnnualPTAExportData:
    pta = db.get(AnnualPTA, identifier)
    if not pta or pta.context_id != CONTEXT:
        raise AuthError(404, "pta_not_found")
    project = db.get(Project, pta.project_id)
    partner = db.get(Partner, project.partner_id) if project else None
    if not project or not partner or project.context_id != CONTEXT:
        raise AuthError(404, "pta_not_found")
    return AnnualPTAExportData(
        pta=pta,
        project=project,
        partner=partner,
        metrics=annual_metrics_data(db, pta, cutoff_value(db, None)),
        rows=current_rows(db, pta, submitted_only=submitted_only),
    )


def current_rows(
    db: Session, pta: AnnualPTA, *, submitted_only: bool = False
) -> list[dict[str, Any]]:
    activities = list(
        db.execute(
            select(
                Activity.id,
                Activity.reference,
                Activity.state,
                Activity.approved_revision_id,
                Activity.closed_at,
            )
            .where(
                Activity.context_id == CONTEXT,
                activity_in_pta(pta),
                Activity.approved_revision_id.is_not(None),
                Activity.state != "withdrawn",
            )
            .order_by(
                (
                    select(ActivityRevision.snapshot["planned_start"].as_string())
                    .where(ActivityRevision.id == Activity.approved_revision_id)
                    .correlate(Activity)
                    .scalar_subquery()
                )
                if submitted_only
                else Activity.planned_start,
                Activity.reference,
                Activity.id,
            )
            .limit(MAX_EXPORT_ROWS + 1)
        )
    )
    if len(activities) > MAX_EXPORT_ROWS:
        raise AuthError(422, "selection_too_large")
    revision_ids = {
        item.approved_revision_id for item in activities if item.approved_revision_id
    }
    revisions = {
        item.id: item
        for item in db.execute(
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
                ActivityRevision.snapshot["allocation"].as_string().label("allocation"),
            ).where(ActivityRevision.id.in_(revision_ids))
        )
    }
    activity_ids = {item.id for item in activities}
    spending_by_activity = {
        item.activity_id: int(item.actual_spent or 0)
        for item in db.execute(
            select(
                Operation.activity_id,
                func.sum(Operation.actual_spent).label("actual_spent"),
            )
            .where(
                Operation.activity_id.in_(activity_ids), Operation.removed_at.is_(None)
            )
            .group_by(Operation.activity_id)
        )
    }
    confirmations = {
        item.activity_id: item
        for item in db.execute(
            select(
                VirementConfirmation.activity_id,
                VirementConfirmation.amount,
                VirementConfirmation.transfer_date,
                VirementConfirmation.revision,
            )
            .where(VirementConfirmation.activity_id.in_(activity_ids))
            .ext(distinct_on(VirementConfirmation.activity_id))
            .order_by(
                VirementConfirmation.activity_id, VirementConfirmation.revision.desc()
            )
        )
    }
    reversements = {
        item.activity_id: item
        for item in db.execute(
            select(
                ReversementDeclaration.activity_id,
                ReversementDeclaration.amount,
                ReversementDeclaration.return_date,
                ReversementDeclaration.revision,
            )
            .where(ReversementDeclaration.activity_id.in_(activity_ids))
            .ext(distinct_on(ReversementDeclaration.activity_id))
            .order_by(
                ReversementDeclaration.activity_id,
                ReversementDeclaration.revision.desc(),
            )
        )
    }
    zero_spending = set(
        db.scalars(
            select(ZeroSpendingDeclaration.activity_id).where(
                ZeroSpendingDeclaration.activity_id.in_(activity_ids),
                ZeroSpendingDeclaration.state == "approved",
            )
        )
    )
    result = []
    for activity in activities:
        revision = revisions.get(activity.approved_revision_id or "")
        if not revision:
            raise AuthError(409, "export_unavailable")
        closed = activity.state == "closed"
        spending = spending_by_activity.get(activity.id, 0) if closed else None
        confirmation = confirmations.get(activity.id) if closed else None
        reversement = reversements.get(activity.id) if closed else None
        required = None
        if closed:
            required = (
                0
                if activity.id in zero_spending
                else max(0, int(revision.allocation) - int(spending or 0))
            )
        result.append(
            {
                "id": activity.id,
                "reference": activity.reference,
                "name": revision.name,
                "revision": revision.revision_number,
                "start": revision.planned_start,
                "end": revision.planned_end,
                "state": STATE_LABELS.get(
                    "approved"
                    if submitted_only and activity.state == "amendment_draft"
                    else activity.state,
                    activity.state,
                ),
                "allocation": revision.allocation,
                "spending": spending,
                "confirmation_amount": confirmation.amount if confirmation else None,
                "confirmation_date": confirmation.transfer_date
                if confirmation
                else None,
                "reversement_required": required,
                "reversement_amount": reversement.amount if reversement else None,
                "reversement_date": reversement.return_date if reversement else None,
                "closed_at": activity.closed_at.isoformat()
                if activity.closed_at
                else None,
            }
        )
    return sorted(
        result,
        key=lambda row: (str(row["start"]), str(row["reference"]), str(row["id"])),
    )
