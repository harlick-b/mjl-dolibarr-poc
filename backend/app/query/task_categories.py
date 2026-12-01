from sqlalchemy.orm import Session

from app.controllers.authentication import AuthService
from app.planning.core.models import OperationType
from app.planning.core.service import CONTEXT, list_rows, principal
from app.serializers.task_categories import task_category_item


def list_task_categories(
    auth: AuthService, session_id: str | None, limit: int, cursor: str | None
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id)
        return list_rows(
            db,
            auth,
            OperationType,
            "task-categories/",
            CONTEXT,
            actor.role,
            limit,
            cursor,
            task_category_item,
            where=(OperationType.context_id == CONTEXT,),
        )
