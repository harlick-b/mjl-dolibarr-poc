"""Authorized dossier pages, aggregated in PostgreSQL before pagination."""

from datetime import datetime
from typing import Any
from urllib.parse import urlencode

from sqlalchemy import func, select, text, tuple_
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session
from sqlalchemy.sql.selectable import CTE

from app.audit.filters import (
    filter_scope,
    history_conditions,
    significant_history_condition,
)
from app.audit.group_status import activity_status, status_label
from app.audit.grouping import LABELS, group_identity
from app.audit.presentation import projected_rows
from app.audit.vocabulary import ACTION_LABELS
from app.auth.authorization import permissions_for
from app.auth.models import Audit, AuthorizedUser
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    AnnualPTA,
    DisbursementRequest,
    FundingRequest,
    Project,
    ReversementRequest,
    VirementRequest,
    ZeroSpendingDeclaration,
)
from app.planning.core.service import CONTEXT, Cursor, principal
from app.planning.operations.execution import closed_reversement_statuses
from app.query.audit_filter_options import (
    authorized_history_actions,
    visible_audit_condition,
)
from app.query.audit_status_inputs import execution_read_facts

Request = (
    FundingRequest
    | DisbursementRequest
    | VirementRequest
    | ZeroSpendingDeclaration
    | ReversementRequest
)
REQUEST_MODELS: dict[str, type[Request]] = {
    "funding_request": FundingRequest,
    "disbursement_request": DisbursementRequest,
    "virement_request": VirementRequest,
    "zero_spending_declaration": ZeroSpendingDeclaration,
    "reversement_request": ReversementRequest,
}


def _marker(
    cursor: Cursor, token: str | None
) -> tuple[tuple[datetime, int] | None, str]:
    value, direction = cursor.decode(token)
    if value is None:
        return None, direction
    try:
        timestamp, raw_identifier = value.rsplit("|", 1)
        parsed = datetime.fromisoformat(timestamp)
        identifier = int(raw_identifier)
        if parsed.tzinfo is None or identifier <= 0:
            raise ValueError
        return (parsed, identifier), direction
    except ValueError:
        raise AuthError(422, "cursor_invalid") from None


def _events(db: Session, actor: AuthorizedUser, filters: dict[str, str]) -> CTE:
    kind, identifier = group_identity()
    return (
        select(
            Audit.id,
            Audit.occurred_at,
            kind,
            identifier,
        )
        .where(
            *history_conditions(
                filters, ACTION_LABELS, authorized_history_actions(db, actor)
            ),
            significant_history_condition(),
            visible_audit_condition(db, actor),
        )
        .cte("visible_events")
    )


def _validate(filters: dict[str, str]) -> None:
    kind = filters.get("record_type")
    if kind and kind not in LABELS:
        raise AuthError(422, "input_invalid")
    if "status" in filters:
        raise AuthError(422, "input_invalid")


