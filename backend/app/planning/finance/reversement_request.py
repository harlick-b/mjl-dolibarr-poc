from sqlalchemy import select
from sqlalchemy.orm import Session

from app.planning.core.models import Activity, ReversementDecision, ReversementRequest
from app.planning.finance import actor_display_names
from app.planning.finance.request_attachments import attachment_output


def decisions(db: Session, request_id: str):
    return list(
        db.scalars(
            select(ReversementDecision)
            .where(ReversementDecision.request_id == request_id)
            .order_by(ReversementDecision.decided_at, ReversementDecision.id)
        )
    )


def processing_allowed(item: Activity) -> bool:
    return item.state in {"approved", "closed"} and item.transfer_id is None


def allowed_actions(
    role, actor_id, request, rows, *, can_manage=False, processing=True
):
    result = ["read"]
    excluded = set(request.snapshot.get("excluded_reviewer_ids", []))
    if (
        role == "AGENT_SAISIE"
        and can_manage
        and request.state in {"submitted", "prevalidated"}
    ):
        result.append("cancel")
    if actor_id in excluded or not processing:
        return result
    if role == "AGENT_VERIFICATEUR" and request.state == "submitted":
        result += ["prevalidate", "return"]
    if (
        role == "VALIDATEUR_DEFINITIF"
        and request.state == "prevalidated"
        and any(
            r.stage == "supervisor"
            and r.outcome == "prevalidated"
            and r.actor_id != actor_id
            for r in rows
        )
    ):
        result += ["approve", "return"]
    return result


def output(
    db: Session,
    request: ReversementRequest,
    role: str,
    actor_id: str,
    *,
    can_manage: bool = False,
    processing: bool = True,
):
    return outputs(
        db, [request], role, actor_id, can_manage=can_manage, processing=processing
    )[0]


def outputs(db, requests, role, actor_id, *, can_manage=False, processing=True):
    if not requests:
        return []
    rows = list(
        db.scalars(
            select(ReversementDecision)
            .where(ReversementDecision.request_id.in_([r.id for r in requests]))
            .order_by(ReversementDecision.decided_at, ReversementDecision.id)
        )
    )
    names = actor_display_names(
        db,
        {r.actor_id for r in rows}
        | {r.cancelled_by_id for r in requests if r.cancelled_by_id},
    )
    by_request = {}
    for row in rows:
        by_request.setdefault(row.request_id, []).append(row)
    return [
        request_output(
            request,
            by_request.get(request.id, []),
            names,
            role,
            actor_id,
            can_manage=can_manage,
            processing=processing,
        )
        for request in requests
    ]


def request_output(request, rows, names, role, actor_id, *, can_manage, processing):
    return {
        "id": request.id,
        "activity_id": request.activity_id,
        "approved_revision_id": request.approved_revision_id,
        "amount": str(request.amount),
        "state": request.state,
        "submitter_id": request.submitter_id,
        "submitted_at": request.submitted_at.isoformat(),
        "observation": request.observation,
        "attachment": attachment_output(request),
        "snapshot": request.snapshot,
        "cancellation": {
            "actor_id": request.cancelled_by_id,
            "actor_name": names.get(
                request.cancelled_by_id, "Utilisateur indisponible"
            ),
            "occurred_at": request.cancelled_at.isoformat()
            if request.cancelled_at
            else None,
            "reason": request.cancellation_reason,
        }
        if request.state == "cancelled"
        else None,
        "decisions": [
            {
                "id": r.id,
                "stage": r.stage,
                "outcome": r.outcome,
                "actor_id": r.actor_id,
                "actor_name": names.get(r.actor_id, "Utilisateur indisponible"),
                "actor_role": r.actor_role,
                "decided_at": r.decided_at.isoformat(),
                "reason": r.reason,
                "prevalidation_decision_id": r.prevalidation_decision_id,
            }
            for r in rows
        ],
        "allowed_actions": allowed_actions(
            role, actor_id, request, rows, can_manage=can_manage, processing=processing
        ),
    }
