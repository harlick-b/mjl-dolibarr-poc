# ruff: noqa: E501
"""Allow transferred activities to retain their original start date."""

from importlib import import_module

import sqlalchemy as sa
from alembic import op

revision = "0056_cross_year_transfer_dates"
down_revision = "0055_notification_reviewers"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("activity_placement_year_valid", "pta_activity", type_="check")
    op.create_check_constraint(
        "activity_placement_year_valid",
        "pta_activity",
        "placement_year BETWEEN 2000 AND 2200 AND (planned_start IS NULL OR planned_start <= planned_end)",
    )
    source = import_module(
        "migrations.versions.0037_transfer_task_dates"
    ).transfer_function()
    source = source.replace(
        "(SELECT count(*) FROM jsonb_object_keys(transfer))<>5",
        "(SELECT count(*) FROM jsonb_object_keys(transfer)) NOT IN (5,7)",
    )
    source = source.replace(
        "a.state NOT IN ('approved','amendment_draft')",
        "a.state NOT IN ('approved','amendment_draft','closed')",
    )
    source = source.replace(
        "OR transfer->>'target_year' !~ '^[0-9]{4}$'",
        "OR transfer->>'target_year' !~ '^[0-9]{4}$'\n"
        "             OR ((SELECT count(*) FROM jsonb_object_keys(transfer))=7 AND (\n"
        "               transfer->>'target_pta_id' IS NULL\n"
        "               OR transfer->>'target_pta_id' !~ '^[0-9a-f-]{36}$'\n"
        "               OR jsonb_typeof(transfer->'manual_dates')<>'boolean'\n"
        "             ))",
    )
    source = source.replace(
        "OR extract(year from (NEW.snapshot->>'planned_start')::date)::integer\n"
        "                  IS DISTINCT FROM (transfer->>'target_year')::integer\n",
        "OR (transfer->>'target_year')::integer < extract(year from (NEW.snapshot->>'planned_start')::date)::integer\n"
        "             OR (transfer->>'target_year')::integer > extract(year from (NEW.snapshot->>'planned_end')::date)::integer\n",
    )
    source = source.replace(
        "OR extract(year from (snap->>'planned_start')::date)::integer\n"
        "                IS DISTINCT FROM (transfer->>'target_year')::integer\n",
        "OR (transfer->>'target_year')::integer < extract(year from (snap->>'planned_start')::date)::integer\n"
        "           OR (transfer->>'target_year')::integer > extract(year from (snap->>'planned_end')::date)::integer\n",
    )
    source = source.replace(
        "(SELECT count(*) FROM jsonb_object_keys(transfer))<>5",
        "(SELECT count(*) FROM jsonb_object_keys(transfer)) NOT IN (5,7)",
    )
    op.execute(sa.text(source))

    # Approved financial records remain valid after a transfer.  Rebuild the
    # closure guard's aggregate queries so they use the activity lineage,
    # rather than requiring the current (post-transfer) revision id.
    replace = import_module(
        "migrations.versions.0052_correction_settlement_guards"
    ).replace_function
    replace(
        "pta_validate_activity_closure",
        "AND z.approved_revision_id=NEW.approved_revision_id",
        "AND z.activity_id=NEW.id",
    )
    replace(
        "pta_validate_activity_closure",
        "AND (d.approved_revision_id=NEW.approved_revision_id OR NEW.effective_spending_amount IS NOT NULL);",
        "AND (d.activity_id=NEW.id OR NEW.effective_spending_amount IS NOT NULL);",
    )
    replace(
        "pta_validate_activity_closure",
        "d.approved_revision_id=NEW.approved_revision_id",
        "d.activity_id=NEW.id",
    )


def downgrade() -> None:
    raise RuntimeError("Downgrade is not supported for the cross-year transfer rule")
