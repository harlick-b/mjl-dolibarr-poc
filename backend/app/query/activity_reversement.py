from datetime import datetime
from urllib.parse import urlencode

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import ReversementDeclaration, ReversementRequest
from app.planning.core.service import (
    Cursor,
    can_manage_reversement,
    get_activity,
    locked_read,
    principal,
)
from app.planning.finance.attachment_storage import PostgresRequestAttachmentStore
from app.planning.finance.disbursement import verified_financial_basis
from app.planning.finance.request_attachments import (
    AttachmentDownload,
    attachment_download,
)
from app.planning.finance.reversement_request import output, outputs, processing_allowed
from app.planning.finance.virement import settlement_ready_for_reversement
from app.planning.operations.document_storage import DocumentStorageError


def retrieve(
    auth: AuthService, session_id: str | None, identifier: str, request_id: str
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="finance.read")
        item = get_activity(db, identifier, actor=actor, shared=False)
        row = db.scalar(
            select(ReversementRequest).where(
                ReversementRequest.id == request_id,
                ReversementRequest.activity_id == item.id,
            )
        )
        if not row:
            raise AuthError(404, "reversement_not_found")
        result = output(
            db,
            row,
            actor.role,
            actor.id,
            can_manage=can_manage_reversement(db, item, actor.role, actor.id),
            processing=processing_allowed(item),
        )
        result["activity_version"] = item.version
        return result


def retrieve_attachment(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    request_id: str,
    storage: PostgresRequestAttachmentStore | None = None,
) -> AttachmentDownload:
    storage = storage or PostgresRequestAttachmentStore()
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="document.download")
        if not permissions_for(db, actor).allows("finance.read"):
            raise AuthError(403, "business_forbidden")
        item = get_activity(db, identifier, actor=actor, shared=False)
        row = db.scalar(
            select(ReversementRequest).where(
                ReversementRequest.id == request_id,
                ReversementRequest.activity_id == item.id,
            )
        )
        if not row:
            raise AuthError(404, "reversement_not_found")
        snapshot = attachment_download(row)

        if snapshot.attachment_storage_backend == "postgres":
            return storage.read(snapshot)
    content = storage.read(snapshot)
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id, permission="document.download")
        if not permissions_for(db, actor).allows("finance.read"):
            raise AuthError(403, "business_forbidden")
        item = get_activity(db, identifier, actor=actor, shared=False)
        row = db.scalar(
            select(ReversementRequest).where(
                ReversementRequest.id == request_id,
                ReversementRequest.activity_id == item.id,
            )
        )
        if not row:
            raise AuthError(404, "reversement_not_found")
        current = attachment_download(row)

        if current != snapshot:
            raise DocumentStorageError
        return content


def listing(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    limit: int,
    token: str | None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="finance.read")
        item = get_activity(db, identifier, actor=actor, shared=False)
        cursor = Cursor(auth, "reversement-requests", item.id, limit)
        marker, direction = cursor.decode(token)
        conditions = [ReversementRequest.activity_id == item.id]
        if marker:
            try:
                marker_time_raw, marker_id = marker.split("|", 1)
                marker_time = datetime.fromisoformat(marker_time_raw)
            except (TypeError, ValueError):
                raise AuthError(422, "cursor_invalid") from None
            conditions.append(
                tuple_(ReversementRequest.submitted_at, ReversementRequest.id)
                < tuple_(marker_time, marker_id)
                if direction == "next"
                else tuple_(ReversementRequest.submitted_at, ReversementRequest.id)
                > tuple_(marker_time, marker_id)
            )
        order = (
            (ReversementRequest.submitted_at.desc(), ReversementRequest.id.desc())
            if direction == "next"
            else (ReversementRequest.submitted_at.asc(), ReversementRequest.id.asc())
        )
        rows = list(
            db.scalars(
                select(ReversementRequest)
                .where(*conditions)
                .order_by(*order)
                .limit(limit + 1)
            )
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()
        can_manage = can_manage_reversement(db, item, actor.role, actor.id)
        can_submit = False
        has_declaration = (
            db.scalar(
                select(ReversementDeclaration.id).where(
                    ReversementDeclaration.activity_id == item.id
                )
            )
            is not None
        )
        has_active_request = (
            db.scalar(
                select(ReversementRequest.id).where(
                    ReversementRequest.activity_id == item.id,
                    ReversementRequest.state.not_in(("returned", "cancelled")),
                )
            )
            is not None
        )
        if (
            can_manage
            and permissions_for(db, actor).allows("repayment.request")
            and processing_allowed(item)
            and item.allocation is not None
            and not has_declaration
            and not has_active_request
        ):
            try:
                spending, _operations, _authors = verified_financial_basis(
                    db, item, lock=True
                )
                can_submit = (
                    item.allocation > spending
                    and settlement_ready_for_reversement(db, item)
                )
            except AuthError:
                can_submit = False

        def link(row: ReversementRequest, move: str) -> str:
            marker_value = f"{row.submitted_at.isoformat()}|{row.id}"
            query = urlencode(
                {"limit": limit, "cursor": cursor.encode(marker_value, move)}
            )
            return (
                f"{auth.policy.origin}/api/v1/activities/{item.id}/"
                f"reversement-requests/?{query}"
            )

        return {
            "allowed_actions": ["submit"] if can_submit else [],
            "pending": [],
            "activity_version": item.version,
            "approved_revision_id": item.approved_revision_id,
            "object": "list",
            "count": db.scalar(
                select(func.count())
                .select_from(ReversementRequest)
                .where(ReversementRequest.activity_id == item.id)
            )
            or 0,
            "data": outputs(
                db,
                rows,
                actor.role,
                actor.id,
                can_manage=can_manage,
                processing=processing_allowed(item),
            ),
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }
