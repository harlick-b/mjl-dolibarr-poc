"""Focused PTA-5 reminder dispatcher."""

from __future__ import annotations

import argparse
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permission_condition, permissions_for
from app.auth.models import RoleDefinition, User
from app.auth.policy import load_policy
from app.controllers.authentication import AuthError, AuthService
from app.core.database import make_engine
from app.planning.core.models import (
    Activity,
    ActivityAssignment,
    ActivityReminder,
    ActivityRevision,
)
from app.planning.core.service import (
    CONTEXT,
    locked_mutation,
)
from app.planning.notifications.notification_delivery import attempt_notification_email
from AppMain.settings import database_url

FRENCH_MONTHS = (
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
)


def french_date(value: date) -> str:
    return f"{value.day} {FRENCH_MONTHS[value.month - 1]} {value.year}"


def _snapshot(revision: ActivityRevision) -> tuple[str, date]:
    name = revision.snapshot.get("name")
    raw_end = revision.snapshot.get("planned_end")
    if not isinstance(name, str) or not isinstance(raw_end, str):
        raise AuthError(409, "reminder_source_invalid")
    try:
        planned_end = date.fromisoformat(raw_end)
    except ValueError:
        raise AuthError(409, "reminder_source_invalid") from None
    return name, planned_end


def dispatch_due_reminders(auth: AuthService, today: date) -> int:
    """Create current cycles, then make each new cycle's only email attempt."""
    created_ids: list[str] = []
    with Session(auth.engine) as db, db.begin():
        auth.environment_verified(db)
        locked_mutation(db)
        rows = db.execute(
            select(Activity, ActivityRevision, ActivityAssignment, User)
            .join(
                ActivityRevision,
                ActivityRevision.id == Activity.approved_revision_id,
            )
            .join(
                ActivityAssignment,
                (ActivityAssignment.activity_id == Activity.id)
                & ActivityAssignment.ended_at.is_(None),
            )
            .join(User, User.id == ActivityAssignment.agent_id)
            .where(
                Activity.context_id == CONTEXT,
                Activity.state.not_in({"closed", "withdrawn"}),
                User.role.in_(
                    select(RoleDefinition.id).where(
                        RoleDefinition.profile == "AGENT_SAISIE"
                    )
                ),
                permission_condition("execution.read"),
                User.state == "active",
            )
        )
        now = auth.now(db)
        for activity, revision, assignment, _user in rows:
            _name, planned_end = _snapshot(revision)
            due_on = planned_end - timedelta(days=21)
            if not due_on <= today <= planned_end:
                continue
            exists = db.scalar(
                select(ActivityReminder.id).where(
                    ActivityReminder.activity_id == activity.id,
                    ActivityReminder.agent_id == assignment.agent_id,
                    ActivityReminder.planned_end == planned_end,
                )
            )
            if exists:
                continue
            reminder = ActivityReminder(
                context_id=CONTEXT,
                activity_id=activity.id,
                approved_revision_id=revision.id,
                agent_id=assignment.agent_id,
                planned_end=planned_end,
                due_on=due_on,
                created_at=now,
                read_at=None,
                email_status="unconfirmed",
                email_completed_at=None,
                version=1,
            )
            db.add(reminder)
            db.flush()
            auth.audit(
                db,
                "reminder.created",
                "system:pta5",
                reminder.id,
                details={
                    "activity_id": activity.id,
                    "agent_id": assignment.agent_id,
                    "planned_end": planned_end.isoformat(),
                },
            )
            created_ids.append(reminder.id)

    for reminder_id in created_ids:
        deliver_reminder(auth, reminder_id)
    return len(created_ids)


def deliver_reminder(auth: AuthService, reminder_id: str) -> str | None:
    """Claim once under the lifecycle lock, then send outside transactions."""
    try:
        delivery: tuple[str, dict[str, object]] | None = None
        with Session(auth.engine) as db, db.begin():
            locked_mutation(db)
            item = db.get(ActivityReminder, reminder_id, with_for_update=True)
            if (
                not item
                or item.email_status != "unconfirmed"
                or item.email_completed_at is not None
            ):
                return None
            recipient = db.get(User, item.agent_id)
            activity = db.get(Activity, item.activity_id)
            revision = (
                db.get(ActivityRevision, activity.approved_revision_id)
                if activity and activity.approved_revision_id
                else None
            )
            assignment = db.scalar(
                select(ActivityAssignment).where(
                    ActivityAssignment.activity_id == item.activity_id,
                    ActivityAssignment.agent_id == item.agent_id,
                    ActivityAssignment.ended_at.is_(None),
                )
            )
            if (
                recipient is not None
                and recipient.state == "active"
                and recipient.role_profile == "AGENT_SAISIE"
                and permissions_for(db, recipient).allows("execution.read")
                and activity is not None
                and activity.state not in {"closed", "withdrawn"}
                and revision is not None
                and assignment is not None
            ):
                name, planned_end = _snapshot(revision)
                if planned_end == item.planned_end:
                    delivery = (
                        recipient.email,
                        {
                            "recipient_name": recipient.full_name,
                            "activity_reference": activity.reference,
                            "activity_name": name,
                            "activity_end_date": french_date(item.planned_end),
                        },
                    )
            item.email_completed_at = auth.now(db)
            if delivery is None:
                item.email_status = "skipped"
                auth.audit(
                    db,
                    "reminder.email_delivery",
                    "system:pta5",
                    item.id,
                    outcome="skipped",
                    details={"email_status": "skipped"},
                )
                return "skipped"

        recipient_email, context = delivery
        status, provider_message_id = attempt_notification_email(
            auth, recipient_email, "activity_reminder", context
        )

        with Session(auth.engine) as db, db.begin():
            item = db.get(ActivityReminder, reminder_id, with_for_update=True)
            if (
                not item
                or item.email_status != "unconfirmed"
                or item.email_completed_at is None
            ):
                return None
            item.email_status = status
            auth.audit(
                db,
                "reminder.email_delivery",
                "system:pta5",
                item.id,
                outcome=status,
                details={
                    "email_status": status,
                    **(
                        {"provider_message_id": provider_message_id}
                        if provider_message_id is not None
                        else {}
                    ),
                },
            )
        return status
    except Exception:
        # The precommitted completion timestamp makes an unknown outcome terminal.
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    url = database_url()
    policy = load_policy(url)
    if not policy:
        parser.exit(1, "Reminder dispatch refused.\n")
    engine = make_engine(url)
    try:
        count = dispatch_due_reminders(AuthService(engine, policy), args.today)
    finally:
        engine.dispose()
    print(f"{count} reminder cycle(s) created.")


if __name__ == "__main__":
    main()
