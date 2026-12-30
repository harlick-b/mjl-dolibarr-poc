from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityAssignmentNotification,
    ActivityReminder,
    ActivityWorkflowNotification,
    FinancialWorkflowNotification,
)
from app.planning.core.service import (
    locked_mutation,
    principal,
    require_activity_visible,
)
from app.query.notifications import notification_item, notification_permission_condition
from app.serializers.notifications import NotificationReadInput

Notification = (
    ActivityReminder
    | ActivityAssignmentNotification
    | ActivityWorkflowNotification
    | FinancialWorkflowNotification
)


def mark_notification_read(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: NotificationReadInput,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, *credentials, mutation=True, permission="activity.read"
        )
        item: Notification | None = db.get(
            ActivityReminder, identifier, with_for_update=True
        )
        if item is None:
            item = db.get(
                ActivityAssignmentNotification, identifier, with_for_update=True
            )
        if item is None:
            item = db.get(
                ActivityWorkflowNotification, identifier, with_for_update=True
            )
        if item is None:
            item = db.get(
                FinancialWorkflowNotification, identifier, with_for_update=True
            )
        recipient_id = (
            item.recipient_id
            if isinstance(
                item, (ActivityWorkflowNotification, FinancialWorkflowNotification)
            )
            else item.agent_id
            if item
            else None
        )
        if not item or recipient_id != actor.id:
            raise AuthError(404, "notification_not_found")
        if not db.scalar(
            select(type(item).id).where(
                type(item).id == item.id,
                notification_permission_condition(
                    type(item), permissions_for(db, actor)
                ),
            )
        ):
            raise AuthError(404, "notification_not_found")
        activity = db.get(Activity, item.activity_id)
        if activity is None:
            raise AuthError(409, "notification_source_invalid")
        require_activity_visible(db, activity, actor)
        if item.read_at is not None:
            return notification_item(db, item)
        if item.version != body.expected_version:
            raise AuthError(409, "version_conflict")
        item.read_at = auth.now(db)
        item.version += 1
        auth.audit(
            db,
            "notification.read",
            actor.id,
            item.id,
            details={"before_version": body.expected_version, "version": item.version},
        )
        db.flush()
        return notification_item(db, item)
