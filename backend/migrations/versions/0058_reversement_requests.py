"""Add reviewed reversement requests."""

import sqlalchemy as sa
from alembic import op

revision = "0058_reversement_requests"
down_revision = "0057_project_supervisors"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint(
        "financial_workflow_notification_request_kind_allowed",
        "pta_financial_workflow_notification",
        type_="check",
    )
    op.create_check_constraint(
        "financial_workflow_notification_request_kind_allowed",
        "pta_financial_workflow_notification",
        "request_kind IN ("
        "'funding','disbursement','virement','zero_spending','reversement'"
        ")",
    )
    op.create_table(
        "pta_reversement_request",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("context_id", sa.String(3), nullable=False),
        sa.Column("activity_id", sa.String(36), nullable=False),
        sa.Column("approved_revision_id", sa.String(36), nullable=False),
        sa.Column("snapshot", sa.dialects.postgresql.JSONB, nullable=False),
        sa.Column("amount", sa.BigInteger, nullable=False),
        sa.Column("observation", sa.String(4000)),
        sa.Column("submitter_id", sa.String(36), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("state", sa.String(16), nullable=False, server_default="submitted"),
        sa.Column("cancelled_by_id", sa.String(36)),
        sa.Column("cancelled_at", sa.DateTime(timezone=True)),
        sa.Column("cancellation_reason", sa.String(4000)),
        sa.Column("attachment_name", sa.String(200)),
        sa.Column("attachment_media_type", sa.String(32)),
        sa.Column("attachment_size", sa.Integer),
        sa.Column("attachment_sha256", sa.String(64)),
        sa.Column("attachment_content", sa.LargeBinary),
        sa.ForeignKeyConstraint(
            ["context_id", "activity_id"],
            ["pta_activity.context_id", "pta_activity.id"],
        ),
        sa.ForeignKeyConstraint(
            ["activity_id", "approved_revision_id"],
            ["pta_activity_revision.activity_id", "pta_activity_revision.id"],
        ),
        sa.ForeignKeyConstraint(["submitter_id"], ["auth_user.id"]),
        sa.ForeignKeyConstraint(["cancelled_by_id"], ["auth_user.id"]),
        sa.CheckConstraint(
            "state IN ('submitted','prevalidated','returned','approved','cancelled')",
            name="reversement_request_state_allowed",
        ),
        sa.CheckConstraint("amount > 0", name="reversement_request_amount_positive"),
        sa.CheckConstraint(
            "octet_length(snapshot::text) <= 1048576",
            name="reversement_request_snapshot_bounded",
        ),
        sa.CheckConstraint(
            "(state='cancelled' AND cancelled_by_id IS NOT NULL AND "
            "cancelled_at IS NOT NULL AND cancellation_reason IS NOT NULL AND "
            "length(btrim(cancellation_reason)) BETWEEN 1 AND 4000) OR "
            "(state<>'cancelled' AND cancelled_by_id IS NULL AND "
            "cancelled_at IS NULL AND cancellation_reason IS NULL)",
            name="reversement_request_cancellation_facts",
        ),
        sa.CheckConstraint(
            "(attachment_name IS NULL AND attachment_media_type IS NULL AND "
            "attachment_size IS NULL AND attachment_sha256 IS NULL AND "
            "attachment_content IS NULL) OR (attachment_name IS NOT NULL AND "
            "attachment_media_type IS NOT NULL AND attachment_size > 0 AND "
            "attachment_size <= 20971520 AND attachment_sha256 IS NOT NULL AND "
            "attachment_content IS NOT NULL)",
            name="reversement_request_attachment_complete",
        ),
        sa.UniqueConstraint("activity_id", "id", name="reversement_request_scope"),
    )
    op.create_index(
        "reversement_request_one_open_per_activity",
        "pta_reversement_request",
        ["activity_id"],
        unique=True,
        postgresql_where=sa.text("state IN ('submitted','prevalidated')"),
    )
    op.create_table(
        "pta_reversement_decision",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("activity_id", sa.String(36), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("stage", sa.String(16), nullable=False),
        sa.Column("outcome", sa.String(16), nullable=False),
        sa.Column("actor_id", sa.String(36), nullable=False),
        sa.Column("actor_role", sa.String(32), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reason", sa.String(4000)),
        sa.Column("prevalidation_decision_id", sa.String(36)),
        sa.ForeignKeyConstraint(
            ["activity_id", "request_id"],
            ["pta_reversement_request.activity_id", "pta_reversement_request.id"],
        ),
        sa.ForeignKeyConstraint(["actor_id"], ["auth_user.id"]),
        sa.UniqueConstraint("request_id", "id", name="reversement_decision_scope"),
        sa.UniqueConstraint("request_id", "stage", name="reversement_decision_stage"),
        sa.CheckConstraint(
            "stage IN ('supervisor','validator')",
            name="reversement_decision_stage_allowed",
        ),
        sa.CheckConstraint(
            "outcome IN ('prevalidated','approved','returned')",
            name="reversement_decision_outcome_allowed",
        ),
        sa.CheckConstraint(
            "(stage='supervisor' AND outcome IN ('prevalidated','returned') AND "
            "actor_role='AGENT_VERIFICATEUR') OR (stage='validator' AND "
            "outcome IN ('approved','returned') AND "
            "actor_role='VALIDATEUR_DEFINITIF')",
            name="reversement_decision_role_allowed",
        ),
        sa.CheckConstraint(
            "(outcome='returned' AND reason IS NOT NULL AND "
            "length(btrim(reason)) BETWEEN 1 AND 4000) OR "
            "(outcome<>'returned' AND reason IS NULL)",
            name="reversement_decision_reason",
        ),
        sa.CheckConstraint(
            "(stage='validator' AND outcome='approved' AND "
            "prevalidation_decision_id IS NOT NULL) OR "
            "(NOT (stage='validator' AND outcome='approved') AND "
            "prevalidation_decision_id IS NULL)",
            name="reversement_prevalidation_reference",
        ),
    )
    op.create_foreign_key(
        "reversement_decision_prevalidation_fk",
        "pta_reversement_decision",
        "pta_reversement_decision",
        ["request_id", "prevalidation_decision_id"],
        ["request_id", "id"],
    )
    op.add_column(
        "pta_reversement_declaration",
        sa.Column("reversement_request_id", sa.String(36)),
    )
    op.create_foreign_key(
        "reversement_declaration_request_fk",
        "pta_reversement_declaration",
        "pta_reversement_request",
        ["activity_id", "reversement_request_id"],
        ["activity_id", "id"],
    )
    # Reuse the established two-stage decision consistency rules. Both request
    # types have the same state/decision columns, including cancellation history.
    state_guard = op.get_bind().scalar(
        sa.text(
            "SELECT pg_get_functiondef("
            "'pta_validate_disbursement_state()'::regprocedure)"
        )
    )
    op.execute(sa.text(state_guard.replace("disbursement", "reversement")))
    op.execute("""
    CREATE FUNCTION pta_preserve_reversement_request() RETURNS trigger
    LANGUAGE plpgsql AS $$ BEGIN
      IF TG_OP='DELETE' THEN
        RAISE EXCEPTION 'Reversement requests are immutable';
      END IF;
      IF TG_OP='INSERT' THEN
        IF NEW.state<>'submitted'
           OR NEW.amount IS DISTINCT FROM
             ((NEW.snapshot->>'allocation')::bigint-(NEW.snapshot->>'spending')::bigint)
           OR jsonb_typeof(NEW.snapshot->'excluded_reviewer_ids')
             IS DISTINCT FROM 'array'
           OR NOT EXISTS (SELECT 1 FROM pta_activity a WHERE a.id=NEW.activity_id
             AND a.state IN ('approved','closed') AND a.transfer_id IS NULL)
        THEN RAISE EXCEPTION 'Invalid reversement request basis'; END IF;
        RETURN NEW;
      END IF;
      IF (to_jsonb(NEW)-ARRAY[
           'state','cancelled_by_id','cancelled_at','cancellation_reason'])
         IS DISTINCT FROM
         (to_jsonb(OLD)-ARRAY[
           'state','cancelled_by_id','cancelled_at','cancellation_reason'])
      THEN RAISE EXCEPTION 'Reversement basis is immutable'; END IF;
      IF NEW.state IS DISTINCT FROM OLD.state AND NOT (
        (OLD.state='submitted' AND NEW.state IN ('prevalidated','returned','cancelled'))
        OR (OLD.state='prevalidated'
          AND NEW.state IN ('approved','returned','cancelled'))
      ) THEN RAISE EXCEPTION 'Invalid reversement transition'; END IF;
      IF OLD.state='cancelled' AND to_jsonb(NEW) IS DISTINCT FROM to_jsonb(OLD)
      THEN RAISE EXCEPTION 'Reversement cancellation is immutable'; END IF;
      RETURN NEW;
    END $$;
    CREATE FUNCTION pta_validate_reversement_reviewer() RETURNS trigger
    LANGUAGE plpgsql AS $$ BEGIN
      IF NOT EXISTS (
        SELECT 1 FROM pta_reversement_request r
        JOIN pta_activity a ON a.id=r.activity_id
        JOIN auth_user u ON u.id=NEW.actor_id
        WHERE r.id=NEW.request_id AND u.state='active' AND u.role=NEW.actor_role
          AND r.submitter_id<>NEW.actor_id
          AND NOT (r.snapshot->'excluded_reviewer_ids' ? NEW.actor_id)
          AND a.state IN ('approved','closed') AND a.transfer_id IS NULL
      ) THEN RAISE EXCEPTION 'Ineligible reversement reviewer'; END IF;
      RETURN NEW;
    END $$;
    CREATE TRIGGER reversement_request_immutable
      BEFORE INSERT OR UPDATE OR DELETE ON pta_reversement_request
      FOR EACH ROW EXECUTE FUNCTION pta_preserve_reversement_request();
    CREATE TRIGGER reversement_decision_immutable
      BEFORE UPDATE OR DELETE ON pta_reversement_decision
      FOR EACH ROW EXECUTE FUNCTION pta_reject_immutable();
    CREATE TRIGGER reversement_reviewer_eligible
      BEFORE INSERT ON pta_reversement_decision
      FOR EACH ROW EXECUTE FUNCTION pta_validate_reversement_reviewer();
    CREATE CONSTRAINT TRIGGER reversement_request_state_consistent
      AFTER INSERT OR UPDATE ON pta_reversement_request
      DEFERRABLE INITIALLY DEFERRED
      FOR EACH ROW EXECUTE FUNCTION pta_validate_reversement_state();
    CREATE CONSTRAINT TRIGGER reversement_decision_state_consistent
      AFTER INSERT OR UPDATE ON pta_reversement_decision
      DEFERRABLE INITIALLY DEFERRED
      FOR EACH ROW EXECUTE FUNCTION pta_validate_reversement_state();

    CREATE FUNCTION pta_validate_reversement_approval_link() RETURNS trigger
    LANGUAGE plpgsql AS $$ DECLARE
      previous pta_reversement_declaration%ROWTYPE;
    BEGIN
      SELECT * INTO previous FROM pta_reversement_declaration
        WHERE activity_id=NEW.activity_id ORDER BY revision DESC LIMIT 1;
      IF previous.id IS NOT NULL AND
         NEW.reversement_request_id IS DISTINCT FROM previous.reversement_request_id
      THEN RAISE EXCEPTION 'Reversement approval linkage is immutable'; END IF;
      IF NEW.reversement_request_id IS NULL THEN
        IF previous.id IS NULL OR previous.reversement_request_id IS NOT NULL
        THEN RAISE EXCEPTION 'Reversement approval required'; END IF;
        -- Corrections of pre-migration declarations keep their original lineage.
        RETURN NEW;
      END IF;
      IF NOT EXISTS (
        SELECT 1 FROM pta_reversement_request r
        JOIN pta_reversement_decision d ON d.request_id=r.id
          AND d.stage='validator' AND d.outcome='approved'
        WHERE r.id=NEW.reversement_request_id AND r.activity_id=NEW.activity_id
          AND r.state='approved' AND r.amount=NEW.amount
          AND d.decided_at<NEW.recorded_at
          AND NEW.return_date>=(d.decided_at AT TIME ZONE 'Africa/Porto-Novo')::date
      ) THEN RAISE EXCEPTION 'Invalid reversement approval linkage'; END IF;
      RETURN NEW;
    END $$;
    CREATE TRIGGER reversement_approval_link_valid
      BEFORE INSERT ON pta_reversement_declaration
      FOR EACH ROW EXECUTE FUNCTION pta_validate_reversement_approval_link();
    """)


def downgrade() -> None:
    raise RuntimeError("Refusing to discard reversement approval history")
