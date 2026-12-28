from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthService
from app.planning.core.models import OperationType
from app.planning.core.service import CONTEXT, list_rows, principal
from app.serializers.task_categories import task_category_item


def list_task_categories(
    auth: AuthService, session_id: str | None, limit: int, cursor: str | None
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="business.read")
        permissions = permissions_for(db, actor)
        return list_rows(
            db,
            auth,
            OperationType,
            "task-categories/",
            CONTEXT,
            actor.role,
            limit,
            cursor,
            lambda row, role: task_category_item(row, role, permissions=permissions),
            where=(OperationType.context_id == CONTEXT,),
        )
