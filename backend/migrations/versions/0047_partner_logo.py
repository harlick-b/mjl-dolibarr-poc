"""Add optional partner logos."""

import sqlalchemy as sa
from alembic import op

revision = "0047_partner_logo"
down_revision = "0046_merge_activity_workflows"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "pta_partner", sa.Column("logo_content", sa.LargeBinary(), nullable=True)
    )
    op.add_column(
        "pta_partner", sa.Column("logo_media_type", sa.String(length=32), nullable=True)
    )
    op.add_column(
        "pta_partner", sa.Column("logo_byte_size", sa.Integer(), nullable=True)
    )
    op.add_column(
        "pta_partner", sa.Column("logo_sha256", sa.String(length=64), nullable=True)
    )
    op.add_column(
        "pta_partner",
        sa.Column("logo_version", sa.Integer(), server_default="1", nullable=False),
    )


def downgrade() -> None:
    for name in (
        "logo_version",
        "logo_sha256",
        "logo_byte_size",
        "logo_media_type",
        "logo_content",
    ):
        op.drop_column("pta_partner", name)
