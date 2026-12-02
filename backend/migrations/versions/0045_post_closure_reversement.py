# ruff: noqa: E501
"""Allow exact Reversement after Activity closure.

Revision ID: 0045_post_closure_reversement
Revises: 0044_subtask_progress
"""

from alembic import op

revision = "0045_post_closure_reversement"
down_revision = "0044_subtask_progress"
branch_labels = None
depends_on = None


_ZERO_BRANCH = """
        IF spent=0 THEN
          SELECT z.id INTO zero_id FROM pta_zero_spending_declaration z
           WHERE z.activity_id=NEW.id
             AND z.approved_revision_id=NEW.approved_revision_id
             AND z.state='approved' AND z.snapshot->>'total'='0'
             AND jsonb_array_length(z.snapshot->'operations')=operation_count
             AND (SELECT count(DISTINCT fact->>'id')
                    FROM jsonb_array_elements(z.snapshot->'operations') fact)=operation_count
             AND NOT EXISTS (
               SELECT 1 FROM jsonb_array_elements(z.snapshot->'operations') fact
                WHERE fact->>'actual_spent' IS DISTINCT FROM '0'
                   OR fact->>'execution_completed' IS DISTINCT FROM 'true'
                   OR NOT EXISTS (
                     SELECT 1 FROM pta_operation o
                      WHERE o.activity_id=NEW.id AND o.removed_at IS NULL
                        AND o.id=fact->>'id' AND o.actual_spent=0
                        AND o.execution_completed
                   )
             )
           LIMIT 1;
          IF zero_id IS NULL THEN
            RAISE EXCEPTION 'Invalid zero-spending closure';
          END IF;
          RETURN NEW;
        END IF;
"""


def _closure_function(*, require_reversement: bool, allow_version_append: bool) -> str:
    closed_guard = (
        """
      IF OLD.state='closed' AND NEW IS DISTINCT FROM OLD
         AND (to_jsonb(NEW)-'version'-'updated_at')
             IS DISTINCT FROM (to_jsonb(OLD)-'version'-'updated_at') THEN
        RAISE EXCEPTION 'Closed Activity is immutable';
      END IF;
      IF OLD.state='closed' AND NEW IS DISTINCT FROM OLD
         AND (NEW.version<>OLD.version+1 OR NEW.updated_at<OLD.updated_at) THEN
        RAISE EXCEPTION 'Invalid closed Activity version';
      END IF;
        """
        if allow_version_append
        else """
      IF OLD.state='closed' AND NEW IS DISTINCT FROM OLD THEN
        RAISE EXCEPTION 'Closed Activity is immutable';
      END IF;
        """
    )
    reversement_guard = (
        """
        IF NEW.allocation-spent>0 THEN
          SELECT r.amount INTO returned FROM pta_reversement_declaration r
           JOIN pta_virement_request v ON v.id=r.request_id
           JOIN pta_virement_confirmation c ON c.id=r.confirmation_id
          WHERE v.activity_id=NEW.id AND v.state='approved'
            AND c.revision=(
              SELECT max(latest.revision)
                FROM pta_virement_confirmation latest
               WHERE latest.request_id=v.id
            )
          ORDER BY r.recorded_at DESC,r.id DESC LIMIT 1;
          IF returned IS NULL OR returned<>NEW.allocation-spent THEN
            RAISE EXCEPTION 'Invalid closure reversement';
          END IF;
        END IF;
        """
        if require_reversement
        else ""
    )
    return f"""
    CREATE OR REPLACE FUNCTION pta_validate_activity_closure() RETURNS trigger
    LANGUAGE plpgsql AS $$ DECLARE
      operation_count integer; snapshot_count integer; spent bigint;
      source_amount bigint; virement_amount bigint; returned bigint;
      zero_id varchar(36);
    BEGIN
      {closed_guard}
      IF NEW.state='closed' AND OLD.state<>'closed' THEN
        IF OLD.state<>'approved' OR NEW.closed_at IS NULL OR NEW.closed_by_id IS NULL
           OR NEW.current_revision_id<>NEW.approved_revision_id
           OR NEW.amendment_id IS NOT NULL OR NEW.withdrawal_id IS NOT NULL
           OR NEW.transfer_id IS NOT NULL
           OR NOT EXISTS (
             SELECT 1 FROM pta_project p
              WHERE p.id=NEW.request_project_id AND p.state='active'
           ) THEN
          RAISE EXCEPTION 'Invalid Activity closure';
        END IF;
        SELECT count(*),sum(o.actual_spent) INTO operation_count,spent
          FROM pta_operation o WHERE o.activity_id=NEW.id AND o.removed_at IS NULL
           AND o.execution_started_at IS NOT NULL AND o.execution_completed
           AND o.actual_spent IS NOT NULL;
        SELECT jsonb_array_length(r.snapshot->'operations') INTO snapshot_count
          FROM pta_activity_revision r WHERE r.id=NEW.approved_revision_id
           AND r.activity_id=NEW.id;
        IF operation_count=0 OR operation_count<>snapshot_count OR spent<0
           OR spent>NEW.allocation OR EXISTS (
             SELECT 1 FROM pta_operation o WHERE o.activity_id=NEW.id
              AND o.removed_at IS NULL AND (o.execution_started_at IS NULL
                OR NOT o.execution_completed OR o.actual_spent IS NULL)
           ) OR EXISTS (
             SELECT 1 FROM pta_activity_revision r,
               jsonb_array_elements(r.snapshot->'operations') fact
              WHERE r.id=NEW.approved_revision_id AND NOT EXISTS (
                SELECT 1 FROM pta_operation o WHERE o.activity_id=NEW.id
                 AND o.removed_at IS NULL AND o.id=fact->>'id')
           ) OR EXISTS (
             SELECT 1 FROM pta_operation o WHERE o.activity_id=NEW.id
              AND o.removed_at IS NULL AND NOT EXISTS (
                SELECT 1 FROM pta_activity_revision r,
                  jsonb_array_elements(r.snapshot->'operations') fact
                 WHERE r.id=NEW.approved_revision_id AND fact->>'id'=o.id)
           ) THEN
          RAISE EXCEPTION 'Incomplete Activity closure';
        END IF;
        {_ZERO_BRANCH}
        SELECT coalesce(sum(d.amount),0) INTO source_amount
          FROM pta_disbursement_request d WHERE d.activity_id=NEW.id
           AND d.state='approved'
           AND d.approved_revision_id=NEW.approved_revision_id;
        IF source_amount<>spent OR EXISTS (
          SELECT 1 FROM pta_disbursement_request d WHERE d.activity_id=NEW.id
           AND d.state IN ('submitted','prevalidated')
        ) THEN
          RAISE EXCEPTION 'Invalid closure disbursement';
        END IF;
        SELECT coalesce(sum(v.amount),0) INTO virement_amount
          FROM pta_virement_request v
         WHERE v.activity_id=NEW.id AND v.state='approved'
           AND EXISTS (
             SELECT 1 FROM pta_disbursement_request d
              WHERE d.id=v.disbursement_request_id AND d.activity_id=NEW.id
                AND d.state='approved'
                AND d.approved_revision_id=NEW.approved_revision_id
           );
        IF virement_amount<>source_amount OR EXISTS (
          SELECT 1 FROM pta_virement_request v WHERE v.activity_id=NEW.id
           AND v.state IN ('submitted','prevalidated')
        ) OR EXISTS (
          SELECT 1 FROM pta_virement_request v
           WHERE v.activity_id=NEW.id AND v.state='approved'
             AND NOT EXISTS (
               SELECT 1 FROM pta_virement_confirmation c
                WHERE c.request_id=v.id AND c.amount=v.amount
                  AND c.revision=(
                    SELECT max(latest.revision)
                      FROM pta_virement_confirmation latest
                     WHERE latest.request_id=v.id
                  )
             )
        ) THEN
          RAISE EXCEPTION 'Invalid closure virement';
        END IF;
        {reversement_guard}
      END IF;
      RETURN NEW;
    END $$;
    """


