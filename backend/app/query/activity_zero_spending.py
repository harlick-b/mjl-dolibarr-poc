from datetime import datetime
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import ZeroSpendingDeclaration
from app.planning.core.service import Cursor, get_activity, is_assigned_agent, principal
from app.planning.finance.zero_spending import exact_declaration, output


def get_activity_zero_spending(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    declaration_id: str,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id)
        item = get_activity(db, identifier, actor=actor, shared=True)
        declaration = exact_declaration(db, item.id, declaration_id)
        assigned = actor.role == "AGENT_SAISIE" and is_assigned_agent(
            db, item.id, actor.id
        )
        return output(db, declaration, actor.role, actor.id, assigned=assigned)


def list_activity_zero_spending(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    limit: int,
    token: str | None,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id)
        item = get_activity(db, identifier, actor=actor, shared=True)
        assigned = actor.role == "AGENT_SAISIE" and is_assigned_agent(
            db, item.id, actor.id
        )
        cursor = Cursor(auth, "zero-spending-declarations", item.id, limit)
        marker, direction = cursor.decode(token)
        conditions = [ZeroSpendingDeclaration.activity_id == item.id]
        if marker:
            try:
                marker_time_raw, marker_id_raw = marker.split("|", 1)
                marker_time = datetime.fromisoformat(marker_time_raw)
                marker_id = str(UUID(marker_id_raw))
            except (ValueError, TypeError):
                raise AuthError(422, "cursor_invalid") from None
            boundary = tuple_(
                ZeroSpendingDeclaration.submitted_at, ZeroSpendingDeclaration.id
            )
            conditions.append(
                boundary < tuple_(marker_time, marker_id)
                if direction == "next"
                else boundary > tuple_(marker_time, marker_id)
            )
        order = (
            (
                ZeroSpendingDeclaration.submitted_at.desc(),
                ZeroSpendingDeclaration.id.desc(),
            )
            if direction == "next"
            else (
                ZeroSpendingDeclaration.submitted_at.asc(),
                ZeroSpendingDeclaration.id.asc(),
            )
        )
        rows = list(
            db.scalars(
                select(ZeroSpendingDeclaration)
                .where(*conditions)
                .order_by(*order)
                .limit(limit + 1)
            )
        )
        total = (
            db.scalar(
                select(func.count())
                .select_from(ZeroSpendingDeclaration)
                .where(ZeroSpendingDeclaration.activity_id == item.id)
            )
            or 0
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: ZeroSpendingDeclaration, move: str) -> str:
            marker_value = f"{row.submitted_at.isoformat()}|{row.id}"
            query = urlencode(
                {"limit": limit, "cursor": cursor.encode(marker_value, move)}
            )
            base = (
                f"{auth.policy.origin}/api/v1/activities/{item.id}"
                "/zero-spending-declarations/"
            )
            return f"{base}?{query}"

        return {
            "object": "list",
            "count": total,
            "data": [
                output(db, row, actor.role, actor.id, assigned=assigned) for row in rows
            ],
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }
