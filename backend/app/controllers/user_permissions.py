from collections.abc import Mapping
from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.auth.models import PermissionException, RoleDefinition, User
from app.auth.permissions import CATALOGUE, evaluate_permissions
from app.controllers.account_administration import require_admin
from app.controllers.authentication import AuthError, AuthService
from app.controllers.roles import record_role_audit
from app.query.roles import role_grants
from app.serializers.user_permissions import PermissionChanges


def permission_view(
    db: Session,
    user: User,
    *,
    editable: bool,
    exceptions: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    role = db.get(RoleDefinition, user.role) if user.role else None
    if exceptions is None:
        exceptions = dict(
            db.execute(
                select(
                    PermissionException.permission, PermissionException.effect
                ).where(PermissionException.user_id == user.id)
            ).all()
        )
    grants = role_grants(db, role.id) if role else set()
    profile = role.profile if role else ""
    inherited = evaluate_permissions(profile=profile, grants=grants, exceptions={})
    effective = evaluate_permissions(
        profile=profile,
        grants=grants,
        exceptions=exceptions,
        admitted=user.application_access and user.state == "active",
        active=bool(role and role.active),
    )
    return dict(
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        identity_source=user.identity_source,
        role_name=role.name if role else None,
        version=user.permissions_version,
        role_version=role.version if role else 0,
        editable=editable
        and bool(role and role.active and profile != "ADMIN_PLATEFORME"),
        exceptions=exceptions,
        permissions=[
            dict(
                key=key,
                label=item.label,
                group=item.group,
                role_allowed=inherited.allows(key),
                allowed=effective.allows(key),
                reason=effective.reason(key),
                dependencies=list(item.dependencies),
            )
            for key, item in CATALOGUE.items()
            if profile in item.profiles
            and (profile != "ADMIN_PLATEFORME" or profile in item.defaults)
        ],
    )


def change_permissions(
    identifier: str,
    body: PermissionChanges,
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
    *,
    preview: bool = False,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SELECT pg_advisory_xact_lock(1843201)"))
        actor = require_admin(db, auth, secret, csrf, mutation=True)
        user = db.get(User, identifier, with_for_update=True)
        if not user:
            raise AuthError(404, "account_not_found")
        role = db.get(RoleDefinition, user.role) if user.role else None
        if not role or not role.active or role.profile == "ADMIN_PLATEFORME":
            raise AuthError(
                403,
                "permissions_protected",
                "Les permissions de ce compte ne peuvent pas être modifiées.",
            )
        if (
            user.permissions_version != body.expected_version
            or role.version != body.role_version
        ):
            raise AuthError(
                409,
                "permissions_stale",
                "Les permissions ont changé. Rechargez-les avant de réessayer.",
            )
        if any(
            key not in CATALOGUE or role.profile not in CATALOGUE[key].profiles
            for key in body.exceptions
        ):
            raise AuthError(
                422,
                "permission_ceiling",
                "Une permission ne respecte pas les limites de ce rôle.",
            )
        before = permission_view(db, user, editable=True)["exceptions"]
        if preview:
            return permission_view(db, user, editable=True, exceptions=body.exceptions)
        if before != body.exceptions:
            db.execute(
                delete(PermissionException).where(
                    PermissionException.user_id == user.id
                )
            )
            db.add_all(
                [
                    PermissionException(user_id=user.id, permission=key, effect=effect)
                    for key, effect in body.exceptions.items()
                ]
            )
            user.permissions_version += 1
            labels = {"allow": "Autoriser", "deny": "Refuser"}

            def description(values: Mapping[str, str]) -> str:
                return (
                    "\n".join(
                        f"{CATALOGUE[key].label} : {labels[value]}"
                        for key, value in sorted(values.items())
                    )
                    or "Selon le rôle"
                )

            record_role_audit(
                db,
                "account_permissions_change",
                actor.id,
                user.id,
                details={
                    "before": {"permissions": description(before)},
                    "after": {"permissions": description(body.exceptions)},
                    "before_exceptions": before,
                    "exceptions": body.exceptions,
                    "version": user.permissions_version,
                },
            )
            db.flush()
        return permission_view(db, user, editable=True)
