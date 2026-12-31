"""Resolve current general permissions inside the caller's transaction.

No cache or session grants: a committed permission change affects the next read.
Resource isolation and workflow eligibility stay with the business use case.
"""

from collections.abc import Iterable

from sqlalchemy import literal, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.auth.models import PermissionException, RoleDefinition, RolePermission, User
from app.auth.permissions import EffectivePermissions, evaluate_permissions


def permissions_for(db: Session, user: User) -> EffectivePermissions:
    role = db.get(RoleDefinition, user.role) if user.role else None
    grants = (
        set(
            db.scalars(
                select(RolePermission.permission).where(
                    RolePermission.role_id == user.role
                )
            )
        )
        if role
        else set()
    )
    exceptions = (
        dict(
            db.execute(
                select(
                    PermissionException.permission, PermissionException.effect
                ).where(PermissionException.user_id == user.id)
            ).all()
        )
        if role
        else {}
    )
    return evaluate_permissions(
        profile=role.profile if role else "",
        grants=grants,
        exceptions=exceptions,
        admitted=user.application_access and user.state == "active",
        active=bool(role and role.active),
    )


def permission_condition(action: str) -> ColumnElement[bool]:
    return any_permission_condition((action,))


def any_permission_condition(actions: Iterable[str]) -> ColumnElement[bool]:
    """Filter candidates before pagination using current rights.

    Actions sharing ceilings and prerequisites use one grant/exception query.
    Repeating a complete correlated predicate for every action makes PostgreSQL's
    candidate-count plan exceed the request timeout as the catalogue grows.
    """
    from sqlalchemy import and_, false, or_
    from sqlalchemy.orm import aliased

    from app.auth.permissions import CATALOGUE

    groups: dict[tuple[frozenset[str], tuple[str, ...], bool], list[str]] = {}
    for action in actions:
        permission = CATALOGUE.get(action)
        if permission:
            group = (
                permission.profiles,
                permission.dependencies,
                "ADMIN_PLATEFORME" in permission.defaults,
            )
            groups.setdefault(group, []).append(action)
    choices = []
    for (profiles, dependencies, admin_default), keys in groups.items():
        denied = aliased(PermissionException)
        grant = (
            select(RolePermission.permission)
            .where(
                RolePermission.role_id == User.role,
                RolePermission.permission.in_(keys),
                ~select(denied.user_id)
                .where(
                    denied.user_id == User.id,
                    denied.permission == RolePermission.permission,
                    denied.effect == "deny",
                )
                .correlate(User, RolePermission)
                .exists(),
            )
            .correlate(User)
            .exists()
        )
        override = (
            select(PermissionException.user_id)
            .where(
                PermissionException.user_id == User.id,
                PermissionException.permission.in_(keys),
                PermissionException.effect == "allow",
            )
            .correlate(User)
            .exists()
        )
        eligible_role = (
            select(RoleDefinition.id)
            .where(
                RoleDefinition.id == User.role,
                RoleDefinition.active.is_(True),
                RoleDefinition.profile.in_(profiles),
                or_(
                    and_(
                        RoleDefinition.profile == "ADMIN_PLATEFORME",
                        literal(admin_default),
                    ),
                    and_(
                        RoleDefinition.profile != "ADMIN_PLATEFORME",
                        or_(grant, override),
                        *(permission_condition(dep) for dep in dependencies),
                    ),
                ),
            )
            .correlate(User)
            .exists()
        )
        choices.append(eligible_role)
    return and_(
        User.state == "active",
        User.application_access.is_(True),
        or_(*choices) if choices else false(),
    )
