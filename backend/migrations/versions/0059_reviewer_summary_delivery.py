"""Store one reviewer summary claim per recipient and local day."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0059_reviewer_summary_delivery"
down_revision = "0058_reversement_requests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pta_reviewer_summary_delivery",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("context_id", sa.String(3), nullable=False),
        sa.Column(
            "recipient_id", sa.String(36), sa.ForeignKey("auth_user.id"), nullable=False
        ),
        sa.Column("local_date", sa.Date, nullable=False),
        sa.Column("item_ids", postgresql.JSONB, nullable=False),
        sa.Column("item_count", sa.Integer, nullable=False),
        sa.Column(
            "status", sa.String(16), nullable=False, server_default="unconfirmed"
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
        sa.UniqueConstraint(
            "recipient_id", "local_date", name="reviewer_summary_recipient_day_once"
        ),
        sa.CheckConstraint(
            "status IN ('unconfirmed','delivered','failed','uncertain','skipped')",
            name="reviewer_summary_status_allowed",
        ),
    )
    op.create_index(
        "reviewer_summary_recipient_created",
        "pta_reviewer_summary_delivery",
        ["recipient_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "reviewer_summary_recipient_created", table_name="pta_reviewer_summary_delivery"
    )
    op.drop_table("pta_reviewer_summary_delivery")
