from typing import Any, cast
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import ZeroSpendingDecision, ZeroSpendingDeclaration
from app.planning.core.service import CONTEXT, is_assigned_agent
from app.planning.finance import actor_display_names


def current_declaration(
    db: Session, activity_id: str, *, lock: bool = False
) -> ZeroSpendingDeclaration | None:
    statement = select(ZeroSpendingDeclaration).where(
        ZeroSpendingDeclaration.activity_id == activity_id,
        ZeroSpendingDeclaration.state.not_in(("returned", "cancelled")),
    )
    if lock:
        statement = statement.with_for_update()
    return db.scalar(statement)


def decisions(db: Session, declaration_id: str) -> list[ZeroSpendingDecision]:
    return list(
        db.scalars(
            select(ZeroSpendingDecision)
            .where(ZeroSpendingDecision.declaration_id == declaration_id)
            .order_by(ZeroSpendingDecision.decided_at, ZeroSpendingDecision.id)
        )
    )


def allowed_actions(
    role: str,
    actor_id: str,
    declaration: ZeroSpendingDeclaration,
    rows: list[ZeroSpendingDecision],
    *,
    assigned: bool = False,
) -> list[str]:
    result = ["read"]
    if (
        role == "AGENT_SAISIE"
        and assigned
        and declaration.state in {"submitted", "prevalidated"}
    ):
        result.append("cancel")
    excluded = set(
        cast(list[str], declaration.snapshot.get("excluded_reviewer_ids", []))
    )
    if actor_id in excluded:
        return result
    if role == "AGENT_VERIFICATEUR" and declaration.state == "submitted":
        result.extend(["prevalidate", "return"])
    if role == "VALIDATEUR_DEFINITIF" and declaration.state == "prevalidated":
        prevalidation = next((row for row in rows if row.stage == "supervisor"), None)
        if prevalidation and prevalidation.actor_id != actor_id:
            result.extend(["approve", "return"])
    return result


def output(
    db: Session,
    declaration: ZeroSpendingDeclaration,
    role: str,
    actor_id: str,
    *,
    assigned: bool | None = None,
) -> dict[str, Any]:
    if assigned is None:
        assigned = role == "AGENT_SAISIE" and is_assigned_agent(
            db, declaration.activity_id, actor_id
        )
    rows = decisions(db, declaration.id)
    actors = actor_display_names(db, (row.actor_id for row in rows))
    return {
        "id": declaration.id,
        "activity_id": declaration.activity_id,
        "approved_revision_id": declaration.approved_revision_id,
        "reason": declaration.reason,
        "state": declaration.state,
        "submitter_id": declaration.submitter_id,
        "submitted_at": declaration.submitted_at.isoformat(),
        "decisions": [
            {
                "id": row.id,
                "stage": row.stage,
                "outcome": row.outcome,
                "actor_id": row.actor_id,
                "actor_name": actors.get(row.actor_id, "Utilisateur indisponible"),
                "actor_role": row.actor_role,
                "decided_at": row.decided_at.isoformat(),
                "reason": row.reason,
                "prevalidation_decision_id": row.prevalidation_decision_id,
            }
            for row in rows
        ],
        "cancellation": (
            {
                "actor_id": declaration.cancelled_by_id,
                "occurred_at": declaration.cancelled_at.isoformat(),
                "reason": declaration.cancellation_reason,
            }
            if declaration.state == "cancelled" and declaration.cancelled_at
            else None
        ),
        "allowed_actions": allowed_actions(
            role, actor_id, declaration, rows, assigned=assigned
        ),
    }


def audit(
    auth: AuthService,
    db: Session,
    action: str,
    actor_id: str,
    declaration: ZeroSpendingDeclaration,
    before: str | None,
) -> None:
    reason = declaration.reason if declaration.state == "submitted" else None
    if declaration.state == "returned":
        reason = db.scalar(
            select(ZeroSpendingDecision.reason).where(
                ZeroSpendingDecision.declaration_id == declaration.id,
                ZeroSpendingDecision.outcome == "returned",
            )
        )
    if declaration.state == "cancelled":
        reason = declaration.cancellation_reason
    auth.business_audit(
        db,
        action,
        actor_id,
        declaration.id,
        {
            "reason": reason,
            "context_id": CONTEXT,
            "activity_id": declaration.activity_id,
            "declaration_id": declaration.id,
            "approved_revision_id": declaration.approved_revision_id,
            "before_state": before,
            "after_state": declaration.state,
        },
    )


def exact_declaration(
    db: Session, activity_id: str, declaration_id: str, *, lock: bool = False
) -> ZeroSpendingDeclaration:
    try:
        declaration_id = str(UUID(declaration_id))
    except ValueError:
        raise AuthError(404, "zero_spending_not_found") from None
    statement = select(ZeroSpendingDeclaration).where(
        ZeroSpendingDeclaration.id == declaration_id,
        ZeroSpendingDeclaration.activity_id == activity_id,
    )
    if lock:
        statement = statement.with_for_update()
    declaration = db.scalar(statement)
    if not declaration:
        raise AuthError(404, "zero_spending_not_found")
    return declaration
