from datetime import date, datetime
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import Date, and_, false, func, or_, select, tuple_
from sqlalchemy import cast as sql_cast
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityAssignment,
    ActivityContributor,
    ActivityRevisionDecision,
    AnnualPTA,
)
from app.planning.core.presentation import activity_rows
from app.planning.core.reader_projection import (
    OVERSIGHT,
    submitted_field,
    visible_state,
)
from app.planning.core.service import (
    CONTEXT,
    Cursor,
    activity_in_pta,
    approved_activity_dates,
    fingerprint,
    locked_read,
    page_rows,
    principal,
    visible_activity_condition,
)


def list_pta_activities(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    limit: int,
    token: str | None,
    q: str,
    state: str,
    review: str,
    agent: UUID | None,
    period_from: date | None,
    period_to: date | None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id, permission="activity.read")
        pta = db.get(AnnualPTA, identifier)
        if not pta or pta.context_id != CONTEXT:
            raise AuthError(404, "pta_not_found")
        q = q.strip()
        if period_from and period_to and period_from > period_to:
            raise AuthError(422, "period_invalid")
        filters = {
            key: value
            for key, value in {
                "q": q,
                "state": state,
                "review": review,
                "agent": str(agent) if agent else "",
                "from": period_from.isoformat() if period_from else "",
                "to": period_to.isoformat() if period_to else "",
            }.items()
            if value
        }
        scope = fingerprint({"pta": pta.id, **filters})
        cursor = Cursor(auth, "pta-activities", scope, limit)
        marker, direction = cursor.decode(token)
        base = [activity_in_pta(pta), visible_activity_condition(actor.id)]
        if q:
            pattern = (
                "%"
                + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                + "%"
            )
            base.append(
                or_(
                    (
                        submitted_field("name")
                        if actor.role_profile in OVERSIGHT
                        else Activity.name
                    ).ilike(pattern),
                    Activity.reference.ilike(pattern),
                )
            )
        projected_state = visible_state(
            actor.id, can_read_finance=permissions_for(db, actor).allows("finance.read")
        )
        if state == "returned":
            base.append(
                projected_state.in_(("returned_supervisor", "returned_validator"))
            )
        elif state:
            base.append(projected_state == state)
        if review == "mine":
            rights = permissions_for(db, actor)
            stages = []
            correction = func.coalesce(
                Activity.amendment_expense_facts.has_key("excluded_reviewer_ids"), False
            )
            for kind, correction_scope in (
                ("planning", ~correction),
                ("expense_correction", correction),
            ):
                if rights.allows(f"{kind}.prevalidate") or rights.allows(
                    f"{kind}.return_first"
                ):
                    stages.append(and_(correction_scope, Activity.state == "submitted"))
                if rights.allows(f"{kind}.approve") or rights.allows(
                    f"{kind}.return_final"
                ):
                    stages.append(
                        and_(
                            correction_scope,
                            Activity.state == "prevalidated",
                            ~select(ActivityRevisionDecision.id)
                            .where(
                                ActivityRevisionDecision.revision_id
                                == Activity.current_revision_id,
                                ActivityRevisionDecision.stage == "supervisor",
                                ActivityRevisionDecision.outcome == "prevalidated",
                                ActivityRevisionDecision.actor_id == actor.id,
                            )
                            .exists(),
                        )
                    )
            base.append(
                ~func.coalesce(
                    Activity.amendment_expense_facts["excluded_reviewer_ids"].contains(
                        [actor.id]
                    ),
                    False,
                )
            )
            base.extend(
                [
                    or_(*stages) if stages else false(),
                    ~select(ActivityContributor.id)
                    .where(
                        ActivityContributor.activity_id == Activity.id,
                        ActivityContributor.user_id == actor.id,
                        ActivityContributor.kind == "content",
                    )
                    .exists(),
                ]
            )
        if agent:
            base.append(
                select(ActivityAssignment.id)
                .where(
                    ActivityAssignment.activity_id == Activity.id,
                    ActivityAssignment.agent_id == str(agent),
                    ActivityAssignment.ended_at.is_(None),
                )
                .exists()
            )
        approved_start, approved_end = approved_activity_dates()
        effective_start = (
            func.coalesce(
                approved_start, sql_cast(submitted_field("planned_start"), Date)
            )
            if actor.role_profile in OVERSIGHT
            else func.coalesce(approved_start, Activity.planned_start)
        )
        effective_end = (
            func.coalesce(approved_end, sql_cast(submitted_field("planned_end"), Date))
            if actor.role_profile in OVERSIGHT
            else func.coalesce(approved_end, Activity.planned_end)
        )
        if period_from:
            base.append(effective_start.is_not(None))
            base.append(func.coalesce(effective_end, effective_start) >= period_from)
        if period_to:
            base.append(effective_start <= period_to)
        conditions = list(base)
        if marker:
            try:
                marker_created_raw, marker_id_raw = marker.split("|", 1)
                marker_created = datetime.fromisoformat(marker_created_raw)
                marker_id = str(UUID(marker_id_raw))
            except ValueError:
                raise AuthError(422, "cursor_invalid") from None
            conditions.append(
                tuple_(Activity.created_at, Activity.id)
                < tuple_(marker_created, marker_id)
                if direction == "next"
                else tuple_(Activity.created_at, Activity.id)
                > tuple_(marker_created, marker_id)
            )
        order = (
            (Activity.created_at.desc(), Activity.id.desc())
            if direction == "next"
            else (Activity.created_at.asc(), Activity.id.asc())
        )
        rows, total = page_rows(
            db,
            Activity,
            tuple(base),
            tuple(conditions),
            order,
            limit,
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()
        if rows:
            locked = {
                row.id: row
                for row in db.scalars(
                    select(Activity)
                    .where(Activity.id.in_([row.id for row in rows]))
                    .order_by(Activity.id)
                    .with_for_update(read=True)
                )
            }
            rows = [locked[row.id] for row in rows]

        def link(row: Activity, move: str) -> str:
            value = cursor.encode(f"{row.created_at.isoformat()}|{row.id}", move)
            query = urlencode({**filters, "limit": limit, "cursor": value})
            return f"{auth.policy.origin}/api/v1/ptas/{pta.id}/activities/?{query}"

        return {
            "object": "list",
            "count": total,
            "data": activity_rows(db, rows, actor_id=actor.id, actor_role=actor.role),
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }
