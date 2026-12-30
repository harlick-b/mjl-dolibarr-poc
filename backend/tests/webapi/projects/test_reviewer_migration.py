from datetime import UTC, datetime
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.auth.models import User
from app.auth.policy import Policy
from app.controllers.authentication import AuthService
from app.planning.core.models import (
    OwnershipContext,
    Partner,
    Project,
    ProjectSupervisor,
)


def test_upgrade_preserves_unavailable_supervisor_and_matches_guard(
    auth_env, monkeypatch
):
    name = "mjl_test_" + uuid4().hex
    admin = create_engine(auth_env.url, isolation_level="AUTOCOMMIT")
    url = (
        make_url(auth_env.url).set(database=name).render_as_string(hide_password=False)
    )
    engine = create_engine(url)
    with admin.connect() as db:
        db.execute(text(f"CREATE DATABASE {name}"))
    try:
        monkeypatch.setenv("DATABASE_URL", url)
        command.upgrade(Config("alembic.ini"), "0055_notification_reviewers")
        now = datetime.now(UTC)
        with Session(engine) as db, db.begin():
            user_id = str(uuid4())
            db.execute(
                text(
                    "INSERT INTO auth_user "
                    "(id,email,full_name,state,role,password_hash,version) "
                    "VALUES (:id,'legacy@example.test','Ancien superviseur','inactive',"
                    "'AGENT_VERIFICATEUR','disposable-test-only',1)"
                ),
                {"id": user_id},
            )
            db.add(OwnershipContext(id="MJL", created_at=now))
            db.flush()
            partner = Partner(
                context_id="MJL",
                name="Migration Partner",
                creator_id=user_id,
                created_at=now,
                updated_at=now,
            )
            db.add(partner)
            db.flush()
            project = Project(
                context_id="MJL",
                partner_id=partner.id,
                reference="PRJ-MIGRATION",
                name="Legacy project",
                creator_id=user_id,
                supervisor_id=user_id,
                created_at=now,
                updated_at=now,
            )
            db.add(project)
            db.flush()
            project_id = project.id
        command.upgrade(Config("alembic.ini"), "head")
        auth = AuthService(
            engine,
            Policy.model_validate({**auth_env.config, "lifecycle_database": name}),
        )
        with Session(engine) as db:
            auth.environment_verified(db)
            assert db.get(Project, project_id).supervisor_id == user_id
            assert list(
                db.scalars(
                    select(ProjectSupervisor.supervisor_id).where(
                        ProjectSupervisor.project_id == project_id
                    )
                )
            ) == [user_id]
            assert db.get(User, user_id).state == "inactive"
    finally:
        engine.dispose()
        with admin.connect() as db:
            db.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
        admin.dispose()
