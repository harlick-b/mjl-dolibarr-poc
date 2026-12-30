from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal
from uuid import uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class RoleDefinition(Base):
    __tablename__ = "auth_role"
    __table_args__ = (
        CheckConstraint(
            "profile IN ('ADMIN_PLATEFORME','AGENT_SAISIE','AGENT_VERIFICATEUR',"
            "'VALIDATEUR_DEFINITIF','GARDE_DES_SCEAUX','OBSERVATEUR','PARTENAIRE')",
            name="auth_role_profile",
        ),
    )
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    profile: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    name: Mapped[str] = mapped_column(String(200))
    directory_key: Mapped[str] = mapped_column(String(80), unique=True)
    version: Mapped[int] = mapped_column(Integer, server_default="1")
    active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))


class RolePermission(Base):
    __tablename__ = "auth_role_permission"
    role_id: Mapped[str] = mapped_column(ForeignKey("auth_role.id"), primary_key=True)
    permission: Mapped[str] = mapped_column(String(80), primary_key=True)


class PermissionException(Base):
    __tablename__ = "auth_permission_exception"
    __table_args__ = (
        CheckConstraint("effect IN ('allow','deny')", name="auth_permission_effect"),
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("auth_user.id"), primary_key=True)
    permission: Mapped[str] = mapped_column(String(80), primary_key=True)
    effect: Mapped[str] = mapped_column(String(5))


class User(Base):
    __tablename__ = "auth_user"
    __table_args__ = (
        CheckConstraint(
            "(first_name IS NULL AND last_name IS NULL) OR "
            "(first_name IS NOT NULL AND last_name IS NOT NULL "
            "AND length(trim(first_name)) > 0 AND length(trim(last_name)) > 0 "
            "AND full_name IS NOT NULL AND full_name = first_name || ' ' || last_name)",
            name="auth_user_profile_names",
        ),
        CheckConstraint(
            "role IN ('ADMIN_PLATEFORME','AGENT_SAISIE',"
            "'AGENT_VERIFICATEUR','VALIDATEUR_DEFINITIF','GARDE_DES_SCEAUX','OBSERVATEUR','PARTENAIRE')",
            name="auth_user_role_check",
        ),
        CheckConstraint(
            "partner_id IS NULL OR role IS NOT DISTINCT FROM 'PARTENAIRE'",
            name="auth_user_partner_binding",
        ),
        CheckConstraint(
            "identity_source IN ('standard','keycloak')",
            name="auth_user_identity_source",
        ),
        CheckConstraint("state IN ('pending','active','inactive')"),
        CheckConstraint("state = 'pending' OR password_hash IS NOT NULL"),
        CheckConstraint("email = lower(email)"),
        CheckConstraint(
            "email ~ '^[^[:space:]@]+@[^[:space:]@]+[.][^[:space:]@]+$'",
            name="auth_user_email_format",
        ),
    )
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    email: Mapped[str] = mapped_column(String(254), unique=True)
    full_name: Mapped[str | None] = mapped_column(String(200))
    first_name: Mapped[str | None] = mapped_column(String(100))
    last_name: Mapped[str | None] = mapped_column(String(100))
    role: Mapped[str | None] = mapped_column(
        String(32),
        ForeignKey("auth_role.id", name="auth_user_role_definition"),
        nullable=True,
    )
    application_access: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )
    identity_source: Mapped[Literal["standard", "keycloak"]] = mapped_column(
        String(16), default="standard", server_default="standard"
    )
    state: Mapped[str] = mapped_column(String(16), default="pending")
    password_hash: Mapped[str | None] = mapped_column(String(255))
    version: Mapped[int] = mapped_column(default=1)
    partner_id: Mapped[str | None] = mapped_column(ForeignKey("pta_partner.id"))


# AuthService.principal checks role assignment before returning the same ORM user.
# The narrowed type is static only; it must not create another SQLAlchemy mapping.
if TYPE_CHECKING:

    class AuthorizedUser(User):
        role: Mapped[str]
else:
    AuthorizedUser = User


class Invitation(Base):
    __tablename__ = "auth_invitation"
    __table_args__ = (
        CheckConstraint("state IN ('prepared','delivered','consumed','revoked')"),
        CheckConstraint("version > 0", name="invitation_version_positive"),
    )
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("auth_user.id"), unique=True)
    verifier: Mapped[str] = mapped_column(String(64))
    generation: Mapped[str] = mapped_column(String(36))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    state: Mapped[str] = mapped_column(String(16), default="prepared")

    version: Mapped[int] = mapped_column(default=1)


class Recovery(Base):
    __tablename__ = "auth_recovery"
    __table_args__ = (CheckConstraint("state IN ('prepared','delivered','consumed')"),)
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("auth_user.id"), unique=True)
    verifier: Mapped[str] = mapped_column(String(64))
    generation: Mapped[str] = mapped_column(String(36))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    state: Mapped[str] = mapped_column(String(16), default="prepared")
    user_proof: Mapped[str] = mapped_column(String(64))


class Audit(Base):
    __tablename__ = "auth_audit"
    __table_args__ = (
        Index(
            "auth_bootstrap_once",
            "action",
            unique=True,
            postgresql_where=text("action = 'bootstrap'"),
        ),
        CheckConstraint(
            "details IS NULL OR (jsonb_typeof(details) = 'object' "
            "AND octet_length(details::text) <= 2048)",
            name="audit_details_bounded",
        ),
    )
    details: Mapped[dict[str, str | int | None] | None] = mapped_column(
        JSONB(none_as_null=True)
    )
    business: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    action: Mapped[str] = mapped_column(String(48))
    actor: Mapped[str] = mapped_column(String(80))
    target: Mapped[str | None] = mapped_column(String(64))
    outcome: Mapped[str] = mapped_column(String(32))
    request_id: Mapped[str] = mapped_column(String(36))


class Context(Base):
    __tablename__ = "auth_context"
    __table_args__ = (
        CheckConstraint("state IN ('anonymous','pending','verified','revoked')"),
    )
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    csrf: Mapped[str] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(16))
    user_id: Mapped[str | None] = mapped_column(ForeignKey("auth_user.id"))
    proof: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_activity: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class OTP(Base):
    __tablename__ = "auth_otp"
    user_id: Mapped[str] = mapped_column(ForeignKey("auth_user.id"), primary_key=True)
    context_id: Mapped[str] = mapped_column(ForeignKey("auth_context.id"))
    generation: Mapped[str] = mapped_column(String(36))
    verifier: Mapped[str] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(16))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(default=0)
    resends: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint("state IN ('prepared','delivered','consumed')"),
        CheckConstraint("attempts >= 0 AND resends >= 0"),
    )


class Abuse(Base):
    __tablename__ = "auth_abuse"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    count: Mapped[int] = mapped_column()
    __table_args__ = (CheckConstraint("count >= 0"),)
