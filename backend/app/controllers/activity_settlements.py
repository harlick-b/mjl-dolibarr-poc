from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    ReversementDeclaration as ReversementDeclarationModel,
)
from app.planning.core.models import (
    VirementConfirmation,
    VirementRequest,
)
from app.planning.core.service import (
    CONTEXT,
    can_manage_reversement,
    get_activity,
    get_activity_for_command,
    locked_mutation,
    principal,
)
from app.planning.finance.reversement import (
    current as current_reversement,
)
from app.planning.finance.reversement import (
    output as reversement_output,
)
from app.planning.finance.reversement import (
    required_amount,
)
from app.planning.finance.virement import (
    exact_request,
    settlement_ready_for_reversement,
    snapshot_spending,
    verified_source,
)
from app.planning.finance.virement_confirmation import (
    current as current_confirmation,
)
from app.planning.finance.virement_confirmation import (
    output as confirmation_output,
)
from app.serializers.activity_settlements import (
    ReversementCorrection,
    ReversementDeclaration,
    VirementConfirmationCorrection,
    VirementConfirmationDeclaration,
)


def record_virement_confirmation(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    request_id: str,
    body: VirementConfirmationDeclaration,
    *,
    correction: bool,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(db, auth, *credentials, roles={"AGENT_SAISIE"}, mutation=True)
        item = get_activity_for_command(db, identifier, actor)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        financial = exact_request(db, item.id, request_id, lock=True)
        verified_source(db, item, financial.disbursement_request_id, lock=True)
        if financial.state != "approved":
            raise AuthError(409, "virement_not_approved")
        previous = current_confirmation(db, financial.id, lock=True)
        if db.scalar(
            select(ReversementDeclarationModel.id).where(
                ReversementDeclarationModel.activity_id == item.id
            )
        ):
            raise AuthError(409, "confirmation_frozen")
        if correction != (previous is not None):
            raise AuthError(
                409,
                "confirmation_required" if correction else "confirmation_exists",
            )
        today = db.scalar(
            select(text("(clock_timestamp() AT TIME ZONE 'Africa/Porto-Novo')::date"))
        )
        if today is None or body.transfer_date > today:
            raise AuthError(422, "transfer_date_invalid")
        if previous and (
            previous.transfer_date == body.transfer_date and previous.note == body.note
        ):
            raise AuthError(409, "confirmation_unchanged")
        now = auth.now(db)
        created = VirementConfirmation(
            activity_id=item.id,
            request_id=financial.id,
            revision=(previous.revision + 1) if previous else 1,
            amount=financial.amount,
            transfer_date=body.transfer_date,
            note=body.note,
            actor_id=actor.id,
            recorded_at=now,
            correction_reason=(
                body.reason
                if isinstance(body, VirementConfirmationCorrection)
                else None
            ),
        )
        db.add(created)
        item.version += 1
        item.updated_at = now
        db.flush()
        auth.business_audit(
            db,
            "virement_confirmation.corrected"
            if correction
            else "virement_confirmation.declared",
            actor.id,
            created.id,
            {
                "context_id": CONTEXT,
                "activity_id": item.id,
                "request_id": financial.id,
                "confirmation_id": created.id,
                "revision": created.revision,
                "amount": str(created.amount),
                "before": confirmation_output(previous) if previous else None,
                "after": confirmation_output(created),
                "reason": created.correction_reason,
            },
        )
        result = confirmation_output(created)
        result["activity_version"] = item.version
        return result


def record_reversement(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    request_id: str,
    body: ReversementDeclaration,
    *,
    correction: bool,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(db, auth, *credentials, roles={"AGENT_SAISIE"}, mutation=True)
        item = get_activity(db, identifier, actor=actor)
        db.refresh(item, with_for_update=True)
        if not can_manage_reversement(db, item, actor.role, actor.id, lock=True):
            raise AuthError(403, "activity_assignment_required")
        if item.state not in {"approved", "closed"}:
            raise AuthError(409, "activity_not_approved")
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        financial = exact_request(db, item.id, request_id, lock=True)
        source = verified_source(
            db,
            item,
            financial.disbursement_request_id,
            lock=True,
            allow_closed=True,
        )
        if financial.state != "approved":
            raise AuthError(409, "virement_not_approved")
        confirmation = current_confirmation(db, financial.id, lock=True)
        if not confirmation:
            raise AuthError(409, "virement_confirmation_required")
        if not settlement_ready_for_reversement(db, item, lock=True):
            raise AuthError(409, "virement_not_settled")
        amount = required_amount(
            source.snapshot,
            item.effective_spending_amount
            if item.effective_spending_amount is not None
            else snapshot_spending(source),
        )
        if amount == 0:
            raise AuthError(409, "reversement_not_required")
        previous = current_reversement(db, financial.id, lock=True)
        existing = db.scalar(
            select(ReversementDeclarationModel)
            .join(
                VirementRequest,
                VirementRequest.id == ReversementDeclarationModel.request_id,
            )
            .where(VirementRequest.activity_id == item.id)
            .order_by(
                ReversementDeclarationModel.recorded_at.desc(),
                ReversementDeclarationModel.id.desc(),
            )
            .limit(1)
            .with_for_update()
        )
        if existing is not None and existing.request_id != financial.id:
            raise AuthError(409, "reversement_exists")
        if correction != (previous is not None):
            raise AuthError(
                409,
                "reversement_required" if correction else "reversement_exists",
            )
        today = db.scalar(
            select(text("(clock_timestamp() AT TIME ZONE 'Africa/Porto-Novo')::date"))
        )
        if (
            today is None
            or body.return_date > today
            or body.return_date < confirmation.transfer_date
        ):
            raise AuthError(422, "return_date_invalid")
        if previous and (
            previous.return_date == body.return_date and previous.note == body.note
        ):
            raise AuthError(409, "reversement_unchanged")
        now = auth.now(db)
        created = ReversementDeclarationModel(
            activity_id=item.id,
            request_id=financial.id,
            confirmation_id=confirmation.id,
            revision=(previous.revision + 1) if previous else 1,
            amount=amount,
            return_date=body.return_date,
            note=body.note,
            actor_id=actor.id,
            recorded_at=now,
            correction_reason=(
                body.reason if isinstance(body, ReversementCorrection) else None
            ),
        )
        db.add(created)
        item.version += 1
        item.updated_at = now
        db.flush()
        auth.business_audit(
            db,
            "reversement.corrected" if correction else "reversement.declared",
            actor.id,
            created.id,
            {
                "context_id": CONTEXT,
                "activity_id": item.id,
                "request_id": financial.id,
                "confirmation_id": confirmation.id,
                "declaration_id": created.id,
                "revision": created.revision,
                "required_amount": str(amount),
                "returned_amount": str(created.amount),
                "before": reversement_output(previous) if previous else None,
                "after": reversement_output(created),
                "reason": created.correction_reason,
            },
        )
        result = reversement_output(created)
        result["activity_version"] = item.version
        return result
