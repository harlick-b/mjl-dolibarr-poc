"""Current dossier situations; recorded event states remain separate."""

from typing import Any

from sqlalchemy.orm import Session

from app.audit.presentation import display_value
from app.auth.models import User
from app.controllers.authentication import AuthError
from app.planning.core.models import Activity
from app.planning.operations.execution import (
    approved_operations,
    closure_blockers,
    pause_reason,
    reversement_status,
)
from app.planning.operations.execution_read_facts import ExecutionReadFacts

EXECUTION_LABELS = {
    "realization": "Réalisation à compléter",
    "zeroSpending": "Déclaration sans dépense à finaliser",
    "disbursement": "Décaissement à finaliser",
    "virement": "Virement à finaliser",
    "reversement": "Reversement requis",
    "closedReversement": "Clôturée - reversement requis",
    "ready": "Clôture possible",
    "closed": "Clôturée",
    "funding": "Financement à régulariser",
    "administrative": "Situation administrative à régulariser",
}


def administrative_status(detail: dict[str, Any]) -> str:
    """Same precedence as Execution's executionAdministrativeStatus UI helper."""
    blockers = detail.get("closure_blockers") or []
    if detail.get("closure"):
        return (
            "closedReversement"
            if detail.get("reversement_status") == "required"
            else "closed"
        )
    if (
        detail.get("pause_reason") == "funding_required"
        or "financial_insufficiency_unresolved" in blockers
    ):
        return "funding"
    if detail.get("execution_paused") and detail.get("pause_reason") not in {
        "disbursement_frozen",
        "zero_spending_frozen",
    }:
        return "administrative"
    if not detail.get("works_completed") or "execution_incomplete" in blockers:
        return "realization"
    for blocker, status in (
        ("zero_spending_not_approved", "zeroSpending"),
        ("disbursement_not_settled", "disbursement"),
        ("virement_not_settled", "virement"),
        ("virement_confirmation_required", "virement"),
    ):
        if blocker in blockers:
            return status
    if (
        detail.get("reversement_status") == "required"
        or "reversement_not_settled" in blockers
    ):
        return "reversement"
    return "administrative" if blockers else "ready"


def activity_status(
    db: Session,
    activity: Activity,
    actor: User,
    read_facts: ExecutionReadFacts | None = None,
    closed_return: str | None = None,
) -> str | None:
    if activity.approved_revision_id is None or activity.state == "withdrawn":
        return activity.state
    if activity.state == "closed":
        return "closedReversement" if closed_return == "required" else "closed"
    assert read_facts is not None
    try:
        _revision, operations = approved_operations(db, activity, read_facts=read_facts)
        child_ids = {
            child["id"]
            for _task, fact in operations
            for child in fact.get("subtasks", [])
            if isinstance(child, dict) and isinstance(child.get("id"), str)
        }
        if not child_ids.issubset({row.id for row in read_facts.subtasks}):
            return None
        reason = pause_reason(
            db,
            activity,
            read_facts.project,
            allow_amendment_draft=True,
            read_facts=read_facts,
        )
        blockers = closure_blockers(db, activity, read_facts=read_facts)
        spent = activity.effective_spending_amount
        if spent is None:
            spent = sum(row.actual_spent or 0 for row, _fact in operations)
        return_status = None
        if not blockers:
            return_status = reversement_status(
                db,
                activity,
                blockers=blockers,
                spent=spent,
                confirmation_ids={
                    key: row.id for key, row in read_facts.confirmations.items()
                },
                read_facts=read_facts,
            )
        return administrative_status(
            {
                "closure_blockers": blockers,
                "pause_reason": reason,
                "execution_paused": reason is not None,
                "works_completed": all(
                    row.execution_completed for row, _fact in operations
                ),
                "reversement_status": return_status,
            }
        )
    except AuthError as error:
        if error.code in {
            "execution_ineligible",
            "financial_basis_stale",
            "financial_insufficiency_unresolved",
        }:
            return None
        raise


def status_label(code: str | None) -> str | None:
    return EXECUTION_LABELS.get(code or "") or display_value(code, "state")
