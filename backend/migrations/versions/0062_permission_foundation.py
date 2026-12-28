"""Seed the shared authorization baseline without enabling role administration."""

import sqlalchemy as sa
from alembic import op

revision = "0062_permission_foundation"
down_revision = "0061_application_access"
branch_labels = None
depends_on = None

# Frozen migration data; never import the evolving runtime catalogue here.
ROLES = [
    "ADMIN_PLATEFORME",
    "AGENT_SAISIE",
    "AGENT_VERIFICATEUR",
    "GARDE_DES_SCEAUX",
    "OBSERVATEUR",
    "PARTENAIRE",
    "VALIDATEUR_DEFINITIF",
]
GRANTS = [
    ("ADMIN_PLATEFORME", "history.business_global"),
    ("ADMIN_PLATEFORME", "accounts.read"),
    ("ADMIN_PLATEFORME", "accounts.manage"),
    ("ADMIN_PLATEFORME", "roles.manage"),
    ("ADMIN_PLATEFORME", "permissions.manage"),
    ("ADMIN_PLATEFORME", "accounts.link_partner"),
    ("ADMIN_PLATEFORME", "history.administration_read"),
    ("AGENT_SAISIE", "business.read"),
    ("AGENT_SAISIE", "category.create"),
    ("AGENT_SAISIE", "activity.create"),
    ("AGENT_SAISIE", "planning.edit"),
    ("AGENT_SAISIE", "planning.submit"),
    ("AGENT_SAISIE", "planning.amend"),
    ("AGENT_SAISIE", "planning.transfer"),
    ("AGENT_SAISIE", "planning.withdraw"),
    ("AGENT_SAISIE", "planning.cancel_request"),
    ("AGENT_SAISIE", "execution.progress"),
    ("AGENT_SAISIE", "expense.record"),
    ("AGENT_SAISIE", "expense.correction_propose"),
    ("AGENT_SAISIE", "funding.request"),
    ("AGENT_SAISIE", "disbursement.request"),
    ("AGENT_SAISIE", "transfer.request"),
    ("AGENT_SAISIE", "transfer.declare"),
    ("AGENT_SAISIE", "transfer.correct_declaration"),
    ("AGENT_SAISIE", "repayment.request"),
    ("AGENT_SAISIE", "repayment.declare"),
    ("AGENT_SAISIE", "repayment.correct_declaration"),
    ("AGENT_SAISIE", "zero_spending.declare"),
    ("AGENT_SAISIE", "finance.cancel_request"),
    ("AGENT_SAISIE", "activity.close"),
    ("AGENT_SAISIE", "document.read"),
    ("AGENT_SAISIE", "document.upload"),
    ("AGENT_SAISIE", "document.withdraw_own"),
    ("AGENT_SAISIE", "history.activity_read"),
    ("AGENT_SAISIE", "business.export"),
    ("AGENT_SAISIE", "dashboard.read"),
    ("AGENT_VERIFICATEUR", "business.read"),
    ("AGENT_VERIFICATEUR", "pta.manage"),
    ("AGENT_VERIFICATEUR", "activity.create"),
    ("AGENT_VERIFICATEUR", "activity.assign"),
    ("AGENT_VERIFICATEUR", "planning.prevalidate"),
    ("AGENT_VERIFICATEUR", "planning.return_first"),
    ("AGENT_VERIFICATEUR", "funding.prevalidate"),
    ("AGENT_VERIFICATEUR", "disbursement.prevalidate"),
    ("AGENT_VERIFICATEUR", "transfer.prevalidate"),
    ("AGENT_VERIFICATEUR", "repayment.prevalidate"),
    ("AGENT_VERIFICATEUR", "zero_spending.prevalidate"),
    ("AGENT_VERIFICATEUR", "expense_correction.prevalidate"),
    ("AGENT_VERIFICATEUR", "funding.return_first"),
    ("AGENT_VERIFICATEUR", "disbursement.return_first"),
    ("AGENT_VERIFICATEUR", "transfer.return_first"),
    ("AGENT_VERIFICATEUR", "repayment.return_first"),
    ("AGENT_VERIFICATEUR", "zero_spending.return_first"),
    ("AGENT_VERIFICATEUR", "expense_correction.return_first"),
    ("AGENT_VERIFICATEUR", "document.read"),
    ("AGENT_VERIFICATEUR", "document.upload"),
    ("AGENT_VERIFICATEUR", "history.activity_read"),
    ("AGENT_VERIFICATEUR", "business.export"),
    ("AGENT_VERIFICATEUR", "dashboard.read"),
    ("GARDE_DES_SCEAUX", "business.read"),
    ("GARDE_DES_SCEAUX", "document.read"),
    ("GARDE_DES_SCEAUX", "history.activity_read"),
    ("GARDE_DES_SCEAUX", "history.business_global"),
    ("GARDE_DES_SCEAUX", "business.export"),
    ("GARDE_DES_SCEAUX", "dashboard.read"),
    ("GARDE_DES_SCEAUX", "accounts.read"),
    ("GARDE_DES_SCEAUX", "history.administration_read"),
    ("OBSERVATEUR", "business.read"),
    ("OBSERVATEUR", "document.read"),
    ("OBSERVATEUR", "history.activity_read"),
    ("OBSERVATEUR", "history.business_global"),
    ("OBSERVATEUR", "business.export"),
    ("OBSERVATEUR", "dashboard.read"),
    ("PARTENAIRE", "business.read"),
    ("PARTENAIRE", "document.read"),
    ("PARTENAIRE", "business.export"),
    ("PARTENAIRE", "dashboard.read"),
    ("VALIDATEUR_DEFINITIF", "business.read"),
    ("VALIDATEUR_DEFINITIF", "partner.manage"),
    ("VALIDATEUR_DEFINITIF", "project.manage"),
    ("VALIDATEUR_DEFINITIF", "project.close"),
    ("VALIDATEUR_DEFINITIF", "pta.manage"),
    ("VALIDATEUR_DEFINITIF", "category.create"),
    ("VALIDATEUR_DEFINITIF", "activity.create"),
    ("VALIDATEUR_DEFINITIF", "activity.assign"),
    ("VALIDATEUR_DEFINITIF", "planning.approve"),
    ("VALIDATEUR_DEFINITIF", "planning.return_final"),
    ("VALIDATEUR_DEFINITIF", "funding.approve"),
    ("VALIDATEUR_DEFINITIF", "disbursement.approve"),
    ("VALIDATEUR_DEFINITIF", "transfer.approve"),
    ("VALIDATEUR_DEFINITIF", "repayment.approve"),
    ("VALIDATEUR_DEFINITIF", "zero_spending.approve"),
    ("VALIDATEUR_DEFINITIF", "expense_correction.approve"),
    ("VALIDATEUR_DEFINITIF", "funding.return_final"),
    ("VALIDATEUR_DEFINITIF", "disbursement.return_final"),
    ("VALIDATEUR_DEFINITIF", "transfer.return_final"),
    ("VALIDATEUR_DEFINITIF", "repayment.return_final"),
    ("VALIDATEUR_DEFINITIF", "zero_spending.return_final"),
    ("VALIDATEUR_DEFINITIF", "expense_correction.return_final"),
    ("VALIDATEUR_DEFINITIF", "document.read"),
    ("VALIDATEUR_DEFINITIF", "document.upload"),
    ("VALIDATEUR_DEFINITIF", "document.withdraw_own"),
    ("VALIDATEUR_DEFINITIF", "document.withdraw_any"),
    ("VALIDATEUR_DEFINITIF", "history.activity_read"),
    ("VALIDATEUR_DEFINITIF", "history.business_global"),
    ("VALIDATEUR_DEFINITIF", "business.export"),
    ("VALIDATEUR_DEFINITIF", "dashboard.read"),
]


