"""Submitted planning facts shared by oversight detail, search and lists."""

from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.auth.models import RoleDefinition, User
from app.planning.core.models import Activity, ActivityRevision

OVERSIGHT = frozenset({"GARDE_DES_SCEAUX", "OBSERVATEUR"})


def oversight_actor(actor_id: str) -> ColumnElement[bool]:
    return (
        select(User.id)
        .join(RoleDefinition, RoleDefinition.id == User.role)
        .where(User.id == actor_id, RoleDefinition.profile.in_(OVERSIGHT))
        .exists()
    )


def submitted_field(name: str) -> ColumnElement[str]:
    return (
        select(ActivityRevision.snapshot[name].as_string())
        .where(ActivityRevision.id == Activity.current_revision_id)
        .correlate(Activity)
        .scalar_subquery()
    )


def visible_state(actor_id: str, *, can_read_finance: bool) -> ColumnElement[str]:
    if not can_read_finance:
        return case(
            (
                func.jsonb_typeof(Activity.amendment_expense_facts) == "object",
                "approved",
            ),
            (
                oversight_actor(actor_id) & (Activity.state == "amendment_draft"),
                "approved",
            ),
            else_=Activity.state,
        )
    return case(
        (oversight_actor(actor_id) & (Activity.state == "amendment_draft"), "approved"),
        else_=Activity.state,
    )


def submitted_plans(db: Session, rows: list[Activity]) -> dict[str, dict[str, Any]]:
    return {
        revision.id: revision.snapshot
        for revision in db.scalars(
            select(ActivityRevision).where(
                ActivityRevision.id.in_(
                    [row.current_revision_id for row in rows if row.current_revision_id]
                )
            )
        )
    }
