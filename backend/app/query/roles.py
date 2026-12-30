from datetime import datetime
from typing import Any
from urllib.parse import urlencode

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.auth.models import (
    AuthorizedUser,
    Invitation,
    PermissionException,
    RoleDefinition,
    RolePermission,
    User,
)
from app.auth.permissions import PROFILES
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.service import Cursor, page_rows


def get_role(db: Session, identifier: str, *, lock: bool = False) -> RoleDefinition:
    role = db.get(RoleDefinition, identifier, with_for_update=lock)
    if not role:
        raise AuthError(404, "role_not_found", "Ce rôle est introuvable.")
    return role


def role_grants(db: Session, identifier: str) -> set[str]:
    return set(
        db.scalars(
            select(RolePermission.permission).where(
                RolePermission.role_id == identifier
            )
        )
    )


def role_counts(db: Session, identifier: str) -> tuple[int, int, int]:
    users = (
        db.scalar(select(func.count()).select_from(User).where(User.role == identifier))
        or 0
    )
    invitations = (
        db.scalar(
            select(func.count())
            .select_from(Invitation)
            .join(User, User.id == Invitation.user_id)
            .where(
                User.role == identifier,
                User.state == "pending",
                Invitation.state.in_(("prepared", "delivered")),
            )
        )
        or 0
    )
    exceptions = (
        db.scalar(
            select(func.count(func.distinct(PermissionException.user_id)))
            .join(User, User.id == PermissionException.user_id)
            .where(User.role == identifier)
        )
        or 0
    )
    return users, invitations, exceptions


def role_item(db: Session, role: RoleDefinition, *, editable: bool) -> dict[str, Any]:
    users, invitations, _ = role_counts(db, role.id)
    return role_projection(
        role,
        editable=editable,
        users=users,
        invitations=invitations,
        grants=sorted(role_grants(db, role.id)),
    )


def role_projection(
    role: RoleDefinition,
    *,
    editable: bool,
    users: int,
    invitations: int,
    grants: list[str],
) -> dict[str, Any]:
    native = role.id in PROFILES
    actions = []
    if editable and role.profile != "ADMIN_PLATEFORME":
        actions = ["configure"]
        if native:
            actions.append("restore")
        elif not role.active:
            actions.append("reactivate")
        elif not users and not invitations:
            actions.append("deactivate")
        if role.active:
            actions.append("copy")
    return dict(
        id=role.id,
        name=role.name,
        key=role.directory_key,
        profile=role.profile,
        native=native,
        active=role.active,
        version=role.version,
        user_count=users,
        pending_invitation_count=invitations,
        permissions=grants,
        allowed_actions=actions,
    )


def roles_page(
    db: Session,
    auth: AuthService,
    actor: AuthorizedUser,
    limit: int,
    cursor: str | None,
) -> dict[str, Any]:
    codec = Cursor(auth, "roles", actor.id, limit)
    marker, direction = codec.decode(cursor)
    conditions: tuple[ColumnElement[bool], ...] = ()
    if marker:
        try:
            created, identifier = marker.split("|", 1)
            timestamp = datetime.fromisoformat(created)
            if timestamp.tzinfo is None or not identifier or len(identifier) > 32:
                raise ValueError
        except ValueError:
            raise AuthError(422, "cursor_invalid") from None
        boundary = tuple_(RoleDefinition.created_at, RoleDefinition.id)
        conditions = (
            boundary < (timestamp, identifier)
            if direction == "next"
            else boundary > (timestamp, identifier),
        )
    ordering = (
        (RoleDefinition.created_at.desc(), RoleDefinition.id.desc())
        if direction == "next"
        else (RoleDefinition.created_at.asc(), RoleDefinition.id.asc())
    )
    rows, total = page_rows(db, RoleDefinition, (), conditions, ordering, limit)
    more = len(rows) > limit
    rows = rows[:limit]
    if direction == "previous":
        rows.reverse()

    def link(row: RoleDefinition, way: str) -> str:
        return (
            auth.policy.origin
            + "/api/v1/access/roles/?"
            + urlencode(
                {
                    "limit": limit,
                    "cursor": codec.encode(
                        f"{row.created_at.isoformat()}|{row.id}", way
                    ),
                }
            )
        )

    ids = [role.id for role in rows]
    counts = dict(
        db.execute(
            select(User.role, func.count())
            .where(User.role.in_(ids))
            .group_by(User.role)
        ).all()
    )
    invitations = dict(
        db.execute(
            select(User.role, func.count())
            .join(Invitation, Invitation.user_id == User.id)
            .where(
                User.role.in_(ids),
                User.state == "pending",
                Invitation.state.in_(("prepared", "delivered")),
            )
            .group_by(User.role)
        ).all()
    )
    grants: dict[str, list[str]] = {identifier: [] for identifier in ids}
    for identifier, permission in db.execute(
        select(RolePermission.role_id, RolePermission.permission)
        .where(RolePermission.role_id.in_(ids))
        .order_by(RolePermission.permission)
    ):
        grants[identifier].append(permission)
    return dict(
        object="list",
        count=total,
        data=[
            role_projection(
                role,
                editable=actor.role == "ADMIN_PLATEFORME",
                users=counts.get(role.id, 0),
                invitations=invitations.get(role.id, 0),
                grants=grants[role.id],
            )
            for role in rows
        ],
        next=link(rows[-1], "next")
        if rows and ((direction == "next" and more) or direction == "previous")
        else None,
        previous=link(rows[0], "previous")
        if rows
        and ((direction == "previous" and more) or (direction == "next" and marker))
        else None,
    )