def upgrade() -> None:
    role = op.create_table(
        "auth_role",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("profile", sa.String(32), nullable=False),
        sa.Column(
            "active", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.CheckConstraint(
            "profile IN ('ADMIN_PLATEFORME','AGENT_SAISIE','AGENT_VERIFICATEUR',"
            "'VALIDATEUR_DEFINITIF','GARDE_DES_SCEAUX','OBSERVATEUR','PARTENAIRE')",
            name="auth_role_profile",
        ),
    )
    grant = op.create_table(
        "auth_role_permission",
        sa.Column(
            "role_id", sa.String(32), sa.ForeignKey("auth_role.id"), primary_key=True
        ),
        sa.Column("permission", sa.String(80), primary_key=True),
    )
    op.create_table(
        "auth_permission_exception",
        sa.Column(
            "user_id", sa.String(36), sa.ForeignKey("auth_user.id"), primary_key=True
        ),
        sa.Column("permission", sa.String(80), primary_key=True),
        sa.Column("effect", sa.String(5), nullable=False),
        sa.CheckConstraint("effect IN ('allow','deny')", name="auth_permission_effect"),
    )
    op.bulk_insert(role, [{"id": key, "profile": key, "active": True} for key in ROLES])
    op.bulk_insert(
        grant, [{"role_id": role_id, "permission": key} for role_id, key in GRANTS]
    )
    op.create_foreign_key(
        "auth_user_role_definition", "auth_user", "auth_role", ["role"], ["id"]
    )
    # Keep auth_user_role_check: new role assignment and passwordless login are
    # deliberately unavailable until their complete enforcement/integration slices.


def downgrade() -> None:
    db = op.get_bind()
    if db.scalar(sa.text("SELECT count(*) FROM auth_permission_exception")):
        raise RuntimeError("Refusing to discard individual permission decisions")
    actual_roles = set(db.execute(sa.text("SELECT id, profile, active FROM auth_role")))
    actual_grants = set(
        db.execute(sa.text("SELECT role_id, permission FROM auth_role_permission"))
    )
    if actual_roles != {(key, key, True) for key in ROLES} or actual_grants != set(
        GRANTS
    ):
        raise RuntimeError("Refusing to discard role permission decisions")
    op.drop_constraint("auth_user_role_definition", "auth_user", type_="foreignkey")
    op.drop_table("auth_permission_exception")
    op.drop_table("auth_role_permission")
    op.drop_table("auth_role")
