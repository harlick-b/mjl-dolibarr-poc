# ruff: noqa: E501
"""Allow Agents to cancel pending zero-spending declarations.

Revision ID: 0043_zero_spending_cancellation
Revises: 0042_zero_spending_closure
"""

import sqlalchemy as sa
from alembic import op

revision = "0043_zero_spending_cancellation"
down_revision = "0042_zero_spending_closure"
branch_labels = None
depends_on = None


def _preserve_function(*, allow_cancellation: bool) -> str:
    facts = ""
    transition = (
        "(OLD.state='submitted' AND NEW.state IN ('prevalidated','returned','cancelled')) OR "
        "(OLD.state='prevalidated' AND NEW.state IN ('approved','returned','cancelled'))"
        if allow_cancellation
        else "(OLD.state='submitted' AND NEW.state IN ('prevalidated','returned')) OR "
        "(OLD.state='prevalidated' AND NEW.state IN ('approved','returned'))"
    )
    cancellation_guard = (
        """
      IF NEW.state='cancelled' THEN
        IF OLD.state='cancelled' AND (
             NEW.cancelled_by_id IS DISTINCT FROM OLD.cancelled_by_id
             OR NEW.cancelled_at IS DISTINCT FROM OLD.cancelled_at
             OR NEW.cancellation_reason IS DISTINCT FROM OLD.cancellation_reason) THEN
          RAISE EXCEPTION 'Zero-spending cancellation facts are immutable';
        END IF;
        IF OLD.state NOT IN ('submitted','prevalidated')
           OR NEW.cancelled_by_id IS NULL OR NEW.cancelled_at IS NULL
           OR NEW.cancellation_reason IS NULL
           OR length(btrim(NEW.cancellation_reason)) NOT BETWEEN 1 AND 4000 THEN
          RAISE EXCEPTION 'Invalid zero-spending cancellation';
        END IF;
      ELSIF NEW.cancelled_by_id IS NOT NULL OR NEW.cancelled_at IS NOT NULL
            OR NEW.cancellation_reason IS NOT NULL THEN
        RAISE EXCEPTION 'Invalid zero-spending cancellation facts';
      END IF;
        """
        if allow_cancellation
        else ""
    )
    return f"""
    CREATE OR REPLACE FUNCTION pta_preserve_zero_spending() RETURNS trigger
    LANGUAGE plpgsql AS $$ BEGIN
      IF TG_TABLE_NAME='pta_zero_spending_decision' THEN
        RAISE EXCEPTION 'Zero-spending decisions are immutable';
      END IF;
      IF TG_OP='INSERT' THEN
        IF NEW.state<>'submitted'
           OR jsonb_typeof(NEW.snapshot) IS DISTINCT FROM 'object'
           OR NEW.snapshot->>'total' IS DISTINCT FROM '0'
           OR jsonb_typeof(NEW.snapshot->'operations') IS DISTINCT FROM 'array'
           OR EXISTS (SELECT 1 FROM jsonb_array_elements(NEW.snapshot->'operations') x
             WHERE jsonb_typeof(x) IS DISTINCT FROM 'object'
                OR coalesce(x->>'id','')=''
                OR coalesce(x->>'approved_allocation','') !~ '^[0-9]+$'
                OR x->>'actual_spent' IS DISTINCT FROM '0'
                OR x->>'execution_completed' IS DISTINCT FROM 'true')
           OR (SELECT count(*) FROM jsonb_array_elements(NEW.snapshot->'operations'))
              <> (SELECT count(DISTINCT x->>'id') FROM jsonb_array_elements(NEW.snapshot->'operations') x)
           OR NOT EXISTS (SELECT 1 FROM pta_activity a
               WHERE a.id=NEW.activity_id AND a.state='approved'
                 AND a.approved_revision_id=NEW.approved_revision_id)
           OR EXISTS (
             SELECT 1 FROM jsonb_array_elements(NEW.snapshot->'operations') x
             WHERE NOT EXISTS (
               SELECT 1 FROM pta_activity_revision r,
                 jsonb_array_elements(r.snapshot->'operations') fact
               WHERE r.id=NEW.approved_revision_id AND r.activity_id=NEW.activity_id
                 AND fact->>'id'=x->>'id'
                 AND fact->>'allocation'=x->>'approved_allocation')
                OR NOT EXISTS (
                  SELECT 1 FROM pta_operation o WHERE o.activity_id=NEW.activity_id
                    AND o.id=x->>'id' AND o.removed_at IS NULL
                    AND o.execution_started_at IS NOT NULL
                    AND o.execution_completed AND o.actual_spent=0))
           OR EXISTS (
             SELECT 1 FROM pta_activity_revision r,
               jsonb_array_elements(r.snapshot->'operations') fact
             WHERE r.id=NEW.approved_revision_id AND r.activity_id=NEW.activity_id
               AND NOT EXISTS (SELECT 1 FROM jsonb_array_elements(NEW.snapshot->'operations') x
                 WHERE x->>'id'=fact->>'id'))
           OR EXISTS (
             SELECT 1 FROM pta_operation o WHERE o.activity_id=NEW.activity_id
               AND o.removed_at IS NULL
               AND NOT EXISTS (SELECT 1 FROM jsonb_array_elements(NEW.snapshot->'operations') x
                 WHERE x->>'id'=o.id)) THEN
          RAISE EXCEPTION 'Invalid initial zero-spending basis';
        END IF;
        RETURN NEW;
      END IF;
      IF TG_OP='DELETE' THEN RAISE EXCEPTION 'Zero-spending declarations are immutable'; END IF;
      IF NEW.id IS DISTINCT FROM OLD.id OR NEW.context_id IS DISTINCT FROM OLD.context_id
         OR NEW.activity_id IS DISTINCT FROM OLD.activity_id
         OR NEW.approved_revision_id IS DISTINCT FROM OLD.approved_revision_id
         OR NEW.snapshot IS DISTINCT FROM OLD.snapshot OR NEW.reason IS DISTINCT FROM OLD.reason
         OR NEW.submitter_id IS DISTINCT FROM OLD.submitter_id
         OR NEW.submitted_at IS DISTINCT FROM OLD.submitted_at {facts} THEN
        RAISE EXCEPTION 'Zero-spending basis is immutable';
      END IF;
      {cancellation_guard}
      IF NEW.state IS DISTINCT FROM OLD.state AND NOT (
        {transition}) THEN
        RAISE EXCEPTION 'Invalid zero-spending transition';
      END IF;
      RETURN NEW;
    END $$;
    """


def _state_function(*, allow_cancellation: bool) -> str:
    cancelled = (
        "OR (declaration_state='cancelled' AND NOT "
        "(supervisors IN (0,1) AND validators=0 AND returns=0))"
        if allow_cancellation
        else ""
    )
    return f"""
    CREATE OR REPLACE FUNCTION pta_validate_zero_spending_state() RETURNS trigger
    LANGUAGE plpgsql AS $$ DECLARE
      declaration_key text; declaration_state text; supervisors integer;
      validators integer; returns integer; supervisor_actor text; validator_actor text;
    BEGIN
      IF TG_TABLE_NAME='pta_zero_spending_declaration' THEN
        declaration_key := NEW.id;
      ELSE
        declaration_key := NEW.declaration_id;
      END IF;
      SELECT state INTO declaration_state FROM pta_zero_spending_declaration WHERE id=declaration_key;
      IF declaration_state IS NULL THEN RETURN NULL; END IF;
      SELECT count(*) FILTER (WHERE stage='supervisor' AND outcome='prevalidated'),
        count(*) FILTER (WHERE stage='validator' AND outcome='approved'),
        count(*) FILTER (WHERE outcome='returned'),
        max(actor_id) FILTER (WHERE stage='supervisor' AND outcome='prevalidated'),
        max(actor_id) FILTER (WHERE stage='validator')
      INTO supervisors,validators,returns,supervisor_actor,validator_actor
      FROM pta_zero_spending_decision WHERE declaration_id=declaration_key;
      IF (declaration_state='submitted' AND supervisors+validators+returns<>0)
         OR (declaration_state='prevalidated' AND NOT (supervisors=1 AND validators=0 AND returns=0))
         OR (declaration_state='approved' AND NOT (supervisors=1 AND validators=1 AND returns=0 AND supervisor_actor<>validator_actor))
         OR (declaration_state='returned' AND NOT (returns=1 AND validators=0 AND supervisors IN (0,1)))
         {cancelled}
         OR EXISTS (SELECT 1 FROM pta_zero_spending_decision d JOIN pta_zero_spending_declaration z ON z.id=d.declaration_id
           WHERE d.declaration_id=declaration_key AND d.decided_at<z.submitted_at) THEN
        RAISE EXCEPTION 'Zero-spending state and decisions disagree';
      END IF;
      IF EXISTS (
        SELECT 1 FROM pta_zero_spending_decision validator
        LEFT JOIN pta_zero_spending_decision supervisor
          ON supervisor.declaration_id=validator.declaration_id
         AND supervisor.id=validator.prevalidation_decision_id
         AND supervisor.stage='supervisor' AND supervisor.outcome='prevalidated'
        WHERE validator.declaration_id=declaration_key
          AND validator.stage='validator' AND validator.outcome='approved'
          AND (supervisor.id IS NULL OR supervisor.actor_id=validator.actor_id
               OR supervisor.decided_at>validator.decided_at)
      ) OR EXISTS (
        SELECT 1 FROM pta_zero_spending_decision validator
        LEFT JOIN pta_zero_spending_decision supervisor
          ON supervisor.declaration_id=validator.declaration_id
         AND supervisor.stage='supervisor' AND supervisor.outcome='prevalidated'
        WHERE validator.declaration_id=declaration_key
          AND validator.stage='validator' AND validator.outcome='returned'
          AND (supervisor.id IS NULL OR supervisor.decided_at>validator.decided_at)
      ) THEN
        RAISE EXCEPTION 'Zero-spending state and decisions disagree';
      END IF;
      RETURN NULL;
    END $$;
    """


