from typing import Literal, cast

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.auth.models import Audit, Invitation, RoleDefinition, User
from app.serializers.account_administration import (
    InvitationFilters,
    InvitationItem,
    Invitations,
    InvitationSummary,
    UserFilters,
    UserItem,
    Users,
)
from app.serializers.authentication import Role


def invitation_actions(
    user: User, invitation: Invitation, bootstrap_admin: bool
) -> list[Literal["resend", "revoke"]]:
    if (
        user.state == "pending"
        and user.identity_source == "standard"
        and invitation.state in {"prepared", "delivered"}
        and not bootstrap_admin
    ):
        return ["resend", "revoke"]
    return []


def invitation_item(
    db: Session,
    user: User,
    invitation: Invitation,
    bootstrap_admin: bool | None = None,
) -> InvitationItem:
    if bootstrap_admin is None:
        bootstrap_admin = (
            db.scalar(
                select(Audit.id)
                .where(Audit.action == "bootstrap", Audit.target == user.id)
                .limit(1)
            )
            is not None
        )
    outcome = db.scalar(
        select(Audit.outcome)
        .where(
            Audit.action == "invitation_delivery",
            Audit.target == user.id,
            Audit.details["generation"].astext == invitation.generation,
        )
        .order_by(Audit.id.desc())
        .limit(1)
    )
    return InvitationItem(
        id=invitation.id,
        email=user.email,
        full_name=user.full_name,
        role=cast(Role, user.role),
        state=cast(
            Literal["prepared", "delivered", "consumed", "revoked"],
            invitation.state,
        ),
        expires_at=invitation.expires_at,
        version=invitation.version,
        delivery_status="delivered"
        if outcome == "sent"
        else "failed"
        if outcome == "failed"
        else "unconfirmed",
        allowed_actions=invitation_actions(user, invitation, bootstrap_admin),
    )


def users(db: Session, filters: UserFilters) -> Users:
    query = select(User).where(
        User.email.contains(filters.email.strip().lower(), autoescape=True)
    )
    term = filters.q.strip().lower()
    if term:
        query = query.where(
            or_(
                User.email.contains(term, autoescape=True),
                func.lower(User.full_name).contains(term, autoescape=True),
            )
        )
    if filters.identity_source:
        query = query.where(User.identity_source == filters.identity_source)
    if filters.application_access is not None:
        query = query.where(User.application_access == filters.application_access)
    if filters.role:
        query = query.where(User.role == filters.role)
    if filters.state:
        query = query.where(User.state == filters.state)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    delivery = (
        select(Audit.outcome)
        .where(
            Audit.action == "invitation_delivery",
            Audit.target == User.id,
            Audit.details["generation"].astext == Invitation.generation,
        )
        .order_by(Audit.id.desc())
        .limit(1)
        .correlate(User, Invitation)
        .scalar_subquery()
    )
    bootstrap_admin = (
        select(Audit.id)
        .where(Audit.action == "bootstrap", Audit.target == User.id)
        .correlate(User)
        .exists()
    )
    created_at = (
        select(Audit.occurred_at)
        .where(
            Audit.action.in_(("bootstrap", "invitation_create")),
            Audit.target == User.id,
        )
        .order_by(Audit.occurred_at.asc(), Audit.id.asc())
        .limit(1)
        .correlate(User)
        .scalar_subquery()
    )
    rows = cast(
        list[tuple[User, Invitation | None, str | None, bool]],
        db.execute(
            query.add_columns(Invitation, delivery, bootstrap_admin)
            .outerjoin(Invitation, Invitation.user_id == User.id)
            .order_by(created_at.desc().nullslast(), User.id.desc())
            .offset((filters.page - 1) * filters.size)
            .limit(filters.size)
        ).all(),
    )
    # Retain role objects so page relationships reuse the identity map.
    _roles = list(
        db.scalars(
            select(RoleDefinition).where(
                RoleDefinition.id.in_([row[0].role for row in rows])
            )
        )
    )
    from app.planning.core.models import Partner

    partner_names = dict(
        db.execute(
            select(Partner.id, Partner.name).where(
                Partner.id.in_([row[0].partner_id for row in rows])
            )
        ).all()
    )
    return Users(
        items=[
            UserItem(
                id=user.id,
                email=user.email,
                full_name=user.full_name,
                role=user.role,
                role_name=user.role_definition.name if user.role_definition else None,
                role_profile=user.role_profile,
                partner_name=partner_names.get(user.partner_id)
                if user.partner_id
                else None,
                allowed_actions=account_actions(user),
                application_access=user.application_access,
                identity_source=cast(
                    Literal["standard", "keycloak"], user.identity_source
                ),
                partner_id=user.partner_id,
                state=cast(Literal["pending", "active", "inactive"], user.state),
                version=user.version,
                invitation=InvitationSummary(
                    id=invitation.id,
                    state=cast(
                        Literal["prepared", "delivered", "revoked"],
                        invitation.state,
                    ),
                    expires_at=invitation.expires_at,
                    version=invitation.version,
                    delivery_status="delivered"
                    if outcome == "sent"
                    else "failed"
                    if outcome == "failed"
                    else "unconfirmed",
                    allowed_actions=invitation_actions(
                        user, invitation, was_bootstrap_admin
                    ),
                )
                if invitation
                and user.state == "pending"
                and user.identity_source == "standard"
                and invitation.state != "consumed"
                else None,
            )
            for user, invitation, outcome, was_bootstrap_admin in rows
        ],
        total=total,
        page=filters.page,
        size=filters.size,
    )


def invitations(db: Session, filters: InvitationFilters) -> Invitations:
    query = (
        select(User, Invitation)
        .join(Invitation, Invitation.user_id == User.id)
        .where(User.email.contains(filters.email.strip().lower(), autoescape=True))
    )
    if filters.state:
        query = query.where(Invitation.state == filters.state)
    bootstrap_admin = (
        select(Audit.id)
        .where(Audit.action == "bootstrap", Audit.target == User.id)
        .correlate(User)
        .exists()
    )
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    created_at = (
        select(Audit.occurred_at)
        .where(
            Audit.action == "invitation_create",
            Audit.target == User.id,
        )
        .order_by(Audit.occurred_at.asc(), Audit.id.asc())
        .limit(1)
        .correlate(User)
        .scalar_subquery()
    )
    rows = db.execute(
        query.add_columns(bootstrap_admin)
        .order_by(created_at.desc().nullslast(), Invitation.id.desc())
        .offset((filters.page - 1) * filters.size)
        .limit(filters.size)
    )
    return Invitations(
        items=[
            invitation_item(
                db,
                cast(User, user),
                cast(Invitation, invitation),
                cast(bool | None, was_bootstrap_admin),
            )
            for user, invitation, was_bootstrap_admin in rows
        ],
        total=total,
        page=filters.page,
        size=filters.size,
    )


def account_actions(user: User) -> list[str]:
    actions = ["permissions"]
    if user.role_profile == "ADMIN_PLATEFORME":
        return actions
    if user.state == "active":
        if user.identity_source == "standard":
            actions += ["access", "deactivate"]
            if not user.partner_id:
                actions.append("role")
        if user.role_profile == "PARTENAIRE" and not user.partner_id:
            actions.append("link_partner")
    return actions
