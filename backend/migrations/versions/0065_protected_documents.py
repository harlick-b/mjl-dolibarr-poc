"""Record document publication without inventing legacy provenance."""

import sqlalchemy as sa
from alembic import op

revision = "0065_protected_documents"
down_revision = "0064_financial_permissions"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("auth_user_role_check", "auth_user")
    op.create_check_constraint(
        "auth_user_role_check",
        "auth_user",
        "role IN ('ADMIN_PLATEFORME','AGENT_SAISIE','AGENT_VERIFICATEUR',"
        "'VALIDATEUR_DEFINITIF','GARDE_DES_SCEAUX','OBSERVATEUR','PARTENAIRE')",
    )
    op.drop_constraint("auth_user_partner_binding", "auth_user")
    op.create_check_constraint(
        "auth_user_partner_binding",
        "auth_user",
        "partner_id IS NULL OR role IS NOT DISTINCT FROM 'PARTENAIRE'",
    )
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
    """)
    op.add_column("pta_activity_document", sa.Column("origin_key", sa.String(80)))
    op.create_table(
        "pta_document_publication",
        sa.Column(
            "document_id",
            sa.String(36),
            sa.ForeignKey("pta_activity_document.id"),
            primary_key=True,
        ),
        sa.Column(
            "revision_id",
            sa.String(36),
            sa.ForeignKey("pta_activity_revision.id"),
            primary_key=True,
        ),
    )
    op.execute("""
    CREATE FUNCTION pta_validate_document_publication() RETURNS trigger
    LANGUAGE plpgsql AS $$ BEGIN
      IF TG_OP <> 'INSERT' THEN
        RAISE EXCEPTION 'Document publication is immutable';
      END IF;
      IF NOT EXISTS (
        SELECT 1 FROM pta_activity_document d JOIN pta_activity_revision r
          ON r.activity_id=d.activity_id AND r.context_id=d.context_id
         WHERE d.id=NEW.document_id AND r.id=NEW.revision_id
           AND d.origin_key IS NOT NULL
      ) THEN
        RAISE EXCEPTION 'Document publication requires matching provenance';
      END IF;
      RETURN NEW;
    END $$;
    CREATE TRIGGER document_publication_immutable
      BEFORE INSERT OR UPDATE OR DELETE ON pta_document_publication
      FOR EACH ROW EXECUTE FUNCTION pta_validate_document_publication();
    """)


def downgrade():
    if op.get_bind().scalar(
        sa.text("""
      SELECT EXISTS(SELECT 1 FROM pta_activity_document WHERE origin_key IS NOT NULL)
        OR EXISTS(SELECT 1 FROM auth_user
          WHERE role IN ('GARDE_DES_SCEAUX','OBSERVATEUR')
          OR (role='PARTENAIRE' AND partner_id IS NULL))
    """)
    ):
        raise RuntimeError(
            "Refusing to discard protected-reader provenance or accounts"
        )
    op.execute("""
    CREATE OR REPLACE FUNCTION auth_preserve_partner_binding() RETURNS trigger
    LANGUAGE plpgsql AS $$ BEGIN
      IF (OLD.role = 'PARTENAIRE' OR NEW.role = 'PARTENAIRE')
         AND (OLD.role IS DISTINCT FROM NEW.role
              OR OLD.partner_id IS DISTINCT FROM NEW.partner_id) THEN
        RAISE EXCEPTION 'Partner identity bindings are immutable'
          USING ERRCODE = '23514';
      END IF;
      RETURN NEW;
    END $$;
    """)
    op.drop_table("pta_document_publication")
    op.execute("DROP FUNCTION pta_validate_document_publication()")
    op.drop_column("pta_activity_document", "origin_key")
    op.drop_constraint("auth_user_partner_binding", "auth_user")
    op.create_check_constraint(
        "auth_user_partner_binding",
        "auth_user",
        "(role IS NOT DISTINCT FROM 'PARTENAIRE' AND partner_id IS NOT NULL) OR "
        "(role IS DISTINCT FROM 'PARTENAIRE' AND partner_id IS NULL)",
    )
    op.drop_constraint("auth_user_role_check", "auth_user")
    op.create_check_constraint(
        "auth_user_role_check",
        "auth_user",
        "role IN ('ADMIN_PLATEFORME','AGENT_SAISIE','AGENT_VERIFICATEUR',"
        "'VALIDATEUR_DEFINITIF','PARTENAIRE')",
    )
