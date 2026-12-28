"""Resolve current general permissions inside the caller's transaction.

No cache or session grants: a committed permission change affects the next read.
Resource isolation and workflow eligibility stay with the business use case.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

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


def permission_condition(action: str):
    """SQL predicate for the same current rights, before count/pagination.

    Correlates to User, so candidate lists and notification recipients share the
    evaluator's admission, ceiling, exception and dependency rules.
    """
    from sqlalchemy import and_, false, or_

    from app.auth.permissions import CATALOGUE

    permission = CATALOGUE.get(action)
    if permission is None:
        return false()
    role = (
        select(RoleDefinition.id)
        .where(
            RoleDefinition.id == User.role,
            RoleDefinition.active.is_(True),
            RoleDefinition.profile.in_(permission.profiles),
        )
        .correlate(User)
        .exists()
    )
    admin = (
        select(RoleDefinition.id)
        .where(
            RoleDefinition.id == User.role, RoleDefinition.profile == "ADMIN_PLATEFORME"
        )
        .correlate(User)
        .exists()
    )
    grant = (
        select(RolePermission.role_id)
        .where(RolePermission.role_id == User.role, RolePermission.permission == action)
        .correlate(User)
        .exists()
    )

    def exception(effect):
        return (
            select(PermissionException.user_id)
            .where(
                PermissionException.user_id == User.id,
                PermissionException.permission == action,
                PermissionException.effect == effect,
            )
            .correlate(User)
            .exists()
        )

    inherited = and_(
        ~admin,
        ~exception("deny"),
        or_(grant, exception("allow")),
        *(permission_condition(dep) for dep in permission.dependencies),
    )
    return and_(
        User.state == "active",
        User.application_access.is_(True),
        role,
        or_(and_(admin, "ADMIN_PLATEFORME" in permission.defaults), inherited),
    )
