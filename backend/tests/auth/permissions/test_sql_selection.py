from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permission_condition, permissions_for
from app.auth.models import PermissionException, User


def test_sql_candidates_obey_denial_dependencies_admission_and_admin_ceiling(auth_env):
    from sqlalchemy import create_engine

    engine = create_engine(auth_env.url)
    try:
        with Session(engine) as db, db.begin():
            users = [
                User(
                    email=f"{name}@example.test",
                    role=role,
                    state="active",
                    application_access=access,
                    password_hash="disposable-test-only",
                )
                for name, role, access in [
                    ("allowed", "AGENT_VERIFICATEUR", True),
                    ("denied", "AGENT_SAISIE", True),
                    ("unadmitted", "AGENT_SAISIE", False),
                    ("admin", "ADMIN_PLATEFORME", True),
                ]
            ]
            db.add_all(users)
            db.flush()
            for user in users:
                db.add(
                    PermissionException(
                        user_id=user.id, permission="planning.edit", effect="allow"
                    )
                )
            db.add(
                PermissionException(
                    user_id=users[1].id, permission="business.read", effect="deny"
                )
            )
            db.flush()
            selected = set(
                db.scalars(
                    select(User.email).where(permission_condition("planning.edit"))
                )
            )
            assert selected == {"allowed@example.test"}
            assert [
                permissions_for(db, user).allows("planning.edit") for user in users
            ] == [True, False, False, False]
            assert set(
                db.scalars(
                    select(User.email).where(permission_condition("roles.manage"))
                )
            ) == {"admin@example.test"}
    finally:
        engine.dispose()
