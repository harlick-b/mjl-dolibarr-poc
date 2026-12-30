from datetime import datetime
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.partner_portal.access import partner_principal
from app.partner_portal.visibility import shared_document_conditions, visible_activity
from app.planning.core.models import ActivityDocument
from app.planning.core.service import Cursor, locked_read


def list_partner_activity_documents(
    auth: AuthService,
    secret: str | None,
    activity_id: str,
    limit: int,
    token: str | None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor, partner = partner_principal(db, auth, secret, permission="document.read")
        visible_activity(db, partner, activity_id)
        cursor = Cursor(auth, "partner_documents", f"{actor.id}:{activity_id}", limit)
        marker, direction = cursor.decode(token)
        conditions = shared_document_conditions(activity_id)
        page_conditions = list(conditions)
        if marker:
            try:
                marker_time_raw, marker_id_raw = marker.split("|", 1)
                marker_time = datetime.fromisoformat(marker_time_raw)
                marker_id = str(UUID(marker_id_raw))
            except (ValueError, TypeError):
                raise AuthError(422, "cursor_invalid") from None
            page_conditions.append(
                tuple_(ActivityDocument.uploaded_at, ActivityDocument.id)
                < tuple_(marker_time, marker_id)
                if direction == "next"
                else tuple_(ActivityDocument.uploaded_at, ActivityDocument.id)
                > tuple_(marker_time, marker_id)
            )
        ordering = (
            (ActivityDocument.uploaded_at.desc(), ActivityDocument.id.desc())
            if direction == "next"
            else (ActivityDocument.uploaded_at.asc(), ActivityDocument.id.asc())
        )
        rows = list(
            db.execute(
                select(
                    ActivityDocument.id,
                    ActivityDocument.display_name.label("name"),
                    ActivityDocument.media_type,
                    ActivityDocument.byte_size.label("size"),
                    ActivityDocument.uploaded_at,
                )
                .where(*page_conditions)
                .order_by(*ordering)
                .limit(limit + 1)
            )
        )
        total = (
            db.scalar(
                select(func.count()).select_from(ActivityDocument).where(*conditions)
            )
            or 0
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: Any, move: str) -> str:
            mark = f"{row.uploaded_at.isoformat()}|{row.id}"
            query = urlencode({"limit": limit, "cursor": cursor.encode(mark, move)})
            return (
                f"{auth.policy.origin}/api/v1/partner-portal/activities/"
                f"{activity_id}/documents/?{query}"
            )

        return {
            "object": "list",
            "count": total,
            "data": [
                {
                    "id": row.id,
                    "name": row.name,
                    "media_type": row.media_type,
                    "size": row.size,
                }
                for row in rows
            ],
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }
