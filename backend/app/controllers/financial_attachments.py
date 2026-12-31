"""Preauthorize remote attachment writes; submission rechecks financial rules."""

from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.service import (
    can_manage_reversement,
    get_activity,
    principal,
    require_agent_assignment,
)
from app.planning.finance.attachment_storage import (
    MinioRequestAttachmentStore,
    PostgresRequestAttachmentStore,
)
from app.planning.finance.request_attachments import RequestAttachment


def prepare_attachment(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    activity_id: str,
    attachment: RequestAttachment | None,
    storage: PostgresRequestAttachmentStore | None,
    *,
    permission: str,
    reversement: bool = False,
) -> RequestAttachment | None:
    if attachment is None or not isinstance(storage, MinioRequestAttachmentStore):
        return attachment
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, *credentials, permission=permission, mutation=True)
        if not permissions_for(db, actor).allows("document.upload"):
            raise AuthError(403, "business_forbidden")
        item = get_activity(db, activity_id, actor=actor)
        if reversement:
            if not can_manage_reversement(db, item, actor.role, actor.id, lock=True):
                raise AuthError(403, "activity_assignment_required")
        else:
            require_agent_assignment(db, item.id, actor)
    return storage.prepare(attachment)
