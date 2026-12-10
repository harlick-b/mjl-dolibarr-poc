"""Exact proposed expense facts; old evidence remains in immutable revisions."""

from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError
from app.planning.core.models import Activity, Operation, Subtask, VirementRequest
from app.planning.finance.disbursement import (
    expense_correction_available,
    pending_request,
    verified_financial_basis,
)
from app.planning.finance.reviewer_eligibility import financial_review_exclusions
from app.serializers.activity_planning import ExpenseChangeInput


def proposal(
    db: Session, item: Activity, changes: list[ExpenseChangeInput], actor_id: str
) -> dict[str, Any]:
    total, operations, authors = verified_financial_basis(db, item, lock=True)
    tasks = {
        row.id: row
        for row in db.scalars(
            select(Operation).where(
                Operation.activity_id == item.id, Operation.removed_at.is_(None)
            )
        )
    }
    children = {
        row.id: row
        for row in db.scalars(
            select(Subtask).where(
                Subtask.activity_id == item.id, Subtask.removed_at.is_(None)
            )
        )
    }
    parents = {row.task_id for row in children.values()}
    revised = {row["id"]: dict(row) for row in operations}
    seen = set()
    facts = []
    for change in changes:
        row = (
            children.get(change.subtask_id)
            if change.subtask_id
            else tasks.get(change.task_id)
        )
        if (
            row is None
            or row.id in seen
            or change.task_id not in revised
            or (isinstance(row, Subtask) and row.task_id != change.task_id)
            or (not change.subtask_id and change.task_id in parents)
            or row.actual_spent is None
        ):
            raise AuthError(422, "input_invalid")
        seen.add(row.id)
        new = int(change.amount)
        if new > 9223372036854775807:
            raise AuthError(422, "input_invalid")
        if new == row.actual_spent:
            continue
        facts.append(
            {
                "task_id": change.task_id,
                "subtask_id": change.subtask_id,
                "name": row.name,
                "old_amount": str(row.actual_spent),
                "new_amount": str(new),
            }
        )
        task = revised[change.task_id]
        task["actual_spent"] = str(
            int(cast(str, task["actual_spent"])) + new - row.actual_spent
        )
    corrected = sum(int(cast(str, row["actual_spent"])) for row in revised.values())
    if not facts:
        raise AuthError(409, "correction_unchanged")
    if corrected > total:
        raise AuthError(422, "correction_amount_exceeds_spending")
    return {
        "old_amount": str(total),
        "new_amount": str(corrected),
        "items": facts,
        "operations_before": operations,
        "operations_after": list(revised.values()),
        "excluded_reviewer_ids": sorted(
            financial_review_exclusions(db, item.id, actor_id) | authors
        ),
    }


def apply_approved(db: Session, facts: dict[str, Any]) -> None:
    for fact in facts["items"]:
        row = (
            db.get(Subtask, fact["subtask_id"])
            if fact["subtask_id"]
            else db.get(Operation, fact["task_id"])
        )
        if row is None or str(row.actual_spent) != fact["old_amount"]:
            raise AuthError(409, "financial_basis_stale")
        row.actual_spent = int(fact["new_amount"])


def correction_context(db: Session, item: Activity) -> dict[str, Any] | None:
    if not item.amendment_expense_facts and not expense_correction_available(db, item):
        return None
    tasks = list(
        db.scalars(
            select(Operation)
            .where(Operation.activity_id == item.id, Operation.removed_at.is_(None))
            .order_by(Operation.position)
        )
    )
    children = list(
        db.scalars(
            select(Subtask)
            .where(Subtask.activity_id == item.id, Subtask.removed_at.is_(None))
            .order_by(Subtask.position)
        )
    )
    rows = []
    for task in tasks:
        leaves: list[Operation | Subtask] = [
            child for child in children if child.task_id == task.id
        ]
        for row in leaves or [task]:
            if row.actual_spent is None:
                return None
            rows.append(
                {
                    "task_id": task.id,
                    "subtask_id": row.id if isinstance(row, Subtask) else None,
                    "name": row.name,
                    "old_amount": str(row.actual_spent),
                    "new_amount": str(row.actual_spent),
                }
            )
    payments = db.scalars(
        select(VirementRequest).where(
            VirementRequest.activity_id == item.id,
            VirementRequest.state.in_(["submitted", "prevalidated", "approved"]),
        )
    )
    return {
        "items": rows,
        "disbursement_pending": pending_request(db, item.id) is not None,
        "payments": [
            {"id": row.id, "amount": str(row.amount), "state": row.state}
            for row in payments
        ],
    }
