from typing import Literal, cast

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.auth.models import (
    AuthorizedUser,
    Invitation,
    PermissionException,
    RoleDefinition,
    User,
)
from app.controllers.authentication import AuthError, AuthService
from app.query.account_administration import account_actions, invitation_item
from app.serializers.account_administration import (
    ApplicationAccess,
    Deactivation,
    InvitationItem,
    Invite,
    RoleChange,
    UserItem,
    Version,
)
from app.serializers.authentication import Role


def require_admin(
    db: Session,
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
    *,
    mutation: bool,
) -> AuthorizedUser:
    return auth.principal(
        db,
        secret,
        csrf=csrf,
        mutation=mutation,
        read_only=not mutation,
        roles={"ADMIN_PLATEFORME"},
        forbidden="admin_required",
    )


def current_invitation(
    auth: AuthService, identifier: str, secret: str | None, csrf: str | None
) -> InvitationItem:
    with Session(auth.engine) as db, db.begin():
        require_admin(db, auth, secret, csrf, mutation=True)
        invitation = db.get(Invitation, identifier)
        assert invitation
        user = db.get(User, invitation.user_id)
        assert user
        return invitation_item(
            db, user, invitation, auth.is_bootstrap_admin(db, user.id)
        )


def create_invitation(
    body: Invite, auth: AuthService, secret: str | None, csrf: str | None
) -> InvitationItem:
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SELECT pg_advisory_xact_lock(1843201)"))
        actor = require_admin(db, auth, secret, csrf, mutation=True)
        if db.scalar(select(User.id).where(User.email == body.email)):
            raise AuthError(409, "account_exists")
        if body.role is not None:
            assignable_role(db, body.role, allow_admin=True)
        user = User(
            email=body.email,
            full_name=body.full_name,
            first_name=body.first_name,
            last_name=body.last_name,
            role=body.role,
            partner_id=body.partner_id,
        )
        db.add(user)
        db.flush()
        invitation = Invitation(user_id=user.id)
        db.add(invitation)
        delivery = auth.prepare_invitation(
            db, user, invitation, actor.id, "invitation_create"
        )
    auth.deliver_invitation(*delivery)
    return current_invitation(auth, delivery[1], secret, csrf)


def change_invitation(
    identifier: str,
    body: Version,
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
    *,
    revoke: bool,
) -> InvitationItem:
    delivery = None
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SELECT pg_advisory_xact_lock(1843201)"))
        actor = require_admin(db, auth, secret, csrf, mutation=True)
        target = db.scalar(
            select(Invitation.user_id).where(Invitation.id == identifier)
        )
        user = db.get(User, target, with_for_update=True) if target else None
        invitation = db.get(Invitation, identifier, with_for_update=True)
        if not user or not invitation:
            raise AuthError(404, "invitation_not_found")
        if user.identity_source != "standard":
            raise AuthError(403, "admin_target_forbidden")
        if user.role == "ADMIN_PLATEFORME" and (
            user.state != "pending" or auth.is_bootstrap_admin(db, user.id)
        ):
            raise AuthError(403, "admin_target_forbidden")
        if revoke and invitation.state == "revoked":
            return invitation_item(db, user, invitation)
        if user.state != "pending" or invitation.state in {"consumed", "revoked"}:
            raise AuthError(409, "invitation_terminal")
        if invitation.version != body.expected_version:
            raise AuthError(409, "invitation_stale")
        if revoke:
            previous = invitation.state
            invitation.state = "revoked"
            invitation.version += 1
            auth.audit(
                db,
                "invitation_revoke",
                actor.id,
                user.id,
                details=auth.invitation_facts(user, invitation, previous),
            )
            result = invitation_item(
                db, user, invitation, auth.is_bootstrap_admin(db, user.id)
            )
        else:
            delivery = auth.prepare_invitation(
                db, user, invitation, actor.id, "invitation_reissue"
            )
    if delivery:
        auth.deliver_invitation(*delivery)
        return current_invitation(auth, identifier, secret, csrf)
    return result


