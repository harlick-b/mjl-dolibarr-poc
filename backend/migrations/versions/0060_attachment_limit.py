"""Raise all business attachment limits to 30 MiB without rewriting evidence."""

from alembic import op

revision = "0060_attachment_limit"
down_revision = "0059_reviewer_summary_delivery"
branch_labels = None
depends_on = None


def _limit(maximum: int) -> None:
    op.drop_constraint("document_size", "pta_activity_document", type_="check")
    op.create_check_constraint(
        "document_size",
        "pta_activity_document",
        f"byte_size > 0 AND byte_size <= {maximum}",
    )
    for prefix in ("disbursement", "virement", "reversement"):
        table = f"pta_{prefix}_request"
        name = (
            "reversement_request_attachment_complete"
            if prefix == "reversement"
            else f"{prefix}_attachment_complete"
        )
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(
            name,
            table,
            "(attachment_name IS NULL AND attachment_media_type IS NULL AND "
            "attachment_size IS NULL AND attachment_sha256 IS NULL AND "
            "attachment_content IS NULL) OR "
            "(attachment_name IS NOT NULL AND attachment_media_type IS NOT NULL "
            f"AND attachment_size > 0 AND attachment_size <= {maximum} AND "
            "attachment_sha256 IS NOT NULL AND attachment_content IS NOT NULL)",
        )


def upgrade() -> None:
    _limit(31_457_280)


def downgrade() -> None:
    # PostgreSQL refuses the tighter constraints if larger files exist; the
    # transactional migration leaves both the evidence and current limits intact.
    _limit(20_971_520)
