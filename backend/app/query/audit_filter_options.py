from typing import Any, Literal
from urllib.parse import urlencode

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, aliased
from sqlalchemy.sql.elements import ColumnElement

from app.audit.filters import (
    activity_match,
    filter_scope,
    significant_history_condition,
)
from app.audit.vocabulary import BUSINESS_ACTIONS, visible_actions
from app.auth.authorization import permissions_for
from app.auth.models import Audit, AuthorizedUser, User
from app.controllers.authentication import AuthService
from app.planning.core.models import Activity, ActivityRevision, AnnualPTA, Project
from app.planning.core.reader_projection import (
    OVERSIGHT,
    submitted_field,
    submitted_plans,
)
from app.planning.core.service import (
    CONTEXT,
    Cursor,
    page_rows,
    visible_activity_condition,
)

FilterKind = Literal["actor", "activity", "project", "action"]


def visible_audit_condition(db: Session, actor: AuthorizedUser) -> ColumnElement[bool]:
    """Exclude events linked to an Activity draft hidden from this actor."""
    condition = (
        ~select(Activity.id)
        .where(
            Activity.context_id == CONTEXT,
            activity_match(),
            ~visible_activity_condition(actor.id),
        )
        .exists()
    )

    if actor.role != "ADMIN_PLATEFORME" and not permissions_for(db, actor).allows(
        "finance.read"
    ):
        condition &= (
            ~select(ActivityRevision.id)
            .where(
                ActivityRevision.id == Audit.business["revision"]["id"].as_string(),
                ActivityRevision.snapshot["expense_correction"].astext.is_not(None),
            )
            .exists()
        )
        opening = aliased(Audit)
        condition &= (
            ~select(opening.id)
            .where(
                opening.target == Audit.target,
                opening.action == "activity.amendment_open",
                opening.business["amendment"]["correction_amount"].astext.is_not(None),
                opening.business["amendment"]["id"].astext.in_(
                    [
                        Audit.business["amendment"]["id"].astext,
                        Audit.business["before"]["amendment_id"].astext,
                        Audit.business["after"]["amendment_id"].astext,
                        Audit.business["revision"]["amendment_id"].astext,
                    ]
                ),
            )
            .exists()
        )

    if actor.role_profile in OVERSIGHT:
        condition &= ~Audit.action.in_(
            ("activity.replace", "activity.amendment_open", "activity.amendment_cancel")
        )
        from app.planning.core.models import ActivityDocument
        from app.planning.operations.document_visibility import (
            published_document_condition,
        )

        condition &= or_(
            ~Audit.action.startswith("document."),
            select(ActivityDocument.id)
            .where(ActivityDocument.id == Audit.target, published_document_condition())
            .exists(),
        )
    return condition


def readable_business_actions(db: Session, actor: AuthorizedUser) -> tuple[str, ...]:
    rights = permissions_for(db, actor)
    modules = {
        "partner": "partner.read",
        "project": "project.read",
        "pta": "pta.read",
        "activity": "activity.read",
        "operation_type": "activity.read",
        "operation": "execution.read",
        "subtask": "execution.read",
        "document": "document.read",
        "funding": "finance.read",
        "disbursement": "finance.read",
        "virement": "finance.read",
        "virement_confirmation": "finance.read",
        "reversement": "finance.read",
        "zero_spending": "finance.read",
    }
    return tuple(
        action
        for action in BUSINESS_ACTIONS
        if action.split(".")[0] in modules
        and rights.allows(modules[action.split(".")[0]])
    )


def authorized_history_actions(
    db: Session, actor: AuthorizedUser, *, export: bool = False
) -> tuple[str, ...]:
    rights = permissions_for(db, actor)
    if actor.role == "ADMIN_PLATEFORME":
        return BUSINESS_ACTIONS
    business = readable_business_actions(db, actor)
    if actor.role_profile == "VALIDATEUR_DEFINITIF":
        business = tuple(
            action for action in business if action in visible_actions(actor.role)
        )
    administration = tuple(action for action in BUSINESS_ACTIONS if "." not in action)
    return tuple(
        dict.fromkeys(
            (
                business
                if rights.allows(
                    "history.business_export" if export else "history.business_global"
                )
                else ()
            )
            + (
                administration
                if rights.allows(
                    "history.administration_export"
                    if export
                    else "history.administration_read"
                )
                else ()
            )
        )
    )


