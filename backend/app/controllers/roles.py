from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.auth.models import Audit, RoleDefinition, RolePermission, User
from app.auth.permissions import CATALOGUE, PROFILES
from app.controllers.account_administration import require_admin
from app.controllers.authentication import AuthError, AuthService, request_id
from app.query.roles import get_role, role_counts, role_grants, role_item
from app.serializers.roles import RoleCreate, RoleStatus, RoleUpdate, RoleVersion


def validate_grants(profile: str, keys: list[str]) -> set[str]:
    grants = set(keys)
    fields: list[dict[str, object]] = []
    for key in sorted(grants):
        permission = CATALOGUE.get(key)
        if not permission or profile not in permission.profiles:
            fields.append(
                dict(
                    path=["permissions", key],
                    code="profile_ceiling",
                    message="Cette permission ne peut pas être accordée à ce rôle.",
                )
            )
        elif missing := set(permission.dependencies) - grants:
            fields.append(
                dict(
                    path=["permissions", key],
                    code="dependency_required",
                    message="Sélectionnez aussi : "
                    + ", ".join(CATALOGUE[dep].label for dep in sorted(missing))
                    + ".",
                )
            )
    if fields:
        raise AuthError(
            422,
            "role_permissions_invalid",
            "Vérifiez les permissions sélectionnées.",
            fields=fields,
        )
    return grants


def replace_grants(db: Session, role: RoleDefinition, grants: set[str]) -> None:
    db.execute(delete(RolePermission).where(RolePermission.role_id == role.id))
    db.add_all(
        RolePermission(role_id=role.id, permission=key) for key in sorted(grants)
    )
    db.flush()


def check_version(role: RoleDefinition, expected: int | None) -> None:
    if role.version != expected:
        raise AuthError(
            409, "role_stale", "Ce rôle a été modifié. Rechargez-le avant de réessayer."
        )


def writable_role(db: Session, identifier: str, expected: int) -> RoleDefinition:
    # Match the account-administration lock order; existing requests finish before
    # a permission change can commit for one of their users.
    list(
        db.scalars(
            select(User)
            .where(User.role == identifier)
            .order_by(User.id)
            .with_for_update()
        )
    )
    role = get_role(db, identifier, lock=True)
    if role.profile == "ADMIN_PLATEFORME":
        raise AuthError(
            403, "role_protected", "Le rôle Administrateur ne peut pas être modifié."
        )
    check_version(role, expected)
    return role


def create_role(
    body: RoleCreate, auth: AuthService, secret: str | None, csrf: str | None
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SELECT pg_advisory_xact_lock(1843201)"))
        actor = require_admin(db, auth, secret, csrf, mutation=True)
        profile = "AGENT_SAISIE"
        if body.source_id:
            source = get_role(db, body.source_id, lock=True)
            if source.profile == "ADMIN_PLATEFORME":
                raise AuthError(
                    403,
                    "role_protected",
                    "Le rôle Administrateur ne peut pas être copié.",
                )
            check_version(source, body.source_version)
            if not source.active:
                raise AuthError(409, "role_inactive", "Choisissez un rôle actif.")
            profile = source.profile
        grants = validate_grants(profile, body.permissions)
        identifier = uuid4().hex
        role = RoleDefinition(
            id=identifier,
            name=body.name,
            directory_key="sigre_custom_" + identifier,
            profile=profile,
            active=True,
        )
        db.add(role)
        db.flush()
        replace_grants(db, role, grants)
        record_role_audit(
            db,
            "role_create",
            actor.id,
            role.id,
            details={
                "role_name": role.name,
                "permissions": sorted(grants),
                "source_id": body.source_id,
                "after": {
                    "permissions": ", ".join(
                        CATALOGUE[key].label for key in sorted(grants)
                    )
                },
            },
        )
        return role_item(db, role, editable=True)


def change_role(
    identifier: str,
    body: RoleUpdate | RoleStatus | RoleVersion,
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
    *,
    action: Literal["configure", "restore", "status"],
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SELECT pg_advisory_xact_lock(1843201)"))
        actor = require_admin(db, auth, secret, csrf, mutation=True)
        role = writable_role(db, identifier, body.expected_version)
        before = role_grants(db, role.id)
        previous_active = role.active
        if action == "status":
            assert isinstance(body, RoleStatus)
            if role.id in PROFILES:
                raise AuthError(
                    403, "role_protected", "Un rôle natif ne peut pas être désactivé."
                )
            users, invitations, _ = role_counts(db, role.id)
            if not body.active and (users or invitations):
                raise AuthError(
                    409,
                    "role_in_use",
                    "Ce rôle est encore attribué à des comptes ou invitations.",
                )
            role.active = body.active
            after = before
        else:
            if action == "restore":
                if role.id not in PROFILES:
                    raise AuthError(
                        403,
                        "role_protected",
                        "Seuls les rôles natifs peuvent être restaurés.",
                    )
                keys = [
                    key
                    for key, item in CATALOGUE.items()
                    if role.profile in item.defaults
                ]
            else:
                assert isinstance(body, RoleUpdate)
                keys = body.permissions
            after = validate_grants(role.profile, keys)
        if before != after or role.active != previous_active:
            replace_grants(db, role, after)
            role.version += 1
            record_role_audit(
                db,
                "role_" + action,
                actor.id,
                role.id,
                details={
                    "role_name": role.name,
                    "added_permissions": sorted(after - before),
                    "removed_permissions": sorted(before - after),
                    "before_active": previous_active,
                    "active": role.active,
                    "version": role.version,
                    "before": {
                        "permissions": ", ".join(
                            CATALOGUE[key].label for key in sorted(before)
                        ),
                        "active": previous_active,
                    },
                    "after": {
                        "permissions": ", ".join(
                            CATALOGUE[key].label for key in sorted(after)
                        ),
                        "active": role.active,
                    },
                },
            )
        return role_item(db, role, editable=True)


def record_role_audit(
    db: Session, action: str, actor: str, target: str, *, details: dict[str, Any]
) -> None:
    db.add(
        Audit(
            action=action,
            actor=actor,
            target=target,
            business=details,
            outcome="ok",
            occurred_at=datetime.now(UTC),
            request_id=request_id.get() or str(uuid4()),
        )
    )
    db.flush()
