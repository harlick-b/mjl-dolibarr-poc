"""Allow zero planned amounts without rewriting historical records.

Revision ID: 0043_zero_planned_amounts
Revises: 0042_zero_spending_closure
"""

from alembic import op

revision = "0043_zero_planned_amounts"
down_revision = "0042_zero_spending_closure"
branch_labels = None
depends_on = None


_CONSTRAINTS = (
    (
        "pta_activity",
        "activity_allocation_positive",
        "activity_allocation_nonnegative",
        "allocation >= 0",
        "allocation > 0",
    ),
    (
        "pta_operation",
        "operation_allocation_positive",
        "operation_allocation_nonnegative",
        "allocation >= 0",
        "allocation > 0",
    ),
    (
        "pta_subtask",
        "subtask_allocation_positive",
        "subtask_allocation_nonnegative",
        "allocation >= 0",
        "allocation > 0",
    ),
    (
        "pta_activity_revision_decision",
        "decision_requested_amount_positive",
        "decision_requested_amount_nonnegative",
        "requested_amount IS NULL OR requested_amount >= 0",
        "requested_amount IS NULL OR requested_amount > 0",
    ),
)


def upgrade() -> None:
    for table, old_name, new_name, upgrade_expression, _ in _CONSTRAINTS:
        op.drop_constraint(old_name, table, type_="check")
        op.create_check_constraint(new_name, table, upgrade_expression)


def downgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (SELECT 1 FROM pta_activity WHERE allocation = 0)
             OR EXISTS (SELECT 1 FROM pta_operation WHERE allocation = 0)
             OR EXISTS (SELECT 1 FROM pta_subtask WHERE allocation = 0)
             OR EXISTS (
               SELECT 1 FROM pta_activity_revision_decision
                WHERE requested_amount = 0
             ) THEN
            RAISE EXCEPTION
              'Refusing to discard valid zero planned amounts';
          END IF;
        END $$;
        """
    )
    for table, old_name, new_name, _, downgrade_expression in reversed(_CONSTRAINTS):
        op.drop_constraint(new_name, table, type_="check")
        op.create_check_constraint(old_name, table, downgrade_expression)
