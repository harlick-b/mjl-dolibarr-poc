"""Persist names, stable directory keys and optimistic role versions."""

import sqlalchemy as sa
from alembic import op

revision = "0067_role_administration"
down_revision = "0066_action_permissions"
branch_labels = None
depends_on = None

NATIVE = (
    ("ADMIN_PLATEFORME", "Administrateur", "sigre_admin"),
    ("AGENT_SAISIE", "Agent de saisie", "sigre_agent_saisie"),
    ("AGENT_VERIFICATEUR", "Superviseur / Prévalidateur", "sigre_agent_verificateur"),
    ("VALIDATEUR_DEFINITIF", "Validateur définitif", "sigre_validateur_definitif"),
    ("GARDE_DES_SCEAUX", "Garde des Sceaux", "sigre_gs"),
    ("OBSERVATEUR", "Observateur", "sigre_obs"),
    ("PARTENAIRE", "Partenaire technique et financier", "sigre_ptf"),
)


def upgrade():
    op.add_column(
        "auth_role",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.add_column("auth_role", sa.Column("name", sa.String(200), nullable=True))
    op.add_column("auth_role", sa.Column("directory_key", sa.String(80), nullable=True))
    op.add_column(
        "auth_role",
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    for identifier, name, key in NATIVE:
        op.execute(
            sa.text(
                "UPDATE auth_role SET name=:name, directory_key=:key WHERE id=:id"
            ).bindparams(name=name, key=key, id=identifier)
        )
    op.alter_column("auth_role", "name", nullable=False)
    op.alter_column("auth_role", "directory_key", nullable=False)
    op.create_unique_constraint(
        "auth_role_directory_key", "auth_role", ["directory_key"]
    )


def downgrade():
    connection = op.get_bind()
    if connection.scalar(
        sa.text(
            "SELECT count(*) FROM auth_role WHERE id NOT IN "
            "('ADMIN_PLATEFORME','AGENT_SAISIE','AGENT_VERIFICATEUR',"
            "'VALIDATEUR_DEFINITIF','GARDE_DES_SCEAUX','OBSERVATEUR',"
            "'PARTENAIRE') OR version <> 1"
        )
    ):
        raise RuntimeError("Cannot discard configured role metadata during downgrade")
    op.drop_column("auth_role", "created_at")
    op.drop_constraint("auth_role_directory_key", "auth_role", type_="unique")
    op.drop_column("auth_role", "version")
    op.drop_column("auth_role", "directory_key")
    op.drop_column("auth_role", "name")