def change_lifecycle(
    identifier: str,
    body: RoleChange | Deactivation,
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
) -> UserItem:
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SELECT pg_advisory_xact_lock(1843201)"))
        actor = require_admin(db, auth, secret, csrf, mutation=True)
        user = db.get(User, identifier, with_for_update=True)
        if not user:
            raise AuthError(404, "account_not_found")
        if user.id == actor.id or user.role == "ADMIN_PLATEFORME":
            raise AuthError(403, "admin_target_forbidden")
        if user.identity_source != "standard" or (
            isinstance(body, RoleChange) and user.partner_id is not None
        ):
            raise AuthError(409, "account_ineligible")
        auth.lifecycle_eligible(db, user.id)
        if user.state != "active":
            raise AuthError(409, "account_ineligible")
        if user.version != body.expected_version:
            raise AuthError(409, "account_stale")
        invitation = db.scalar(
            select(Invitation).where(Invitation.user_id == user.id).with_for_update()
        )
        changed = not isinstance(body, RoleChange) or body.role != user.role
        if changed:
            facts: dict[str, str | int | None] = {
                **({"before_role": user.role} if user.role else {}),
                "before_user_state": user.state,
                "before_user_version": user.version,
            }
            if isinstance(body, RoleChange):
                facts["before_role"] = user.role
                before_name = (
                    user.role_definition.name if user.role_definition else None
                )
                target_role = assignable_role(db, body.role)
                cleared = dict(
                    db.execute(
                        select(
                            PermissionException.permission, PermissionException.effect
                        ).where(PermissionException.user_id == user.id)
                    ).all()
                )
                db.execute(
                    delete(PermissionException).where(
                        PermissionException.user_id == user.id
                    )
                )
                user.permissions_version += 1
                user.role = body.role
                user.role_definition = target_role
                action = "account_role_change"
            else:
                user.state = "inactive"
                action = "account_deactivate"
                if invitation and invitation.state in {"prepared", "delivered"}:
                    facts.update(
                        {
                            "invitation_id": invitation.id,
                            "generation": invitation.generation,
                            "before_state": invitation.state,
                            "before_version": invitation.version,
                        }
                    )
                    invitation.state = "revoked"
                    invitation.version += 1
                    facts.update(
                        {"after_state": invitation.state, "version": invitation.version}
                    )
            user.version += 1
            facts.update(
                {
                    **({"role": user.role} if user.role else {}),
                    "user_state": user.state,
                    "user_version": user.version,
                }
            )
            if isinstance(body, RoleChange):
                from app.auth.permissions import CATALOGUE
                from app.controllers.roles import record_role_audit

                labels = {"allow": "Autoriser", "deny": "Refuser"}
                record_role_audit(
                    db,
                    action,
                    actor.id,
                    user.id,
                    details={
                        **{
                            key: value
                            for key, value in facts.items()
                            if key not in {"before_role", "role"}
                        },
                        "before_role_id": facts["before_role"],
                        "role_id": user.role,
                        "identity_source": user.identity_source,
                        "cleared_exceptions": cleared,
                        "before": {
                            "role": before_name,
                            "permissions": "\n".join(
                                f"{CATALOGUE[key].label} : {labels[effect]}"
                                for key, effect in sorted(cleared.items())
                            )
                            or "Selon le rôle",
                        },
                        "after": {
                            "role": target_role.name,
                            "permissions": "Selon le rôle",
                        },
                    },
                )
            else:
                auth.audit(db, action, actor.id, user.id, details=facts)
        return UserItem(
            partner_id=user.partner_id,
            application_access=user.application_access,
            identity_source=cast(Literal["standard", "keycloak"], user.identity_source),
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=cast(Role, user.role),
            role_name=user.role_definition.name if user.role_definition else None,
            role_profile=user.role_profile,
            allowed_actions=account_actions(user),
            state=cast(Literal["pending", "active", "inactive"], user.state),
            version=user.version,
        )


def change_application_access(
    identifier: str,
    body: ApplicationAccess,
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
) -> UserItem:
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SELECT pg_advisory_xact_lock(1843201)"))
        actor = require_admin(db, auth, secret, csrf, mutation=True)
        user = db.get(User, identifier, with_for_update=True)
        if not user:
            raise AuthError(404, "account_not_found")
        if (
            user.identity_source != "standard"
            or user.role == "ADMIN_PLATEFORME"
            or user.id == actor.id
        ):
            raise AuthError(403, "admin_target_forbidden")
        if user.state != "active":
            raise AuthError(409, "account_ineligible")
        if user.version != body.expected_version:
            raise AuthError(409, "account_stale")
        if user.application_access != body.application_access:
            previous = user.application_access
            user.application_access = body.application_access
            user.version += 1
            auth.audit(
                db,
                "account_access_change",
                actor.id,
                user.id,
                details={
                    "before_application_access": previous,
                    "application_access": user.application_access,
                    "user_version": user.version,
                },
            )
        return UserItem(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=cast(Role, user.role),
            state=cast(Literal["pending", "active", "inactive"], user.state),
            version=user.version,
            application_access=user.application_access,
            identity_source=cast(Literal["standard", "keycloak"], user.identity_source),
        )


def link_partner(
    identifier: str,
    partner_id: str,
    expected_version: int,
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
) -> None:
    """Prepare the first permanent PTF binding; public administration opens in S5."""
    from app.planning.core.models import Partner
    from app.planning.core.service import CONTEXT

    with Session(auth.engine) as db, db.begin():
        db.execute(text("SELECT pg_advisory_xact_lock(1843201)"))
        actor = require_admin(db, auth, secret, csrf, mutation=True)
        user = db.get(User, identifier, with_for_update=True)
        if not user:
            raise AuthError(404, "account_not_found")
        if (
            user.role_profile != "PARTENAIRE"
            or user.state != "active"
            or user.partner_id
        ):
            raise AuthError(409, "account_ineligible")
        if user.version != expected_version:
            raise AuthError(409, "account_stale")
        partner = db.get(Partner, partner_id, with_for_update=True)
        if not partner or partner.context_id != CONTEXT or not partner.active:
            raise AuthError(404, "partner_not_found")
        user.partner_id = partner.id
        user.version += 1
        auth.audit(
            db,
            "account_partner_link",
            actor.id,
            user.id,
            details={
                "partner_id": partner.id,
                "partner_name": partner.name,
                "before_partner_name": "",
                "user_version": user.version,
            },
        )


def assignable_role(
    db: Session, identifier: str, *, allow_admin: bool = False
) -> RoleDefinition:
    role = db.get(RoleDefinition, identifier, with_for_update=True)
    if not role or not role.active:
        raise AuthError(409, "role_unavailable", "Ce rôle n’est plus disponible.")
    if role.profile == "ADMIN_PLATEFORME" and not allow_admin:
        raise AuthError(403, "admin_target_forbidden")
    return role
