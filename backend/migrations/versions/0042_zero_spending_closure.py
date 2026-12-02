"""Allow verified zero-spending Activity closure.

Revision ID: 0042_zero_spending_closure
Revises: 0041_reviewer_finance
"""

from alembic import op

revision = "0042_zero_spending_closure"
down_revision = "0041_reviewer_finance"
branch_labels = None
depends_on = None


def _install(*, allow_zero_spending: bool) -> None:
    spent_guard = "spent<0" if allow_zero_spending else "spent<=0"
    zero_branch = (
        """
        IF spent=0 THEN
          IF NOT EXISTS (
            SELECT 1 FROM pta_zero_spending_declaration z
             WHERE z.activity_id=NEW.id
               AND z.approved_revision_id=NEW.approved_revision_id
               AND z.state='approved' AND z.snapshot->>'total'='0'
               AND jsonb_array_length(z.snapshot->'operations')=operation_count
               AND (SELECT count(DISTINCT fact->>'id')
                      FROM jsonb_array_elements(
                        z.snapshot->'operations'
                      ) fact)=operation_count
               AND NOT EXISTS (
                 SELECT 1 FROM jsonb_array_elements(z.snapshot->'operations') fact
                  WHERE fact->>'actual_spent' IS DISTINCT FROM '0'
                     OR fact->>'execution_completed' IS DISTINCT FROM 'true'
                     OR NOT EXISTS (SELECT 1 FROM pta_operation o
                                     WHERE o.activity_id=NEW.id
                                       AND o.removed_at IS NULL
                                       AND o.id=fact->>'id' AND o.actual_spent=0
                                       AND o.execution_completed))
          ) THEN RAISE EXCEPTION 'Invalid zero-spending closure'; END IF;
          RETURN NEW;
        END IF;
        """
        if allow_zero_spending
        else ""
    )
    op.execute(
        f"""
        CREATE OR REPLACE FUNCTION pta_validate_activity_closure() RETURNS trigger
        LANGUAGE plpgsql AS $$ DECLARE
          operation_count integer; snapshot_count integer; spent bigint;
          source_amount bigint; virement_amount bigint; returned bigint;
        BEGIN
          IF OLD.state='closed' AND NEW IS DISTINCT FROM OLD THEN
            RAISE EXCEPTION 'Closed Activity is immutable';
          END IF;
          IF NEW.state='closed' AND OLD.state<>'closed' THEN
            IF OLD.state<>'approved' OR NEW.closed_at IS NULL
               OR NEW.closed_by_id IS NULL
               OR NEW.current_revision_id<>NEW.approved_revision_id
               OR NEW.amendment_id IS NOT NULL OR NEW.withdrawal_id IS NOT NULL
               OR NEW.transfer_id IS NOT NULL
               OR NOT EXISTS (SELECT 1 FROM pta_project p
                                WHERE p.id=NEW.request_project_id
                                  AND p.state='active') THEN
              RAISE EXCEPTION 'Invalid Activity closure';
            END IF;
            SELECT count(*),sum(o.actual_spent) INTO operation_count,spent
              FROM pta_operation o WHERE o.activity_id=NEW.id
               AND o.removed_at IS NULL AND o.execution_started_at IS NOT NULL
               AND o.execution_completed AND o.actual_spent IS NOT NULL;
            SELECT jsonb_array_length(r.snapshot->'operations') INTO snapshot_count
              FROM pta_activity_revision r WHERE r.id=NEW.approved_revision_id
               AND r.activity_id=NEW.id;
            IF operation_count=0 OR operation_count<>snapshot_count OR {spent_guard}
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
               ) THEN RAISE EXCEPTION 'Incomplete Activity closure'; END IF;
            {zero_branch}
            SELECT coalesce(sum(d.amount),0) INTO source_amount
              FROM pta_disbursement_request d WHERE d.activity_id=NEW.id
               AND d.state='approved'
               AND d.approved_revision_id=NEW.approved_revision_id;
            IF source_amount<>spent OR EXISTS (
              SELECT 1 FROM pta_disbursement_request d WHERE d.activity_id=NEW.id
               AND d.state IN ('submitted','prevalidated')
            ) THEN RAISE EXCEPTION 'Invalid closure disbursement'; END IF;
            SELECT coalesce(sum(v.amount),0) INTO virement_amount
              FROM pta_virement_request v
             WHERE v.activity_id=NEW.id AND v.state='approved'
               AND EXISTS (SELECT 1 FROM pta_disbursement_request d
                            WHERE d.id=v.disbursement_request_id
                              AND d.activity_id=NEW.id AND d.state='approved'
                              AND d.approved_revision_id=NEW.approved_revision_id);
            IF virement_amount<>source_amount OR EXISTS (
              SELECT 1 FROM pta_virement_request v WHERE v.activity_id=NEW.id
               AND v.state IN ('submitted','prevalidated')
            ) OR EXISTS (
              SELECT 1 FROM pta_virement_request v
               WHERE v.activity_id=NEW.id AND v.state='approved'
                 AND NOT EXISTS (
                   SELECT 1 FROM pta_virement_confirmation c
                    WHERE c.request_id=v.id AND c.amount=v.amount
                      AND c.revision=(SELECT max(latest.revision)
                                      FROM pta_virement_confirmation latest
                                      WHERE latest.request_id=v.id)
                 )
            ) THEN RAISE EXCEPTION 'Invalid closure virement'; END IF;
            IF NEW.allocation-spent>0 THEN
              SELECT r.amount INTO returned FROM pta_reversement_declaration r
               JOIN pta_virement_request v ON v.id=r.request_id
               JOIN pta_virement_confirmation c ON c.id=r.confirmation_id
              WHERE v.activity_id=NEW.id AND v.state='approved'
                AND c.revision=(SELECT max(latest.revision)
                                  FROM pta_virement_confirmation latest
                                 WHERE latest.request_id=v.id)
              ORDER BY r.recorded_at DESC,r.id DESC LIMIT 1;
              IF returned IS NULL OR returned<>NEW.allocation-spent THEN
                RAISE EXCEPTION 'Invalid closure reversement';
              END IF;
            END IF;
          END IF;
          RETURN NEW;
        END $$;
        """
    )


def upgrade() -> None:
    _install(allow_zero_spending=True)


def downgrade() -> None:
    op.execute(
        """
        DO $$ BEGIN
          IF EXISTS (
            SELECT 1 FROM pta_activity a
            JOIN pta_zero_spending_declaration z ON z.activity_id=a.id
             AND z.approved_revision_id=a.approved_revision_id
             AND z.state='approved'
            WHERE a.state='closed'
          ) THEN
            RAISE EXCEPTION
              'Refusing destructive zero-spending closure downgrade';
          END IF;
        END $$;
        """
    )
    _install(allow_zero_spending=False)