def _closed_financial_guard(*, allow_reversement_insert: bool) -> str:
    exception = (
        "IF TG_TABLE_NAME='pta_reversement_declaration' AND TG_OP='INSERT' THEN RETURN NEW; END IF;"
        if allow_reversement_insert
        else ""
    )
    return f"""
    CREATE OR REPLACE FUNCTION pta_reject_closed_financial_change() RETURNS trigger
    LANGUAGE plpgsql AS $$ DECLARE activity_key varchar(36); BEGIN
      activity_key:=CASE WHEN TG_OP='DELETE' THEN OLD.activity_id ELSE NEW.activity_id END;
      IF EXISTS (SELECT 1 FROM pta_activity a
                  WHERE a.id=activity_key AND a.state='closed') THEN
        {exception}
        RAISE EXCEPTION 'Closed Activity settlement is immutable';
      END IF;
      RETURN CASE WHEN TG_OP='DELETE' THEN OLD ELSE NEW END;
    END $$;
    """


def upgrade() -> None:
    op.execute(_closure_function(require_reversement=False, allow_version_append=True))
    op.execute(_closed_financial_guard(allow_reversement_insert=True))


def downgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (
            SELECT 1 FROM pta_activity a
             JOIN pta_activity_revision ar ON ar.id=a.approved_revision_id
            WHERE a.state='closed'
              AND (ar.snapshot->>'allocation')::bigint > (
                SELECT coalesce(sum(o.actual_spent),0)
                  FROM pta_operation o
                 WHERE o.activity_id=a.id AND o.removed_at IS NULL
              )
              AND NOT EXISTS (
                SELECT 1 FROM pta_reversement_declaration r
                 WHERE r.activity_id=a.id
              )
          ) OR EXISTS (
            SELECT 1 FROM pta_reversement_declaration r
             JOIN pta_activity a ON a.id=r.activity_id
            WHERE a.state='closed' AND r.recorded_at>a.closed_at
          ) THEN
            RAISE EXCEPTION
              'Refusing to restore closure-before-Reversement ordering';
          END IF;
        END $$;
        """
    )
    op.execute(_closed_financial_guard(allow_reversement_insert=False))
    op.execute(_closure_function(require_reversement=True, allow_version_append=False))
