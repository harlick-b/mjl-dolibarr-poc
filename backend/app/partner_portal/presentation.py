from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.permissions import EffectivePermissions
from app.controllers.authentication import AuthError
from app.planning.core.models import (
    Activity,
    ActivityRevision,
    ActivityRevisionDecision,
    AnnualPTA,
    Operation,
    Partner,
    Project,
    ReversementDeclaration,
    Subtask,
    VirementConfirmation,
    VirementRequest,
    ZeroSpendingDeclaration,
)
from app.planning.core.task_hierarchy import (
    activity_progress,
    format_percentage,
    manual_task_progress,
    percentage,
)


def activity_detail_data(
    db: Session,
    partner: Partner,
    activity: Activity,
    pta: AnnualPTA,
    project: Project,
    *,
    rights: EffectivePermissions | None = None,
) -> dict[str, Any]:
    revision = db.get(ActivityRevision, activity.approved_revision_id)
    if not revision or revision.activity_id != activity.id:
        raise AuthError(409, "portal_projection_unavailable")
    snapshot = revision.snapshot
    snapshot_operations = snapshot.get("operations")
    if not isinstance(snapshot_operations, list):
        raise AuthError(409, "portal_projection_unavailable")
    operation_ids = {
        str(row.get("id"))
        for row in snapshot_operations
        if isinstance(row, dict) and row.get("id")
    }
    current_operations = {
        row.id: row
        for row in db.scalars(
            select(Operation).where(
                Operation.activity_id == activity.id, Operation.id.in_(operation_ids)
            )
        )
    }
    child_ids = {
        str(child.get("id"))
        for row in snapshot_operations
        if isinstance(row, dict)
        for child in row.get("subtasks", [])
        if isinstance(child, dict) and child.get("id")
    }
    current_subtasks = {
        row.id: row
        for row in db.scalars(select(Subtask).where(Subtask.id.in_(child_ids)))
    }
    tasks: list[dict[str, Any]] = []
    weighted_progress: list[tuple[int, int]] = []
    progress_available = True
    for row in snapshot_operations:
        if not isinstance(row, dict):
            raise AuthError(409, "portal_projection_unavailable")
        current = current_operations.get(str(row.get("id")))
        subtasks = []
        child_weighted: list[tuple[int, int]] = []
        for child in row.get("subtasks", []):
            if not isinstance(child, dict):
                raise AuthError(409, "portal_projection_unavailable")
            current_child = current_subtasks.get(str(child.get("id")))
            child_progress = manual_task_progress(
                current_child.manual_progress_basis_points if current_child else None,
                completed=bool(current_child and current_child.execution_completed),
                weighted=True,
            )
            assert child_progress is not None
            child_weight = percentage(child.get("weight"), required=True)
            assert child_weight is not None
            child_weighted.append((child_weight, child_progress))
            subtasks.append(
                {
                    "name": str(child.get("name") or ""),
                    "description": str(child.get("description") or ""),
                    "allocation": str(child.get("allocation") or "0"),
                    "weight": child.get("weight"),
                    "planned_start": child.get("planned_start"),
                    "planned_end": child.get("planned_end"),
                    "final_spending": (
                        str(current_child.actual_spent)
                        if activity.state == "closed"
                        and current_child
                        and current_child.actual_spent is not None
                        else None
                    ),
                    "progress": format_percentage(child_progress),
                }
            )
        task_progress = (
            activity_progress(child_weighted)
            if child_weighted
            else manual_task_progress(
                current.manual_progress_basis_points if current else None,
                completed=bool(current and current.execution_completed),
                weighted=row.get("weight") is not None,
            )
        )
        task_weight = percentage(row.get("weight"), required=False)
        if task_weight is None or task_progress is None:
            progress_available = False
        else:
            weighted_progress.append((task_weight, task_progress))
        tasks.append(
            {
                "name": str(row.get("name") or ""),
                "description": str(row.get("description") or ""),
                "allocation": str(row.get("allocation") or "0"),
                "weight": row.get("weight"),
                "planned_start": row.get("planned_start"),
                "planned_end": row.get("planned_end"),
                "final_spending": (
                    str(current.actual_spent)
                    if activity.state == "closed"
                    and current
                    and current.actual_spent is not None
                    else None
                ),
                "progress": format_percentage(task_progress),
                "subtasks": subtasks,
            }
        )
    decision_rows = list(
        db.execute(
            select(ActivityRevisionDecision, ActivityRevision)
            .join(
                ActivityRevision,
                ActivityRevision.id == ActivityRevisionDecision.revision_id,
            )
            .where(
                ActivityRevisionDecision.activity_id == activity.id,
                ActivityRevisionDecision.stage == "validator",
                ActivityRevisionDecision.outcome == "approved",
            )
            .order_by(ActivityRevisionDecision.decided_at)
        )
    )
    decisions = [
        {
            "kind": (
                "transfer"
                if isinstance(item_revision.snapshot.get("transfer"), dict)
                else "initial"
                if index == 0
                else "amendment"
            ),
            "revision": item_revision.revision_number,
            "decided_at": decision.decided_at.isoformat(),
        }
        for index, (decision, item_revision) in enumerate(decision_rows)
    ]
    finance = None
    if activity.state == "closed":
        spending = db.scalar(
            select(func.sum(Operation.actual_spent)).where(
                Operation.activity_id == activity.id, Operation.id.in_(operation_ids)
            )
        )
        if spending is None or activity.closed_at is None:
            raise AuthError(409, "portal_projection_unavailable")
        zero = db.scalar(
            select(ZeroSpendingDeclaration.id).where(
                ZeroSpendingDeclaration.activity_id == activity.id,
                ZeroSpendingDeclaration.state == "approved",
            )
        )
        approved_virements = list(
            db.scalars(
                select(VirementRequest).where(
                    VirementRequest.activity_id == activity.id,
                    VirementRequest.state == "approved",
                )
            )
        )
        approved_virement_ids = {row.id for row in approved_virements}
        latest_confirmations: dict[str, VirementConfirmation] = {}
        if approved_virement_ids:
            for confirmation in db.scalars(
                select(VirementConfirmation)
                .where(VirementConfirmation.request_id.in_(approved_virement_ids))
                .order_by(
                    VirementConfirmation.request_id,
                    VirementConfirmation.revision.desc(),
                )
            ):
                latest_confirmations.setdefault(confirmation.request_id, confirmation)
        exact_confirmations = [
            latest_confirmations[row.id]
            for row in approved_virements
            if row.id in latest_confirmations
            and latest_confirmations[row.id].amount == row.amount
        ]
        if approved_virements and len(exact_confirmations) != len(approved_virements):
            raise AuthError(409, "portal_projection_unavailable")
        reversement = db.scalar(
            select(ReversementDeclaration)
            .where(ReversementDeclaration.activity_id == activity.id)
            .order_by(ReversementDeclaration.revision.desc())
            .limit(1)
        )
        allocation = int(str(snapshot.get("allocation")))
        required = 0 if zero else max(0, allocation - int(spending))
        finance = {
            "approved_allocation": str(allocation),
            "final_spending": str(spending),
            "zero_spending": bool(zero),
            "confirmed_transfer_amount": (
                str(sum(row.amount for row in exact_confirmations))
                if exact_confirmations
                else None
            ),
            "confirmed_transfer_date": (
                max(row.transfer_date for row in exact_confirmations).isoformat()
                if exact_confirmations
                else None
            ),
            "reversement_required": str(required),
            "reversement_amount": str(reversement.amount) if reversement else None,
            "reversement_date": (
                reversement.return_date.isoformat() if reversement else None
            ),
            "closed_at": activity.closed_at.isoformat(),
        }
    result: dict[str, Any] = {
        "id": activity.id,
        "reference": activity.reference,
        "name": str(snapshot.get("name") or ""),
        "description": str(snapshot.get("description") or ""),
        "planned_start": str(snapshot.get("planned_start") or ""),
        "planned_end": str(snapshot.get("planned_end") or ""),
        "allocation": str(snapshot.get("allocation") or "0"),
        "state": "closed" if activity.state == "closed" else "approved",
        "context": {
            "partner": partner.name,
            "project_reference": project.reference,
            "project": project.name,
            "year": pta.year,
        },
        "tasks": tasks,
        "progress": (
            format_percentage(activity_progress(weighted_progress))
            if progress_available
            else None
        ),
        "decisions": decisions,
        "finance": finance,
    }

    if rights is not None:
        if not rights.allows("finance.read"):
            result["finance"] = None
        if not rights.allows("execution.read"):
            result["progress"] = None
        for task in tasks:
            for row in (task, *task["subtasks"]):
                if not rights.allows("expense.read"):
                    row["final_spending"] = None
                if not rights.allows("execution.read"):
                    row["progress"] = None
        if result["finance"] and not rights.allows("expense.read"):
            result["finance"]["final_spending"] = None
    return result
