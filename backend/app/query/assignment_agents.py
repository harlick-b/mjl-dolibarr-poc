from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth.models import User
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.permission_eligibility import (
    responsibility_condition,
    review_condition,
)
from app.planning.core.service import (
    CONTEXT,
    Cursor,
    fingerprint,
    page_rows,
    principal,
)


def list_assignment_agents(
    auth: AuthService,
    session_id: str | None,
    limit: int,
    token: str | None,
    q: str,
    role: str = "AGENT_SAISIE",
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        principal(
            db,
            auth,
            session_id,
            permission="activity.assign",
        )
        q = q.strip()
        cursor = Cursor(
            auth,
            "assignment-agents",
            CONTEXT
            if not q and role == "AGENT_SAISIE"
            else fingerprint({"context": CONTEXT, "q": q, "role": role}),
            limit,
        )
        marker, direction = cursor.decode(token)
        if role not in {"AGENT_SAISIE", "AGENT_VERIFICATEUR"}:
            raise AuthError(422, "invalid_role_filter")
        filters = [
            responsibility_condition()
            if role == "AGENT_SAISIE"
            else review_condition("supervisor")
        ]
        if q:
            filters.append(
                func.lower(
                    func.coalesce(User.full_name, "") + " " + User.email
                ).contains(q.lower(), autoescape=True)
            )
        conditions = list(filters)
        if marker:
            try:
                marker = str(UUID(marker))
            except ValueError:
                raise AuthError(422, "cursor_invalid") from None
            conditions.append(
                User.id > marker if direction == "next" else User.id < marker
            )
        order = User.id.asc() if direction == "next" else User.id.desc()
        rows, total = page_rows(
            db,
            User,
            tuple(filters),
            tuple(conditions),
            (order,),
            limit,
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: User, move: str) -> str:
            value = cursor.encode(row.id, move)
            query = urlencode(
                {
                    "limit": limit,
                    "cursor": value,
                    **({"q": q} if q else {}),
                    "role": role,
                }
            )
            return f"{auth.policy.origin}/api/v1/assignment-agents/?{query}"

        return {
            "object": "list",
            "count": total,
            "data": [
                {"id": row.id, "email": row.email, "full_name": row.full_name}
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
