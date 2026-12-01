from typing import Any, Literal
from urllib.parse import urlencode

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.audit.filters import activity_match
from app.auth.models import Audit, User
from app.controllers.authentication import AuthService
from app.planning.core.models import Activity, Project
from app.planning.core.service import (
    CONTEXT,
    Cursor,
    page_rows,
    visible_activity_condition,
)

FilterKind = Literal["actor", "activity", "project", "action"]


def visible_audit_condition(actor: User) -> ColumnElement[bool]:
    """Exclude events linked to an Activity draft hidden from this actor."""
    return (
        ~select(Activity.id)
        .where(
            Activity.context_id == CONTEXT,
            activity_match(),
            ~visible_activity_condition(actor.id),
        )
        .exists()
    )


def filter_options_page(
    db: Session,
    auth: AuthService,
    actor: User,
    kind: FilterKind,
    pagination: tuple[int, str | None],
    actions: tuple[str, ...],
    action_labels: dict[str, str],
) -> dict[str, Any]:
    limit, token = pagination
    cursor = Cursor(
        auth,
        "audit-filter-options",
        CONTEXT + ":" + kind + ":" + actor.role + ":" + actor.id,
        limit,
    )
    marker, direction = cursor.decode(token)
    if kind == "action":
        options = [{"id": key, "label": action_labels[key]} for key in actions]
        options.sort(key=lambda row: row["id"])
        if marker:
            options = [
                row
                for row in options
                if (row["id"] > marker if direction == "next" else row["id"] < marker)
            ]
        if direction == "previous":
            options.reverse()
        total = len(actions)
    else:
        model: Any = {"actor": User, "activity": Activity, "project": Project}[kind]
        exists: ColumnElement[bool]
        if kind == "actor":
            exists = (
                select(Audit.id)
                .where(
                    Audit.action.in_(actions),
                    Audit.actor == model.id,
                    *(
                        [visible_audit_condition(actor)]
                        if actor.role == "VALIDATEUR_DEFINITIF"
                        else []
                    ),
                )
                .exists()
            )
        elif kind == "activity":
            exists = (
                select(Audit.id)
                .where(Audit.action.in_(actions), activity_match())
                .exists()
            )
        else:
            exists = (
                select(Audit.id)
                .where(Audit.action.in_(actions), Audit.target == model.id)
                .exists()
            )
            activity_exists = (
                select(Activity.id)
                .where(
                    Activity.request_project_id == model.id,
                    select(Audit.id)
                    .where(Audit.action.in_(actions), activity_match())
                    .exists(),
                )
                .exists()
            )
            exists = exists | activity_exists
        conditions = [exists]
        if kind != "actor":
            conditions.append(model.context_id == CONTEXT)
        if kind == "activity" and actor.role == "VALIDATEUR_DEFINITIF":
            conditions.append(visible_activity_condition(actor.id))
        filtered = list(conditions)
        if marker:
            filtered.append(
                model.id > marker if direction == "next" else model.id < marker
            )
        rows, total = page_rows(
            db,
            model,
            tuple(conditions),
            tuple(filtered),
            (model.id.asc() if direction == "next" else model.id.desc(),),
            limit,
        )
        options = [
            {
                "id": row.id,
                "label": (row.full_name or row.email) if kind == "actor" else row.name,
            }
            for row in rows
        ]
    more = len(options) > limit
    options = options[:limit]
    if direction == "previous":
        options.reverse()

    def link(row: dict[str, str], move: str) -> str:
        return f"{auth.policy.origin}/api/v1/audit-events/filter-options/?" + urlencode(
            {
                "kind": kind,
                "limit": limit,
                "cursor": cursor.encode(row["id"], move),
            }
        )

    return {
        "object": "list",
        "count": total,
        "data": options,
        "next": link(options[-1], "next")
        if options and ((direction == "next" and more) or direction == "previous")
        else None,
        "previous": link(options[0], "previous")
        if options
        and ((direction == "previous" and more) or (direction == "next" and marker))
        else None,
    }
