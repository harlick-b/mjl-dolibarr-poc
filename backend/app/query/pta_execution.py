from datetime import date, datetime
from typing import Literal, cast
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import Date, and_, func, or_, select, tuple_
from sqlalchemy import cast as sql_cast
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.auth.authorization import permissions_for
from app.auth.models import User
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityAssignment,
    ActivityRevision,
    AnnualPTA,
    DisbursementRequest,
    FundingRequest,
    Operation,
    Project,
    VirementConfirmation,
    VirementRequest,
    ZeroSpendingDeclaration,
)
from app.planning.core.service import (
    CONTEXT,
    Cursor,
    activity_in_pta,
    fingerprint,
    page_rows,
    principal,
)
from app.planning.operations.execution import (
    closed_reversement_statuses,
    execution_detail,
    matches_verified_closure_state,
)
from app.serializers.pta_execution import PTAExecutionRead


def list_pta_execution(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    limit: int,
    token: str | None,
    q: str,
    state: str,
    agent: UUID | None,
    period_from: date | None,
    period_to: date | None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="activity.read")
        rights = permissions_for(db, actor)
        if not (rights.allows("execution.read") or rights.allows("finance.read")):
            raise AuthError(403, "business_forbidden")
        if state in {"ongoing", "physical"} and not rights.allows("execution.read"):
            raise AuthError(403, "business_forbidden")
        if state in {"review", "transfer", "reversal", "ready"} and not (
            rights.allows("finance.read") and rights.allows("expense.read")
        ):
            raise AuthError(403, "business_forbidden")
        pta = db.get(AnnualPTA, identifier)
        if not pta or pta.context_id != CONTEXT:
            raise AuthError(404, "pta_not_found")
        if period_from and period_to and period_from > period_to:
            raise AuthError(422, "period_invalid")
        filters = {
            key: value
            for key, value in {
                "q": q.strip(),
                "state": state,
                "agent": str(agent) if agent else "",
                "from": period_from.isoformat() if period_from else "",
                "to": period_to.isoformat() if period_to else "",
            }.items()
            if value
        }
        scope = fingerprint({"pta": pta.id, **filters})
        cursor = Cursor(auth, "pta-execution", scope, limit)
        marker, direction = cursor.decode(token)
        conditions = [
            activity_in_pta(pta),
            Activity.approved_revision_id.is_not(None),
            Activity.state != "withdrawn",
        ]
        if q.strip():
            conditions.append(
                or_(
                    Activity.reference.icontains(q.strip(), autoescape=True),
                    select(ActivityRevision.id)
                    .where(
                        ActivityRevision.id == Activity.approved_revision_id,
                        ActivityRevision.snapshot["name"].astext.icontains(
                            q.strip(), autoescape=True
                        ),
                    )
                    .exists(),
                )
            )
        if state == "closed":
            conditions.append(Activity.state == "closed")
        elif state in {"ongoing", "physical"}:
            incomplete = (
                select(Operation.id)
                .where(
                    Operation.activity_id == Activity.id,
                    Operation.removed_at.is_(None),
                    Operation.execution_completed.is_(False),
                    select(ActivityRevision.id)
                    .where(
                        ActivityRevision.id == Activity.approved_revision_id,
                        ActivityRevision.snapshot["operations"].contains(
                            func.jsonb_build_array(
                                func.jsonb_build_object("id", Operation.id)
                            )
                        ),
                    )
                    .correlate(Activity, Operation)
                    .exists(),
                )
                .exists()
            )
            conditions.extend(
                [
                    Activity.state != "closed",
                    incomplete if state == "ongoing" else ~incomplete,
                ]
            )
        elif state == "review":
            conditions.extend(
                [
                    Activity.state != "closed",
                    or_(
                        *[
                            select(model.id)
                            .where(
                                model.activity_id == Activity.id,
                                model.state.in_(("submitted", "prevalidated")),
                            )
                            .exists()
                            for model in (
                                FundingRequest,
                                DisbursementRequest,
                                ZeroSpendingDeclaration,
                                VirementRequest,
                            )
                        ]
                    ),
                ]
            )
        elif state == "transfer":
            conditions.extend(
                [
                    Activity.state != "closed",
                    select(VirementRequest.id)
                    .where(
                        VirementRequest.activity_id == Activity.id,
                        VirementRequest.state == "approved",
                        ~select(VirementConfirmation.id)
                        .where(VirementConfirmation.request_id == VirementRequest.id)
                        .exists(),
                    )
                    .exists(),
                ]
            )
        elif state == "ready":
            conditions.append(Activity.state != "closed")
        if agent:
            conditions.append(
                select(ActivityAssignment.id)
                .where(
                    ActivityAssignment.activity_id == Activity.id,
                    ActivityAssignment.agent_id == str(agent),
                    or_(
                        ActivityAssignment.ended_at.is_(None),
                        and_(
                            Activity.state == "closed",
                            Activity.closed_at.is_not(None),
                            ActivityAssignment.ended_at == Activity.closed_at,
                        ),
                    ),
                )
                .exists()
            )
        approved_start = (
            select(sql_cast(ActivityRevision.snapshot["planned_start"].astext, Date))
            .where(ActivityRevision.id == Activity.approved_revision_id)
            .scalar_subquery()
        )
        approved_end = (
            select(sql_cast(ActivityRevision.snapshot["planned_end"].astext, Date))
            .where(ActivityRevision.id == Activity.approved_revision_id)
            .scalar_subquery()
        )
        if period_from:
            conditions.append(approved_start.is_not(None))
            conditions.append(
                func.coalesce(approved_end, approved_start) >= period_from
            )
        if period_to:
            conditions.append(approved_start <= period_to)
        precomputed_reversement_statuses: dict[
            str, Literal["not_required", "required", "declared"]
        ] = {}
        if state in {"reversal", "ready"}:
            verified_state = cast(Literal["reversal", "ready"], state)
            candidates = list(db.scalars(select(Activity).where(*conditions)))
            closed_candidates = [item for item in candidates if item.state == "closed"]
            precomputed_reversement_statuses.update(
                closed_reversement_statuses(db, closed_candidates)
            )
            verified_ids = [
                item.id
                for item in candidates
                if (
                    precomputed_reversement_statuses.get(item.id) == "required"
                    if item.state == "closed"
                    else matches_verified_closure_state(db, item, verified_state)
                )
            ]
            conditions.append(Activity.id.in_(verified_ids))
        base_conditions = tuple(conditions)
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
            base_conditions,
            tuple(conditions),
            order,
            limit,
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()
        closed_rows = [
            row
            for row in rows
            if row.state == "closed" and row.id not in precomputed_reversement_statuses
        ]
        precomputed_reversement_statuses.update(
            closed_reversement_statuses(db, closed_rows)
        )

        def link(row: Activity, move: str) -> str:
            query = urlencode(
                {
                    **filters,
                    "limit": limit,
                    "cursor": cursor.encode(
                        f"{row.created_at.isoformat()}|{row.id}", move
                    ),
                }
            )
            return f"{auth.policy.origin}/api/v1/ptas/{pta.id}/execution/?{query}"

        agents: dict[str, list[str]] = {}
        assigned_ids: set[str] = set()
        for activity_id, full_name, agent_id in db.execute(
            select(ActivityAssignment.activity_id, User.full_name, User.id)
            .join(User, User.id == ActivityAssignment.agent_id)
            .join(Activity, Activity.id == ActivityAssignment.activity_id)
            .where(
                ActivityAssignment.activity_id.in_([row.id for row in rows]),
                or_(
                    ActivityAssignment.ended_at.is_(None),
                    and_(
                        Activity.state == "closed",
                        Activity.closed_at.is_not(None),
                        ActivityAssignment.ended_at == Activity.closed_at,
                    ),
                ),
            )
            .order_by(User.full_name, User.id)
        ):
            agents.setdefault(activity_id, []).append(full_name or "Agent")
            if agent_id == actor.id:
                assigned_ids.add(activity_id)
        details = [
            execution_detail(
                db,
                row,
                actor.role,
                actor.id,
                assigned=row.id in assigned_ids,
                precomputed_reversement_status=precomputed_reversement_statuses.get(
                    row.id
                ),
            )
            for row in rows
        ]
        project_name = db.scalar(
            select(Project.name).where(Project.id == pta.project_id)
        )
        for detail in details:
            detail["project_name"] = project_name
            detail["agents"] = agents.get(detail["id"], [])
        fields = set(PTAExecutionRead.model_fields)
        return {
            "object": "list",
            "count": total,
            "data": [
                {key: value for key, value in row.items() if key in fields}
                for row in details
            ],
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }


def list_pta_execution_agents(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    limit: int,
    token: str | None,
    q: str,
    selected: UUID | None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="activity.read")
        rights = permissions_for(db, actor)
        if not (rights.allows("execution.read") or rights.allows("finance.read")):
            raise AuthError(403, "business_forbidden")
        pta = db.get(AnnualPTA, identifier)
        if not pta or pta.context_id != CONTEXT:
            raise AuthError(404, "pta_not_found")
        q = q.strip()
        scope = (
            pta.id
            if not q and not selected
            else fingerprint({"pta": pta.id, "q": q, "selected": str(selected or "")})
        )
        cursor = Cursor(auth, "execution-agents", scope, limit)
        marker, direction = cursor.decode(token)
        assigned = (
            select(ActivityAssignment.id)
            .join(Activity, Activity.id == ActivityAssignment.activity_id)
            .where(
                activity_in_pta(pta),
                Activity.approved_revision_id.is_not(None),
                Activity.state != "withdrawn",
                ActivityAssignment.agent_id == User.id,
                or_(
                    ActivityAssignment.ended_at.is_(None),
                    and_(
                        Activity.state == "closed",
                        Activity.closed_at.is_not(None),
                        ActivityAssignment.ended_at == Activity.closed_at,
                    ),
                ),
            )
            .exists()
        )
        base: list[ColumnElement[bool]] = [assigned]
        if selected:
            base.append(User.id == str(selected))
        if q:
            base.append(
                func.lower(
                    func.coalesce(User.full_name, "") + " " + User.email
                ).contains(q.lower(), autoescape=True)
            )
        conditions = list(base)
        if marker:
            conditions.append(
                User.id > marker if direction == "next" else User.id < marker
            )
        rows, total = page_rows(
            db,
            User,
            tuple(base),
            tuple(conditions),
            (User.id.asc() if direction == "next" else User.id.desc(),),
            limit,
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: User, move: str) -> str:
            return (
                f"{auth.policy.origin}/api/v1/ptas/{pta.id}/execution/agents/?"
                + urlencode(
                    {
                        "limit": limit,
                        "cursor": cursor.encode(row.id, move),
                        **({"q": q} if q else {}),
                        **({"selected": str(selected)} if selected else {}),
                    }
                )
            )

        return {
            "object": "list",
            "count": total,
            "data": [
                {"id": row.id, "label": row.full_name or row.email} for row in rows
            ],
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }
