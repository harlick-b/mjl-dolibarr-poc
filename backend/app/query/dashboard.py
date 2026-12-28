"""Actor-scoped Dashboard reads. Monetary facts never come from the browser."""

from collections.abc import Callable
from datetime import date
from typing import Any
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import Activity, AnnualPTA, Partner, Project
from app.planning.core.service import (
    CONTEXT,
    Cursor,
    approved_activity_dates,
    fingerprint,
    locked_read,
    principal,
    visible_activity_condition,
)
from app.planning.dashboard import dashboard_attention_data
from app.planning.period_reporting import PERIOD_KEYS, aggregate_period, period_events
from app.planning.reporting import (
    MONEY_KEYS,
    activity_facts,
    aggregate,
    amount,
)
from app.serializers.dashboard import (
    AttentionFilters,
    DashboardContributions,
    DashboardFilters,
    DashboardOptions,
)


def report(
    auth: AuthService, secret: str | None, filters: DashboardFilters
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, secret)
        today = auth.now(db).astimezone(ZoneInfo("Africa/Porto-Novo")).date()
        year = filters.year or today.year
        projects = list(
            db.scalars(
                select(Project)
                .where(Project.context_id == CONTEXT)
                .order_by(Project.created_at.desc(), Project.id.desc())
            )
        )
        if filters.project and str(filters.project) not in {p.id for p in projects}:
            raise AuthError(404, "project_not_found")
        if filters.partner:
            partner = db.get(Partner, str(filters.partner))
            if not partner or partner.context_id != CONTEXT:
                raise AuthError(404, "partner_not_found")
            projects = [p for p in projects if p.partner_id == str(filters.partner)]
        if filters.project:
            if str(filters.project) not in {p.id for p in projects}:
                raise AuthError(422, "input_invalid")
            projects = [p for p in projects if p.id == str(filters.project)]
        if filters.pta:
            pta = db.get(AnnualPTA, str(filters.pta))
            if not pta or pta.context_id != CONTEXT:
                raise AuthError(404, "pta_not_found")
            if pta.project_id not in {p.id for p in projects} or (
                filters.year and filters.year != pta.year
            ):
                raise AuthError(422, "input_invalid")
            projects = [p for p in projects if p.id == pta.project_id]
            year = pta.year
        partners = list(
            db.scalars(select(Partner).where(Partner.context_id == CONTEXT))
        )
        partner_names = {p.id: p.name for p in partners}
        partner_order = {p.id: f"{p.created_at.isoformat()}|{p.id}" for p in partners}
        start, end = approved_activity_dates()
        project_ids = [p.id for p in projects]
        conditions = [
            Activity.context_id == CONTEXT,
            Activity.request_project_id.in_(project_ids),
            Activity.approved_revision_id.is_not(None),
            visible_activity_condition(actor.id),
        ]
        if filters.view == "pta":
            if filters.start or filters.end:
                raise AuthError(422, "input_invalid")
            conditions.extend(
                [
                    Activity.state != "withdrawn",
                    start <= date(year, 12, 31),
                    end >= date(year, 1, 1),
                    select(AnnualPTA.id)
                    .where(
                        AnnualPTA.project_id == Activity.request_project_id,
                        AnnualPTA.year == year,
                    )
                    .exists(),
                ]
            )
        elif filters.year or filters.pta:
            raise AuthError(422, "input_invalid")
        items = list(db.scalars(select(Activity).where(*conditions)))
        period_start = filters.start or date(today.year, 1, 1)
        period_end = filters.end or today
        if period_start > period_end or period_end == date.max:
            raise AuthError(422, "input_invalid")
        aggregate_values: Callable[[list[dict[str, Any]]], dict[str, Any]]
        if filters.view == "period":
            facts = period_events(db, items, period_start, period_end)
            aggregate_values = aggregate_period
        else:
            facts = activity_facts(db, items, today)
            aggregate_values = aggregate
        totals = aggregate_values(facts)
        if isinstance(filters, DashboardContributions):
            allowed = (
                set(MONEY_KEYS)
                | {
                    "financial_rate",
                    "mean_physical_progress",
                    "not_started",
                    "in_progress",
                    "completed",
                    "closed",
                    "overdue",
                }
                if filters.view == "pta"
                else set(PERIOD_KEYS)
            )
            if filters.metric not in allowed:
                raise AuthError(422, "input_invalid")
            if filters.group:
                allowed_projects = {
                    p.id
                    for p in projects
                    if (p.partner_id if filters.group_by == "partner" else p.id)
                    == str(filters.group)
                }
                if not allowed_projects:
                    raise AuthError(404, "project_not_found")
                facts = [r for r in facts if r["project_id"] in allowed_projects]
            entries = []
            if filters.view == "period":
                entries = [
                    {**r, "metric": amount(r["amount"])}
                    for r in facts
                    if r["metric"] == filters.metric
                ]
            else:
                for r in facts:
                    key = filters.metric
                    if (
                        key in ("not_started", "in_progress", "completed")
                        and r["physical_state"] != key
                    ):
                        continue
                    if key in ("closed", "overdue") and not r[key]:
                        continue
                    value = (
                        aggregate([r])[key]
                        if key in ("financial_rate", "mean_physical_progress")
                        else r["metrics"].get(key, amount(1))
                    )
                    entries.append(
                        {
                            "id": r["id"],
                            "activity_id": r["id"],
                            "name": r["name"],
                            "created_at": r["created_at"],
                            "metric": value,
                        }
                    )
            for entry in entries:
                entry["_order"] = f"{entry['created_at']}|{entry['id']}"
            payload = dashboard_page(
                auth, "/dashboard/contributions/", entries, filters
            )
            if filters.metric in totals:
                payload["summary"] = aggregate_values(facts)[filters.metric]
            return payload

        groups: dict[str, dict[str, Any]] = {}
        for p in projects:
            key = p.partner_id if filters.group_by == "partner" else p.id
            group = groups.setdefault(
                key,
                {
                    "id": key,
                    "name": partner_names[p.partner_id]
                    if filters.group_by == "partner"
                    else p.name,
                    "partner_name": None
                    if filters.group_by == "partner"
                    else partner_names[p.partner_id],
                    "_order": partner_order[p.partner_id]
                    if filters.group_by == "partner"
                    else f"{p.created_at.isoformat()}|{p.id}",
                    "project_ids": [],
                },
            )
            group["project_ids"].append(p.id)
        columns = [
            {
                **{k: v for k, v in g.items() if k != "project_ids"},
                "metrics": aggregate_values(
                    [r for r in facts if r["project_id"] in g["project_ids"]]
                ),
            }
            for g in groups.values()
        ]
        params = filters.model_dump(mode="json", by_alias=True, exclude_none=True)
        params.pop("cursor", None)
        scope = (
            {
                **params,
                "year": year,
                **({"project": projects[0].id} if filters.pta else {}),
            }
            if filters.view == "pta"
            else {
                **params,
                "from": period_start.isoformat(),
                "to": period_end.isoformat(),
            }
        )
        comparison = dashboard_page(auth, "/dashboard/", columns, filters, scope=scope)

        physical = None
        if filters.view == "pta":
            physical = {
                state: sum(r["physical_state"] == state for r in facts)
                for state in ("not_started", "in_progress", "completed")
            }
            physical.update(
                {
                    "closed": sum(r["closed"] for r in facts),
                    "overdue": sum(r["overdue"] for r in facts),
                    "total": len(facts),
                }
            )
        cards = (
            (
                "approved_budget",
                "recorded_spending",
                "financial_rate",
                "mean_physical_progress",
            )
            if filters.view == "pta"
            else (
                "authorized_disbursements",
                "confirmed_transfers",
                "recorded_spending",
                "accepted_spending",
            )
        )
        return {
            "object": "dashboard_report",
            "scope": scope,
            "metrics": {k: totals[k] for k in cards},
            "total": totals,
            **({"physical": physical} if physical is not None else {}),
            "can_group_by_partner": len({p.partner_id for p in projects})
            < len(projects),
            "comparison": comparison,
        }


def dashboard_page(
    auth: AuthService,
    path: str,
    rows: list[dict[str, Any]],
    filters: Any,
    *,
    scope: dict[str, Any] | None = None,
    descending: bool = True,
) -> dict[str, Any]:
    params = filters.model_dump(mode="json", by_alias=True, exclude_none=True)
    params.pop("cursor", None)
    cursor = Cursor(auth, path, fingerprint(scope or params), filters.limit)
    marker, direction = cursor.decode(filters.cursor)
    ordered = sorted(rows, key=lambda row: row["_order"], reverse=descending)

    # The marker contains the ordering tuple, not a live row identity. An action
    # handled since the preceding read must not invalidate forward traversal.
    def before(key: str, boundary: str) -> bool:
        return key > boundary if descending else key < boundary

    eligible = [
        row
        for row in ordered
        if not marker
        or (
            before(row["_order"], marker)
            if direction == "previous"
            else before(marker, row["_order"])
        )
    ]
    page = (
        eligible[-filters.limit :]
        if marker and direction == "previous"
        else eligible[: filters.limit]
    )

    def link(row: dict[str, Any], move: str) -> str:
        return f"{auth.policy.origin}/api/v1{path}?" + urlencode(
            {**params, "cursor": cursor.encode(row["_order"], move)}
        )

    return {
        "object": "list",
        "count": len(rows),
        "data": page,
        "next": link(page[-1], "next")
        if page and any(before(page[-1]["_order"], r["_order"]) for r in ordered)
        else None,
        "previous": link(page[0], "previous")
        if page and any(before(r["_order"], page[0]["_order"]) for r in ordered)
        else None,
    }


