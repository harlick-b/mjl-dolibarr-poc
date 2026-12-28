"""One bounded email attempt shared by durable planning notifications."""

from typing import Literal

from jinja2 import UndefinedError
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.controllers.authentication import AuthService
from app.planning.core.models import Activity, ActivityAssignment
from app.planning.core.permission_eligibility import responsibility_condition
from app.xlib.mail import MailDeliveryUncertain

EmailAttemptStatus = Literal["delivered", "failed", "uncertain"]


def correction_email_recipient(
    db: Session,
    activity: Activity,
    submitter_id: str,
    *,
    after_closure: bool = False,
    programming: bool = False,
) -> str | None:
    """Prefer the submitter, otherwise the longest-standing responsible Agent."""
    assignment_end = (
        ActivityAssignment.ended_at == activity.closed_at
        if after_closure and activity.closed_at is not None
        else ActivityAssignment.ended_at.is_(None)
    )
    return db.scalar(
        select(ActivityAssignment.agent_id)
        .join(User, User.id == ActivityAssignment.agent_id)
        .where(
            ActivityAssignment.activity_id == activity.id,
            assignment_end,
            responsibility_condition()
            if programming
            else and_(
                User.role == "AGENT_SAISIE",
                User.state == "active",
                User.application_access.is_(True),
            ),
        )
        .order_by(
            (ActivityAssignment.agent_id == submitter_id).desc(),
            ActivityAssignment.assigned_at,
            ActivityAssignment.agent_id,
        )
        .limit(1)
    )


def activity_action_url(auth: AuthService, activity: Activity) -> str:
    module = "execution" if activity.approved_revision_id else "planning"
    return f"{auth.policy.origin}/{module}/activities/{activity.id}"


def attempt_notification_email(
    auth: AuthService,
    recipient: str,
    kind: str,
    context: dict[str, object],
) -> tuple[EmailAttemptStatus, str | None]:
    try:
        return "delivered", auth.send_mail(recipient, kind, **context)
    except MailDeliveryUncertain:
        return "uncertain", None
    except (OSError, UndefinedError):
        return "failed", None
