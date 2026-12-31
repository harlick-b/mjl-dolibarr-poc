from typing import Any, cast
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.auth.models import User
from app.auth.permissions import EffectivePermissions
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityRevision,
    ActivityRevisionDecision,
    DisbursementRequest,
    Project,
    ReversementDeclaration,
    ReversementRequest,
    VirementConfirmation,
    VirementDecision,
    VirementRequest,
)
from app.planning.core.service import (
    CONTEXT,
    can_manage_reversement,
    get_activity,
    has_approved_transfer_history,
    is_assigned_agent,
)
from app.planning.finance import actor_display_names
from app.planning.finance.disbursement import (
    verified_financial_basis,
)
from app.planning.finance.request_attachments import attachment_output
from app.planning.finance.reviewer_eligibility import financial_actions
from app.planning.operations.execution import pause_reason


def active_request(
    db: Session, activity_id: str, *, lock: bool = False
) -> VirementRequest | None:
    statement = (
        select(VirementRequest)
        .where(
            VirementRequest.activity_id == activity_id,
            VirementRequest.state.not_in(("returned", "cancelled")),
        )
        .order_by(VirementRequest.submitted_at.desc(), VirementRequest.id.desc())
        .limit(1)
    )
    if lock:
        statement = statement.with_for_update()
    return db.scalar(statement)


def pending_request(
    db: Session, activity_id: str, *, lock: bool = False
) -> VirementRequest | None:
    statement = select(VirementRequest).where(
        VirementRequest.activity_id == activity_id,
        VirementRequest.state.in_(("submitted", "prevalidated")),
    )
    if lock:
        statement = statement.with_for_update()
    return db.scalar(statement)


def approved_amount_for_source(
    db: Session, source_id: str, *, lock: bool = False
) -> int:
    statement = select(VirementRequest).where(
        VirementRequest.disbursement_request_id == source_id,
        VirementRequest.state == "approved",
    )
    if lock:
        statement = statement.with_for_update()
    return sum(row.amount for row in db.scalars(statement))


def settlement_ready_for_reversement(
    db: Session, item: Activity, *, lock: bool = False
) -> bool:
    spent, _operations, _authors = verified_financial_basis(db, item, lock=lock)
    source_statement = select(DisbursementRequest).where(
        DisbursementRequest.activity_id == item.id,
        DisbursementRequest.state == "approved",
    )
    if item.effective_spending_amount is None and not has_approved_transfer_history(
        db, item
    ):
        source_statement = source_statement.where(
            DisbursementRequest.approved_revision_id == item.approved_revision_id
        )
    virement_statement = select(VirementRequest).where(
        VirementRequest.activity_id == item.id,
        VirementRequest.state == "approved",
    )
    if lock:
        source_statement = source_statement.with_for_update()
        virement_statement = virement_statement.with_for_update()
    sources = list(db.scalars(source_statement))
    virements = list(db.scalars(virement_statement))
    source_ids = {row.id for row in sources}
    if (
        sum(row.amount for row in sources)
        if item.effective_spending_amount is None
        else min(spent, sum(row.amount for row in sources))
    ) != spent or sum(row.amount for row in virements) != spent:
        return False
    if any(row.disbursement_request_id not in source_ids for row in virements):
        return False
    if not virements:
        return False
    confirmation_statement = (
        select(VirementConfirmation)
        .where(VirementConfirmation.request_id.in_(row.id for row in virements))
        .order_by(
            VirementConfirmation.request_id,
            VirementConfirmation.revision.desc(),
        )
    )
    if lock:
        confirmation_statement = confirmation_statement.with_for_update()
    confirmations: dict[str, VirementConfirmation] = {}
    for confirmation in db.scalars(confirmation_statement):
        confirmations.setdefault(confirmation.request_id, confirmation)
    if any(
        row.id not in confirmations or confirmations[row.id].amount != row.amount
        for row in virements
    ):
        return False
    return True


def request_decisions(db: Session, request_id: str) -> list[VirementDecision]:
    return list(
        db.scalars(
            select(VirementDecision)
            .where(VirementDecision.request_id == request_id)
            .order_by(VirementDecision.decided_at, VirementDecision.id)
        )
    )


