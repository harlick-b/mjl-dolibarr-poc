"""Separate standard and Keycloak identities without converting existing users."""

import sqlalchemy as sa
from alembic import op

revision = "0071_sso_credentials"
down_revision = "0070_financial_storage"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().scalar(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM auth_user "
            "WHERE identity_source = 'keycloak' AND password_hash IS NOT NULL)"
        )
    ):
        raise RuntimeError(
            "Existing Keycloak credentials require explicit reconciliation"
        )
    op.drop_constraint("auth_user_check", "auth_user", type_="check")
    op.create_check_constraint(
        "auth_user_login_credentials",
        "auth_user",
        "(identity_source = 'standard' AND "
        "(state = 'pending' OR password_hash IS NOT NULL)) OR "
        "(identity_source = 'keycloak' AND password_hash IS NULL)",
    )
    op.execute("""
        CREATE FUNCTION auth_preserve_login_type() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
          IF NEW.identity_source IS DISTINCT FROM OLD.identity_source THEN
            RAISE EXCEPTION 'Account login type is immutable'
              USING ERRCODE = '23514';
          END IF;
          RETURN NEW;
        END;
        $$;
        CREATE TRIGGER auth_user_login_type_immutable
        BEFORE UPDATE OF identity_source ON auth_user
        FOR EACH ROW EXECUTE FUNCTION auth_preserve_login_type();
    """)


def downgrade() -> None:
    if op.get_bind().scalar(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM auth_user WHERE identity_source = 'keycloak')"
        )
    ):
        raise RuntimeError("Refusing to discard Keycloak account types")
    op.execute("DROP TRIGGER auth_user_login_type_immutable ON auth_user")
    op.execute("DROP FUNCTION auth_preserve_login_type()")
    op.drop_constraint("auth_user_login_credentials", "auth_user", type_="check")
    op.create_check_constraint(
        "auth_user_check", "auth_user", "state = 'pending' OR password_hash IS NOT NULL"
    )
