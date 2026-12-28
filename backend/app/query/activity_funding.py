from datetime import datetime
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import FundingRequest, Project
from app.planning.core.service import Cursor, get_activity, is_assigned_agent, principal
from app.planning.finance.disbursement import financial_freeze_reason
from app.planning.finance.funding import exact_request, output, outputs
from app.planning.finance.funding_basis import funding_basis
from app.planning.operations.execution import pause_reason


def retrieve_activity_funding(
    auth: AuthService, session_id: str | None, identifier: str, request_id: str
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="business.read")
        item = get_activity(db, identifier, actor=actor, shared=True)
        result = output(
            db, exact_request(db, item.id, request_id), actor.role, actor.id
        )
        result["activity_version"] = item.version
        return result


def list_activity_funding(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    limit: int,
    token: str | None,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="business.read")
        item = get_activity(db, identifier, actor=actor, shared=True)
        cursor = Cursor(auth, "funding-requests", item.id, limit)
        marker, direction = cursor.decode(token)
        conditions = [FundingRequest.activity_id == item.id]
        if marker:
            try:
                marker_time_raw, marker_id_raw = marker.split("|", 1)
                marker_time = datetime.fromisoformat(marker_time_raw)
                marker_id = str(UUID(marker_id_raw))
            except (ValueError, TypeError):
                raise AuthError(422, "cursor_invalid") from None
            conditions.append(
                tuple_(FundingRequest.submitted_at, FundingRequest.id)
                < tuple_(marker_time, marker_id)
                if direction == "next"
                else tuple_(FundingRequest.submitted_at, FundingRequest.id)
                > tuple_(marker_time, marker_id)
            )
        order = (
            (FundingRequest.submitted_at.desc(), FundingRequest.id.desc())
            if direction == "next"
            else (FundingRequest.submitted_at.asc(), FundingRequest.id.asc())
        )
        rows = list(
            db.scalars(
                select(FundingRequest)
                .where(*conditions)
                .order_by(*order)
                .limit(limit + 1)
            )
        )
        total = (
            db.scalar(
                select(func.count())
                .select_from(FundingRequest)
                .where(FundingRequest.activity_id == item.id)
            )
            or 0
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: FundingRequest, move: str) -> str:
            marker_value = f"{row.submitted_at.isoformat()}|{row.id}"
            query = urlencode(
                {"limit": limit, "cursor": cursor.encode(marker_value, move)}
            )
            base = f"{auth.policy.origin}/api/v1/activities/{item.id}/funding-requests/"
            return f"{base}?{query}"

        pending, _shortfall = funding_basis(db, item)
        assigned = is_assigned_agent(db, item.id, actor.id)
        can_submit = (
            assigned
            and permissions_for(db, actor).allows("funding.request")
            and bool(pending)
            and pause_reason(
                db, item, db.get(Project, item.request_project_id), funding=False
            )
            is None
            and financial_freeze_reason(db, item.id) is None
            and not db.scalar(
                select(FundingRequest.id).where(
                    FundingRequest.activity_id == item.id,
                    FundingRequest.approved_revision_id
                    == pending[0]["approved_revision_id"],
                    FundingRequest.state.not_in(("returned", "cancelled")),
                )
            )
        )
        return {
            "allowed_actions": ["submit"] if can_submit else [],
            "pending": pending,
            "activity_version": item.version,
            "approved_revision_id": item.approved_revision_id,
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
