from typing import Any, cast
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import FundingDecision, FundingRequest
from app.planning.core.service import CONTEXT, is_assigned_agent
from app.planning.finance import actor_display_names


def decisions(db: Session, request_id: str) -> list[FundingDecision]:
    return list(
        db.scalars(
            select(FundingDecision)
            .where(FundingDecision.request_id == request_id)
            .order_by(FundingDecision.decided_at, FundingDecision.id)
        )
    )


def allowed_actions(
    role: str, actor_id: str, request: FundingRequest, rows: list[FundingDecision]
) -> list[str]:
    result = ["read"]
    excluded = set(cast(list[str], request.snapshot.get("excluded_reviewer_ids", [])))
    if role == "AGENT_SAISIE" and request.state in {"submitted", "prevalidated"}:
        result.append("cancel")
    if actor_id in excluded:
        return result
    if role == "AGENT_VERIFICATEUR" and request.state == "submitted":
        result.extend(["prevalidate", "return"])
    if role == "VALIDATEUR_DEFINITIF" and request.state == "prevalidated":
        prevalidation = next((row for row in rows if row.stage == "supervisor"), None)
        if prevalidation and prevalidation.actor_id != actor_id:
            result.extend(["approve", "return"])
    return result


def _output(
    request: FundingRequest,
    role: str,
    actor_id: str,
    rows: list[FundingDecision],
    actors: dict[str, str],
    *,
    assigned: bool,
) -> dict[str, Any]:
    return {
        "id": request.id,
        "activity_id": request.activity_id,
        "approved_revision_id": request.approved_revision_id,
        "amount": str(request.amount),
        "state": request.state,
        "submitter_id": request.submitter_id,
        "submitted_at": request.submitted_at.isoformat(),
        "snapshot": {
            key: request.snapshot[key] for key in ("old_allocation", "new_allocation")
        },
        "cancellation": (
            {
                "actor_id": request.cancelled_by_id,
                "occurred_at": request.cancelled_at.isoformat()
                if request.cancelled_at
                else None,
                "reason": request.cancellation_reason,
            }
            if request.state == "cancelled"
            else None
        ),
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
        "allowed_actions": ["read"]
        if role == "AGENT_SAISIE" and not assigned
        else allowed_actions(role, actor_id, request, rows),
    }


def outputs(
    db: Session,
    requests: list[FundingRequest],
    role: str,
    actor_id: str,
    *,
    assigned: bool,
) -> list[dict[str, Any]]:
    if not requests:
        return []
    request_ids = [request.id for request in requests]
    decision_rows = list(
        db.scalars(
            select(FundingDecision)
            .where(FundingDecision.request_id.in_(request_ids))
            .order_by(FundingDecision.decided_at, FundingDecision.id)
        )
    )
    rows_by_request: dict[str, list[FundingDecision]] = {
        request_id: [] for request_id in request_ids
    }
    for row in decision_rows:
        rows_by_request[row.request_id].append(row)
    actors = actor_display_names(db, (row.actor_id for row in decision_rows))
    return [
        _output(
            request,
            role,
            actor_id,
            rows_by_request[request.id],
            actors,
            assigned=assigned,
        )
        for request in requests
    ]


def output(
    db: Session,
    request: FundingRequest,
    role: str,
    actor_id: str,
    *,
    assigned: bool | None = None,
) -> dict[str, Any]:
    is_assigned = (
        is_assigned_agent(db, request.activity_id, actor_id)
        if role == "AGENT_SAISIE" and assigned is None
        else bool(assigned)
    )
    return outputs(db, [request], role, actor_id, assigned=is_assigned)[0]


def audit(
    auth: AuthService,
    db: Session,
    action: str,
    actor_id: str,
    request: FundingRequest,
    before: str | None,
) -> None:
    reason = request.cancellation_reason if request.state == "cancelled" else None
    if request.state == "returned":
        reason = db.scalar(
            select(FundingDecision.reason).where(
                FundingDecision.request_id == request.id,
                FundingDecision.outcome == "returned",
            )
        )
    auth.business_audit(
        db,
        action,
        actor_id,
        request.id,
        {
            "reason": reason,
            "context_id": CONTEXT,
            "activity_id": request.activity_id,
            "request_id": request.id,
            "amount": str(request.amount),
            "before_state": before,
            "after_state": request.state,
        },
    )


def exact_request(
    db: Session, activity_id: str, request_id: str, *, lock: bool = False
) -> FundingRequest:
    try:
        request_id = str(UUID(request_id))
    except ValueError:
        raise AuthError(404, "funding_not_found") from None
    statement = select(FundingRequest).where(
        FundingRequest.id == request_id, FundingRequest.activity_id == activity_id
    )
    if lock:
        statement = statement.with_for_update()
    result = db.scalar(statement)
    if not result:
        raise AuthError(404, "funding_not_found")
    return result
