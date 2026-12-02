"""Permit only reviewed corrections to cancel an untransferred approved virement."""

# SQL is kept close to the historical trigger definition for auditability.
# ruff: noqa: E501

from alembic import op

revision = "0050_virement_correction"
down_revision = "0049_expense_original"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION pta_preserve_virement() RETURNS trigger
        LANGUAGE plpgsql AS $func$
        DECLARE approval_time timestamptz; source_exclusions jsonb; source_amount bigint;
          approved_total bigint;
        BEGIN
          IF TG_TABLE_NAME='pta_virement_decision' THEN
            RAISE EXCEPTION 'Virement decisions are immutable';
          END IF;
          IF TG_OP='INSERT' THEN
            SELECT d.decided_at,
                   COALESCE(r.snapshot->'excluded_reviewer_ids','[]'::jsonb), r.amount
              INTO approval_time,source_exclusions,source_amount
              FROM pta_disbursement_request r
              JOIN pta_disbursement_decision d ON d.request_id=r.id
             WHERE r.id=NEW.disbursement_request_id AND r.activity_id=NEW.activity_id
               AND r.state='approved' AND d.stage='validator' AND d.outcome='approved';
            SELECT coalesce(sum(v.amount),0) INTO approved_total
              FROM pta_virement_request v
             WHERE v.disbursement_request_id=NEW.disbursement_request_id
               AND v.state='approved';
            IF NEW.state<>'submitted' OR approval_time IS NULL
               OR approval_time>=NEW.submitted_at
               OR approved_total+NEW.amount>source_amount
               OR jsonb_typeof(source_exclusions)<>'array'
               OR NOT (NEW.excluded_reviewer_ids @> source_exclusions)
               OR NOT (NEW.excluded_reviewer_ids @> jsonb_build_array(NEW.submitter_id))
               OR EXISTS (SELECT 1 FROM pta_activity_contributor c
                           WHERE c.activity_id=NEW.activity_id AND c.kind='content'
                             AND NOT (NEW.excluded_reviewer_ids @> jsonb_build_array(c.user_id)))
               OR EXISTS (SELECT 1 FROM jsonb_array_elements(NEW.excluded_reviewer_ids) value
                           WHERE jsonb_typeof(value)<>'string') THEN
              RAISE EXCEPTION 'Invalid initial virement basis';
            END IF;
            RETURN NEW;
          END IF;
          IF TG_OP='DELETE' THEN RAISE EXCEPTION 'Virement requests are immutable'; END IF;
          IF NEW.id IS DISTINCT FROM OLD.id
             OR NEW.context_id IS DISTINCT FROM OLD.context_id
             OR NEW.activity_id IS DISTINCT FROM OLD.activity_id
             OR NEW.disbursement_request_id IS DISTINCT FROM OLD.disbursement_request_id
             OR NEW.amount IS DISTINCT FROM OLD.amount
             OR NEW.observation IS DISTINCT FROM OLD.observation
             OR NEW.attachment_name IS DISTINCT FROM OLD.attachment_name
             OR NEW.attachment_media_type IS DISTINCT FROM OLD.attachment_media_type
             OR NEW.attachment_size IS DISTINCT FROM OLD.attachment_size
             OR NEW.attachment_sha256 IS DISTINCT FROM OLD.attachment_sha256
             OR NEW.attachment_content IS DISTINCT FROM OLD.attachment_content
             OR NEW.excluded_reviewer_ids IS DISTINCT FROM OLD.excluded_reviewer_ids
             OR NEW.submitter_id IS DISTINCT FROM OLD.submitter_id
             OR NEW.submitted_at IS DISTINCT FROM OLD.submitted_at THEN
            RAISE EXCEPTION 'Virement basis is immutable';
          END IF;
          IF NEW.state IS DISTINCT FROM OLD.state AND NOT (
               (OLD.state='submitted' AND NEW.state IN ('prevalidated','returned','cancelled'))
            OR (OLD.state='prevalidated' AND NEW.state IN ('approved','returned','cancelled'))
            OR (OLD.state='approved' AND NEW.state='cancelled'
                AND NEW.cancellation_reason LIKE 'Correction:%'
                AND NOT EXISTS (SELECT 1 FROM pta_virement_confirmation c
                                WHERE c.request_id=OLD.id))
          ) THEN RAISE EXCEPTION 'Invalid virement transition'; END IF;
          IF OLD.state='cancelled' AND (
               NEW.cancelled_by_id IS DISTINCT FROM OLD.cancelled_by_id
            OR NEW.cancelled_at IS DISTINCT FROM OLD.cancelled_at
            OR NEW.cancellation_reason IS DISTINCT FROM OLD.cancellation_reason) THEN
            RAISE EXCEPTION 'Virement cancellation is immutable';
          END IF;
          RETURN NEW;
        END $func$;
        """
    )


def downgrade() -> None:
    raise RuntimeError("Controlled virement cancellation is irreversible")
