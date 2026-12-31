"""Preserve historical actor roles independently of financial review stages."""

import sqlalchemy as sa
from alembic import op

revision = "0064_financial_permissions"
down_revision = "0063_programming_permissions"
branch_labels = None
depends_on = None
KINDS = ("funding", "disbursement", "virement", "reversement", "zero_spending")
STAGES = (
    "((stage='supervisor' AND outcome IN ('prevalidated','returned')) OR "
    "(stage='validator' AND outcome IN ('approved','returned')))"
)
LEGACY = (
    "(stage='supervisor' AND outcome IN ('prevalidated','returned') AND "
    "actor_role='AGENT_VERIFICATEUR') OR "
    "(stage='validator' AND outcome IN ('approved','returned') AND "
    "actor_role='VALIDATEUR_DEFINITIF')"
)


def upgrade():
    for kind in KINDS:
        table = f"pta_{kind}_decision"
        name = f"{kind}_decision_role_allowed"
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(
            name, table, "length(btrim(actor_role)) > 0 AND " + STAGES
        )


def downgrade():
    db = op.get_bind()
    for kind in KINDS:
        if db.scalar(
            sa.text(
                f"SELECT EXISTS(SELECT 1 FROM pta_{kind}_decision WHERE NOT ({LEGACY}))"
            )
        ):
            raise RuntimeError("Cannot discard permission-based financial evidence")
    for kind in KINDS:
        table = f"pta_{kind}_decision"
        name = f"{kind}_decision_role_allowed"
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(name, table, LEGACY)
