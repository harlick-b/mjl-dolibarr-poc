"""Join cancellation and post-closure Reversement migration histories."""

revision = "0046_merge_activity_workflows"
down_revision = ("0043_zero_spending_cancellation", "0045_post_closure_reversement")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
