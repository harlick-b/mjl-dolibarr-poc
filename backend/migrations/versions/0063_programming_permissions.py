"""Separate programming review stage from the actor's historical role."""

import sqlalchemy as sa
from alembic import op

revision = "0063_programming_permissions"
down_revision = "0062_permission_foundation"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint(
        "decision_stage_role_outcome", "pta_activity_revision_decision", type_="check"
    )
    op.create_check_constraint(
        "decision_stage_role_outcome",
        "pta_activity_revision_decision",
        "length(btrim(actor_role)) > 0 AND "
        "((stage = 'supervisor' AND outcome IN ('prevalidated','returned')) "
        "OR (stage = 'validator' AND outcome IN ('approved','returned')))",
    )
    op.drop_constraint(
        "contribution_kind_allowed", "pta_activity_contributor", type_="check"
    )
    op.create_check_constraint(
        "contribution_kind_allowed",
        "pta_activity_contributor",
        "kind IN ('content','supervisor_creation','validator_creation',"
        "'brief_creation')",
    )


def downgrade():
    db = op.get_bind()
    if db.scalar(
        sa.text(
            "SELECT EXISTS(SELECT 1 FROM pta_activity_contributor WHERE "
            "kind='brief_creation') OR EXISTS(SELECT 1 FROM "
            "pta_activity_revision_decision WHERE "
            "(stage='supervisor' AND actor_role <> "
            "'AGENT_VERIFICATEUR') OR "
            "(stage='validator' AND "
            "actor_role <> 'VALIDATEUR_DEFINITIF'))"
        )
    ):
        raise RuntimeError("Cannot discard permission-based programming evidence")
    op.drop_constraint(
        "decision_stage_role_outcome", "pta_activity_revision_decision", type_="check"
    )
    op.create_check_constraint(
        "decision_stage_role_outcome",
        "pta_activity_revision_decision",
        "(stage = 'supervisor' AND outcome IN ('prevalidated','returned') AND "
        "actor_role = 'AGENT_VERIFICATEUR') OR "
        "(stage = 'validator' AND outcome IN ('approved','returned') AND "
        "actor_role = 'VALIDATEUR_DEFINITIF')",
    )
    op.drop_constraint(
        "contribution_kind_allowed", "pta_activity_contributor", type_="check"
    )
    op.create_check_constraint(
        "contribution_kind_allowed",
        "pta_activity_contributor",
        "kind IN ('content','supervisor_creation','validator_creation')",
    )