def upgrade() -> None:
    op.add_column(
        "pta_zero_spending_declaration",
        sa.Column("cancelled_by_id", sa.String(36), nullable=True),
    )
    op.add_column(
        "pta_zero_spending_declaration",
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "pta_zero_spending_declaration",
        sa.Column("cancellation_reason", sa.String(4000), nullable=True),
    )
    op.create_foreign_key(
        "zero_spending_cancelled_by",
        "pta_zero_spending_declaration",
        "auth_user",
        ["cancelled_by_id"],
        ["id"],
    )
    op.drop_constraint(
        "zero_spending_state_allowed", "pta_zero_spending_declaration", type_="check"
    )
    op.create_check_constraint(
        "zero_spending_state_allowed",
        "pta_zero_spending_declaration",
        "state IN ('submitted','prevalidated','returned','approved','cancelled')",
    )
    op.create_check_constraint(
        "zero_spending_cancellation_facts",
        "pta_zero_spending_declaration",
        "(state='cancelled' AND cancelled_by_id IS NOT NULL AND cancelled_at IS NOT NULL "
        "AND cancellation_reason IS NOT NULL AND length(btrim(cancellation_reason)) "
        "BETWEEN 1 AND 4000) OR (state<>'cancelled' AND cancelled_by_id IS NULL "
        "AND cancelled_at IS NULL AND cancellation_reason IS NULL)",
    )
    op.drop_index(
        "zero_spending_one_current_per_activity",
        table_name="pta_zero_spending_declaration",
    )
    op.create_index(
        "zero_spending_one_current_per_activity",
        "pta_zero_spending_declaration",
        ["activity_id"],
        unique=True,
        postgresql_where=sa.text("state NOT IN ('returned','cancelled')"),
    )
    op.execute(_preserve_function(allow_cancellation=True))
    op.execute(_state_function(allow_cancellation=True))


def downgrade() -> None:
    op.execute("""
    DO $$ BEGIN
      IF EXISTS (SELECT 1 FROM pta_zero_spending_declaration WHERE state='cancelled') THEN
        RAISE EXCEPTION 'Cannot downgrade while cancelled zero-spending declarations exist';
      END IF;
    END $$;
    """)
    op.execute(_preserve_function(allow_cancellation=False))
    op.execute(_state_function(allow_cancellation=False))
    op.drop_index(
        "zero_spending_one_current_per_activity",
        table_name="pta_zero_spending_declaration",
    )
    op.create_index(
        "zero_spending_one_current_per_activity",
        "pta_zero_spending_declaration",
        ["activity_id"],
        unique=True,
        postgresql_where=sa.text("state <> 'returned'"),
    )
    op.drop_constraint(
        "zero_spending_cancellation_facts",
        "pta_zero_spending_declaration",
        type_="check",
    )
    op.drop_constraint(
        "zero_spending_state_allowed", "pta_zero_spending_declaration", type_="check"
    )
    op.create_check_constraint(
        "zero_spending_state_allowed",
        "pta_zero_spending_declaration",
        "state IN ('submitted','prevalidated','returned','approved')",
    )
    op.drop_constraint(
        "zero_spending_cancelled_by",
        "pta_zero_spending_declaration",
        type_="foreignkey",
    )
    op.drop_column("pta_zero_spending_declaration", "cancellation_reason")
    op.drop_column("pta_zero_spending_declaration", "cancelled_at")
    op.drop_column("pta_zero_spending_declaration", "cancelled_by_id")
