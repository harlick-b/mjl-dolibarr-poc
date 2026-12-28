from collections.abc import Sequence, Set
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Audit
from app.auth.permissions import EffectivePermissions
from app.planning.core.models import (
    Activity,
    ActivityContributor,
    DisbursementDecision,
    FundingDecision,
    ReversementDecision,
    VirementDecision,
    ZeroSpendingDecision,
)

EXECUTION_AUTHOR_ACTIONS = {
    "operation.execution_started",
    "operation.execution_recorded",
    "operation.execution_corrected",
    "subtask.execution_recorded",
    "subtask.execution_corrected",
}


def financial_review_exclusions(
    db: Session, activity_id: str, submitter_id: str
) -> set[str]:
    """Freeze the people who authored the financial basis of a request."""
    excluded = {submitter_id}
    excluded.update(
        db.scalars(
            select(ActivityContributor.user_id).where(
                ActivityContributor.activity_id == activity_id,
                ActivityContributor.kind == "content",
            )
        )
    )
    excluded.update(
        db.scalars(
            select(Audit.actor).where(
                Audit.action.in_(EXECUTION_AUTHOR_ACTIONS),
                Audit.business["activity_id"].as_string() == activity_id,
            )
        )
    )
    return excluded


def expense_correction_excludes(
    activity: Activity, snapshot: dict[str, Any], actor_id: str
) -> bool:
    """Apply the correction's frozen authorship exclusions at review time."""
    return (
        activity.amendment_correction_amount is not None
        and actor_id in snapshot["expense_correction"]["excluded_reviewer_ids"]
    )


def review_permission(kind: str, state: str, decision: str) -> str:
    action = (
        ("return_first" if state == "submitted" else "return_final")
        if decision == "return"
        else decision
    )
    return f"{kind}.{action}"


def financial_actions(
    rights: EffectivePermissions,
    kind: str,
    actor_id: str,
    state: str,
    excluded: Set[str],
    rows: Sequence[
        FundingDecision
        | DisbursementDecision
        | VirementDecision
        | ReversementDecision
        | ZeroSpendingDecision
    ],
    *,
    responsible: bool = False,
    processing: bool = True,
) -> list[str]:
    result = ["read"]
    if (
        responsible
        and state in {"submitted", "prevalidated"}
        and rights.allows("finance.cancel_request")
    ):
        result.append("cancel")
    if not processing or actor_id in excluded:
        return result
    candidates: tuple[str, ...]
    if state == "submitted":
        candidates = ("prevalidate", "return")
    elif state == "prevalidated" and any(
        row.stage == "supervisor"
        and row.outcome == "prevalidated"
        and row.actor_id != actor_id
        for row in rows
    ):
        candidates = ("approve", "return")
    else:
        candidates = ()
    result.extend(
        action
        for action in candidates
        if rights.allows(review_permission(kind, state, action))
    )
    return result
