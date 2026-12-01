from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import Partner, Project
from app.planning.core.service import CONTEXT, list_rows, principal
from app.serializers.projects import project_item


def get_project(db: Session, identifier: str, *, lock: bool = False) -> Project:
    item = db.get(Project, identifier, with_for_update=lock)
    if not item or item.context_id != CONTEXT:
        raise AuthError(404, "project_not_found")
    return item


def list_projects(
    auth: AuthService,
    session_id: str | None,
    limit: int,
    cursor: str | None,
    state: Literal["active", "closed"] | None,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id)
        result = list_rows(
            db,
            auth,
            Project,
            "projects/",
            CONTEXT if state is None else f"{CONTEXT}:{state}",
            actor.role,
            limit,
            cursor,
            project_item,
            where=(
                Project.context_id == CONTEXT,
                *((Project.state == state,) if state else ()),
            ),
        )
        if state:
            for direction in ("next", "previous"):
                link = result[direction]
                if link:
                    result[direction] = f"{link}&state={state}"
        ids = {row["partner_id"] for row in result["data"]}
        names = dict(
            db.execute(
                select(Partner.id, Partner.name).where(
                    Partner.id.in_(ids), Partner.context_id == CONTEXT
                )
            ).all()
        )
        for row in result["data"]:
            row["partner_name"] = names.get(row["partner_id"])
        return result


def retrieve_project(
    auth: AuthService, session_id: str | None, identifier: str
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id)
        return project_item(get_project(db, identifier), actor.role)