def group_filter_options(
    auth: AuthService,
    secret: str | None,
    pagination: tuple[int, str | None],
    kind: str,
    record_type: str | None,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(
            db, auth, secret, roles={"VALIDATEUR_DEFINITIF"}, read_only=True
        )
        if not permissions_for(db, actor).allows("history.business_global"):
            raise AuthError(403, "business_forbidden")
        filters = {"record_type": record_type} if record_type else {}
        _validate(filters)
        options = [
            {"id": code, "label": label} for code, label in sorted(LABELS.items())
        ]
        limit, token = pagination
        scope = {**filters, "kind": kind}
        cursor = Cursor(
            auth, "audit-group-options", filter_scope(scope) + ":" + actor.id, limit
        )
        marker, direction = cursor.decode(token)
        if marker and marker not in {row["id"] for row in options}:
            raise AuthError(422, "cursor_invalid")
        count = len(options)
        if marker:
            options = [
                row
                for row in options
                if (row["id"] > marker if direction == "next" else row["id"] < marker)
            ]
        if direction == "previous":
            options.reverse()
        more = len(options) > limit
        options = options[:limit]
        if direction == "previous":
            options.reverse()

        def link(row: dict[str, Any], move: str) -> str:
            return (
                f"{auth.policy.origin}/api/v1/audit-groups/filter-options/?"
                + urlencode(
                    {**scope, "limit": limit, "cursor": cursor.encode(row["id"], move)}
                )
            )

        return {
            "object": "list",
            "count": count,
            "data": options,
            "next": link(options[-1], "next")
            if options and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(options[0], "previous")
            if options
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }


def _page(
    db: Session,
    auth: AuthService,
    source: CTE,
    conditions: list[Any],
    cursor: Cursor,
    pagination: tuple[int, str | None],
    path: str,
    filters: dict[str, str],
) -> tuple[list[RowMapping], dict[str, Any]]:
    limit, token = pagination
    marker, direction = _marker(cursor, token)
    base = select(source).where(*conditions).cte("selected_records")
    count = int(db.scalar(select(func.count()).select_from(base)) or 0)
    statement = select(base)
    if marker:
        key = tuple_(base.c.occurred_at, base.c.id)
        statement = statement.where(
            key < marker if direction == "next" else key > marker
        )
    order = (base.c.occurred_at, base.c.id)
    rows = list(
        db.execute(
            statement.order_by(
                *[
                    column.desc() if direction == "next" else column.asc()
                    for column in order
                ]
            ).limit(limit + 1)
        ).mappings()
    )
    more = len(rows) > limit
    rows = rows[:limit]
    if direction == "previous":
        rows.reverse()

    def link(row: RowMapping, move: str) -> str:
        return f"{auth.policy.origin}/api/v1{path}?" + urlencode(
            {
                **filters,
                "limit": limit,
                "cursor": cursor.encode(
                    f"{row['occurred_at'].isoformat()}|{row['id']}", move
                ),
            }
        )

    return rows, {
        "object": "list",
        "count": count,
        "next": link(rows[-1], "next")
        if rows and ((direction == "next" and more) or direction == "previous")
        else None,
        "previous": link(rows[0], "previous")
        if rows
        and ((direction == "previous" and more) or (direction == "next" and marker))
        else None,
    }


def _projection(
    db: Session, rows: list[RowMapping], actor: AuthorizedUser
) -> dict[int, dict[str, Any]]:
    ids = [row["id"] for row in rows]
    audits = {row.id: row for row in db.scalars(select(Audit).where(Audit.id.in_(ids)))}
    projected = projected_rows(
        db,
        [audits[key] for key in ids],
        human_details=True,
        can_read_expenses=actor.role == "ADMIN_PLATEFORME"
        or permissions_for(db, actor).allows("expense.read"),
    )
    return {row["id"]: row for row in projected}


def group_history_page(
    auth: AuthService,
    secret: str | None,
    pagination: tuple[int, str | None],
    filters: dict[str, str],
    *,
    record_type: str | None = None,
) -> dict[str, Any]:
    filters = {
        **filters,
        **({"record_type": record_type} if record_type else {}),
    }
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        actor = principal(
            db, auth, secret, roles={"VALIDATEUR_DEFINITIF"}, read_only=True
        )
        if not permissions_for(db, actor).allows("history.business_global"):
            raise AuthError(403, "business_forbidden")
        _validate(filters)
        events = _events(db, actor, filters)
        partition = (events.c.record_type, events.c.record_id)
        ranked = select(
            events,
            func.row_number()
            .over(
                partition_by=partition,
                order_by=(events.c.occurred_at.desc(), events.c.id.desc()),
            )
            .label("rank"),
            func.count().over(partition_by=partition).label("event_count"),
        ).cte("ranked_groups")
        conditions = [ranked.c.rank == 1]
        cursor = Cursor(
            auth,
            "audit-groups",
            filter_scope(filters) + ":" + actor.role + ":" + actor.id,
            pagination[0],
        )
        rows, result = _page(
            db, auth, ranked, conditions, cursor, pagination, "/audit-groups/", filters
        )
        projected = _projection(db, rows, actor)
        activity_ids = {
            row["activity"]["id"] for row in projected.values() if row["activity"]
        }
        activities = {
            row.id: row
            for row in db.scalars(
                select(Activity).where(
                    Activity.id.in_(activity_ids), Activity.context_id == CONTEXT
                )
            )
        }
        ptas = {
            row.id: row
            for row in db.scalars(
                select(AnnualPTA).where(
                    AnnualPTA.id.in_(
                        {
                            row["record_id"]
                            for row in rows
                            if row["record_type"] == "pta"
                        }
                        | {item.pta_id for item in activities.values()}
                    ),
                    AnnualPTA.context_id == CONTEXT,
                )
            )
        }
        projects = {
            row.id: row
            for row in db.scalars(
                select(Project).where(
                    Project.id.in_(
                        {item.project_id for item in ptas.values()}
                        | {item.request_project_id for item in activities.values()}
                    ),
                    Project.context_id == CONTEXT,
                )
            )
        }
        requests = {}
        for kind, model in REQUEST_MODELS.items():
            requests.update(
                {
                    (kind, row.id): row.state
                    for row in db.execute(
                        select(model.id, model.state).where(
                            model.id.in_(
                                [
                                    row["record_id"]
                                    for row in rows
                                    if row["record_type"] == kind
                                ]
                            ),
                            model.context_id == CONTEXT,
                        )
                    )
                }
            )
        activity_rows = [
            activities[row["record_id"]]
            for row in rows
            if row["record_type"] == "activity" and row["record_id"] in activities
        ]
        rights = permissions_for(db, actor)
        complete_status = all(
            rights.allows(key)
            for key in ("execution.read", "expense.read", "finance.read")
        )
        status_inputs = (
            execution_read_facts(db, activity_rows) if complete_status else {}
        )
        closed_returns = (
            closed_reversement_statuses(db, activity_rows) if complete_status else {}
        )
        data = []
        for row in rows:
            kind, identifier = row["record_type"], row["record_id"]
            event = projected[row["id"]]
            activity = (
                activities.get(event["activity"]["id"]) if event["activity"] else None
            )
            pta = ptas.get(
                identifier if kind == "pta" else activity.pta_id if activity else ""
            )
            project = projects.get(
                pta.project_id
                if pta
                else activity.request_project_id
                if activity
                else ""
            )
            current_status = None
            name, reference = LABELS[kind], None
            context = None
            if kind == "activity" and activity:
                name, reference = activity.name, activity.reference
                current_status = (
                    activity_status(
                        db,
                        activity,
                        actor,
                        status_inputs.get(activity.id),
                        closed_returns.get(activity.id),
                    )
                    if complete_status
                    else None
                )
                context = {
                    key: getattr(activity, key)
                    for key in (
                        "state",
                        "current_revision_id",
                        "approved_revision_id",
                        "amendment_id",
                        "withdrawal_id",
                        "transfer_id",
                    )
                }
                if (
                    not rights.allows("finance.read")
                    and activity.amendment_expense_facts
                ):
                    context.update(
                        state="approved",
                        current_revision_id=activity.approved_revision_id,
                        amendment_id=None,
                    )
            elif kind == "pta" and pta:
                name, reference = pta.name, str(pta.year)
            elif (kind, identifier) in requests:
                current_status = requests[(kind, identifier)]
            data.append(
                {
                    "record_type": kind,
                    "record_id": identifier,
                    "label": LABELS[kind],
                    "name": name,
                    "reference": reference,
                    "current_status": current_status,
                    "current_status_label": status_label(current_status),
                    "activity_context": context,
                    "project": {"id": project.id, "name": project.name}
                    if project
                    else None,
                    "pta": {"id": pta.id, "name": pta.name} if pta else None,
                    "activity": event["activity"],
                    "latest_event": event,
                    "event_count": row["event_count"],
                }
            )
        return {**result, "data": data}


def group_events_page(
    auth: AuthService,
    secret: str | None,
    record_type: str,
    record_id: str,
    pagination: tuple[int, str | None],
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        actor = principal(
            db, auth, secret, roles={"VALIDATEUR_DEFINITIF"}, read_only=True
        )
        if not permissions_for(db, actor).allows("history.business_global"):
            raise AuthError(403, "business_forbidden")
        _validate({"record_type": record_type})
        events = _events(db, actor, {})
        cursor = Cursor(
            auth,
            "audit-group-events",
            f"{CONTEXT}:{actor.id}:{actor.role}:{record_type}:{record_id}",
            pagination[0],
        )
        rows, result = _page(
            db,
            auth,
            events,
            [events.c.record_type == record_type, events.c.record_id == record_id],
            cursor,
            pagination,
            f"/audit-groups/{record_type}/{record_id}/events/",
            {},
        )
        if not result["count"]:
            raise AuthError(404, "audit_group_not_found", "Dossier introuvable.")
        projected = _projection(db, rows, actor)
        return {**result, "data": [projected[row["id"]] for row in rows]}