def options(
    auth: AuthService, secret: str | None, filters: DashboardOptions
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        principal(db, auth, secret)
        projects = list(
            db.scalars(
                select(Project)
                .where(Project.context_id == CONTEXT)
                .order_by(Project.created_at.desc(), Project.id.desc())
            )
        )
        if filters.partner:
            partner = db.get(Partner, str(filters.partner))
            if not partner or partner.context_id != CONTEXT:
                raise AuthError(404, "partner_not_found")
            projects = [p for p in projects if p.partner_id == str(filters.partner)]
        if filters.project:
            project = db.get(Project, str(filters.project))
            if not project or project.context_id != CONTEXT:
                raise AuthError(404, "project_not_found")
            if filters.partner and project.partner_id != str(filters.partner):
                raise AuthError(422, "input_invalid")
            if filters.kind == "year":
                projects = [project]
        if filters.kind == "project":
            rows = [
                {
                    "id": p.id,
                    "label": p.name,
                    "_order": f"{p.created_at.isoformat()}|{p.id}",
                }
                for p in projects
            ]
        elif filters.kind == "partner":
            rows = [
                {
                    "id": p.id,
                    "label": p.name,
                    "_order": f"{p.created_at.isoformat()}|{p.id}",
                }
                for p in db.scalars(
                    select(Partner)
                    .where(
                        Partner.context_id == CONTEXT,
                        Partner.id.in_({p.partner_id for p in projects}),
                    )
                    .order_by(Partner.created_at.desc(), Partner.id.desc())
                )
            ]
        else:
            years = set(
                db.scalars(
                    select(AnnualPTA.year).where(
                        AnnualPTA.project_id.in_([p.id for p in projects])
                    )
                )
            )
            years.add(auth.now(db).astimezone(ZoneInfo("Africa/Porto-Novo")).year)
            rows = [
                {"id": str(year), "label": str(year), "_order": str(year)}
                for year in sorted(years, reverse=True)
            ]
        if filters.selected:
            rows = [r for r in rows if r["id"] == filters.selected]
        if filters.q.strip():
            rows = [
                r for r in rows if filters.q.strip().casefold() in r["label"].casefold()
            ]
        return dashboard_page(auth, "/dashboard/options/", rows, filters)


def attention(
    auth: AuthService, secret: str | None, filters: AttentionFilters
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, secret)
        data = dashboard_attention_data(db, None, actor, limit=None)
        return dashboard_page(
            auth, "/dashboard/attention/", data["items"], filters, descending=False
        )
