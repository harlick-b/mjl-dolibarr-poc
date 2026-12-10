"""Bind effective spending and cumulative authority to the approved correction."""

# ruff: noqa: E501
from importlib import import_module

from alembic import op

revision = "0054_expense_integrity"
down_revision = "0053_itemized_correction"
branch_labels = None
depends_on = None


def upgrade() -> None:
    replace = import_module(
        "migrations.versions.0052_correction_settlement_guards"
    ).replace_function
    replace(
        "pta_preserve_disbursement",
        "AND d.approved_revision_id=NEW.approved_revision_id",
        """AND (d.approved_revision_id=NEW.approved_revision_id OR EXISTS (
          SELECT 1 FROM pta_activity a WHERE a.id=NEW.activity_id
            AND a.effective_spending_amount IS NOT NULL))""",
    )
    replace(
        "pta_preserve_virement",
        "OR approved_total+NEW.amount>source_amount",
        """OR approved_total+NEW.amount>source_amount
               OR EXISTS (SELECT 1 FROM pta_activity a WHERE a.id=NEW.activity_id
                 AND a.effective_spending_amount IS NOT NULL
                 AND (SELECT coalesce(sum(v.amount),0) FROM pta_virement_request v
                       WHERE v.activity_id=NEW.activity_id AND v.state='approved')
                     + NEW.amount > a.effective_spending_amount)""",
    )
    op.execute("""
    CREATE FUNCTION pta_validate_reviewed_expense() RETURNS trigger
    LANGUAGE plpgsql AS $$ BEGIN
      IF NEW.effective_spending_amount IS DISTINCT FROM OLD.effective_spending_amount THEN
        IF NEW.effective_spending_amount IS NULL OR NEW.state<>'approved'
           OR NEW.approved_revision_id IS NOT DISTINCT FROM OLD.approved_revision_id
           OR NOT EXISTS (
             SELECT 1 FROM pta_activity_revision r
             JOIN pta_activity_revision_decision d ON d.revision_id=r.id
              AND d.stage='validator' AND d.outcome='approved'
             WHERE r.id=NEW.approved_revision_id AND r.activity_id=NEW.id
               AND r.snapshot->>'base_approved_revision_id'=OLD.approved_revision_id
               AND r.snapshot->'expense_correction'->>'new_amount'=NEW.effective_spending_amount::text
           ) OR NEW.effective_spending_amount IS DISTINCT FROM (
             SELECT sum(o.actual_spent) FROM pta_operation o
              WHERE o.activity_id=NEW.id AND o.removed_at IS NULL
           ) OR EXISTS (SELECT 1 FROM pta_virement_confirmation c WHERE c.activity_id=NEW.id)
        THEN RAISE EXCEPTION 'Invalid reviewed expense correction'; END IF;
      END IF;
      RETURN NULL;
    END $$;
    CREATE CONSTRAINT TRIGGER reviewed_expense_consistent
      AFTER UPDATE ON pta_activity DEFERRABLE INITIALLY DEFERRED
      FOR EACH ROW EXECUTE FUNCTION pta_validate_reviewed_expense();
    """)


def downgrade() -> None:
    raise RuntimeError("Reviewed correction evidence cannot be discarded")
