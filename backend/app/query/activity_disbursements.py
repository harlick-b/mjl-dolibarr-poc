from datetime import datetime
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import DisbursementRequest
from app.planning.core.service import (
    Cursor,
    get_activity,
    is_assigned_agent,
    locked_read,
    principal,
)
from app.planning.finance.attachment_storage import PostgresRequestAttachmentStore
from app.planning.finance.disbursement import exact_request, output, outputs
from app.planning.finance.request_attachments import (
    AttachmentDownload,
    attachment_download,
)
from app.planning.operations.document_storage import DocumentStorageError


def retrieve_activity_disbursement(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    request_id: str,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="finance.read")
        item = get_activity(db, identifier, actor=actor, shared=True)
        result = output(
            db, exact_request(db, item.id, request_id), actor.role, actor.id
        )
        result["activity_version"] = item.version
        return result


def retrieve_activity_disbursement_attachment(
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
        item = get_activity(db, identifier, actor=actor, shared=True)
        snapshot = attachment_download(exact_request(db, item.id, request_id))

        if snapshot.attachment_storage_backend == "postgres":
            return storage.read(snapshot)
    content = storage.read(snapshot)
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id, permission="document.download")
        if not permissions_for(db, actor).allows("finance.read"):
            raise AuthError(403, "business_forbidden")
        item = get_activity(db, identifier, actor=actor, shared=True)
        current = attachment_download(exact_request(db, item.id, request_id))

        if current != snapshot:
            raise DocumentStorageError
        return content


def list_activity_disbursements(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    limit: int,
    token: str | None,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="finance.read")
        item = get_activity(db, identifier, actor=actor, shared=True)
        cursor = Cursor(auth, "disbursement-requests", item.id, limit)
        marker, direction = cursor.decode(token)
        conditions = [DisbursementRequest.activity_id == item.id]
        if marker:
            try:
                marker_time_raw, marker_id_raw = marker.split("|", 1)
                marker_time = datetime.fromisoformat(marker_time_raw)
                marker_id = str(UUID(marker_id_raw))
            except (ValueError, TypeError):
                raise AuthError(422, "cursor_invalid") from None
            conditions.append(
                tuple_(DisbursementRequest.submitted_at, DisbursementRequest.id)
                < tuple_(marker_time, marker_id)
                if direction == "next"
                else tuple_(DisbursementRequest.submitted_at, DisbursementRequest.id)
                > tuple_(marker_time, marker_id)
            )
        order = (
            (DisbursementRequest.submitted_at.desc(), DisbursementRequest.id.desc())
            if direction == "next"
            else (DisbursementRequest.submitted_at.asc(), DisbursementRequest.id.asc())
        )
        rows = list(
            db.scalars(
                select(DisbursementRequest)
                .where(*conditions)
                .order_by(*order)
                .limit(limit + 1)
            )
        )
        total = (
            db.scalar(
                select(func.count())
                .select_from(DisbursementRequest)
                .where(DisbursementRequest.activity_id == item.id)
            )
            or 0
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: DisbursementRequest, move: str) -> str:
            marker_value = f"{row.submitted_at.isoformat()}|{row.id}"
            query = urlencode(
                {"limit": limit, "cursor": cursor.encode(marker_value, move)}
            )
            base = (
                f"{auth.policy.origin}/api/v1/activities/{item.id}/"
                "disbursement-requests/"
            )
            return f"{base}?{query}"

        assigned = is_assigned_agent(db, item.id, actor.id)
        return {
            "object": "list",
            "count": total,
            "data": outputs(db, rows, actor.role, actor.id, assigned=assigned),
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }
