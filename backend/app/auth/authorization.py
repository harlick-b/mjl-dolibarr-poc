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
