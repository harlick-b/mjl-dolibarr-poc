from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthService
from app.planning.core.models import OperationType
from app.planning.core.service import CONTEXT, clean, locked_mutation, principal
from app.serializers.task_categories import TaskCategoryWrite, task_category_item


def create_task_category(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    body: TaskCategoryWrite,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            permission="category.create",
            mutation=True,
        )
        now = auth.now(db)
        item = OperationType(
            context_id=CONTEXT,
            label=clean(body.label, 200),
            description=body.description,
            active=True,
            creator_id=actor.id,
            created_at=now,
            updated_at=now,
        )
        db.add(item)
        db.flush()
        payload = task_category_item(
            item, actor.role, permissions=permissions_for(db, actor)
        )
        auth.business_audit(
            db,
            "operation_type.create",
            actor.id,
            item.id,
            {"context_id": CONTEXT, "after": payload},
        )
        return payload
