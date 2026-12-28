"""Raise attachment limits while preserving PostgreSQL and MinIO references."""

from alembic import op

revision = "0065_vm_attachment_limit"
down_revision = "0064_sso_admission"
branch_labels = None
depends_on = None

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


def _limit(maximum: int) -> None:
    op.drop_constraint("document_size", "pta_activity_document", type_="check")
    op.create_check_constraint(
        "document_size",
        "pta_activity_document",
        f"byte_size > 0 AND byte_size <= {maximum}",
    )
    for table, name in (
        ("pta_disbursement_request", "disbursement_attachment_complete"),
        ("pta_virement_request", "virement_attachment_complete"),
        ("pta_reversement_request", "reversement_request_attachment_complete"),
    ):
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(
            name, table, COMPLETE.replace("20971520", str(maximum))
        )


def upgrade() -> None:
    _limit(31_457_280)


def downgrade() -> None:
    # Validation refuses a downgrade when larger immutable files exist.
    _limit(20_971_520)