def filter_options_page(
    db: Session,
    auth: AuthService,
    actor: AuthorizedUser,
    kind: FilterKind,
    pagination: tuple[int, str | None],
    actions: tuple[str, ...],
    action_labels: dict[str, str],
    q: str = "",
    selected: str = "",
) -> dict[str, Any]:
    limit, token = pagination
    cursor = Cursor(
        auth,
        "audit-filter-options",
        filter_scope({"kind": kind, "q": q, "selected": selected})
        + ":"
        + actor.role
        + ":"
        + actor.id,
        limit,
    )
    marker, direction = cursor.decode(token)
    if kind == "action":
        options = [{"id": key, "label": action_labels[key]} for key in actions]
        if q:
            needle = q.casefold()
            options = [
                row
                for row in options
                if needle in row["label"].casefold() or needle in row["id"].casefold()
            ]
        if selected:
            options = [row for row in options if row["id"] == selected]
        total = len(options)
        options.sort(key=lambda row: row["id"])
        if marker:
            options = [
                row
                for row in options
                if (row["id"] > marker if direction == "next" else row["id"] < marker)
            ]
        if direction == "previous":
            options.reverse()
    else:
        model: Any = {"actor": User, "activity": Activity, "project": Project}[kind]
        exists: ColumnElement[bool]
        if kind == "actor":
            exists = (
                select(Audit.id)
                .where(
                    Audit.action.in_(actions),
                    significant_history_condition(),
                    Audit.actor == model.id,
                    *(
                        [visible_audit_condition(db, actor)]
                        if actor.role != "ADMIN_PLATEFORME"
                        else []
                    ),
                )
                .exists()
            )
        elif kind == "activity":
            exists = (
                select(Audit.id)
                .where(
                    Audit.action.in_(actions),
                    significant_history_condition(),
                    activity_match(),
                )
                .exists()
            )
        else:
            exists = (
                select(Audit.id)
                .where(
                    Audit.action.in_(actions),
                    significant_history_condition(),
                    Audit.target == model.id,
                )
                .exists()
            )
            activity_exists = (
                select(Activity.id)
                .where(
                    Activity.request_project_id == model.id,
                    select(Audit.id)
                    .where(
                        Audit.action.in_(actions),
                        significant_history_condition(),
                        activity_match(),
                        *(
                            [visible_audit_condition(db, actor)]
                            if actor.role != "ADMIN_PLATEFORME"
                            else []
                        ),
                    )
                    .exists(),
                )
                .exists()
            )
            pta_exists = (
                select(AnnualPTA.id)
                .where(
                    AnnualPTA.project_id == model.id,
                    AnnualPTA.context_id == CONTEXT,
                    select(Audit.id)
                    .where(
                        Audit.action.in_(actions),
                        Audit.action.startswith("pta."),
                        Audit.target == AnnualPTA.id,
                        significant_history_condition(),
                    )
                    .exists(),
                )
                .exists()
            )
            exists = exists | activity_exists | pta_exists
        conditions: list[ColumnElement[bool]] = [exists]
        if q:
            needle = q.strip()
            if kind == "actor":
                conditions.append(
                    (model.full_name.icontains(needle, autoescape=True))
                    | (model.email.icontains(needle, autoescape=True))
                )
            else:
                conditions.append(
                    (
                        submitted_field("name")
                        if kind == "activity" and actor.role_profile in OVERSIGHT
                        else model.name
                    ).icontains(needle, autoescape=True)
                )
        if selected:
            conditions.append(model.id == selected)
        if kind != "actor":
            conditions.append(model.context_id == CONTEXT)
        if kind == "activity" and actor.role != "ADMIN_PLATEFORME":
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
        plans = (
            submitted_plans(db, rows)
            if kind == "activity" and actor.role_profile in OVERSIGHT
            else {}
        )
        names = (
            {
                row.id: plans.get(row.current_revision_id, {}).get("name", "Activité")
                for row in rows
            }
            if plans
            else {}
        )
        options = [
            {
                "id": row.id,
                "label": (row.full_name or row.email)
                if kind == "actor"
                else names.get(row.id, "Activité")
                if actor.role_profile in OVERSIGHT and kind == "activity"
                else row.name,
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
                **({"q": q} if q else {}),
                **({"selected": selected} if selected else {}),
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
