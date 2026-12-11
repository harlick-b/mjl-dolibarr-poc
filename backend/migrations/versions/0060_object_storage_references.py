"""Add private object-storage references while retaining PostgreSQL bytes."""

import sqlalchemy as sa
from alembic import op

revision = "0060_object_storage_references"
down_revision = "0059_reviewer_summary_delivery"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "pta_activity_document",
        sa.Column(
            "storage_backend", sa.String(16), nullable=False, server_default="postgres"
        ),
    )
    op.add_column(
        "pta_activity_document", sa.Column("storage_key", sa.String(512), nullable=True)
    )
    op.add_column(
        "pta_activity_document",
        sa.Column("storage_version", sa.String(256), nullable=True),
    )
    op.alter_column("pta_activity_document", "content", nullable=True)
    op.create_check_constraint(
        "document_storage_reference",
        "pta_activity_document",
        "(storage_backend = 'postgres' AND content IS NOT NULL "
        "AND storage_key IS NULL AND storage_version IS NULL) OR "
        "(storage_backend = 'minio' AND content IS NULL "
        "AND storage_key IS NOT NULL AND storage_version IS NOT NULL)",
    )

    op.add_column(
        "pta_partner",
        sa.Column(
            "logo_storage_backend",
            sa.String(16),
            nullable=False,
            server_default="postgres",
        ),
    )
    op.add_column(
        "pta_partner", sa.Column("logo_storage_key", sa.String(512), nullable=True)
    )
    op.add_column(
        "pta_partner", sa.Column("logo_storage_version", sa.String(256), nullable=True)
    )
    op.create_check_constraint(
        "partner_logo_storage_reference",
        "pta_partner",
        "(logo_storage_backend = 'postgres' AND logo_byte_size IS NULL "
        "AND logo_content IS NULL "
        "AND logo_media_type IS NULL AND logo_sha256 IS NULL "
        "AND logo_storage_key IS NULL AND logo_storage_version IS NULL) OR "
        "(logo_storage_backend = 'postgres' AND logo_byte_size IS NOT NULL "
        "AND logo_content IS NOT NULL AND logo_media_type IS NOT NULL "
        "AND logo_sha256 IS NOT NULL AND logo_storage_key IS NULL "
        "AND logo_storage_version IS NULL) OR "
        "(logo_storage_backend = 'minio' AND logo_byte_size IS NOT NULL "
        "AND logo_content IS NULL AND logo_media_type IS NOT NULL "
        "AND logo_sha256 IS NOT NULL AND logo_storage_key IS NOT NULL "
        "AND logo_storage_version IS NOT NULL)",
    )


def downgrade() -> None:
    if op.get_bind().scalar(
        sa.text(
            "SELECT count(*) FROM pta_activity_document "
            "WHERE storage_backend <> 'postgres'"
        )
    ):
        raise RuntimeError("Refusing to discard object-backed Activity documents")
    if op.get_bind().scalar(
        sa.text(
            "SELECT count(*) FROM pta_partner WHERE logo_storage_backend <> 'postgres'"
        )
    ):
        raise RuntimeError("Refusing to discard object-backed Partner logos")
    op.drop_constraint("partner_logo_storage_reference", "pta_partner")
    op.drop_column("pta_partner", "logo_storage_version")
    op.drop_column("pta_partner", "logo_storage_key")
    op.drop_column("pta_partner", "logo_storage_backend")
    op.drop_constraint("document_storage_reference", "pta_activity_document")
    op.alter_column("pta_activity_document", "content", nullable=False)
    op.drop_column("pta_activity_document", "storage_version")
    op.drop_column("pta_activity_document", "storage_key")
    op.drop_column("pta_activity_document", "storage_backend")
