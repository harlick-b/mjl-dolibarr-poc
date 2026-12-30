from datetime import datetime
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session, aliased
from sqlalchemy.sql.elements import ColumnElement

from app.auth.authorization import permissions_for
from app.auth.models import User
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityAssignment,
    AnnualPTA,
    Partner,
    Project,
)
from app.planning.core.presentation import (
    annual_metrics_data,
    approved_plans,
    planning_state_counts,
    planning_summary,
)
from app.planning.core.service import (
    CONTEXT,
    Cursor,
    activity_in_pta,
    cutoff_value,
    fingerprint,
    locked_read,
    page_rows,
    principal,
    visible_activity_condition,
)
from app.planning.dashboard import dashboard_attention_data, dashboard_finance_data
from app.query.projects import get_project
from app.serializers.ptas import pta_item, pta_list_item


def list_ptas(
    auth: AuthService,
    session_id: str | None,
    limit: int,
    token: str | None,
    project_id: str | None = None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id, permission="pta.read")
        permissions = permissions_for(db, actor)
        if not permissions.allows("pta.read"):
            raise AuthError(
                403, "permission_denied", "Vous n’avez pas accès à ces PTA."
            )
        if project_id:
            get_project(db, project_id)
        cursor = Cursor(auth, "project-ptas", project_id or CONTEXT, limit)
        marker, direction = cursor.decode(token)
        base = (
            (AnnualPTA.project_id == project_id,)
            if project_id
            else (AnnualPTA.context_id == CONTEXT,)
        )
        conditions = list(base)
        if marker:
            try:
                marker_created_raw, marker_id_raw = marker.split("|", 1)
                marker_created = datetime.fromisoformat(marker_created_raw)
                marker_id = str(UUID(marker_id_raw))
            except ValueError:
                raise AuthError(422, "cursor_invalid") from None
            conditions.append(
                tuple_(AnnualPTA.created_at, AnnualPTA.id)
                < tuple_(marker_created, marker_id)
                if direction == "next"
                else tuple_(AnnualPTA.created_at, AnnualPTA.id)
                > tuple_(marker_created, marker_id)
            )
        ordering = (
            (AnnualPTA.created_at.desc(), AnnualPTA.id.desc())
            if direction == "next"
            else (AnnualPTA.created_at.asc(), AnnualPTA.id.asc())
        )
        rows, total = page_rows(
            db,
            AnnualPTA,
            base,
            tuple(conditions),
            ordering,
            limit,
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: AnnualPTA, move: str) -> str:
            value = cursor.encode(f"{row.created_at.isoformat()}|{row.id}", move)
            query = urlencode({"limit": limit, "cursor": value})
            path = f"/projects/{project_id}/ptas/" if project_id else "/ptas/"
            return f"{auth.policy.origin}/api/v1{path}?{query}"

        project_rows = {
            project.id: project
            for project in db.scalars(
                select(Project).where(Project.id.in_([row.project_id for row in rows]))
            )
        }
        partner_names = dict(
            db.execute(
                select(Partner.id, Partner.name).where(
                    Partner.id.in_(
                        [project.partner_id for project in project_rows.values()]
                    )
                )
            ).all()
        )
        can_read_activities = permissions.allows("activity.read")
        plans = (
            approved_plans(
                db, [(row.project_id, row.year) for row in rows], auth.now(db)
            )
            if can_read_activities
            else {}
        )
        counts = (
            planning_state_counts(
                db,
                [row.id for row in rows],
                actor.id,
                can_read_finance=permissions.allows("finance.read"),
            )
            if can_read_activities
            else {}
        )
        return {
            "object": "list",
            "count": total,
            "data": [
                {
                    **pta_list_item(row, actor.role, permissions=permissions),
                    "project_name": project_rows[row.project_id].name,
                    "project_state": project_rows[row.project_id].state,
                    "partner_name": partner_names.get(
                        project_rows[row.project_id].partner_id
                    ),
                    "summary": planning_summary(
                        counts.get(row.id, {}),
                        plans[(row.project_id, row.year)]["allocation"],
                    )
                    if can_read_activities
                    else None,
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


def retrieve_pta_context(
    auth: AuthService,
    session_id: str | None,
    project_id: str,
    year: int,
    as_of: str | None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id, permission="pta.read")
        permissions = permissions_for(db, actor)
        if not permissions.allows("pta.read"):
            raise AuthError(
                403, "permission_denied", "Vous n’avez pas accès à ces PTA."
            )
        project = get_project(db, project_id)
        if not 2000 <= year <= 2200:
            raise AuthError(422, "input_invalid")
        pta = db.scalar(
            select(AnnualPTA).where(
                AnnualPTA.project_id == project.id, AnnualPTA.year == year
            )
        )
        cutoff = cutoff_value(db, as_of)
        can_read_activities = permissions.allows("activity.read")
        plan = (
            approved_plans(db, [(project.id, year)], cutoff)[(project.id, year)]
            if can_read_activities
            else None
        )
        counts = (
            planning_state_counts(
                db,
                [pta.id] if pta else [],
                actor.id,
                can_read_finance=permissions.allows("finance.read"),
            )
            if can_read_activities
            else {}
        )
        return {
            "project": {
                "id": project.id,
                "name": project.name,
                "partner_name": db.scalar(
                    select(Partner.name).where(
                        Partner.id == project.partner_id, Partner.context_id == CONTEXT
                    )
                ),
            },
            "year": year,
            "pta": None
            if not pta
            else pta_item(pta, actor.role, permissions=permissions),
            "allowed_actions": ["read"]
            + (
                ["create_activity"]
                if pta
                and permissions.allows("activity.create")
                and (
                    permissions.allows("planning.edit")
                    or permissions.allows("activity.assign")
                )
                and project.state == "active"
                else []
            ),
            "approved_plan": plan,
            "summary": planning_summary(
                counts.get(pta.id, {}) if pta else {},
                plan["allocation"],
            )
            if plan is not None
            else None,
        }


def retrieve_pta_metrics(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id, permission="pta.read")
        pta = db.get(AnnualPTA, identifier)
        if not pta or pta.context_id != CONTEXT:
            raise AuthError(404, "pta_not_found")
        rights = permissions_for(db, actor)
        physical = rights.allows("dashboard.execution_read")
        financial = rights.allows("dashboard.finance_read")
        if not (physical or financial):
            raise AuthError(403, "business_forbidden")
        return annual_metrics_data(
            db, pta, cutoff_value(db, None), physical=physical, financial=financial
        )


def retrieve_pta_dashboard(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id, permission="pta.read")
        pta = db.get(AnnualPTA, identifier)
        if not pta or pta.context_id != CONTEXT:
            raise AuthError(404, "pta_not_found")
        rights = permissions_for(db, actor)
        physical = rights.allows("dashboard.execution_read")
        financial = rights.allows("dashboard.finance_read")
        if not (physical or financial):
            raise AuthError(403, "business_forbidden")
        metrics = annual_metrics_data(
            db, pta, cutoff_value(db, None), physical=physical, financial=financial
        )
        return {
            **metrics,
            "finance": dashboard_finance_data(db, pta, metrics) if financial else None,
            "attention": dashboard_attention_data(db, pta, actor)
            if actor.role_profile not in {"GARDE_DES_SCEAUX", "OBSERVATEUR"}
            else {"count": 0, "items": []},
        }


def list_pta_activity_agents(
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
        pta = db.get(AnnualPTA, identifier)
        if not pta or pta.context_id != CONTEXT:
            raise AuthError(404, "pta_not_found")
        q = q.strip()
        scope = (
            pta.id
            if not q and not selected
            else fingerprint({"pta": pta.id, "q": q, "selected": str(selected or "")})
        )
        cursor = Cursor(auth, "pta-activity-agents", scope, limit)
        marker, direction = cursor.decode(token)
        listed_assignment = aliased(ActivityAssignment)
        assigned = (
            select(listed_assignment.id)
            .join(Activity, Activity.id == listed_assignment.activity_id)
            .where(
                activity_in_pta(pta),
                visible_activity_condition(actor.id),
                listed_assignment.agent_id == User.id,
                listed_assignment.ended_at.is_(None),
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
            try:
                marker = str(UUID(marker))
            except ValueError:
                raise AuthError(422, "cursor_invalid") from None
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
            query = urlencode(
                {
                    "limit": limit,
                    "cursor": cursor.encode(row.id, move),
                    **({"q": q} if q else {}),
                    **({"selected": str(selected)} if selected else {}),
                }
            )
            return f"{auth.policy.origin}/api/v1/ptas/{pta.id}/activity-agents/?{query}"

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
