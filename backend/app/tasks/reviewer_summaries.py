"""Weekday email summaries for designated Activity and financial reviewers."""

from __future__ import annotations

import argparse
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.authorization import permission_condition
from app.auth.models import User
from app.auth.policy import load_policy
from app.controllers.authentication import AuthService
from app.core.database import make_engine
from app.planning.core.models import ReviewerSummaryDelivery
from app.planning.core.service import CONTEXT, locked_mutation
from app.planning.notifications.notification_delivery import (
    attempt_notification_email,
)
from app.planning.notifications.reviewer_summary_items import candidate_rows
from AppMain.settings import database_url

LOCAL_ZONE = ZoneInfo("Africa/Porto-Novo")
MAX_ITEMS = 20


def _claim(
    db: Session,
    auth: AuthService,
    recipient: User,
    local_date: date,
    rows: list[dict[str, object]],
    total_count: int,
) -> ReviewerSummaryDelivery | None:
    existing = db.scalar(
        select(ReviewerSummaryDelivery)
        .where(
            ReviewerSummaryDelivery.recipient_id == recipient.id,
            ReviewerSummaryDelivery.local_date == local_date,
        )
        .with_for_update()
    )
    if existing:
        return None
    now = auth.now(db)
    item_ids = [str(row["id"]) for row in rows]
    delivery = ReviewerSummaryDelivery(
        context_id=CONTEXT,
        recipient_id=recipient.id,
        local_date=local_date,
        item_ids=item_ids,
        item_count=total_count,
        status="unconfirmed",
        created_at=now,
        completed_at=None,
        version=1,
    )
    try:
        with db.begin_nested():
            db.add(delivery)
            db.flush()
    except IntegrityError as error:
        if (
            getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            != "reviewer_summary_recipient_day_once"
        ):
            raise
        return None
    return delivery


def dispatch_reviewer_summaries(auth: AuthService, now: datetime | None = None) -> int:
    current = now or datetime.now(LOCAL_ZONE)
    if current.tzinfo is None:
        current = current.replace(tzinfo=LOCAL_ZONE)
    local_date = current.astimezone(LOCAL_ZONE).date()
    if current.astimezone(LOCAL_ZONE).weekday() >= 5 or current.astimezone(
        LOCAL_ZONE
    ).time() < time(8):
        return 0
    deliveries: list[tuple[str, dict[str, object], str]] = []
    with Session(auth.engine) as db, db.begin():
        auth.environment_verified(db)
        locked_mutation(db)
        users = list(
            db.scalars(
                select(User).where(
                    permission_condition("activity.read"),
                )
            )
        )
        attempted = set(
            db.scalars(
                select(ReviewerSummaryDelivery.recipient_id).where(
                    ReviewerSummaryDelivery.local_date == local_date,
                )
            )
        )
        for recipient in users:
            if recipient.id in attempted:
                continue
            rows = candidate_rows(db, auth, recipient)
            if not rows:
                continue
            presented = {
                identity
                for identities in db.scalars(
                    select(ReviewerSummaryDelivery.item_ids).where(
                        ReviewerSummaryDelivery.recipient_id == recipient.id,
                        ReviewerSummaryDelivery.status == "delivered",
                    )
                )
                for identity in identities
            }
            for row in rows:
                row["is_new"] = row["id"] not in presented
            rows.sort(
                key=lambda row: (
                    not row["is_new"],
                    row["project_name"],
                    row["activity_reference"],
                    row["id"],
                )
            )
            visible_rows = rows[:MAX_ITEMS]
            delivery = _claim(db, auth, recipient, local_date, visible_rows, len(rows))
            if delivery is None:
                continue
            deliveries.append(
                (
                    recipient.email,
                    {
                        "recipient_name": recipient.full_name,
                        "reviewer_role": "Examen des dossiers",
                        "summary_date": local_date.strftime("%d/%m/%Y"),
                        "total_count": len(rows),
                        "items": visible_rows,
                        "omitted_count": max(0, len(rows) - len(visible_rows)),
                        "queue_url": f"{auth.policy.origin}/dashboard",
                    },
                    delivery.id,
                )
            )
    for email, mail_context, identifier in deliveries:
        # A previous delivery may have taken time. Recheck current authority and
        # every listed record after the durable claim, before contacting mail.
        with Session(auth.engine) as db, db.begin():
            locked_mutation(db)
            delivery = db.get(ReviewerSummaryDelivery, identifier, with_for_update=True)
            if delivery is None:
                continue
            current_recipient = db.get(User, delivery.recipient_id)
            current_ids = (
                {row["id"] for row in candidate_rows(db, auth, current_recipient)}
                if current_recipient
                else set()
            )
            if not set(delivery.item_ids).issubset(current_ids):
                delivery.status = "skipped"
                delivery.completed_at = auth.now(db)
                continue
        status, _provider_id = attempt_notification_email(
            auth, email, "reviewer_summary", mail_context
        )
        with Session(auth.engine) as db, db.begin():
            delivery = db.get(ReviewerSummaryDelivery, identifier, with_for_update=True)
            if delivery and delivery.status == "unconfirmed":
                delivery.status = status
                delivery.completed_at = auth.now(db)
    return len(deliveries)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--now", type=datetime.fromisoformat)
    args = parser.parse_args()
    url = database_url()
    policy = load_policy(url)
    if not policy:
        parser.exit(1, "Reviewer summary dispatch refused.\n")
    engine = make_engine(url)
    try:
        print(dispatch_reviewer_summaries(AuthService(engine, policy), args.now))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
