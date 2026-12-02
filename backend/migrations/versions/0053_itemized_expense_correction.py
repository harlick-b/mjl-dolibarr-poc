"""Keep the proposed expense changes separate from approved planning."""
# ruff: noqa: E501

from importlib import import_module

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0053_itemized_correction"
down_revision = "0052_correction_settlement"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("pta_activity", sa.Column("amendment_expense_facts", JSONB))
    replace = import_module(
        "migrations.versions.0052_correction_settlement_guards"
    ).replace_function
    replace(
        "pta_validate_activity_closure",
        "AND d.approved_revision_id=NEW.approved_revision_id",
        "AND (d.approved_revision_id=NEW.approved_revision_id OR NEW.effective_spending_amount IS NOT NULL)",
    )
    replace(
        "pta_validate_activity_closure",
        "IF source_amount<>spent OR EXISTS (",
        """IF NEW.effective_spending_amount IS NOT NULL THEN
          source_amount := LEAST(source_amount, NEW.effective_spending_amount);
        END IF;
        IF source_amount<>spent OR EXISTS (""",
    )
    replace(
        "pta_validate_activity_closure",
        "IF spent=0 THEN",
        """IF spent=0 AND NEW.effective_spending_amount=0 THEN RETURN NEW; END IF;
        IF spent=0 THEN""",
    )
    replace(
        "pta_preserve_reversement_declaration",
        "IF expected_amount IS NULL OR expected_amount<=0",
        """IF EXISTS (SELECT 1 FROM pta_activity a WHERE a.id=NEW.activity_id
                     AND a.effective_spending_amount IS NOT NULL) THEN
          SELECT a.effective_spending_amount, a.allocation-a.effective_spending_amount
            INTO spent_total,expected_amount FROM pta_activity a WHERE a.id=NEW.activity_id;
        END IF;
        IF expected_amount IS NULL OR expected_amount<=0""",
    )
    replace(
        "pta_preserve_reversement_declaration",
        "OR (SELECT coalesce(sum(d.amount),0)",
        "OR (SELECT CASE WHEN EXISTS (SELECT 1 FROM pta_activity a WHERE a.id=NEW.activity_id AND a.effective_spending_amount IS NOT NULL) THEN LEAST(coalesce(sum(d.amount),0), spent_total) ELSE coalesce(sum(d.amount),0) END",
    )


def downgrade() -> None:
    raise RuntimeError("Reviewed correction evidence cannot be discarded")
