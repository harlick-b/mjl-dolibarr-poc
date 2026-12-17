"""Separate standard and Keycloak identities without converting existing users."""

import sqlalchemy as sa
from alembic import op

revision = "0062_account_login_types"
down_revision = "0061_financial_storage"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "auth_user",
        sa.Column(
            "auth_type", sa.String(16), nullable=False, server_default="standard"
        ),
    )
    op.drop_constraint("auth_user_check", "auth_user", type_="check")
    op.create_check_constraint(
        "auth_user_login_type", "auth_user", "auth_type IN ('standard','keycloak')"
    )
    op.create_check_constraint(
        "auth_user_login_credentials",
        "auth_user",
        "(auth_type = 'standard' AND "
        "(state = 'pending' OR password_hash IS NOT NULL)) OR "
        "(auth_type = 'keycloak' AND password_hash IS NULL AND role <> 'PARTENAIRE')",
    )
    op.execute("""
        CREATE FUNCTION auth_preserve_login_type() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
          IF NEW.auth_type IS DISTINCT FROM OLD.auth_type THEN
            RAISE EXCEPTION 'Account login type is immutable'
              USING ERRCODE = '23514';
          END IF;
          RETURN NEW;
        END;
        $$;
        CREATE TRIGGER auth_user_login_type_immutable
        BEFORE UPDATE OF auth_type ON auth_user
        FOR EACH ROW EXECUTE FUNCTION auth_preserve_login_type();
    """)


def downgrade() -> None:
    if op.get_bind().scalar(
        sa.text("SELECT EXISTS (SELECT 1 FROM auth_user WHERE auth_type = 'keycloak')")
    ):
        raise RuntimeError("Refusing to discard Keycloak account types")
    op.execute("DROP TRIGGER auth_user_login_type_immutable ON auth_user")
    op.execute("DROP FUNCTION auth_preserve_login_type()")
    op.drop_constraint("auth_user_login_credentials", "auth_user", type_="check")
    op.drop_constraint("auth_user_login_type", "auth_user", type_="check")
    op.drop_column("auth_user", "auth_type")
    op.create_check_constraint(
        "auth_user_check", "auth_user", "state = 'pending' OR password_hash IS NOT NULL"
    )
