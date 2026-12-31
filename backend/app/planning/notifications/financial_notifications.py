"""Durable notifications for supported financial review workflows."""

from datetime import datetime
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permission_condition, permissions_for
from app.auth.models import User
from app.controllers.authentication import AuthService
from app.planning.core.models import (
    Activity,
    ActivityAssignment,
    DisbursementDecision,
    DisbursementRequest,
    FinancialWorkflowNotification,
    FundingDecision,
    FundingRequest,
    ReversementDecision,
    ReversementRequest,
    VirementDecision,
    VirementRequest,
    ZeroSpendingDecision,
    ZeroSpendingDeclaration,
)
from app.planning.core.permission_eligibility import (
    FINANCIAL_PERMISSION_KINDS,
    FINANCIAL_REQUEST_ACTIONS,
    review_condition,
)
from app.planning.core.service import CONTEXT, locked_mutation
from app.planning.notifications.notification_delivery import (
    activity_action_url,
    attempt_notification_email,
    correction_email_recipient,
)

FinancialRequest = (
    FundingRequest
    | DisbursementRequest
    | VirementRequest
    | ZeroSpendingDeclaration
    | ReversementRequest
)

REQUEST_LABELS = {
    "funding": "Demande de financement complémentaire",
    "disbursement": "Demande d’autorisation de décaissement",
    "virement": "Demande de virement",
    "zero_spending": "Déclaration sans dépense",
    "reversement": "Demande de reversement",
}

REQUEST_MODELS: dict[str, type[FinancialRequest]] = {
    "funding": FundingRequest,
    "disbursement": DisbursementRequest,
    "virement": VirementRequest,
    "zero_spending": ZeroSpendingDeclaration,
    "reversement": ReversementRequest,
}

DECISION_MODELS: dict[str, Any] = {
    "funding": FundingDecision,
    "disbursement": DisbursementDecision,
    "virement": VirementDecision,
    "zero_spending": ZeroSpendingDecision,
    "reversement": ReversementDecision,
}


def excluded_reviewer_ids(request: FinancialRequest) -> set[str]:
    if isinstance(request, VirementRequest):
        return set(request.excluded_reviewer_ids)
    return set(cast(list[str], request.snapshot.get("excluded_reviewer_ids", [])))


def _record(
    db: Session,
    auth: AuthService,
    activity: Activity,
    request: FinancialRequest,
    request_kind: str,
    recipient_ids: list[str],
    *,
    kind: str,
    stage: str,
    reason: str | None = None,
) -> list[str]:
    now = auth.now(db)
    identifiers: list[str] = []
    email_recipient = (
        correction_email_recipient(
            db,
            activity,
            request.submitter_id,
            after_closure=request_kind == "reversement",
            permission=FINANCIAL_REQUEST_ACTIONS[request_kind],
        )
        if kind == "financial_correction"
        else None
    )
    for recipient_id in recipient_ids:
        send_email = recipient_id == email_recipient
        item = FinancialWorkflowNotification(
            context_id=CONTEXT,
            activity_id=activity.id,
            request_kind=request_kind,
            request_id=request.id,
            recipient_id=recipient_id,
            kind=kind,
            stage=stage,
            reason=reason,
            created_at=now,
            read_at=None,
            handled_at=None,
            email_status="unconfirmed" if send_email else "skipped",
            email_completed_at=None if send_email else now,
            version=1,
        )
        db.add(item)
        db.flush()
        auth.audit(
            db,
            "financial_notification.created",
            "system:financial-notification",
            item.id,
            details={"activity_id": activity.id},
        )
        identifiers.append(item.id)
    return identifiers


