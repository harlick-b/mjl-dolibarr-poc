"""Store designated notification reviewers."""

import sqlalchemy as sa
from alembic import op

revision = "0055_notification_reviewers"
down_revision = "0054_expense_integrity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "mjl_ownership_context",
        sa.Column("reviewer_version", sa.Integer(), server_default="1", nullable=False),
    )
    op.add_column(
        "mjl_ownership_context",
        sa.Column("validator_recipient_id", sa.String(length=36), nullable=True),
    )
    op.create_foreign_key(
        "ownership_context_validator_recipient_fk",
        "mjl_ownership_context",
        "auth_user",
        ["validator_recipient_id"],
        ["id"],
    )
    op.add_column(
        "pta_project", sa.Column("supervisor_id", sa.String(length=36), nullable=True)
    )
    op.create_foreign_key(
        "project_supervisor_fk", "pta_project", "auth_user", ["supervisor_id"], ["id"]
    )


def downgrade() -> None:
    raise RuntimeError("Reviewer assignment history must be preserved")
