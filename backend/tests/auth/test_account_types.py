"""Separate login types, using isolated PostgreSQL and synthetic identities."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import Invitation, Recovery, User
from app.controllers.account_administration import change_lifecycle
from app.controllers.authentication import AuthError, digest
from app.serializers.account_administration import RoleChange
from tests.auth.test_access import PASSWORD, headers
from tests.auth.test_access import admin as admin_fixture
from tests.auth.test_auth import messages
from tests.conftest import reset_database_to_revision

admin = admin_fixture


def test_account_types_enforce_password_rules_and_shared_email_uniqueness(auth_env):
    engine = create_engine(auth_env.url)
    try:
        with Session(engine) as db, db.begin():
            db.add(
                User(
                    email="sso@example.test",
                    role="AGENT_SAISIE",
                    state="active",
                    identity_source="keycloak",
                )
            )
        with Session(engine) as db:
            assert (
                db.scalar(
                    select(User).where(User.email == "sso@example.test")
                ).password_hash
                is None
            )
        for user in (
            User(email="sso@example.test", role="AGENT_SAISIE", state="pending"),
            User(
                email="bad-password@example.test",
                role="AGENT_SAISIE",
                state="active",
                identity_source="keycloak",
                password_hash="forbidden",
            ),
            User(
                email="missing-password@example.test",
                role="AGENT_SAISIE",
                state="active",
                identity_source="standard",
            ),
        ):
            with pytest.raises(IntegrityError), Session(engine) as db, db.begin():
                db.add(user)
                db.flush()
    finally:
        engine.dispose()


def test_keycloak_cannot_request_password_or_receive_duplicate_invitation(
    admin, auth_env
):
    auth = admin.app.state.auth
    auth.policy = auth.policy.model_copy(
        update={"lifecycle_database": auth.engine.url.database}
    )
    auth.provision_context("test-operator", "Isolated account type verification")
    with Session(auth.engine) as db, db.begin():
        user = User(
            email="sso@example.test",
            role="AGENT_SAISIE",
            state="active",
            identity_source="keycloak",
        )
        db.add(user)
        db.flush()
        user_id = user.id
    assert auth.prepare_recovery("sso@example.test") is None
    result = admin.post(
        "/api/v1/access/invitations",
        headers=headers(admin),
        json={
            "email": "SSO@example.test",
            "full_name": "Existing SSO User",
            "role": "AGENT_SAISIE",
        },
    )
    assert result.status_code == 409
    with pytest.raises(AuthError, match="account_ineligible"):
        change_lifecycle(
            user_id,
            RoleChange(expected_version=1, role="AGENT_VERIFICATEUR"),
            auth,
            admin.cookies.get(auth.policy.cookie_name),
            headers(admin)["X-CSRF-Token"],
        )
    denied = admin.patch(
        f"/api/v1/access/users/{user_id}",
        headers=headers(admin),
        json={"expected_version": 1, "deactivate": True},
    )
    assert denied.status_code == 409
    listed = admin.get("/api/v1/access/users").json()["items"]
    assert next(row for row in listed if row["id"] == user_id)["state"] == "active"
    assert not [
        m for m in messages(auth_env.mailbox) if m["recipient"] == "sso@example.test"
    ]


def test_keycloak_rejects_local_login_and_even_valid_local_credential_links(
    admin, auth_env
):
    auth = admin.app.state.auth
    auth.policy = auth.policy.model_copy(
        update={"lifecycle_database": auth.engine.url.database}
    )
    auth.provision_context("test-operator", "Isolated account type verification")
    with Session(auth.engine) as db, db.begin():
        user = User(
            email="sso@example.test",
            role="AGENT_SAISIE",
            state="active",
            identity_source="keycloak",
        )
        db.add(user)
        db.flush()
        recovery = Recovery(
            user_id=user.id,
            verifier=digest("test-verifier"),
            generation="test-generation",
            state="delivered",
            user_proof=auth.user_proof(user),
            expires_at=auth.now(db) + timedelta(minutes=5),
        )
        db.add(recovery)
        db.flush()
        selector = recovery.id
        with pytest.raises(AuthError, match="account_ineligible"):
            auth.prepare_invitation(
                db,
                user,
                Invitation(user_id=user.id),
                "test-operator",
                "invitation_create",
            )
    with TestClient(admin.app, base_url="http://localhost") as client:
        client.app.state.auth.policy = auth.policy
        result = client.post(
            "/api/v1/auth/login",
            headers=headers(client),
            json={
                "email": "sso@example.test",
                "password": PASSWORD,
            },
        )
        assert result.status_code == 401
        for endpoint, extra in (
            ("inspect", {}),
            ("complete", {"password": PASSWORD, "confirmation": PASSWORD}),
        ):
            response = client.post(
                "/api/v1/auth/password-reset/" + endpoint,
                headers=headers(client),
                json={
                    "selector": selector,
                    "verifier": "test-verifier",
                    **extra,
                },
            )
            assert response.status_code == 400, response.text
    assert not [
        m for m in messages(auth_env.mailbox) if m["recipient"] == "sso@example.test"
    ]


def test_migration_preserves_existing_standard_credentials(auth_env):
    reset_database_to_revision(auth_env.url, "0070_financial_storage")
    engine = create_engine(auth_env.url)
    try:
        with engine.begin() as db:
            db.execute(
                text("""
                INSERT INTO auth_user(id,email,role,state,password_hash,version)
                VALUES ('existing','existing@example.test','AGENT_SAISIE',
                        'active','retained-credential',7)
            """)
            )
            before = db.execute(text("SELECT * FROM auth_user")).mappings().one()
        command.upgrade(Config("alembic.ini"), "0071_sso_credentials")
        with engine.connect() as db:
            after = dict(db.execute(text("SELECT * FROM auth_user")).mappings().one())
            assert after["identity_source"] == "standard"
            assert after == dict(before)
        with pytest.raises(IntegrityError), engine.begin() as db:
            db.execute(
                text(
                    "UPDATE auth_user SET identity_source='keycloak',password_hash=NULL"
                )
            )
        command.downgrade(Config("alembic.ini"), "0070_financial_storage")
        with engine.connect() as db:
            assert dict(
                db.execute(text("SELECT * FROM auth_user")).mappings().one()
            ) == dict(before)
        command.upgrade(Config("alembic.ini"), "0071_sso_credentials")
        # Exercise the predecessor schema without using the newer ORM columns.
        with engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO auth_user(id,email,role,state,version,"
                    "identity_source) "
                    "VALUES ('sso-old','sso@example.test','AGENT_SAISIE',"
                    "'active',1,'keycloak')"
                )
            )
        with pytest.raises(RuntimeError, match="Refusing to discard Keycloak"):
            command.downgrade(Config("alembic.ini"), "0070_financial_storage")
        with engine.connect() as db:
            assert (
                db.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
                == "0071_sso_credentials"
            )
            assert db.execute(
                text(
                    "SELECT identity_source, password_hash FROM auth_user "
                    "WHERE email='sso@example.test'"
                )
            ).one() == ("keycloak", None)
    finally:
        engine.dispose()


def test_concurrent_cross_type_email_registration_has_one_winner(auth_env):
    engine = create_engine(auth_env.url)

    def register(kind):
        try:
            with Session(engine) as db, db.begin():
                db.add(
                    User(
                        email="shared@example.test",
                        role="AGENT_SAISIE",
                        state="pending",
                        identity_source=kind,
                    )
                )
                db.flush()
            return "created"
        except IntegrityError:
            return "duplicate"

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(register, ["standard", "keycloak"])) == [
                "created",
                "duplicate",
            ]
    finally:
        engine.dispose()


def test_schema_check_rejects_removed_account_type_protection(admin):
    auth = admin.app.state.auth
    auth.policy = auth.policy.model_copy(
        update={"lifecycle_database": auth.engine.url.database}
    )
    with Session(auth.engine) as db, db.begin():
        auth.environment_verified(db, require_context=False)
        db.execute(
            text("ALTER TABLE auth_user DROP CONSTRAINT auth_user_login_credentials")
        )
        with pytest.raises(AuthError, match="eligibility_unverified"):
            auth.environment_verified(db, require_context=False)
