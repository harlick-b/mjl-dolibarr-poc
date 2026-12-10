"""Allow several Supervisors per Project."""

from alembic import op
import sqlalchemy as sa

revision = "0057_project_supervisors"
down_revision = "0056_cross_year_transfer_dates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pta_project_supervisor",
        sa.Column("context_id", sa.String(length=3), nullable=False),
        sa.Column("project_id", sa.String(length=36), nullable=False),
        sa.Column("supervisor_id", sa.String(length=36), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["context_id", "project_id"],
            ["pta_project.context_id", "pta_project.id"],
        ),
        sa.ForeignKeyConstraint(["supervisor_id"], ["auth_user.id"]),
        sa.PrimaryKeyConstraint("context_id", "project_id", "supervisor_id"),
    )
    op.execute(
        sa.text(
            """
            INSERT INTO pta_project_supervisor
                (context_id, project_id, supervisor_id, assigned_at)
            SELECT context_id, id, supervisor_id, updated_at
            FROM pta_project
            WHERE supervisor_id IS NOT NULL
            """
        )
    )


def downgrade() -> None:
    raise RuntimeError("Supervisor assignment history must be preserved")
