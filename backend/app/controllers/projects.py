from sqlalchemy import select
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import Activity, AnnualPTA, Partner, Project
from app.planning.core.service import (
    CONTEXT,
    clean,
    locked_mutation,
    principal,
    reference,
)
from app.query.projects import get_project
from app.serializers.projects import (
    ProjectClose,
    ProjectCreate,
    ProjectEdit,
    project_item,
)


def create_project(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    body: ProjectCreate,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            roles={"VALIDATEUR_DEFINITIF"},
            mutation=True,
        )
        partner = db.get(Partner, body.partner_id, with_for_update=True)
        if not partner or partner.context_id != CONTEXT:
            raise AuthError(404, "partner_not_found")
        if not partner.active:
            raise AuthError(409, "partner_inactive")
        if db.scalar(
            select(Project.id).where(
                Project.partner_id == partner.id, Project.state == "active"
            )
        ):
            raise AuthError(409, "active_project_exists")
        now = auth.now(db)
        item = Project(
            context_id=CONTEXT,
            partner_id=partner.id,
            reference=reference(db, "pta_project_reference_seq", "PRJ"),
            name=clean(body.name, 200),
            state="active",
            version=1,
            creator_id=actor.id,
            created_at=now,
            updated_at=now,
        )
        db.add(item)
        db.flush()
        payload = project_item(item, actor.role)
        auth.business_audit(
            db,
            "project.create",
            actor.id,
            item.id,
            {"context_id": CONTEXT, "after": payload},
        )
        return payload


def update_project(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: ProjectEdit | ProjectClose,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            roles={"VALIDATEUR_DEFINITIF"},
            mutation=True,
        )
        item = get_project(db, identifier, lock=True)
        if item.version != body.expected_version:
            raise AuthError(409, "project_stale")
        if isinstance(body, ProjectEdit):
            if item.name != body.name:
                before = project_item(item, actor.role)
                item.name = body.name
                item.version += 1
                item.updated_at = auth.now(db)
                auth.business_audit(
                    db,
                    "project.update",
                    actor.id,
                    item.id,
                    {
                        "context_id": CONTEXT,
                        "before": before,
                        "after": project_item(item, actor.role),
                    },
                )
            return project_item(item, actor.role)
        if item.state != "active":
            raise AuthError(409, "project_closed")
        if db.scalar(
            select(Activity.id)
            .join(AnnualPTA, Activity.pta_id == AnnualPTA.id)
            .where(
                AnnualPTA.project_id == item.id,
                Activity.state.notin_(("closed", "withdrawn")),
            )
            .limit(1)
        ):
            raise AuthError(409, "project_not_empty")
        before = project_item(item, actor.role)
        item.state = "closed"
        item.version += 1
        item.updated_at = auth.now(db)
        auth.business_audit(
            db,
            "project.close",
            actor.id,
            item.id,
            {
                "context_id": CONTEXT,
                "before": before,
                "after": project_item(item, actor.role),
            },
        )
        return project_item(item, actor.role)
