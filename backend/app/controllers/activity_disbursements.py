from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.controllers.financial_attachments import prepare_attachment
from app.planning.core.models import (
    DisbursementDecision as DisbursementDecisionModel,
)
from app.planning.core.models import (
    DisbursementRequest,
    Project,
)
from app.planning.core.service import (
    CONTEXT,
    get_activity_for_command,
    locked_mutation,
    principal,
)
from app.planning.finance.attachment_storage import PostgresRequestAttachmentStore
from app.planning.finance.disbursement import (
    allowed_actions,
    approved_amount,
    audit,
    decisions,
    exact_request,
    output,
    pending_request,
    verified_financial_basis,
)
from app.planning.finance.request_attachments import (
    RequestAttachment,
    attachment_values,
)
from app.planning.finance.reviewer_eligibility import (
    financial_review_exclusions,
    review_permission,
)
from app.planning.notifications.financial_notifications import (
    mark_review_handled,
    record_agent_notifications,
    record_review_notifications,
)
from app.planning.operations.execution import pause_reason
from app.serializers.activity_disbursements import (
    DisbursementCancellation,
    DisbursementDecision,
    DisbursementSubmit,
)


@dataclass(frozen=True)
class ActivityDisbursementResult:
    payload: dict[str, Any]
    notification_ids: tuple[str, ...] = ()


def submit_activity_disbursement(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: DisbursementSubmit,
    attachment: RequestAttachment | None = None,
    storage: PostgresRequestAttachmentStore | None = None,
) -> ActivityDisbursementResult:
    attachment = prepare_attachment(
        auth,
        credentials,
        identifier,
        attachment,
        storage,
        permission="disbursement.request",
    )
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, *credentials, permission="disbursement.request", mutation=True
        )
        if attachment and not permissions_for(db, actor).allows("document.upload"):
            raise AuthError(403, "business_forbidden")
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if item.approved_revision_id != body.expected_approved_revision_id:
            raise AuthError(409, "approved_revision_stale")
        project = db.get(Project, item.request_project_id, with_for_update=True)
        reason = pause_reason(
            db, item, project, allow_amendment_draft=bool(item.amendment_expense_facts)
        )
        if reason:
            raise AuthError(409, reason)
        if pending_request(db, item.id, lock=True):
            raise AuthError(409, "disbursement_exists")
        total, operations, authors = verified_financial_basis(db, item)
        amount = int(body.amount)
        remaining = total - approved_amount(
            db, item.id, body.expected_approved_revision_id, lock=True
        )
        if remaining <= 0:
            raise AuthError(409, "disbursement_fully_authorized")
        if amount > remaining:
            raise AuthError(422, "disbursement_amount_exceeds_spending")
        excluded = financial_review_exclusions(db, item.id, actor.id) | authors
        now = auth.now(db)
        created = DisbursementRequest(
            context_id=CONTEXT,
            activity_id=item.id,
            approved_revision_id=item.approved_revision_id,
            snapshot={
                "allocation": str(item.allocation),
                "operations": operations,
                "excluded_reviewer_ids": sorted(excluded),
            },
            amount=amount,
            observation=body.observation,
            **attachment_values(attachment),
            submitter_id=actor.id,
            submitted_at=now,
            state="submitted",
        )
        db.add(created)
        item.version += 1
        item.updated_at = now
        db.flush()
        audit(auth, db, "disbursement.submit", actor.id, created, None)
        notification_ids = record_review_notifications(
            db, auth, item, created, "disbursement", "supervisor"
        )
        result = output(db, created, actor.role, actor.id)
        result["activity_version"] = item.version
        return ActivityDisbursementResult(result, tuple(notification_ids))


def decide_activity_disbursement(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    request_id: str,
    body: DisbursementDecision,
) -> ActivityDisbursementResult:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            *credentials,
            permission="finance.read",
            mutation=True,
        )
        item = get_activity_for_command(db, identifier, actor, assigned=False)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        financial = exact_request(db, item.id, request_id, lock=True)
        rows = decisions(db, financial.id)
        rights = permissions_for(db, actor)
        if not rights.allows(
            review_permission("disbursement", financial.state, body.decision)
        ):
            raise AuthError(403, "business_forbidden")
        actions = allowed_actions(rights, actor.id, financial, rows)
        if body.decision not in actions:
            raise AuthError(409, "decision_ineligible")
        if body.decision == "return" and not body.reason:
            raise AuthError(422, "reason_required")
        before = financial.state
        now = auth.now(db)
        if financial.state == "submitted":
            stage = "supervisor"
            outcome = "prevalidated" if body.decision == "prevalidate" else "returned"
            financial.state = (
                "prevalidated" if outcome == "prevalidated" else "returned"
            )
            prevalidation_id = None
        else:
            stage = "validator"
            outcome = "approved" if body.decision == "approve" else "returned"
            financial.state = "approved" if outcome == "approved" else "returned"
            prevalidation = next(
                (
                    row
                    for row in rows
                    if row.stage == "supervisor" and row.outcome == "prevalidated"
                ),
                None,
            )
            if not prevalidation:
                raise AuthError(409, "decision_ineligible")
            prevalidation_id = prevalidation.id if outcome == "approved" else None
        db.add(
            DisbursementDecisionModel(
                activity_id=item.id,
                request_id=financial.id,
                stage=stage,
                outcome=outcome,
                actor_id=actor.id,
                actor_role=actor.role,
                decided_at=now,
                reason=body.reason,
                prevalidation_decision_id=prevalidation_id,
            )
        )
        mark_review_handled(db, "disbursement", financial.id, stage, now)
        if outcome == "prevalidated":
            notification_ids = record_review_notifications(
                db,
                auth,
                item,
                financial,
                "disbursement",
                "validator",
                exclude_user_id=actor.id,
            )
        elif outcome == "returned":
            notification_ids = record_agent_notifications(
                db,
                auth,
                item,
                financial,
                "disbursement",
                kind="financial_correction",
                reason=body.reason,
            )
        else:
            notification_ids = record_agent_notifications(
                db,
                auth,
                item,
                financial,
                "disbursement",
                kind="financial_approved",
            )
        item.version += 1
        item.updated_at = now
        db.flush()
        audit(auth, db, f"disbursement.{outcome}", actor.id, financial, before)
        result = output(db, financial, actor.role, actor.id)
        result["activity_version"] = item.version
        return ActivityDisbursementResult(
            result,
            tuple(notification_ids) if outcome != "approved" else (),
        )


def cancel_activity_disbursement(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    request_id: str,
    body: DisbursementCancellation,
) -> ActivityDisbursementResult:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            *credentials,
            permission="disbursement.cancel_request",
            mutation=True,
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        financial = exact_request(db, item.id, request_id, lock=True)
        if financial.state not in {"submitted", "prevalidated"}:
            raise AuthError(409, "cancellation_ineligible")
        before = financial.state
        now = auth.now(db)
        financial.state = "cancelled"
        financial.cancelled_by_id = actor.id
        financial.cancelled_at = now
        financial.cancellation_reason = body.reason
        mark_review_handled(
            db,
            "disbursement",
            financial.id,
            "supervisor" if before == "submitted" else "validator",
            now,
        )
        item.version += 1
        item.updated_at = now
        db.flush()
        audit(auth, db, "disbursement.cancel", actor.id, financial, before)
        result = output(db, financial, actor.role, actor.id)
        result["activity_version"] = item.version
        return ActivityDisbursementResult(result)