def source_request(
    db: Session, activity_id: str, request_id: str, *, lock: bool = False
) -> DisbursementRequest:
    statement = select(DisbursementRequest).where(
        DisbursementRequest.id == request_id,
        DisbursementRequest.activity_id == activity_id,
    )
    if lock:
        statement = statement.with_for_update()
    result = db.scalar(statement)
    if not result:
        raise AuthError(404, "disbursement_not_found")
    return result


def snapshot_spending(source: DisbursementRequest) -> int:
    operations = source.snapshot.get("operations")
    if not isinstance(operations, list):
        raise AuthError(409, "financial_basis_stale")
    amounts: list[int] = []
    for operation in operations:
        amount = operation.get("actual_spent") if isinstance(operation, dict) else None
        if (
            not isinstance(amount, str)
            or not amount.isascii()
            or not amount.isdecimal()
        ):
            raise AuthError(409, "financial_basis_stale")
        amounts.append(int(amount))
    return sum(amounts)


def verified_source(
    db: Session,
    item: Activity,
    request_id: str,
    *,
    lock: bool = False,
    allow_closed: bool = False,
) -> DisbursementRequest:
    project = db.get(Project, item.request_project_id, with_for_update=lock)
    reason = pause_reason(
        db, item, project, allow_amendment_draft=bool(item.amendment_expense_facts)
    )
    if reason and not (allow_closed and item.state == "closed"):
        raise AuthError(409, reason)
    source = source_request(db, item.id, request_id, lock=lock)
    if source.state != "approved":
        raise AuthError(409, "disbursement_not_approved")
    total, operations, _authors = verified_financial_basis(db, item)
    source_operations = source.snapshot.get("operations")
    if item.effective_spending_amount is not None:
        source_revision = db.get(ActivityRevision, source.approved_revision_id)
        if source_revision is None:
            raise AuthError(409, "financial_basis_stale")
        revisions = db.scalars(
            select(ActivityRevision)
            .join(
                ActivityRevisionDecision,
                ActivityRevisionDecision.revision_id == ActivityRevision.id,
            )
            .where(
                ActivityRevision.activity_id == item.id,
                ActivityRevision.revision_number > source_revision.revision_number,
                ActivityRevisionDecision.stage == "validator",
                ActivityRevisionDecision.outcome == "approved",
            )
            .order_by(ActivityRevision.revision_number)
        )
        for revision in revisions:
            correction = cast(
                dict[str, Any] | None, revision.snapshot.get("expense_correction")
            )
            if correction:
                if source_operations != correction["operations_before"]:
                    raise AuthError(409, "financial_basis_stale")
                source_operations = correction["operations_after"]
    if (
        (
            source.approved_revision_id != item.approved_revision_id
            and item.effective_spending_amount is None
            and not has_approved_transfer_history(db, item)
        )
        or (source.amount > total and item.effective_spending_amount is None)
        or source.snapshot.get("allocation") != str(item.allocation)
        or source_operations != operations
    ):
        raise AuthError(409, "financial_basis_stale")
    return source


def exact_request(
    db: Session, activity_id: str, request_id: str, *, lock: bool = False
) -> VirementRequest:
    try:
        request_id = str(UUID(request_id))
    except ValueError:
        raise AuthError(404, "virement_not_found") from None
    statement = select(VirementRequest).where(
        VirementRequest.id == request_id,
        VirementRequest.activity_id == activity_id,
    )
    if lock:
        statement = statement.with_for_update()
    result = db.scalar(statement)
    if not result:
        raise AuthError(404, "virement_not_found")
    return result


def allowed_actions(
    rights: EffectivePermissions,
    actor_id: str,
    financial: VirementRequest,
    rows: list[VirementDecision],
    *,
    assigned: bool = False,
    can_manage: bool = False,
    processing: bool = True,
) -> list[str]:
    return financial_actions(
        rights,
        "transfer",
        actor_id,
        financial.state,
        set(financial.excluded_reviewer_ids),
        rows,
        responsible=assigned or can_manage,
        processing=processing,
    )