def record_review_notifications(
    db: Session,
    auth: AuthService,
    activity: Activity,
    request: FinancialRequest,
    request_kind: str,
    stage: str,
    *,
    exclude_user_id: str | None = None,
) -> list[str]:
    excluded = excluded_reviewer_ids(request)
    if exclude_user_id:
        excluded.add(exclude_user_id)
    conditions = [
        review_condition(stage, FINANCIAL_PERMISSION_KINDS[request_kind]),
        User.state == "active",
        User.application_access.is_(True),
    ]
    if excluded:
        conditions.append(User.id.not_in(excluded))
    recipient_ids = list(
        db.scalars(select(User.id).where(*conditions).order_by(User.id))
    )
    return _record(
        db,
        auth,
        activity,
        request,
        request_kind,
        recipient_ids,
        kind="financial_review",
        stage=stage,
    )


def record_agent_notifications(
    db: Session,
    auth: AuthService,
    activity: Activity,
    request: FinancialRequest,
    request_kind: str,
    *,
    kind: str,
    reason: str | None = None,
) -> list[str]:
    if request_kind == "reversement" and isinstance(request, ReversementRequest):
        # Closure ends assignments; use the responsibility set that existed at
        # closure, otherwise use the current assignment set. This keeps every
        # still-active responsible Agent informed, including after reassignment.
        assignment_end = (
            ActivityAssignment.ended_at == activity.closed_at
            if activity.state == "closed" and activity.closed_at is not None
            else ActivityAssignment.ended_at.is_(None)
        )
        recipient_ids = list(
            db.scalars(
                select(ActivityAssignment.agent_id)
                .join(User, User.id == ActivityAssignment.agent_id)
                .where(
                    ActivityAssignment.activity_id == activity.id,
                    assignment_end,
                    permission_condition(FINANCIAL_REQUEST_ACTIONS[request_kind]),
                    User.state == "active",
                    User.application_access.is_(True),
                )
                .order_by(ActivityAssignment.agent_id)
            )
        )
    else:
        recipient_ids = list(
            db.scalars(
                select(ActivityAssignment.agent_id)
                .join(User, User.id == ActivityAssignment.agent_id)
                .where(
                    ActivityAssignment.activity_id == activity.id,
                    ActivityAssignment.ended_at.is_(None),
                    permission_condition(FINANCIAL_REQUEST_ACTIONS[request_kind]),
                    User.state == "active",
                    User.application_access.is_(True),
                )
                .order_by(ActivityAssignment.agent_id)
            )
        )
    return _record(
        db,
        auth,
        activity,
        request,
        request_kind,
        recipient_ids,
        kind=kind,
        stage="agent",
        reason=reason,
    )


def mark_review_handled(
    db: Session,
    request_kind: str,
    request_id: str,
    stage: str,
    handled_at: datetime,
) -> None:
    for item in db.scalars(
        select(FinancialWorkflowNotification)
        .where(
            FinancialWorkflowNotification.request_kind == request_kind,
            FinancialWorkflowNotification.request_id == request_id,
            FinancialWorkflowNotification.kind == "financial_review",
            FinancialWorkflowNotification.stage == stage,
            FinancialWorkflowNotification.handled_at.is_(None),
        )
        .with_for_update()
    ):
        item.handled_at = handled_at


def _request_amount(db: Session, source: FinancialRequest) -> int | None:
    if isinstance(source, (FundingRequest, DisbursementRequest)):
        return source.amount
    if isinstance(source, ZeroSpendingDeclaration):
        return 0
    if isinstance(source, (VirementRequest, ReversementRequest)):
        return source.amount
    return None


def _actor_id(
    db: Session,
    item: FinancialWorkflowNotification,
    source: FinancialRequest,
) -> str | None:
    if item.stage == "supervisor" and item.kind == "financial_review":
        return source.submitter_id
    decision_model = DECISION_MODELS.get(item.request_kind)
    if decision_model is None:
        return None
    outcome = "prevalidated" if item.stage == "validator" else "returned"
    request_column = (
        decision_model.declaration_id
        if item.request_kind == "zero_spending"
        else decision_model.request_id
    )
    return db.scalar(
        select(decision_model.actor_id)
        .where(
            request_column == source.id,
            decision_model.outcome == outcome,
        )
        .order_by(decision_model.decided_at.desc())
        .limit(1)
    )


def deliver_financial_notification(auth: AuthService, identifier: str) -> str | None:
    delivery: tuple[str, str, dict[str, object]] | None = None
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        item = db.get(FinancialWorkflowNotification, identifier, with_for_update=True)
        if (
            not item
            or item.email_status != "unconfirmed"
            or item.email_completed_at is not None
        ):
            return None
        if item.kind == "financial_review" and item.stage in {
            "supervisor",
            "validator",
        }:
            item.email_completed_at = auth.now(db)
            item.email_status = "skipped"
            auth.audit(
                db,
                "financial_notification.email_delivery",
                "system:financial-notification",
                item.id,
                outcome="skipped",
                details={"email_status": "skipped", "reason": "review_summary"},
            )
            return "skipped"
        if item.kind == "financial_review" and item.handled_at is not None:
            item.email_completed_at = auth.now(db)
            item.email_status = "skipped"
            return "skipped"
        recipient = db.get(User, item.recipient_id)
        activity = db.get(Activity, item.activity_id)
        model = REQUEST_MODELS.get(item.request_kind)
        source = cast(
            FinancialRequest | None,
            db.get(model, item.request_id) if model else None,
        )
        if activity and source and item.kind == "financial_correction":
            selected = correction_email_recipient(
                db,
                activity,
                source.submitter_id,
                after_closure=item.request_kind == "reversement",
                permission=FINANCIAL_REQUEST_ACTIONS[item.request_kind],
            )
            attempted = db.scalar(
                select(FinancialWorkflowNotification.id)
                .where(
                    FinancialWorkflowNotification.request_kind == item.request_kind,
                    FinancialWorkflowNotification.request_id == item.request_id,
                    FinancialWorkflowNotification.kind == "financial_correction",
                    FinancialWorkflowNotification.id != item.id,
                    FinancialWorkflowNotification.email_completed_at.is_not(None),
                    FinancialWorkflowNotification.email_status != "skipped",
                )
                .limit(1)
            )
            if item.recipient_id != selected or attempted:
                item.email_status = "skipped"
                item.email_completed_at = auth.now(db)
                return "skipped"
        if (
            recipient
            and recipient.state == "active"
            and recipient.application_access
            and permissions_for(db, recipient).allows(
                FINANCIAL_REQUEST_ACTIONS[item.request_kind]
            )
            and activity
            and source
        ):
            mail_kind = (
                "financial_correction"
                if item.kind == "financial_correction"
                else "financial_review_supervisor"
                if item.stage == "supervisor"
                else "financial_review_validator"
            )
            amount = _request_amount(db, source)
            actor_id = _actor_id(db, item, source)
            actor = db.get(User, actor_id) if actor_id else None
            if amount is not None:
                delivery = (
                    recipient.email,
                    mail_kind,
                    {
                        "recipient_name": recipient.full_name,
                        "actor_name": actor.full_name if actor else None,
                        "request_label": REQUEST_LABELS[item.request_kind],
                        "request_amount": f"{amount:,}".replace(",", " "),
                        "activity_reference": activity.reference,
                        "activity_name": activity.name,
                        "action_url": activity_action_url(auth, activity),
                        **(
                            {"reason": item.reason}
                            if item.kind == "financial_correction"
                            else {}
                        ),
                    },
                )
        item.email_completed_at = auth.now(db)
        if delivery is None:
            item.email_status = "skipped"
            return "skipped"

    recipient_email, mail_kind, context = delivery
    status, _provider_id = attempt_notification_email(
        auth, recipient_email, mail_kind, context
    )
    with Session(auth.engine) as db, db.begin():
        item = db.get(FinancialWorkflowNotification, identifier, with_for_update=True)
        if not item or item.email_status != "unconfirmed":
            return None
        item.email_status = status
        auth.audit(
            db,
            "financial_notification.email_delivery",
            "system:financial-notification",
            item.id,
            outcome=status,
            details={"email_status": status},
        )
    return status
