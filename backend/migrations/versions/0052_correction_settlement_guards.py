"""Reconcile reviewed corrections with deferred payment and settlement guards."""

import sqlalchemy as sa
from alembic import op

revision = "0052_correction_settlement"
down_revision = "0051_merge_all_current_heads"
branch_labels = None
depends_on = None


def replace_function(name: str, old: str, new: str) -> None:
    connection = op.get_bind()
    definition = connection.execute(
        sa.text("SELECT pg_get_functiondef(to_regprocedure(:name))"),
        {"name": f"{name}()"},
    ).scalar_one()
    if old not in definition:
        raise RuntimeError(f"Unexpected predecessor for {name}")
    op.execute(definition.replace(old, new))


def upgrade() -> None:
    # A cancelled payment retains both decisions. Its immutable correction
    # revision supplies the explicit supersession link, not a free-text prefix.
    op.add_column(
        "pta_virement_request",
        sa.Column(
            "cancelled_by_revision_id",
            sa.String(36),
            nullable=True,
        ),
    )
    op.create_foreign_key(
        "virement_correction_revision",
        "pta_virement_request",
        "pta_activity_revision",
        ["activity_id", "cancelled_by_revision_id"],
        ["activity_id", "id"],
    )
    replace_function(
        "pta_preserve_virement",
        "AND NEW.cancellation_reason LIKE 'Correction:%'",
        """AND NEW.cancelled_by_revision_id IS NOT NULL
                AND EXISTS (
                  SELECT 1 FROM pta_activity_revision r
                   WHERE r.id=NEW.cancelled_by_revision_id
                     AND r.activity_id=NEW.activity_id
                     AND r.snapshot->'expense_correction' IS NOT NULL
                     AND r.submitter_id=NEW.cancelled_by_id
                     AND r.submitted_at=NEW.cancelled_at)""",
    )
    replace_function(
        "pta_preserve_virement",
        "NEW.cancelled_by_id IS DISTINCT FROM OLD.cancelled_by_id",
        """NEW.cancelled_by_revision_id IS DISTINCT FROM OLD.cancelled_by_revision_id
            OR NEW.cancelled_by_id IS DISTINCT FROM OLD.cancelled_by_id""",
    )
    replace_function(
        "pta_validate_virement_state",
        "validator_count=0 AND ((returned_count=0 AND supervisor_count IN (0,1)) OR",
        """(validator_count=1 AND supervisor_count=1 AND returned_count=0
          AND EXISTS (SELECT 1 FROM pta_virement_request v
            JOIN pta_activity_revision r ON r.id=v.cancelled_by_revision_id
             AND r.activity_id=v.activity_id
            WHERE v.id=request_key AND r.snapshot->'expense_correction' IS NOT NULL
              AND NOT EXISTS (SELECT 1 FROM pta_virement_confirmation c
                              WHERE c.request_id=v.id))) OR
        validator_count=0 AND ((returned_count=0 AND supervisor_count IN (0,1)) OR""",
    )


def downgrade() -> None:
    raise RuntimeError("Reviewed correction evidence cannot be discarded")
