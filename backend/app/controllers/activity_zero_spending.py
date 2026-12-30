from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Project,
    ZeroSpendingDeclaration,
)
from app.planning.core.models import (
    ZeroSpendingDecision as ZeroSpendingDecisionModel,
)
from app.planning.core.service import (
    CONTEXT,
    get_activity_for_command,
    locked_mutation,
    principal,
)
from app.planning.finance.disbursement import verified_financial_basis
from app.planning.finance.reviewer_eligibility import (
    financial_review_exclusions,
    review_permission,
)
from app.planning.finance.zero_spending import (
    allowed_actions,
    audit,
    current_declaration,
    decisions,
    exact_declaration,
    output,
)
from app.planning.notifications.financial_notifications import (
    mark_review_handled,
    record_agent_notifications,
    record_review_notifications,
)
from app.planning.operations.execution import pause_reason
from app.serializers.activity_zero_spending import (
    ZeroSpendingCancellation,
    ZeroSpendingDecision,
    ZeroSpendingSubmit,
)


@dataclass(frozen=True)
class ActivityZeroSpendingResult:
    payload: dict[str, Any]
    notification_ids: tuple[str, ...] = ()


def cancel_activity_zero_spending(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    declaration_id: str,
    body: ZeroSpendingCancellation,
) -> ActivityZeroSpendingResult:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            *credentials,
            permission="zero_spending.cancel_request",
            mutation=True,
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        declaration = exact_declaration(db, item.id, declaration_id, lock=True)
        if "cancel" not in allowed_actions(
            permissions_for(db, actor),
            actor.id,
            declaration,
            decisions(db, declaration.id),
            assigned=True,
        ):
            raise AuthError(409, "cancellation_ineligible")
        before = declaration.state
        now = auth.now(db)
        declaration.state = "cancelled"
        declaration.cancelled_by_id = actor.id
        declaration.cancelled_at = now
        declaration.cancellation_reason = body.reason
        mark_review_handled(
            db,
            "zero_spending",
            declaration.id,
            "validator" if before == "prevalidated" else "supervisor",
            now,
        )
        item.version += 1
        item.updated_at = now
        db.flush()
        audit(auth, db, "zero_spending.cancel", actor.id, declaration, before)
        result = output(db, declaration, actor.role, actor.id, assigned=True)
        result["activity_version"] = item.version
        return ActivityZeroSpendingResult(result)


def submit_activity_zero_spending(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: ZeroSpendingSubmit,
) -> ActivityZeroSpendingResult:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, *credentials, permission="zero_spending.declare", mutation=True
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if item.approved_revision_id != body.expected_approved_revision_id:
            raise AuthError(409, "approved_revision_stale")
        project = db.get(Project, item.request_project_id, with_for_update=True)
        reason = pause_reason(db, item, project)
        if reason:
            raise AuthError(409, reason)
        if current_declaration(db, item.id, lock=True):
            raise AuthError(409, "zero_spending_exists")
        total, operations, authors = verified_financial_basis(db, item, allow_zero=True)
        if total != 0:
            raise AuthError(409, "zero_spending_ineligible")
        excluded = financial_review_exclusions(db, item.id, actor.id) | authors
        now = auth.now(db)
        declaration = ZeroSpendingDeclaration(
            context_id=CONTEXT,
            activity_id=item.id,
            approved_revision_id=item.approved_revision_id,
            snapshot={
                "total": "0",
                "operations": operations,
                "excluded_reviewer_ids": sorted(excluded),
            },
            reason=body.reason,
            submitter_id=actor.id,
            submitted_at=now,
            state="submitted",
        )
        db.add(declaration)
        item.version += 1
        item.updated_at = now
        db.flush()
        audit(auth, db, "zero_spending.submit", actor.id, declaration, None)
        notification_ids = record_review_notifications(
            db, auth, item, declaration, "zero_spending", "supervisor"
        )
        result = output(db, declaration, actor.role, actor.id)
        result["activity_version"] = item.version
        return ActivityZeroSpendingResult(result, tuple(notification_ids))


def decide_activity_zero_spending(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    declaration_id: str,
    body: ZeroSpendingDecision,
) -> ActivityZeroSpendingResult:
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
        declaration = exact_declaration(db, item.id, declaration_id, lock=True)
        rows = decisions(db, declaration.id)
        rights = permissions_for(db, actor)
        if not rights.allows(
            review_permission("zero_spending", declaration.state, body.decision)
        ):
            raise AuthError(403, "business_forbidden")
        if body.decision not in allowed_actions(rights, actor.id, declaration, rows):
            raise AuthError(409, "decision_ineligible")
        if body.decision == "return" and not body.reason:
            raise AuthError(422, "reason_required")
        if body.decision != "return" and body.reason is not None:
            raise AuthError(422, "input_invalid")
        before = declaration.state
        now = auth.now(db)
        if declaration.state == "submitted":
            stage = "supervisor"
            outcome = "prevalidated" if body.decision == "prevalidate" else "returned"
            prevalidation_id = None
        else:
            stage = "validator"
            outcome = "approved" if body.decision == "approve" else "returned"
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
        declaration.state = outcome
        db.add(
            ZeroSpendingDecisionModel(
                activity_id=item.id,
                declaration_id=declaration.id,
                stage=stage,
                outcome=outcome,
                actor_id=actor.id,
                actor_role=actor.role,
                decided_at=now,
                reason=body.reason,
                prevalidation_decision_id=prevalidation_id,
            )
        )
        mark_review_handled(db, "zero_spending", declaration.id, stage, now)
        if outcome == "prevalidated":
            notification_ids = record_review_notifications(
                db,
                auth,
                item,
                declaration,
                "zero_spending",
                "validator",
                exclude_user_id=actor.id,
            )
        elif outcome == "returned":
            notification_ids = record_agent_notifications(
                db,
                auth,
                item,
                declaration,
                "zero_spending",
                kind="financial_correction",
                reason=body.reason,
            )
        else:
            notification_ids = record_agent_notifications(
                db,
                auth,
                item,
                declaration,
                "zero_spending",
                kind="financial_approved",
            )
        item.version += 1
        item.updated_at = now
        db.flush()
        audit(auth, db, f"zero_spending.{outcome}", actor.id, declaration, before)
        result = output(db, declaration, actor.role, actor.id)
        result["activity_version"] = item.version
        return ActivityZeroSpendingResult(
            result, tuple(notification_ids) if outcome != "approved" else ()
        )
