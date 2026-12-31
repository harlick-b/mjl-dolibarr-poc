from dataclasses import dataclass
from typing import Any, cast

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.controllers.financial_attachments import prepare_attachment
from app.planning.core.models import VirementDecision as VirementDecisionModel
from app.planning.core.models import VirementRequest
from app.planning.core.service import (
    CONTEXT,
    get_activity_for_command,
    locked_mutation,
    principal,
)
from app.planning.finance.attachment_storage import PostgresRequestAttachmentStore
from app.planning.finance.disbursement import verified_financial_basis
from app.planning.finance.request_attachments import (
    RequestAttachment,
    attachment_values,
)
from app.planning.finance.reviewer_eligibility import (
    financial_review_exclusions,
    review_permission,
)
from app.planning.finance.virement import (
    allowed_actions,
    audit,
    exact_request,
    output,
    pending_request,
    request_decisions,
    verified_source,
)
from app.planning.notifications.financial_notifications import (
    mark_review_handled,
    record_agent_notifications,
    record_review_notifications,
)
from app.serializers.activity_virements import (
    VirementCancellation,
    VirementDecision,
    VirementSubmit,
)


@dataclass(frozen=True)
class ActivityVirementResult:
    payload: dict[str, Any]
    notification_ids: tuple[str, ...] = ()


def submit_activity_virement(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: VirementSubmit,
    attachment: RequestAttachment | None = None,
    storage: PostgresRequestAttachmentStore | None = None,
) -> ActivityVirementResult:
    attachment = prepare_attachment(
        auth,
        credentials,
        identifier,
        attachment,
        storage,
        permission="transfer.request",
    )
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, *credentials, permission="transfer.request", mutation=True
        )
        if attachment and not permissions_for(db, actor).allows("document.upload"):
            raise AuthError(403, "business_forbidden")
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if pending_request(db, item.id, lock=True):
            raise AuthError(409, "virement_exists")
        source = verified_source(
            db, item, body.expected_disbursement_request_id, lock=True
        )
        amount = int(body.amount)
        effective_total, _operations, _authors = verified_financial_basis(
            db, item, lock=True
        )
        approved_total = (
            db.scalar(
                select(func.coalesce(func.sum(VirementRequest.amount), 0)).where(
                    VirementRequest.activity_id == item.id,
                    VirementRequest.state == "approved",
                )
            )
            or 0
        )
        remaining = effective_total - int(approved_total)
        if remaining <= 0:
            raise AuthError(409, "virement_fully_authorized")
        source_remaining = source.amount - int(
            db.scalar(
                select(func.coalesce(func.sum(VirementRequest.amount), 0)).where(
                    VirementRequest.disbursement_request_id == source.id,
                    VirementRequest.state == "approved",
                )
            )
            or 0
        )
        if amount > min(remaining, source_remaining):
            raise AuthError(422, "virement_amount_exceeds_authorized")
        excluded = set(
            cast(list[str], source.snapshot.get("excluded_reviewer_ids", []))
        )
        excluded.update(financial_review_exclusions(db, item.id, actor.id))
        now = auth.now(db)
        created = VirementRequest(
            context_id=CONTEXT,
            activity_id=item.id,
            disbursement_request_id=source.id,
            amount=amount,
            observation=body.observation,
            **attachment_values(attachment),
            excluded_reviewer_ids=sorted(excluded),
            submitter_id=actor.id,
            submitted_at=now,
            state="submitted",
        )
        db.add(created)
        item.version += 1
        item.updated_at = now
        db.flush()
        audit(auth, db, "virement.submit", actor.id, created, source, None)
        notification_ids = record_review_notifications(
            db, auth, item, created, "virement", "supervisor"
        )
        result = output(db, created, actor.role, actor.id)
        result["activity_version"] = item.version
        return ActivityVirementResult(result, tuple(notification_ids))


def decide_activity_virement(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    request_id: str,
    body: VirementDecision,
) -> ActivityVirementResult:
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
        source = verified_source(db, item, financial.disbursement_request_id, lock=True)
        rows = request_decisions(db, financial.id)
        rights = permissions_for(db, actor)
        if not rights.allows(
            review_permission("transfer", financial.state, body.decision)
        ):
            raise AuthError(403, "business_forbidden")
        if body.decision not in allowed_actions(rights, actor.id, financial, rows):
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
                (row for row in rows if row.stage == "supervisor"), None
            )
            if not prevalidation:
                raise AuthError(409, "decision_ineligible")
            prevalidation_id = prevalidation.id
        db.add(
            VirementDecisionModel(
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
        mark_review_handled(db, "virement", financial.id, stage, now)
        if outcome == "prevalidated":
            notification_ids = record_review_notifications(
                db,
                auth,
                item,
                financial,
                "virement",
                "validator",
                exclude_user_id=actor.id,
            )
        elif outcome == "returned":
            notification_ids = record_agent_notifications(
                db,
                auth,
                item,
                financial,
                "virement",
                kind="financial_correction",
                reason=body.reason,
            )
        else:
            notification_ids = record_agent_notifications(
                db,
                auth,
                item,
                financial,
                "virement",
                kind="financial_approved",
            )
        item.version += 1
        item.updated_at = now
        db.flush()
        audit(auth, db, f"virement.{outcome}", actor.id, financial, source, before)
        result = output(db, financial, actor.role, actor.id)
        result["activity_version"] = item.version
        return ActivityVirementResult(
            result,
            tuple(notification_ids) if outcome != "approved" else (),
        )


def cancel_activity_virement(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    request_id: str,
    body: VirementCancellation,
) -> ActivityVirementResult:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, *credentials, permission="transfer.cancel_request", mutation=True
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        financial = exact_request(db, item.id, request_id, lock=True)
        source = verified_source(db, item, financial.disbursement_request_id, lock=True)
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
            "virement",
            financial.id,
            "supervisor" if before == "submitted" else "validator",
            now,
        )
        item.version += 1
        item.updated_at = now
        db.flush()
        audit(auth, db, "virement.cancel", actor.id, financial, source, before)
        result = output(db, financial, actor.role, actor.id)
        result["activity_version"] = item.version
        return ActivityVirementResult(result)
