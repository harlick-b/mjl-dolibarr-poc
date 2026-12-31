from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.controllers.financial_attachments import prepare_attachment
from app.planning.core.models import (
    ReversementDecision,
    ReversementDeclaration,
    ReversementRequest,
)
from app.planning.core.service import (
    CONTEXT,
    can_manage_reversement,
    get_activity,
    locked_mutation,
    principal,
)
from app.planning.finance.attachment_storage import PostgresRequestAttachmentStore
from app.planning.finance.disbursement import verified_financial_basis
from app.planning.finance.request_attachments import (
    RequestAttachment,
    attachment_values,
)
from app.planning.finance.reversement import required_amount
from app.planning.finance.reversement_request import (
    allowed_actions,
    decisions,
    output,
    processing_allowed,
)
from app.planning.finance.reviewer_eligibility import (
    financial_review_exclusions,
    review_permission,
)
from app.planning.finance.virement import settlement_ready_for_reversement
from app.planning.notifications.financial_notifications import (
    mark_review_handled,
    record_agent_notifications,
    record_review_notifications,
)
from app.serializers.activity_reversement import Cancellation, Decision, Submit


@dataclass(frozen=True)
class Result:
    payload: dict[str, Any]
    notification_ids: tuple[str, ...] = ()


def submit(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: Submit,
    attachment: RequestAttachment | None = None,
    storage: PostgresRequestAttachmentStore | None = None,
) -> Result:
    attachment = prepare_attachment(
        auth,
        credentials,
        identifier,
        attachment,
        storage,
        permission="repayment.request",
        reversement=True,
    )
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, *credentials, permission="repayment.request", mutation=True
        )
        if attachment and not permissions_for(db, actor).allows("document.upload"):
            raise AuthError(403, "business_forbidden")
        item = get_activity(db, identifier, actor=actor)
        db.refresh(item, with_for_update=True)
        if (
            item.version != body.expected_version
            or item.approved_revision_id != body.expected_approved_revision_id
        ):
            raise AuthError(409, "activity_stale")
        if not can_manage_reversement(db, item, actor.role, actor.id, lock=True):
            raise AuthError(403, "activity_assignment_required")
        if not processing_allowed(item):
            raise AuthError(409, "activity_not_approved")
        if not settlement_ready_for_reversement(db, item, lock=True):
            raise AuthError(409, "reversement_not_ready")
        if db.scalar(
            select(ReversementDeclaration.id).where(
                ReversementDeclaration.activity_id == item.id
            )
        ):
            raise AuthError(409, "reversement_already_recorded")
        spending, operations, authors = verified_financial_basis(db, item, lock=True)
        amount = required_amount({"allocation": str(item.allocation)}, spending)
        if amount <= 0:
            raise AuthError(409, "reversement_not_required")
        if db.scalar(
            select(ReversementRequest).where(
                ReversementRequest.activity_id == item.id,
                ReversementRequest.state.not_in(("returned", "cancelled")),
            )
        ):
            raise AuthError(409, "reversement_exists")
        now = auth.now(db)
        excluded = financial_review_exclusions(db, item.id, actor.id) | authors
        req = ReversementRequest(
            context_id=CONTEXT,
            activity_id=item.id,
            approved_revision_id=item.approved_revision_id,
            snapshot={
                "allocation": str(item.allocation),
                "spending": str(spending),
                "operations": operations,
                "excluded_reviewer_ids": sorted(excluded | authors),
            },
            amount=amount,
            observation=body.observation,
            **attachment_values(attachment),
            submitter_id=actor.id,
            submitted_at=now,
            state="submitted",
        )
        db.add(req)
        item.version += 1
        item.updated_at = now
        db.flush()
        auth.business_audit(
            db,
            "reversement.submit",
            actor.id,
            req.id,
            {
                "context_id": CONTEXT,
                "activity_id": item.id,
                "request_id": req.id,
                "amount": str(amount),
                "before_state": None,
                "after_state": req.state,
                "reason": None,
            },
        )
        notification_ids = record_review_notifications(
            db, auth, item, req, "reversement", "supervisor"
        )
        payload = output(db, req, actor.role, actor.id, can_manage=True)
        payload["activity_version"] = item.version
        return Result(payload, tuple(notification_ids))


