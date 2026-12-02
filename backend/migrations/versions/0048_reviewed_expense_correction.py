"""Add reviewed expense-correction state to activities.

Revision ID: 0048_expense_correction
Revises: 0046_merge_activity_workflows
"""

import sqlalchemy as sa
from alembic import op

revision = "0048_expense_correction"
down_revision = "0047_partner_logo"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "pta_activity",
        sa.Column("amendment_correction_amount", sa.BigInteger(), nullable=True),
    )
    op.add_column(
        "pta_activity",
        sa.Column("effective_spending_amount", sa.BigInteger(), nullable=True),
    )
    op.create_check_constraint(
        "activity_amendment_correction_nonnegative",
        "pta_activity",
        "amendment_correction_amount IS NULL OR amendment_correction_amount >= 0",
    )
    op.create_check_constraint(
        "activity_effective_spending_nonnegative",
        "pta_activity",
        "effective_spending_amount IS NULL OR effective_spending_amount >= 0",
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.execute(
        sa.text(
            "SELECT 1 FROM pta_activity WHERE effective_spending_amount IS NOT NULL "
            "OR amendment_correction_amount IS NOT NULL LIMIT 1"
        )
    ).first():
        raise RuntimeError("Reviewed expense corrections are present")
    op.drop_constraint("activity_effective_spending_nonnegative", "pta_activity")
    op.drop_constraint("activity_amendment_correction_nonnegative", "pta_activity")
    op.drop_column("pta_activity", "effective_spending_amount")
    op.drop_column("pta_activity", "amendment_correction_amount")
