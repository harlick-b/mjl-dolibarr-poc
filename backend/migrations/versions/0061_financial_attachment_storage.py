"""Private immutable object references for financial attachments."""

import sqlalchemy as sa
from alembic import op

revision = "0061_financial_storage"
down_revision = "0060_object_storage_references"
branch_labels = None
depends_on = None

TABLES = (
    ("pta_disbursement_request", "disbursement_attachment_complete"),
    ("pta_virement_request", "virement_attachment_complete"),
    ("pta_reversement_request", "reversement_request_attachment_complete"),
)
COMPLETE = (
    "(attachment_storage_backend = 'postgres' AND attachment_name IS NULL AND "
    "attachment_media_type IS NULL AND attachment_size IS NULL AND "
    "attachment_sha256 IS NULL "
    "AND attachment_content IS NULL AND attachment_storage_key IS NULL AND "
    "attachment_storage_version IS NULL) OR (attachment_name IS NOT NULL AND "
    "attachment_media_type IS NOT NULL AND attachment_size IS NOT "
    "NULL AND attachment_size > 0 "
    "AND attachment_size <= 20971520 AND attachment_sha256 IS NOT NULL AND "
    "((attachment_storage_backend = 'postgres' AND "
    "attachment_content IS NOT NULL AND "
    "attachment_storage_key IS NULL AND attachment_storage_version IS NULL) OR "
    "(attachment_storage_backend = 'minio' AND attachment_content IS NULL AND "
    "attachment_storage_key IS NOT NULL AND length(attachment_storage_key) > 0 AND "
    "attachment_storage_version IS NOT NULL AND "
    "length(attachment_storage_version) > 0))) "
)
LEGACY_COMPLETE = (
    "(attachment_name IS NULL AND attachment_media_type IS NULL AND "
    "attachment_size IS NULL AND "
    "attachment_sha256 IS NULL AND attachment_content IS NULL) OR "
    "(attachment_name IS NOT NULL "
    "AND attachment_media_type IS NOT NULL AND attachment_size > 0 "
    "AND attachment_size <= "
    "20971520 AND attachment_sha256 IS NOT NULL AND "
    "attachment_content IS NOT NULL) "
)


def upgrade() -> None:
    op.execute("""
    CREATE FUNCTION pta_preserve_financial_attachment() RETURNS trigger
    LANGUAGE plpgsql AS $$
    BEGIN
      IF NEW.attachment_storage_backend IS DISTINCT FROM OLD.attachment_storage_backend
         OR NEW.attachment_storage_key IS DISTINCT FROM OLD.attachment_storage_key
         OR NEW.attachment_storage_version
            IS DISTINCT FROM OLD.attachment_storage_version
      THEN RAISE EXCEPTION 'Financial attachment reference is immutable'; END IF;
      RETURN NEW;
    END; $$
    """)
    for table, constraint in TABLES:
        op.add_column(
            table,
            sa.Column(
                "attachment_storage_backend",
                sa.String(16),
                nullable=False,
                server_default="postgres",
            ),
        )
        op.add_column(table, sa.Column("attachment_storage_key", sa.String(512)))
        op.add_column(table, sa.Column("attachment_storage_version", sa.String(256)))
        op.drop_constraint(constraint, table)
        op.create_check_constraint(constraint, table, COMPLETE)
        op.execute(
            f"CREATE TRIGGER financial_attachment_immutable BEFORE UPDATE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION pta_preserve_financial_attachment()"
        )


def downgrade() -> None:
    for table, _constraint in TABLES:
        if op.get_bind().scalar(
            sa.text(
                f"SELECT EXISTS (SELECT 1 FROM {table} "
                "WHERE attachment_storage_backend <> 'postgres')"
            )
        ):
            raise RuntimeError(
                "Refusing to discard object-backed financial attachments"
            )
    for table, constraint in TABLES:
        op.execute(f"DROP TRIGGER financial_attachment_immutable ON {table}")
        op.drop_constraint(constraint, table)
        op.drop_column(table, "attachment_storage_version")
        op.drop_column(table, "attachment_storage_key")
        op.drop_column(table, "attachment_storage_backend")
        op.create_check_constraint(constraint, table, LEGACY_COMPLETE)
    op.execute("DROP FUNCTION pta_preserve_financial_attachment()")
