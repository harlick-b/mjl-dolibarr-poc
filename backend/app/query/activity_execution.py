from typing import Any, cast
from urllib.parse import urlencode

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.auth.models import Audit
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.service import Cursor, get_activity, principal
from app.planning.operations.execution import execution_detail


def retrieve_activity_execution(
    auth: AuthService, session_id: str | None, identifier: str
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="activity.read")
        rights = permissions_for(db, actor)
        if not (rights.allows("execution.read") or rights.allows("finance.read")):
            raise AuthError(403, "business_forbidden")
        item = get_activity(db, identifier, actor=actor, shared=True)
        result = execution_detail(db, item, actor.role, actor.id)
        if (
            actor.role_profile in {"GARDE_DES_SCEAUX", "OBSERVATEUR"}
            and item.state == "amendment_draft"
        ):
            result["state"] = "approved"
            if result["pause_reason"] == "amendment_pending":
                result["pause_reason"] = None
                result["execution_paused"] = False
            result["mutation_unavailable_reason"] = "reviewer_read_only"
            if (
                result["virement_context"]
                and result["virement_context"]["unavailable_reason"]
                == "amendment_pending"
            ):
                result["virement_context"]["unavailable_reason"] = "reviewer_read_only"
        return result


def list_activity_execution_history(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    limit: int,
    token: str | None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="history.activity_read")
        rights = permissions_for(db, actor)
        if not rights.allows("execution.read"):
            raise AuthError(403, "business_forbidden")
        get_activity(db, identifier, actor=actor, shared=True)
        cursor = Cursor(auth, "execution-history", identifier, limit)
        marker, direction = cursor.decode(token)
        base = [
            Audit.action.in_(
                {
                    "operation.execution_started",
                    "operation.execution_recorded",
                    "operation.execution_corrected",
                    "subtask.execution_recorded",
                    "subtask.execution_corrected",
                }
            ),
            Audit.business["activity_id"].as_string() == identifier,
        ]
        conditions = list(base)
        if marker:
            try:
                marker_id = int(marker)
            except ValueError:
                raise AuthError(422, "cursor_invalid") from None
            conditions.append(
                Audit.id > marker_id if direction == "next" else Audit.id < marker_id
            )
        order = Audit.id.asc() if direction == "next" else Audit.id.desc()
        rows = list(
            db.scalars(
                select(Audit).where(*conditions).order_by(order).limit(limit + 1)
            )
        )
        total = db.scalar(select(func.count()).select_from(Audit).where(*base)) or 0
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: Audit, move: str) -> str:
            query = urlencode(
                {"limit": limit, "cursor": cursor.encode(str(row.id), move)}
            )
            return (
                f"{auth.policy.origin}/api/v1/activities/{identifier}/"
                f"execution/history/?{query}"
            )

        data = []
        for row in rows:
            facts = cast(dict[str, Any], row.business)
            data.append(
                {
                    "id": str(row.id),
                    "action": row.action,
                    "actor_id": row.actor,
                    "occurred_at": row.occurred_at.isoformat(),
                    "task_id": facts.get("task_id", facts.get("operation_id")),
                    "subtask_id": facts.get("subtask_id"),
                    "approved_revision_id": facts["approved_revision_id"],
                    "approved_allocation": facts["approved_allocation"],
                    "before": {
                        **facts["before"],
                        **(
                            {"actual_spent": None}
                            if not rights.allows("expense.read")
                            else {}
                        ),
                    },
                    "after": {
                        **facts["after"],
                        **(
                            {"actual_spent": None}
                            if not rights.allows("expense.read")
                            else {}
                        ),
                    },
                    "correction_reason": facts["correction_reason"],
                }
            )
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
