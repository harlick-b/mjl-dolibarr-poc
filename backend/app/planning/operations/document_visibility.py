"""Publication evidence for submitted/approved document readers."""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.planning.core.models import (
    Activity,
    ActivityDocument,
    ActivityDocumentWithdrawal,
    ActivityRevisionDecision,
    DocumentPublication,
)
from app.planning.core.reader_projection import OVERSIGHT as OVERSIGHT


def origin_key(activity: Activity) -> str:
    # A cancelled amendment must never publish through a later amendment.
    revision = activity.current_revision_id or "initial"
    return f"{activity.amendment_id or activity.id}:{revision}"


def publish_documents(db: Session, activity: Activity, revision_id: str) -> None:
    identifiers = db.scalars(
        select(ActivityDocument.id).where(
            ActivityDocument.activity_id == activity.id,
            or_(
                ActivityDocument.origin_key == origin_key(activity),
                select(DocumentPublication.document_id)
                .where(
                    DocumentPublication.document_id == ActivityDocument.id,
                    DocumentPublication.revision_id == activity.current_revision_id,
                )
                .exists(),
            ),
            ~select(DocumentPublication.document_id)
            .where(
                DocumentPublication.document_id == ActivityDocument.id,
                DocumentPublication.revision_id == revision_id,
            )
            .exists(),
        )
    )
    for identifier in identifiers:
        db.add(DocumentPublication(document_id=identifier, revision_id=revision_id))


def published_document_condition(*, approved: bool = False) -> ColumnElement[bool]:
    conditions = [DocumentPublication.document_id == ActivityDocument.id]
    if approved:
        conditions.append(
            select(ActivityRevisionDecision.id)
            .where(
                ActivityRevisionDecision.revision_id == DocumentPublication.revision_id,
                ActivityRevisionDecision.stage == "validator",
                ActivityRevisionDecision.outcome == "approved",
            )
            .exists()
        )
    return (
        select(DocumentPublication.document_id).where(*conditions).exists()
        & ~select(ActivityDocumentWithdrawal.document_id)
        .where(ActivityDocumentWithdrawal.document_id == ActivityDocument.id)
        .exists()
    )
