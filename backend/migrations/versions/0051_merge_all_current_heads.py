"""Merge the concurrent current migration heads."""

revision = "0051_merge_all_current_heads"
down_revision = (
    "0050_virement_correction",
    "0050_merge_partner_expense",
)
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
