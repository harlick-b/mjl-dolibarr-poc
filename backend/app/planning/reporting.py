"""Exact current-Activity facts shared by consolidated Dashboard projections."""

from collections import defaultdict
from datetime import date
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.planning.core.models import (
    Activity,
    ActivityRevision,
    ActivityRevisionDecision,
    DisbursementRequest,
    Operation,
    ReversementDeclaration,
    Subtask,
    VirementConfirmation,
    VirementRequest,
    ZeroSpendingDeclaration,
)
from app.planning.core.task_hierarchy import (
    activity_progress,
    manual_task_progress,
    percentage,
)
from app.planning.operations.execution import current_reversement_statuses

MONEY_KEYS = (
    "approved_budget",
    "authorized_disbursements",
    "authorized_transfers",
    "confirmed_transfers",
    "recorded_spending",
    "accepted_spending",
    "pending_returns",
    "completed_returns",
)


def amount(
    value: int | None,
    *,
    known: int | None = None,
    expected: int | None = None,
    reason: str = "missing_task_spending",
) -> dict[str, Any]:
    complete = known == expected
    return {
        "value": str(value) if value is not None else None,
        "availability": "complete"
        if complete
        else "partial"
        if known
        else "unavailable",
        "reason": None if complete else reason,
        **(
            {"coverage": {"unit": "task", "known": known, "expected": expected}}
            if expected is not None
            else {}
        ),
    }


def unavailable(reason: str) -> dict[str, Any]:
    return {"value": None, "availability": "unavailable", "reason": reason}


def activity_facts(
    db: Session,
    items: list[Activity],
    today: date,
) -> list[dict[str, Any]]:
    ids = [item.id for item in items]
    if not ids:
        return []
    revisions = {
        r.id: r
        for r in db.scalars(
            select(ActivityRevision).where(
                ActivityRevision.id.in_([item.approved_revision_id for item in items])
            )
        )
    }
    tasks: dict[str, list[Operation]] = defaultdict(list)
    for task in db.scalars(
        select(Operation).where(
            Operation.activity_id.in_(ids), Operation.removed_at.is_(None)
        )
    ):
        tasks[task.activity_id].append(task)
    children = {
        child.id: child
        for child in db.scalars(
            select(Subtask).where(
                Subtask.activity_id.in_(ids), Subtask.removed_at.is_(None)
            )
        )
    }
    transfers = set(
        db.scalars(
            select(ActivityRevision.activity_id)
            .join(
                ActivityRevisionDecision,
                ActivityRevisionDecision.revision_id == ActivityRevision.id,
            )
            .where(
                ActivityRevision.activity_id.in_(ids),
                ActivityRevision.snapshot.has_key("transfer"),
                ActivityRevisionDecision.stage == "validator",
                ActivityRevisionDecision.outcome == "approved",
            )
        )
    )
    sources: dict[str, list[DisbursementRequest]] = defaultdict(list)
    for row in db.scalars(
        select(DisbursementRequest).where(
            DisbursementRequest.activity_id.in_(ids),
            DisbursementRequest.state == "approved",
        )
    ):
        sources[row.activity_id].append(row)
    payments: dict[str, list[VirementRequest]] = defaultdict(list)
    for payment in db.scalars(
        select(VirementRequest).where(
            VirementRequest.activity_id.in_(ids), VirementRequest.state == "approved"
        )
    ):
        payments[payment.activity_id].append(payment)
    confirmations = {
        row.request_id: row
        for row in db.scalars(
            select(VirementConfirmation)
            .where(VirementConfirmation.activity_id.in_(ids))
            .ext(distinct_on(VirementConfirmation.request_id))
            .order_by(
                VirementConfirmation.request_id, VirementConfirmation.revision.desc()
            )
        )
    }
    returns = {
        row.activity_id: row
        for row in db.scalars(
            select(ReversementDeclaration)
            .where(ReversementDeclaration.activity_id.in_(ids))
            .ext(distinct_on(ReversementDeclaration.activity_id))
            .order_by(
                ReversementDeclaration.activity_id,
                ReversementDeclaration.recorded_at.desc(),
                ReversementDeclaration.id.desc(),
            )
        )
    }
    zero = set(
        db.scalars(
            select(ZeroSpendingDeclaration.activity_id).where(
                ZeroSpendingDeclaration.activity_id.in_(ids),
                ZeroSpendingDeclaration.state == "approved",
            )
        )
    )
    statuses = current_reversement_statuses(db, items)
    result = []
    for item in items:
        revision = revisions[cast(str, item.approved_revision_id)]
        approved = {
            str(f["id"]): f
            for f in cast(list[dict[str, Any]], revision.snapshot["operations"])
        }
        rows = [t for t in tasks[item.id] if t.id in approved]
        known = [t.actual_spent for t in rows if t.actual_spent is not None]
        spending = sum(known)
        all_known = len(known) == len(approved)
        complete = len(rows) == len(approved) and all(
            t.execution_completed for t in rows
        )
        started = any(
            t.execution_started_at
            or t.execution_completed
            or t.actual_spent is not None
            or t.manual_progress_basis_points is not None
            for t in rows
        )
        weights = []
        for task in rows:
            fact = approved[task.id]
            progress = manual_task_progress(
                task.manual_progress_basis_points,
                completed=task.execution_completed,
                weighted=fact.get("weight") is not None,
            )
            if fact.get("subtasks"):
                child_weights = []
                for cf in fact["subtasks"]:
                    child = children.get(cf["id"])
                    if child is None:
                        break
                    weight = percentage(cf.get("weight"), required=False)
                    cp = manual_task_progress(
                        child.manual_progress_basis_points,
                        completed=child.execution_completed,
                        weighted=weight is not None,
                    )
                    if weight is None or cp is None:
                        break
                    child_weights.append((weight, cp))
                progress = (
                    activity_progress(child_weights)
                    if len(child_weights) == len(fact["subtasks"])
                    else None
                )
            weight = percentage(fact.get("weight"), required=False)
            if weight is not None and progress is not None:
                weights.append((weight, progress))
        physical = (
            activity_progress(weights)
            if weights and len(weights) == len(approved)
            else None
        )
        budget = int(cast(str, revision.snapshot["allocation"]))
        authority = sum(
            r.amount
            for r in sources[item.id]
            if r.approved_revision_id == item.approved_revision_id
            or item.id in transfers
            or item.effective_spending_amount is not None
        )
        if item.effective_spending_amount is not None:
            authority = min(authority, item.effective_spending_amount)
        accepted = (
            item.id in zero
            or item.effective_spending_amount == 0
            or (all_known and spending > 0 and authority == spending)
        )
        confirmed = [
            confirmations[p.id] for p in payments[item.id] if p.id in confirmations
        ]
        return_status = statuses.get(item.id)
        due = max(0, budget - spending) if return_status == "required" else 0
        declared = returns.get(item.id)
        values = {
            "approved_budget": amount(budget),
            "authorized_disbursements": amount(authority),
            "authorized_transfers": amount(sum(p.amount for p in payments[item.id])),
            "confirmed_transfers": amount(sum(c.amount for c in confirmed)),
            "recorded_spending": amount(
                spending if known or not approved else None,
                known=len(known),
                expected=len(approved),
            ),
            "accepted_spending": amount(spending if accepted else 0),
            "pending_returns": amount(due),
            "completed_returns": amount(
                declared.amount if declared and return_status == "declared" else 0
            ),
        }
        result.append(
            {
                "id": item.id,
                "name": str(revision.snapshot["name"])
                if "name" in revision.snapshot
                else item.name,
                "project_id": item.request_project_id,
                "created_at": item.created_at.isoformat(),
                "metrics": values,
                "progress": physical,
                "physical_state": "completed"
                if complete
                else "in_progress"
                if started
                else "not_started",
                "closed": item.state == "closed",
                "overdue": date.fromisoformat(str(revision.snapshot["planned_end"]))
                < today
                and not complete,
            }
        )
    return result


def aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    metrics = {}
    for key in MONEY_KEYS:
        inputs = [row["metrics"][key] for row in rows]
        present = [int(v["value"]) for v in inputs if v["value"] is not None]
        known = (
            sum(v["coverage"]["known"] for v in inputs)
            if key == "recorded_spending"
            else None
        )
        expected = (
            sum(v["coverage"]["expected"] for v in inputs)
            if key == "recorded_spending"
            else None
        )
        metrics[key] = amount(
            sum(present) if present or not rows else None,
            known=known,
            expected=expected,
        )
    spending, budget = metrics["recorded_spending"], metrics["approved_budget"]
    if spending["availability"] != "complete" or budget["availability"] != "complete":
        rate = unavailable("incomplete_inputs")
    elif int(budget["value"]) == 0:
        rate = {
            "value": None,
            "availability": "not_calculable",
            "reason": "zero_budget",
        }
    else:
        numerator, denominator = int(spending["value"]), int(budget["value"])
        tenths = (numerator * 1000 + denominator // 2) // denominator
        rate = {
            "value": f"{tenths // 10}.{tenths % 10}",
            "availability": "complete",
            "reason": None,
        }
    rate.update({"numerator": spending["value"], "denominator": budget["value"]})
    metrics["financial_rate"] = rate
    progress = [r["progress"] for r in rows if r["progress"] is not None]
    mean: dict[str, Any] = (
        unavailable("missing_physical_progress")
        if len(progress) != len(rows)
        else {
            "value": None,
            "availability": "not_calculable",
            "reason": "empty_population",
        }
        if not rows
        else {"value": None, "availability": "complete", "reason": None}
    )
    mean.update(
        {
            "sum_basis_points": str(sum(progress)),
            "activity_count": len(rows),
            "coverage": {
                "unit": "activity",
                "known": len(progress),
                "expected": len(rows),
            },
        }
    )
    metrics["mean_physical_progress"] = mean
    return metrics
