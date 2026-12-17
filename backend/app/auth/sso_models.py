"""Persistent SSO identity, one-use login request and provider session."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.auth.models import Base


class SSOIdentityBinding(Base):
    __tablename__ = "auth_sso_identity"
    __table_args__ = (UniqueConstraint("issuer", "subject"),)
    user_id: Mapped[str] = mapped_column(ForeignKey("auth_user.id"), primary_key=True)
    issuer: Mapped[str] = mapped_column(String(512))
    subject: Mapped[str] = mapped_column(String(255))


class SSORequest(Base):
    __tablename__ = "auth_sso_request"
    context_id: Mapped[str] = mapped_column(
        ForeignKey("auth_context.id"), primary_key=True
    )
    state_hash: Mapped[str] = mapped_column(String(64), unique=True)
    credentials: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SSOSession(Base):
    __tablename__ = "auth_sso_session"
    context_id: Mapped[str] = mapped_column(
        ForeignKey("auth_context.id"), primary_key=True
    )
    credentials: Mapped[str] = mapped_column(Text)
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    renewal_id: Mapped[str | None] = mapped_column(String(36))
    renewal_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
