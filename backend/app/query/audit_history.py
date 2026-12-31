from datetime import datetime
from typing import Any
from urllib.parse import urlencode

from sqlalchemy import or_, tuple_
from sqlalchemy.orm import Session

from app.audit.filters import (
    filter_scope,
    history_conditions,
    significant_history_condition,
)
from app.audit.presentation import projected_rows
from app.audit.vocabulary import ACTION_LABELS
from app.auth.authorization import permissions_for
from app.auth.models import Audit
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.service import Cursor, page_rows, principal
from app.query.audit_filter_options import (
    authorized_history_actions,
    readable_business_actions,
    visible_audit_condition,
)


def history_page(
    auth: AuthService,
    secret: str | None,
    pagination: tuple[int, str | None],
    filters: dict[str, str],
    *,
    activity_id: str | None = None,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(
            db,
            auth,
            secret,
            permission="history.activity_read" if activity_id else None,
            roles={
                "ADMIN_PLATEFORME",
                "GARDE_DES_SCEAUX",
                "OBSERVATEUR",
                "AGENT_SAISIE",
                "AGENT_VERIFICATEUR",
                "VALIDATEUR_DEFINITIF",
            },
            read_only=True,
        )
        if activity_id:
            from app.planning.core.service import get_activity, require_activity_visible

            activity = get_activity(db, activity_id, shared=True)
            require_activity_visible(db, activity, actor)
        actions = (
            readable_business_actions(db, actor)
            if activity_id
            else authorized_history_actions(db, actor)
        )
        if not actions:
            raise AuthError(403, "business_forbidden")
        path = (
            f"/activities/{activity_id}/history/" if activity_id else "/audit-events/"
        )
        limit, token = pagination
        cursor = Cursor(
            auth,
            "audit-events",
            filter_scope(filters) + ":" + actor.role + ":" + actor.id,
            limit,
        )
        marker, direction = cursor.decode(token)
        base_conditions = history_conditions(
            filters,
            ACTION_LABELS,
            actions,
            submitted_only=actor.role_profile in {"GARDE_DES_SCEAUX", "OBSERVATEUR"},
        )
        if not activity_id:
            base_conditions.append(significant_history_condition())
        if activity_id:
            base_conditions.append(
                or_(
                    Audit.action != "activity.submit",
                    Audit.business["before"]["state"].astext != "draft",
                )
            )
        if actor.role != "ADMIN_PLATEFORME":
            base_conditions.append(visible_audit_condition(db, actor))
        conditions: list[Any] = list(base_conditions)
        if marker:
            try:
                timestamp, identifier = marker.rsplit("|", 1)
                marker_time = datetime.fromisoformat(timestamp)
                marker_id = int(identifier)
            except ValueError:
                raise AuthError(422, "cursor_invalid") from None
            if marker_id <= 0 or marker_time.tzinfo is None:
                raise AuthError(422, "cursor_invalid")
            conditions.append(
                tuple_(Audit.occurred_at, Audit.id) < (marker_time, marker_id)
                if direction == "next"
                else tuple_(Audit.occurred_at, Audit.id) > (marker_time, marker_id)
            )
        order = (
            (Audit.occurred_at.desc(), Audit.id.desc())
            if direction == "next"
            else (Audit.occurred_at.asc(), Audit.id.asc())
        )
        rows, total = page_rows(
            db,
            Audit,
            tuple(base_conditions),
            tuple(conditions),
            order,
            limit,
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: Audit, move: str) -> str:
            query = urlencode(
                {
                    **filters,
                    "limit": limit,
                    "cursor": cursor.encode(
                        f"{row.occurred_at.isoformat()}|{row.id}", move
                    ),
                }
            )
            return f"{auth.policy.origin}/api/v1{path}?{query}"

        data = projected_rows(
            db,
            rows,
            include_actor_role=bool(activity_id),
            human_details=True,
            can_read_expenses=actor.role == "ADMIN_PLATEFORME"
            or permissions_for(db, actor).allows("expense.read"),
            submitted_only=actor.role_profile in {"GARDE_DES_SCEAUX", "OBSERVATEUR"},
        )
        if activity_id:
            data = [
                {key: value for key, value in row.items() if key != "activity"}
                | {
                    "actor": (
                        {
                            "full_name": row["actor"]["full_name"]
                            or "Utilisateur indisponible",
                            "role": row["actor"]["role"],
                        }
                        if row["actor"]
                        else None
                    )
                }
                for row in data
            ]
        return {
            "object": "list",
            "count": total,
            "data": data,
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }
