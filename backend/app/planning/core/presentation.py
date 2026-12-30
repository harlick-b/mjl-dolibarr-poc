"""Bounded read projections for internal planning tables; no workflow mutations."""

from datetime import datetime
from typing import Any, cast

from sqlalchemy import Date, and_, bindparam, func, literal, or_, select, text
from sqlalchemy import cast as sql_cast
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.auth.models import User
from app.auth.permissions import EffectivePermissions
from app.planning.core.models import (
    Activity,
    ActivityAssignment,
    ActivityContributor,
    ActivityRevision,
    ActivityRevisionDecision,
    AnnualPTA,
    Operation,
)
from app.planning.core.reader_projection import (
    OVERSIGHT,
    submitted_plans,
    visible_state,
)
from app.planning.core.service import (
    CONTEXT,
    activity_in_pta,
    visible_activity_condition,
)


def approved_plans(
    db: Session, project_years: list[tuple[str, int]], cutoff: datetime
) -> dict[tuple[str, int], dict[str, int | str]]:
    """Resolve the latest effective approval once per Activity across the page."""
    if not project_years:
        return {}
    rows = db.execute(
        text(
            """
            WITH latest AS (
              SELECT DISTINCT ON (r.activity_id)
                r.activity_id, r.snapshot
              FROM pta_activity_revision r
              JOIN pta_activity_revision_decision d
                ON d.revision_id=r.id AND d.stage='validator' AND d.outcome='approved'
              WHERE d.decided_at<=:cutoff
              ORDER BY r.activity_id, r.revision_number DESC
            ), effective AS (
              SELECT DISTINCT ON (l.activity_id, p.year)
                p.project_id, p.year, l.activity_id, l.snapshot
              FROM latest l
              JOIN pta_activity a ON a.id=l.activity_id
              JOIN pta_annual p ON p.project_id=a.request_project_id
                AND (l.snapshot->>'planned_start')::date <= make_date(p.year,12,31)
                AND (l.snapshot->>'planned_end')::date >= make_date(p.year,1,1)
              WHERE p.project_id IN :project_ids AND p.context_id=:context_id
              ORDER BY l.activity_id, p.year
            )
            SELECT project_id, year,
              count(*) AS activity_count,
              sum((snapshot->>'allocation')::numeric)::text AS allocation
            FROM effective
            WHERE NOT (snapshot ? 'withdrawal')
            GROUP BY project_id, year
            """
        ).bindparams(bindparam("project_ids", expanding=True)),
        {
            "project_ids": sorted({project_id for project_id, _year in project_years}),
            "context_id": CONTEXT,
            "cutoff": cutoff,
        },
    ).all()
    totals = {(row.project_id, row.year): row for row in rows}
    return {
        key: {
            "as_of": cutoff.isoformat(),
            "activity_count": int(totals[key].activity_count) if key in totals else 0,
            "allocation": str(totals[key].allocation) if key in totals else "0",
        }
        for key in project_years
    }


def annual_metrics_data(
    db: Session,
    pta: AnnualPTA,
    cutoff: datetime,
    *,
    physical: bool = True,
    financial: bool = True,
) -> dict[str, Any]:
    plan = approved_plans(db, [(pta.project_id, pta.year)], cutoff)[
        (pta.project_id, pta.year)
    ]
    realized = db.execute(
        select(
            func.count(func.distinct(Activity.id)).label("activity_count"),
            (
                func.coalesce(func.sum(Operation.actual_spent), 0)
                if financial
                else literal(None)
            ).label("spending"),
        )
        .join(Operation, Operation.activity_id == Activity.id)
        .where(
            activity_in_pta(pta),
            Activity.state == "closed",
            Operation.removed_at.is_(None),
        )
    ).one()
    return {
        "pta_id": pta.id,
        "as_of": plan["as_of"],
        "physical": {
            "closed_activities": int(realized.activity_count),
            "approved_activities": plan["activity_count"],
        }
        if physical
        else None,
        "financial": {
            "closed_spending": str(realized.spending),
            "approved_allocation": plan["allocation"],
        }
        if financial
        else None,
    }


def planning_state_counts(
    db: Session, pta_ids: list[str], actor_id: str, *, can_read_finance: bool
) -> dict[str, dict[str, int]]:
    counts: dict[str, dict[str, int]] = {}
    approved_start = sql_cast(
        select(ActivityRevision.snapshot["planned_start"].as_string())
        .where(ActivityRevision.id == Activity.approved_revision_id)
        .scalar_subquery(),
        Date,
    )
    approved_end = sql_cast(
        select(ActivityRevision.snapshot["planned_end"].as_string())
        .where(ActivityRevision.id == Activity.approved_revision_id)
        .scalar_subquery(),
        Date,
    )
    projected_state = visible_state(actor_id, can_read_finance=can_read_finance)
    for pta_id, state, count in db.execute(
        select(AnnualPTA.id, projected_state, func.count())
        .join(AnnualPTA, AnnualPTA.project_id == Activity.request_project_id)
        .where(
            AnnualPTA.id.in_(pta_ids),
            or_(
                and_(
                    Activity.pta_id == AnnualPTA.id,
                    Activity.approved_revision_id.is_(None),
                ),
                (
                    Activity.approved_revision_id.is_not(None)
                    & (approved_start <= func.make_date(AnnualPTA.year, 12, 31))
                    & (approved_end >= func.make_date(AnnualPTA.year, 1, 1))
                ),
            ),
            Activity.state != "withdrawn",
            visible_activity_condition(actor_id),
        )
        .group_by(AnnualPTA.id, projected_state)
    ):
        counts.setdefault(pta_id, {})[state] = count
    return counts


def planning_summary(
    counts: dict[str, int], allocation: str | int
) -> dict[str, int | str]:
    return {
        "activities": sum(counts.values()),
        "approved": counts.get("approved", 0) + counts.get("closed", 0),
        "review": counts.get("submitted", 0) + counts.get("prevalidated", 0),
        "correction": counts.get("returned_supervisor", 0)
        + counts.get("returned_validator", 0),
        "draft": counts.get("draft", 0) + counts.get("amendment_draft", 0),
        "approved_allocation": str(allocation),
    }


def activity_review_action(
    *,
    rights: EffectivePermissions,
    state: str,
    activity_id: str,
    revision_id: str | None,
    contributor_ids: set[str],
    prevalidated_revision_ids: set[str],
    expense_correction: bool = False,
) -> str | None:
    kind = "expense_correction" if expense_correction else "planning"
    if activity_id in contributor_ids:
        return None
    if state == "submitted":
        return (
            "prevalidate"
            if rights.allows(f"{kind}.prevalidate")
            else "return"
            if rights.allows(f"{kind}.return_first")
            else None
        )
    if state == "prevalidated" and revision_id not in prevalidated_revision_ids:
        return (
            "approve"
            if rights.allows(f"{kind}.approve")
            else "return"
            if rights.allows(f"{kind}.return_final")
            else None
        )
    return None


def activity_rows(
    db: Session,
    rows: list[Activity],
    *,
    actor_id: str,
    actor_role: str,
) -> list[dict[str, Any]]:
    actor = db.get_one(User, actor_id)
    rights = permissions_for(db, actor)
    ids = [row.id for row in rows]
    operations = dict(
        db.execute(
            select(Operation.activity_id, func.count())
            .where(Operation.activity_id.in_(ids), Operation.removed_at.is_(None))
            .group_by(Operation.activity_id)
        ).all()
    )
    names: dict[str, list[str]] = {}
    for activity_id, name, email in db.execute(
        select(ActivityAssignment.activity_id, User.full_name, User.email)
        .join(User, User.id == ActivityAssignment.agent_id)
        .where(
            ActivityAssignment.activity_id.in_(ids),
            ActivityAssignment.ended_at.is_(None),
        )
        .order_by(User.full_name, User.email)
    ):
        names.setdefault(activity_id, []).append(name or email)
    approved_values = {
        revision_id: (planned_start, planned_end, allocation)
        for revision_id, planned_start, planned_end, allocation in db.execute(
            select(
                ActivityRevision.id,
                ActivityRevision.snapshot["planned_start"].as_string(),
                ActivityRevision.snapshot["planned_end"].as_string(),
                ActivityRevision.snapshot["allocation"].as_string(),
            ).where(
                ActivityRevision.id.in_(
                    [
                        row.approved_revision_id
                        for row in rows
                        if row.approved_revision_id
                    ]
                )
            )
        )
    }
    contributor_ids = set(
        db.scalars(
            select(ActivityContributor.activity_id).where(
                ActivityContributor.activity_id.in_(ids),
                ActivityContributor.user_id == actor_id,
                ActivityContributor.kind == "content",
            )
        )
    )
    contributor_ids.update(
        row.id
        for row in rows
        if actor_id
        in cast(
            list[str],
            (row.amendment_expense_facts or {}).get("excluded_reviewer_ids", []),
        )
    )
    prevalidated_revision_ids = set(
        db.scalars(
            select(ActivityRevisionDecision.revision_id).where(
                ActivityRevisionDecision.revision_id.in_(
                    [row.current_revision_id for row in rows if row.current_revision_id]
                ),
                ActivityRevisionDecision.stage == "supervisor",
                ActivityRevisionDecision.outcome == "prevalidated",
                ActivityRevisionDecision.actor_id == actor_id,
            )
        )
    )
    published = submitted_plans(db, rows) if actor.role_profile in OVERSIGHT else {}
    result = [
        {
            "id": row.id,
            "reference": row.reference,
            "name": row.name,
            "allocation": str(row.allocation) if row.allocation is not None else None,
            "approved_revision_id": row.approved_revision_id,
            "planned_start": (
                row.planned_start.isoformat() if row.planned_start else None
            ),
            "planned_end": (row.planned_end.isoformat() if row.planned_end else None),
            "approved_planned_start": approved_values.get(
                row.approved_revision_id, (None, None, None)
            )[0],
            "approved_planned_end": approved_values.get(
                row.approved_revision_id, (None, None, None)
            )[1],
            "approved_allocation": approved_values.get(
                row.approved_revision_id, (None, None, None)
            )[2],
            "state": row.state,
            "operation_count": operations.get(row.id, 0),
            "agents": names.get(row.id, []),
            "review_action": activity_review_action(
                rights=rights,
                state=row.state,
                activity_id=row.id,
                revision_id=row.current_revision_id,
                contributor_ids=contributor_ids,
                prevalidated_revision_ids=prevalidated_revision_ids,
                expense_correction=bool(row.amendment_expense_facts),
            ),
        }
        for row in rows
    ]

    if actor.role_profile in OVERSIGHT:
        for item, row in zip(result, rows, strict=True):
            plan = published[cast(str, row.current_revision_id)]
            for field in ("name", "allocation", "planned_start", "planned_end"):
                item[field] = plan[field]
            item["operation_count"] = len(plan["operations"])
            if row.state == "amendment_draft":
                item["state"] = "approved"
    return result