def decide(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    request_id: str,
    body: Decision,
) -> Result:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            *credentials,
            permission="finance.read",
            mutation=True,
        )
        item = get_activity(db, identifier, actor=actor)
        db.refresh(item, with_for_update=True)
        req = db.scalar(
            select(ReversementRequest)
            .where(
                ReversementRequest.id == request_id,
                ReversementRequest.activity_id == item.id,
            )
            .with_for_update()
        )
        if not req:
            raise AuthError(404, "reversement_not_found")
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        rows = decisions(db, req.id)
        rights = permissions_for(db, actor)
        if not rights.allows(review_permission("repayment", req.state, body.decision)):
            raise AuthError(403, "business_forbidden")
        actions = allowed_actions(
            rights, actor.id, req, rows, processing=processing_allowed(item)
        )
        if body.decision not in actions:
            raise AuthError(409, "decision_ineligible")
        if body.decision == "return" and not body.reason:
            raise AuthError(422, "reason_required")
        if body.decision != "return" and body.reason is not None:
            raise AuthError(422, "input_invalid")
        now = auth.now(db)
        before = req.state
        stage = "supervisor" if req.state == "submitted" else "validator"
        outcome = {
            "prevalidate": "prevalidated",
            "approve": "approved",
            "return": "returned",
        }[body.decision]
        pre = next(
            (
                r
                for r in rows
                if r.stage == "supervisor" and r.outcome == "prevalidated"
            ),
            None,
        )
        req.state = outcome
        db.add(
            ReversementDecision(
                activity_id=item.id,
                request_id=req.id,
                stage=stage,
                outcome=outcome,
                actor_id=actor.id,
                actor_role=actor.role,
                decided_at=now,
                reason=body.reason,
                prevalidation_decision_id=pre.id
                if stage == "validator" and outcome == "approved" and pre
                else None,
            )
        )
        mark_review_handled(db, "reversement", req.id, stage, now)
        notification_ids = []
        if outcome == "prevalidated":
            notification_ids = record_review_notifications(
                db,
                auth,
                item,
                req,
                "reversement",
                "validator",
                exclude_user_id=actor.id,
            )
        elif outcome == "returned":
            notification_ids = record_agent_notifications(
                db,
                auth,
                item,
                req,
                "reversement",
                kind="financial_correction",
                reason=body.reason,
            )
        else:
            notification_ids = record_agent_notifications(
                db, auth, item, req, "reversement", kind="financial_approved"
            )
        item.version += 1
        item.updated_at = now
        db.flush()
        auth.business_audit(
            db,
            f"reversement.{outcome}",
            actor.id,
            req.id,
            {
                "context_id": CONTEXT,
                "activity_id": item.id,
                "request_id": req.id,
                "amount": str(req.amount),
                "before_state": before,
                "after_state": outcome,
                "reason": body.reason,
            },
        )
        payload = output(db, req, actor.role, actor.id)
        payload["activity_version"] = item.version
        return Result(payload, tuple(notification_ids))


def cancel(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    request_id: str,
    body: Cancellation,
) -> Result:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, *credentials, permission="repayment.cancel_request", mutation=True
        )
        item = get_activity(db, identifier, actor=actor)
        db.refresh(item, with_for_update=True)
        req = db.scalar(
            select(ReversementRequest)
            .where(
                ReversementRequest.id == request_id,
                ReversementRequest.activity_id == item.id,
            )
            .with_for_update()
        )
        if not req:
            raise AuthError(404, "reversement_not_found")
        if not can_manage_reversement(db, item, actor.role, actor.id, lock=True):
            raise AuthError(403, "activity_assignment_required")
        if item.version != body.expected_version or req.state not in {
            "submitted",
            "prevalidated",
        }:
            raise AuthError(409, "cancellation_ineligible")
        now = auth.now(db)
        before = req.state
        req.state = "cancelled"
        req.cancelled_by_id = actor.id
        req.cancelled_at = now
        req.cancellation_reason = body.reason
        item.version += 1
        item.updated_at = now
        db.flush()
        auth.business_audit(
            db,
            "reversement.cancel",
            actor.id,
            req.id,
            {
                "context_id": CONTEXT,
                "activity_id": item.id,
                "request_id": req.id,
                "amount": str(req.amount),
                "before_state": before,
                "after_state": "cancelled",
                "reason": body.reason,
            },
        )
        payload = output(
            db,
            req,
            actor.role,
            actor.id,
            can_manage=True,
            processing=processing_allowed(item),
        )
        payload["activity_version"] = item.version
        return Result(payload)
