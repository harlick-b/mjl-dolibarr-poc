"""Store the immutable amount being corrected."""

import sqlalchemy as sa
from alembic import op

revision = "0049_expense_original"
down_revision = "0048_expense_correction"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "pta_activity",
        sa.Column("amendment_original_spending_amount", sa.BigInteger(), nullable=True),
    )
    op.create_check_constraint(
        "activity_amendment_original_spending_nonnegative",
        "pta_activity",
        "amendment_original_spending_amount IS NULL OR "
        "amendment_original_spending_amount >= 0",
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.execute(
        sa.text(
            "SELECT 1 FROM pta_activity "
            "WHERE amendment_original_spending_amount IS NOT NULL LIMIT 1"
        )
    ).first():
        raise RuntimeError("Reviewed expense correction facts are present")
    op.drop_constraint(
        "activity_amendment_original_spending_nonnegative", "pta_activity"
    )
    op.drop_column("pta_activity", "amendment_original_spending_amount")
