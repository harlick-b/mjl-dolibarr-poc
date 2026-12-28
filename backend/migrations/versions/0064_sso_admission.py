"""Allow admitted accounts to wait without granting a default role."""

import sqlalchemy as sa
from alembic import op

revision = "0064_sso_admission"
down_revision = "0063_keycloak_sessions"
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
    op.alter_column("auth_user", "role", nullable=True)
    op.drop_constraint("auth_user_partner_binding", "auth_user", type_="check")
    op.create_check_constraint(
        "auth_user_partner_binding",
        "auth_user",
        "(role IS NOT DISTINCT FROM 'PARTENAIRE' AND partner_id IS NOT NULL) OR "
        "(role IS DISTINCT FROM 'PARTENAIRE' AND partner_id IS NULL)",
    )
    op.drop_constraint("auth_user_login_credentials", "auth_user", type_="check")
    op.create_check_constraint(
        "auth_user_login_credentials",
        "auth_user",
        "(auth_type = 'standard' AND "
        "(state = 'pending' OR password_hash IS NOT NULL)) OR "
        "(auth_type = 'keycloak' AND password_hash IS NULL "
        "AND role IS DISTINCT FROM 'PARTENAIRE')",
    )


def downgrade() -> None:
    if op.get_bind().scalar(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM auth_user "
            "WHERE role IS NULL OR NOT application_access)"
        )
    ):
        raise RuntimeError("Refusing to discard application access decisions")
    op.drop_constraint("auth_user_login_credentials", "auth_user", type_="check")
    op.create_check_constraint(
        "auth_user_login_credentials",
        "auth_user",
        "(auth_type = 'standard' AND "
        "(state = 'pending' OR password_hash IS NOT NULL)) OR "
        "(auth_type = 'keycloak' AND password_hash IS NULL AND role <> 'PARTENAIRE')",
    )
    op.drop_constraint("auth_user_partner_binding", "auth_user", type_="check")
    op.create_check_constraint(
        "auth_user_partner_binding",
        "auth_user",
        "(role='PARTENAIRE' AND partner_id IS NOT NULL) OR "
        "(role<>'PARTENAIRE' AND partner_id IS NULL)",
    )
    op.alter_column("auth_user", "role", nullable=False)
    op.drop_column("auth_user", "application_access")
