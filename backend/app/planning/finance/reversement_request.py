from typing import cast

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.auth.models import User
from app.auth.permissions import EffectivePermissions
from app.planning.core.models import Activity, ReversementDecision, ReversementRequest
from app.planning.finance import actor_display_names
from app.planning.finance.request_attachments import attachment_output
from app.planning.finance.reviewer_eligibility import financial_actions


def decisions(db: Session, request_id: str) -> list[ReversementDecision]:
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
    rights: EffectivePermissions,
    actor_id: str,
    request: ReversementRequest,
    rows: list[ReversementDecision],
    *,
    assigned: bool = False,
    can_manage: bool = False,
    processing: bool = True,
) -> list[str]:
    return financial_actions(
        rights,
        "repayment",
        actor_id,
        request.state,
        set(cast(list[str], request.snapshot.get("excluded_reviewer_ids", []))),
        rows,
        responsible=assigned or can_manage,
        processing=processing,
    )


def output(
    db: Session,
    request: ReversementRequest,
    role: str,
    actor_id: str,
    *,
    can_manage: bool = False,
    processing: bool = True,
) -> dict[str, object]:
    return outputs(
        db, [request], role, actor_id, can_manage=can_manage, processing=processing
    )[0]


def outputs(
    db: Session,
    requests: list[ReversementRequest],
    role: str,
    actor_id: str,
    *,
    can_manage: bool = False,
    processing: bool = True,
) -> list[dict[str, object]]:
    rights = permissions_for(db, db.get_one(User, actor_id))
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
    by_request: dict[str, list[ReversementDecision]] = {}
    for row in rows:
        by_request.setdefault(row.request_id, []).append(row)
    return [
        request_output(
            request,
            by_request.get(request.id, []),
            names,
            rights,
            actor_id,
            can_manage=can_manage,
            processing=processing,
        )
        for request in requests
    ]


def request_output(
    request: ReversementRequest,
    rows: list[ReversementDecision],
    names: dict[str, str],
    rights: EffectivePermissions,
    actor_id: str,
    *,
    can_manage: bool,
    processing: bool,
) -> dict[str, object]:
    return {
        "id": request.id,
        "activity_id": request.activity_id,
        "approved_revision_id": request.approved_revision_id,
        "amount": str(request.amount),
        "state": request.state,
        "submitter_id": request.submitter_id,
        "submitted_at": request.submitted_at.isoformat(),
        "observation": request.observation,
        "attachment": attachment_output(request)
        if rights.allows("document.read")
        else None,
        "snapshot": {
            key: value
            for key, value in request.snapshot.items()
            if rights.allows("expense.read") or key not in {"spending", "operations"}
        },
        "cancellation": {
            "actor_id": request.cancelled_by_id,
            "actor_name": names.get(
                request.cancelled_by_id or "", "Utilisateur indisponible"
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
            rights,
            actor_id,
            request,
            rows,
            can_manage=can_manage,
            processing=processing,
        ),
    }
