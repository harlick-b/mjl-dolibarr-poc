from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import (
    any_permission_condition,
    permission_condition,
    permissions_for,
)
from app.auth.models import PermissionException, RoleDefinition, User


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


def test_grouped_candidates_preserve_other_grants_and_mixed_profile_ceilings(auth_env):
    from sqlalchemy import create_engine

    engine = create_engine(auth_env.url)
    try:
        with Session(engine) as db, db.begin():
            users = [
                User(
                    email=f"{name}@example.test",
                    role=role,
                    state="active",
                    application_access=True,
                    password_hash="disposable-test-only",
                )
                for name, role in [
                    ("partial", "AGENT_SAISIE"),
                    ("denied", "AGENT_SAISIE"),
                    ("explicit", "AGENT_VERIFICATEUR"),
                    ("no_read", "VALIDATEUR_DEFINITIF"),
                    ("admin", "ADMIN_PLATEFORME"),
                ]
            ]
            db.add_all(users)
            db.flush()
            for user in users:
                db.add(
                    PermissionException(
                        user_id=user.id, permission="execution.progress", effect="deny"
                    )
                )
            db.add(
                PermissionException(
                    user_id=users[1].id, permission="expense.record", effect="deny"
                )
            )
            db.add(
                PermissionException(
                    user_id=users[2].id, permission="expense.record", effect="allow"
                )
            )
            db.add(
                PermissionException(
                    user_id=users[3].id, permission="business.read", effect="deny"
                )
            )
            for user in users[3:]:
                db.add(
                    PermissionException(
                        user_id=user.id, permission="expense.record", effect="allow"
                    )
                )
            db.flush()
            for actions, expected in [
                (("execution.progress", "expense.record"), {"partial", "explicit"}),
                (
                    ("execution.progress", "expense.record", "roles.manage"),
                    {"partial", "explicit", "admin"},
                ),
            ]:
                selected = set(
                    db.scalars(
                        select(User.email).where(any_permission_condition(actions))
                    )
                )
                assert selected == {f"{name}@example.test" for name in expected}
                assert selected == {
                    user.email
                    for user in users
                    if any(
                        permissions_for(db, user).allows(action) for action in actions
                    )
                }
            db.get(RoleDefinition, "AGENT_VERIFICATEUR").active = False
            db.flush()
            selected = set(
                db.scalars(
                    select(User.email).where(
                        any_permission_condition(
                            ("execution.progress", "expense.record")
                        )
                    )
                )
            )
            assert selected == {"partial@example.test"}
            assert not permissions_for(db, users[2]).allows("expense.record")
    finally:
        engine.dispose()
