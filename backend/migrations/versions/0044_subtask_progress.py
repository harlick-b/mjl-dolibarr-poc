"""Store partial physical progress for Subtasks.

Revision ID: 0044_subtask_progress
Revises: 0043_zero_planned_amounts
"""

import sqlalchemy as sa
from alembic import op

revision = "0044_subtask_progress"
down_revision = "0043_zero_planned_amounts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "pta_subtask",
        sa.Column("manual_progress_basis_points", sa.Integer(), nullable=True),
    )
    op.create_check_constraint(
        "subtask_progress_allowed",
        "pta_subtask",
        "manual_progress_basis_points IS NULL OR "
        "manual_progress_basis_points BETWEEN 0 AND 10000",
    )
    op.create_check_constraint(
        "subtask_progress_completion_consistent",
        "pta_subtask",
        "manual_progress_basis_points IS NULL OR "
        "execution_completed = (manual_progress_basis_points = 10000)",
    )


def downgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (
            SELECT 1 FROM pta_subtask
             WHERE manual_progress_basis_points IS NOT NULL
          ) THEN
            RAISE EXCEPTION
              'Refusing to discard recorded Subtask progress';
          END IF;
        END $$;
        """
    )
    op.drop_constraint(
        "subtask_progress_completion_consistent",
        "pta_subtask",
        type_="check",
    )
    op.drop_constraint("subtask_progress_allowed", "pta_subtask", type_="check")
    op.drop_column("pta_subtask", "manual_progress_basis_points")
