from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import AnnualPTA
from app.planning.core.service import CONTEXT, locked_mutation, principal
from app.query.projects import get_project
from app.serializers.ptas import PTACreate, PTAUpdate, pta_item


def create_pta(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    project_id: str,
    body: PTACreate,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            permission="pta.manage",
            mutation=True,
        )
        project = get_project(db, project_id, lock=True)
        if project.state != "active":
            raise AuthError(409, "project_closed", "Ce projet est clos.")
        if db.scalar(
            select(AnnualPTA.id).where(
                AnnualPTA.project_id == project_id, AnnualPTA.year == body.year
            )
        ):
            raise AuthError(
                409,
                "pta_exists",
                "Un PTA existe déjà pour ce projet et cette année.",
            )
        item = AnnualPTA(
            context_id=CONTEXT,
            project_id=project_id,
            year=body.year,
            name=body.name,
            description=body.description,
            version=1,
            creator_id=actor.id,
            created_at=auth.now(db),
        )
        db.add(item)
        db.flush()
        payload = pta_item(item, actor.role, permissions=permissions_for(db, actor))
        auth.business_audit(
            db,
            "pta.create",
            actor.id,
            item.id,
            {"context_id": CONTEXT, "after": payload},
        )
        return payload


def update_pta(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: PTAUpdate,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            permission="pta.manage",
            mutation=True,
        )
        item = db.get(AnnualPTA, identifier, with_for_update=True)
        if not item or item.context_id != CONTEXT:
            raise AuthError(404, "pta_not_found")
        if item.version != body.expected_version:
            raise AuthError(
                409,
                "pta_stale",
                "Ce PTA a été modifié. Fermez le formulaire puis ouvrez-le à nouveau.",
            )
        before = pta_item(item, actor.role, permissions=permissions_for(db, actor))
        if item.name == body.name and item.description == body.description:
            return before
        item.name, item.description = body.name, body.description
        item.version += 1
        db.flush()
        payload = pta_item(item, actor.role, permissions=permissions_for(db, actor))
        auth.business_audit(
            db,
            "pta.update",
            actor.id,
            item.id,
            {"context_id": CONTEXT, "before": before, "after": payload},
        )
        return payload