def output(
    db: Session,
    financial: VirementRequest,
    role: str,
    actor_id: str,
    *,
    assigned: bool | None = None,
) -> dict[str, Any]:
    return outputs(db, [financial], role, actor_id, assigned=assigned)[0]


def outputs(
    db: Session,
    financials: list[VirementRequest],
    role: str,
    actor_id: str,
    *,
    assigned: bool | None = None,
) -> list[dict[str, Any]]:
    if not financials:
        return []
    activity_id = financials[0].activity_id
    source_ids = {row.disbursement_request_id for row in financials}
    sources = {
        row.id: row
        for row in db.scalars(
            select(DisbursementRequest).where(
                DisbursementRequest.id.in_(source_ids),
                DisbursementRequest.activity_id == activity_id,
            )
        )
    }
    request_ids = [row.id for row in financials]
    decision_rows = list(
        db.scalars(
            select(VirementDecision)
            .where(VirementDecision.request_id.in_(request_ids))
            .order_by(
                VirementDecision.request_id,
                VirementDecision.decided_at,
                VirementDecision.id,
            )
        )
    )
    decisions_by_request: dict[str, list[VirementDecision]] = {}
    for decision in decision_rows:
        decisions_by_request.setdefault(decision.request_id, []).append(decision)
    actors = actor_display_names(
        db,
        [
            *(row.submitter_id for row in financials),
            *(row.actor_id for row in decision_rows),
        ],
    )
    confirmation_rows = list(
        db.scalars(
            select(VirementConfirmation)
            .where(VirementConfirmation.request_id.in_(request_ids))
            .order_by(
                VirementConfirmation.request_id,
                VirementConfirmation.revision.desc(),
            )
        )
    )
    confirmations: dict[str, VirementConfirmation] = {}
    for confirmation_row in confirmation_rows:
        confirmations.setdefault(confirmation_row.request_id, confirmation_row)
    reversement = db.scalar(
        select(ReversementDeclaration)
        .where(ReversementDeclaration.activity_id == activity_id)
        .order_by(
            ReversementDeclaration.recorded_at.desc(),
            ReversementDeclaration.id.desc(),
        )
        .limit(1)
    )
    reversement_request = db.scalar(
        select(ReversementRequest)
        .where(
            ReversementRequest.activity_id == activity_id,
            ReversementRequest.state.not_in(("returned", "cancelled")),
        )
        .order_by(ReversementRequest.submitted_at.desc())
        .limit(1)
    )
    item = get_activity(db, activity_id)
    project = db.get(Project, item.request_project_id)
    settlement_allowed = (
        pause_reason(
            db, item, project, allow_amendment_draft=bool(item.amendment_expense_facts)
        )
        is None
    )
    rights = permissions_for(db, db.get_one(User, actor_id))
    can_work = (
        is_assigned_agent(db, activity_id, actor_id) if assigned is None else assigned
    )
    can_reversement = can_manage_reversement(db, item, role, actor_id)
    settlement_ready: bool | None = None
    result: list[dict[str, Any]] = []
    for financial in financials:
        source = sources.get(financial.disbursement_request_id)
        if source is None:
            raise AuthError(404, "disbursement_not_found")
        rows = decisions_by_request.get(financial.id, [])
        confirmation = confirmations.get(financial.id)
        actions = allowed_actions(rights, actor_id, financial, rows, assigned=can_work)
        if (
            can_work
            and rights.allows(
                "transfer.correct_declaration" if confirmation else "transfer.declare"
            )
            and financial.state == "approved"
            and settlement_allowed
            and reversement is None
        ):
            actions.append(
                "correct_confirmation" if confirmation else "declare_confirmation"
            )
        reversement_output: dict[str, Any] | None = None
        if confirmation and financial.state == "approved":
            allocation = source.snapshot.get("allocation")
            if (
                not isinstance(allocation, str)
                or not allocation.isascii()
                or not allocation.isdecimal()
            ):
                raise AuthError(409, "financial_basis_stale")
            required = int(allocation) - (
                item.effective_spending_amount
                if item.effective_spending_amount is not None
                else snapshot_spending(source)
            )
            if required < 0:
                raise AuthError(409, "financial_insufficiency_unresolved")
            reversement_actions = ["read"]
            if (
                can_reversement
                and required > 0
                and (settlement_allowed or item.state == "closed")
            ):
                if settlement_ready is None:
                    settlement_ready = settlement_ready_for_reversement(db, item)
                if settlement_ready:
                    if reversement and rights.allows("repayment.correct_declaration"):
                        reversement_actions.append("correct")
                    elif (
                        not reversement
                        and rights.allows("repayment.declare")
                        and reversement_request
                        and reversement_request.state == "approved"
                    ):
                        reversement_actions.append("declare")
            reversement_output = {
                "required_amount": str(required),
                "request_state": (
                    reversement_request.state if reversement_request else None
                ),
                "declared_amount": str(reversement.amount) if reversement else "0",
                "status": (
                    "not_required"
                    if required == 0
                    else "declared"
                    if reversement
                    else "required"
                ),
                "current_declaration": (
                    {
                        "id": reversement.id,
                        "request_id": reversement.request_id,
                        "revision": reversement.revision,
                        "returned_amount": str(reversement.amount),
                        "return_date": reversement.return_date.isoformat(),
                        "note": reversement.note,
                        "actor_id": reversement.actor_id,
                        "recorded_at": reversement.recorded_at.isoformat(),
                        "correction_reason": reversement.correction_reason,
                    }
                    if reversement
                    else None
                ),
                "allowed_actions": reversement_actions,
            }
        result.append(
            {
                "id": financial.id,
                "activity_id": financial.activity_id,
                "disbursement_request_id": source.id,
                "approved_revision_id": source.approved_revision_id,
                "amount": str(financial.amount),
                "observation": financial.observation,
                "attachment": attachment_output(financial)
                if rights.allows("document.read")
                else None,
                "state": financial.state,
                "submitter_id": financial.submitter_id,
                "submitter_name": actors.get(
                    financial.submitter_id, "Utilisateur indisponible"
                ),
                "submitted_at": financial.submitted_at.isoformat(),
                "cancellation": (
                    {
                        "actor_id": financial.cancelled_by_id,
                        "occurred_at": (
                            financial.cancelled_at.isoformat()
                            if financial.cancelled_at
                            else None
                        ),
                        "reason": financial.cancellation_reason,
                        "correction_revision_id": financial.cancelled_by_revision_id,
                    }
                    if financial.state == "cancelled"
                    else None
                ),
                "decisions": [
                    {
                        "id": row.id,
                        "stage": row.stage,
                        "outcome": row.outcome,
                        "actor_id": row.actor_id,
                        "actor_name": actors.get(
                            row.actor_id, "Utilisateur indisponible"
                        ),
                        "actor_role": row.actor_role,
                        "decided_at": row.decided_at.isoformat(),
                        "reason": row.reason,
                        "prevalidation_decision_id": row.prevalidation_decision_id,
                    }
                    for row in rows
                ],
                "allowed_actions": actions,
                "current_confirmation": (
                    {
                        "id": confirmation.id,
                        "revision": confirmation.revision,
                        "amount": str(confirmation.amount),
                        "transfer_date": confirmation.transfer_date.isoformat(),
                        "note": confirmation.note,
                        "actor_id": confirmation.actor_id,
                        "recorded_at": confirmation.recorded_at.isoformat(),
                        "correction_reason": confirmation.correction_reason,
                    }
                    if confirmation
                    else None
                ),
                "reversement": reversement_output,
            }
        )
    return result


def audit(
    auth: AuthService,
    db: Session,
    action: str,
    actor_id: str,
    financial: VirementRequest,
    source: DisbursementRequest,
    before: str | None,
) -> None:
    reason = financial.cancellation_reason if financial.state == "cancelled" else None
    if financial.state == "returned":
        reason = db.scalar(
            select(VirementDecision.reason).where(
                VirementDecision.request_id == financial.id,
                VirementDecision.outcome == "returned",
            )
        )
    auth.business_audit(
        db,
        action,
        actor_id,
        financial.id,
        {
            "reason": reason,
            "context_id": CONTEXT,
            "activity_id": financial.activity_id,
            "request_id": financial.id,
            "disbursement_request_id": source.id,
            "amount": str(financial.amount),
            "before_state": before,
            "after_state": financial.state,
        },
    )
