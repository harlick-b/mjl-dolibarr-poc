from typing import Literal, cast

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.auth.models import Audit, Invitation, User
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


def invitation_item(db: Session, user: User, invitation: Invitation) -> InvitationItem:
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
        list[tuple[User, Invitation | None, str | None]],
        db.execute(
            query.add_columns(Invitation, delivery)
            .outerjoin(Invitation, Invitation.user_id == User.id)
            .order_by(created_at.desc().nullslast(), User.id.desc())
            .offset((filters.page - 1) * filters.size)
            .limit(filters.size)
        ).all(),
    )
    return Users(
        items=[
            UserItem(
                id=user.id,
                email=user.email,
                full_name=user.full_name,
                role=cast(Role, user.role),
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
                )
                if invitation
                and user.state == "pending"
                and invitation.state != "consumed"
                else None,
            )
            for user, invitation, outcome in rows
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
        query.order_by(created_at.desc().nullslast(), Invitation.id.desc())
        .offset((filters.page - 1) * filters.size)
        .limit(filters.size)
    )
    return Invitations(
        items=[invitation_item(db, user, invitation) for user, invitation in rows],
        total=total,
        page=filters.page,
        size=filters.size,
    )
