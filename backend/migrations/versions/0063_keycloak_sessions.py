"""Bind SSO identities and keep login requests/provider credentials server-side."""

import sqlalchemy as sa
from alembic import op

revision = "0063_keycloak_sessions"
down_revision = "0062_account_login_types"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_sso_identity",
        sa.Column(
            "user_id", sa.String(36), sa.ForeignKey("auth_user.id"), primary_key=True
        ),
        sa.Column("issuer", sa.String(512), nullable=False),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.UniqueConstraint("issuer", "subject"),
    )
    op.create_table(
        "auth_sso_request",
        sa.Column(
            "context_id",
            sa.String(64),
            sa.ForeignKey("auth_context.id"),
            primary_key=True,
        ),
        sa.Column("state_hash", sa.String(64), unique=True, nullable=False),
        sa.Column("credentials", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "auth_sso_session",
        sa.Column(
            "context_id",
            sa.String(64),
            sa.ForeignKey("auth_context.id"),
            primary_key=True,
        ),
        sa.Column("credentials", sa.Text(), nullable=False),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("renewal_id", sa.String(36)),
        sa.Column("renewal_until", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    if op.get_bind().scalar(sa.text("SELECT EXISTS (SELECT 1 FROM auth_sso_identity)")):
        raise RuntimeError("Refusing to discard SSO identity bindings")
    op.drop_table("auth_sso_session")
    op.drop_table("auth_sso_request")
    op.drop_table("auth_sso_identity")
