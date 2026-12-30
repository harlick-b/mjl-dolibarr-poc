"""Separate application entry from the business role; retain existing access."""

import sqlalchemy as sa
from alembic import op

revision = "0061_application_access"
down_revision = "0060_attachment_limit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "auth_user",
        sa.Column(
            "application_access",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.add_column(
        "auth_user",
        sa.Column(
            "identity_source", sa.String(16), nullable=False, server_default="standard"
        ),
    )
    op.create_check_constraint(
        "auth_user_identity_source",
        "auth_user",
        "identity_source IN ('standard','keycloak')",
    )
    op.alter_column("auth_user", "role", nullable=True)
    op.drop_constraint("auth_user_partner_binding", "auth_user", type_="check")
    op.create_check_constraint(
        "auth_user_partner_binding",
        "auth_user",
        "(role IS NOT DISTINCT FROM 'PARTENAIRE' AND partner_id IS NOT NULL) OR "
        "(role IS DISTINCT FROM 'PARTENAIRE' AND partner_id IS NULL)",
    )


def downgrade() -> None:
    connection = op.get_bind()
    if connection.scalar(
        sa.text(
            "SELECT count(*) FROM auth_user "
            "WHERE role IS NULL OR NOT application_access "
            "OR identity_source <> 'standard'"
        )
    ):
        raise RuntimeError("Refusing to discard application access decisions")
    op.alter_column("auth_user", "role", nullable=False)
    op.drop_constraint("auth_user_partner_binding", "auth_user", type_="check")
    op.create_check_constraint(
        "auth_user_partner_binding",
        "auth_user",
        "(role='PARTENAIRE' AND partner_id IS NOT NULL) OR "
        "(role<>'PARTENAIRE' AND partner_id IS NULL)",
    )
    op.drop_constraint("auth_user_identity_source", "auth_user", type_="check")
    op.drop_column("auth_user", "identity_source")
    op.drop_column("auth_user", "application_access")
