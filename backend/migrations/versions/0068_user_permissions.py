"""Open role assignment and version individual permissions independently of sessions."""

import sqlalchemy as sa
from alembic import op

revision = "0068_user_permissions"
down_revision = "0067_role_administration"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "auth_user",
        sa.Column(
            "permissions_version", sa.Integer(), nullable=False, server_default="1"
        ),
    )
    op.drop_constraint("auth_user_role_check", "auth_user", type_="check")
    op.drop_constraint("auth_user_partner_binding", "auth_user", type_="check")
    op.execute("""
    CREATE OR REPLACE FUNCTION auth_preserve_partner_binding() RETURNS trigger
    LANGUAGE plpgsql AS $$ DECLARE new_profile text; BEGIN
      SELECT profile INTO new_profile FROM auth_role WHERE id=NEW.role;
      IF NEW.partner_id IS NOT NULL AND new_profile IS DISTINCT FROM 'PARTENAIRE' THEN
        RAISE EXCEPTION 'Partner scope requires a partner profile' USING ERRCODE='23514';
      END IF;
      IF TG_OP='UPDATE' AND OLD.partner_id IS NOT NULL
         AND (OLD.partner_id IS DISTINCT FROM NEW.partner_id OR OLD.role IS DISTINCT FROM NEW.role) THEN
        RAISE EXCEPTION 'Partner identity bindings are immutable' USING ERRCODE='23514';
      END IF;
      RETURN NEW;
    END $$;
    DROP TRIGGER auth_user_partner_immutable ON auth_user;
    CREATE TRIGGER auth_user_partner_immutable BEFORE INSERT OR UPDATE ON auth_user
      FOR EACH ROW EXECUTE FUNCTION auth_preserve_partner_binding();
    """)  # noqa: E501 - PostgreSQL function text is schema-fingerprinted.


def downgrade():
    db = op.get_bind()
    if db.scalar(
        sa.text(
            "SELECT count(*) FROM auth_user WHERE role NOT IN "
            "('ADMIN_PLATEFORME','AGENT_SAISIE','AGENT_VERIFICATEUR',"
            "'VALIDATEUR_DEFINITIF','GARDE_DES_SCEAUX','OBSERVATEUR','PARTENAIRE') "
            "OR permissions_version<>1"
        )
    ):
        raise RuntimeError("Cannot discard custom assignments or permission versions")
    op.execute("""
    CREATE OR REPLACE FUNCTION auth_preserve_partner_binding() RETURNS trigger
    LANGUAGE plpgsql AS $$ BEGIN
      IF (OLD.role = 'PARTENAIRE' OR NEW.role = 'PARTENAIRE')
         AND (OLD.role IS DISTINCT FROM NEW.role
              OR (OLD.partner_id IS NOT NULL
                  AND OLD.partner_id IS DISTINCT FROM NEW.partner_id)) THEN
        RAISE EXCEPTION 'Partner identity bindings are immutable'
          USING ERRCODE = '23514';
      END IF;
      RETURN NEW;
    END $$;
    DROP TRIGGER auth_user_partner_immutable ON auth_user;
    CREATE TRIGGER auth_user_partner_immutable BEFORE UPDATE ON auth_user
      FOR EACH ROW EXECUTE FUNCTION auth_preserve_partner_binding();
    """)  # noqa: E501 - PostgreSQL function text is schema-fingerprinted.
    op.create_check_constraint(
        "auth_user_role_check",
        "auth_user",
        "role IN ('ADMIN_PLATEFORME','AGENT_SAISIE','AGENT_VERIFICATEUR',"
        "'VALIDATEUR_DEFINITIF','GARDE_DES_SCEAUX','OBSERVATEUR','PARTENAIRE')",
    )
    op.create_check_constraint(
        "auth_user_partner_binding",
        "auth_user",
        "partner_id IS NULL OR role IS NOT DISTINCT FROM 'PARTENAIRE'",
    )
    op.drop_column("auth_user", "permissions_version")
