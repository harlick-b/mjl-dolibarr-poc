"""Merge the partner-logo and reviewed-expense migration branches."""

revision = "0050_merge_partner_expense"
down_revision = ("0047_partner_logo", "0049_expense_original")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
