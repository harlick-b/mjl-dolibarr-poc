from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError
from app.planning.core.models import ReversementDeclaration


def output(row: ReversementDeclaration) -> dict[str, Any]:
    return {
        "id": row.id,
        "activity_id": row.activity_id,
        "request_id": row.request_id,
        "reversement_request_id": row.reversement_request_id,
        "confirmation_id": row.confirmation_id,
        "revision": row.revision,
        "returned_amount": str(row.amount),
        "return_date": row.return_date.isoformat(),
        "note": row.note,
        "actor_id": row.actor_id,
        "recorded_at": row.recorded_at.isoformat(),
        "correction_reason": row.correction_reason,
    }


def current(
    db: Session, request_id: str, *, lock: bool = False
) -> ReversementDeclaration | None:
    statement = (
        select(ReversementDeclaration)
        .where(ReversementDeclaration.request_id == request_id)
        .order_by(ReversementDeclaration.revision.desc())
        .limit(1)
    )
    if lock:
        statement = statement.with_for_update()
    return db.scalar(statement)


def required_amount(snapshot: dict[str, object], spent: int) -> int:
    allocation = snapshot.get("allocation")
    if (
        not isinstance(allocation, str)
        or not allocation.isascii()
        or not allocation.isdecimal()
    ):
        raise AuthError(409, "financial_basis_stale")
    required = int(allocation) - spent
    if required < 0:
        raise AuthError(409, "financial_insufficiency_unresolved")
    return required
