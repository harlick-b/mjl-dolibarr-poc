from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.planning.core.models import VirementConfirmation


def output(row: VirementConfirmation) -> dict[str, Any]:
    return {
        "id": row.id,
        "activity_id": row.activity_id,
        "request_id": row.request_id,
        "revision": row.revision,
        "amount": str(row.amount),
        "transfer_date": row.transfer_date.isoformat(),
        "note": row.note,
        "actor_id": row.actor_id,
        "recorded_at": row.recorded_at.isoformat(),
        "correction_reason": row.correction_reason,
    }


def current(
    db: Session, request_id: str, *, lock: bool = False
) -> VirementConfirmation | None:
    statement = (
        select(VirementConfirmation)
        .where(VirementConfirmation.request_id == request_id)
        .order_by(VirementConfirmation.revision.desc())
        .limit(1)
    )
    if lock:
        statement = statement.with_for_update()
    return db.scalar(statement)
