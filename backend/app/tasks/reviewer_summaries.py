"""Weekday email summaries for designated Activity and financial reviewers."""

from __future__ import annotations

import argparse
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import User
from app.auth.policy import load_policy
from app.controllers.authentication import AuthService
from app.core.database import make_engine
from app.planning.core.models import (
    Activity,
    ActivityContributor,
    ActivityRevision,
    ActivityRevisionDecision,
    ActivityWorkflowNotification,
    AnnualPTA,
    DisbursementRequest,
    FinancialWorkflowNotification,
    FundingRequest,
    OwnershipContext,
    Project,
    ReversementRequest,
    ReviewerSummaryDelivery,
    VirementRequest,
    ZeroSpendingDeclaration,
)
from app.planning.core.service import CONTEXT, locked_mutation
from app.planning.finance.reviewer_eligibility import financial_review_exclusions
from app.planning.notifications.financial_notifications import (
    DECISION_MODELS,
    excluded_reviewer_ids,
)
from app.planning.notifications.notification_delivery import (
    activity_action_url,
    attempt_notification_email,
    reviewer_summary_enabled,
)
from AppMain.settings import database_url

LOCAL_ZONE = ZoneInfo("Africa/Porto-Novo")
MAX_ITEMS = 20


def _candidate_rows(
    db: Session, auth: AuthService, recipient: User
) -> list[dict[str, object]]:
    activity_rows = db.execute(
        select(ActivityWorkflowNotification, Activity, AnnualPTA, Project)
        .join(Activity, Activity.id == ActivityWorkflowNotification.activity_id)
        .join(AnnualPTA, AnnualPTA.id == Activity.pta_id)
        .join(Project, Project.id == AnnualPTA.project_id)
        .where(
            ActivityWorkflowNotification.kind == "activity_review",
            ActivityWorkflowNotification.stage
            == (
                "supervisor" if recipient.role == "AGENT_VERIFICATEUR" else "validator"
            ),
            ActivityWorkflowNotification.handled_at.is_(None),
            Activity.state
            == (
                "submitted"
                if recipient.role == "AGENT_VERIFICATEUR"
                else "prevalidated"
            ),
            Activity.current_revision_id == ActivityWorkflowNotification.revision_id,
        )
        .order_by(Project.name, Activity.reference, ActivityWorkflowNotification.id)
    ).all()
    financial_rows = db.execute(
        select(FinancialWorkflowNotification, Activity, AnnualPTA, Project)
        .join(Activity, Activity.id == FinancialWorkflowNotification.activity_id)
        .join(AnnualPTA, AnnualPTA.id == Activity.pta_id)
        .join(Project, Project.id == AnnualPTA.project_id)
        .where(
            FinancialWorkflowNotification.kind == "financial_review",
            FinancialWorkflowNotification.stage
            == (
                "supervisor" if recipient.role == "AGENT_VERIFICATEUR" else "validator"
            ),
            FinancialWorkflowNotification.handled_at.is_(None),
            Activity.state.not_in({"closed", "withdrawn"}),
        )
        .order_by(Project.name, Activity.reference, FinancialWorkflowNotification.id)
    ).all()
    rows: list[dict[str, object]] = []
    seen: set[tuple[str, str, str, str | None, str | None]] = set()
    for item, activity, pta, project in activity_rows:
        if (
            recipient.role == "AGENT_VERIFICATEUR"
            and project.supervisor_id != recipient.id
        ):
            continue
        revision = db.get(ActivityRevision, item.revision_id)
        excluded = set(
            db.scalars(
                select(ActivityContributor.user_id).where(
                    ActivityContributor.activity_id == activity.id,
                    ActivityContributor.kind == "content",
                )
            )
        )
        if revision:
            excluded.add(revision.submitter_id)
            if recipient.role == "VALIDATEUR_DEFINITIF":
                actor_id = db.scalar(
                    select(ActivityRevisionDecision.actor_id).where(
                        ActivityRevisionDecision.revision_id == revision.id,
                        ActivityRevisionDecision.stage == "supervisor",
                        ActivityRevisionDecision.outcome == "prevalidated",
                    )
                )
                if actor_id:
                    excluded.add(actor_id)
        if recipient.id in excluded:
            continue
        key = ("activity", activity.id, item.revision_id, None, None)
        if key in seen:
            continue
        seen.add(key)
        rows.append(
            {
                "id": item.id,
                "project_name": project.name,
                "pta_name": pta.name,
                "activity_reference": activity.reference,
                "activity_name": activity.name,
                "request_label": "Revue d’activité",
                "action_url": activity_action_url(auth, activity),
            }
        )
    for item, activity, pta, project in financial_rows:
        if (
            recipient.role == "AGENT_VERIFICATEUR"
            and project.supervisor_id != recipient.id
        ):
            continue
        request_model = {
            "funding": FundingRequest,
            "disbursement": DisbursementRequest,
            "virement": VirementRequest,
            "zero_spending": ZeroSpendingDeclaration,
            "reversement": ReversementRequest,
        }.get(item.request_kind)
        request = db.get(request_model, item.request_id) if request_model else None
        if not request or request.state not in {"submitted", "prevalidated"}:
            continue
        excluded = excluded_reviewer_ids(request) | financial_review_exclusions(
            db, activity.id, request.submitter_id
        )
        if recipient.role == "VALIDATEUR_DEFINITIF":
            decision_model = DECISION_MODELS[item.request_kind]
            request_key = (
                decision_model.declaration_id
                if item.request_kind == "zero_spending"
                else decision_model.request_id
            )
            prevalidator_id = db.scalar(
                select(decision_model.actor_id).where(
                    request_key == request.id,
                    decision_model.stage == "supervisor",
                    decision_model.outcome == "prevalidated",
                )
            )
            if prevalidator_id:
                excluded.add(prevalidator_id)
        if recipient.id in excluded:
            continue
        key = ("financial", activity.id, "", item.request_kind, item.request_id)
        if key in seen:
            continue
        seen.add(key)
        rows.append(
            {
                "id": item.id,
                "project_name": project.name,
                "pta_name": pta.name,
                "activity_reference": activity.reference,
                "activity_name": activity.name,
                "request_label": f"Demande financière ({item.request_kind})",
                "action_url": activity_action_url(auth, activity),
            }
        )
    return rows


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
    except IntegrityError:
        return None
    return delivery


def dispatch_reviewer_summaries(auth: AuthService, now: datetime | None = None) -> int:
    if not reviewer_summary_enabled():
        return 0
    current = now or datetime.now(LOCAL_ZONE)
    if current.tzinfo is None:
        current = current.replace(tzinfo=LOCAL_ZONE)
    local_date = current.astimezone(LOCAL_ZONE).date()
    if current.astimezone(LOCAL_ZONE).weekday() >= 5 or current.astimezone(
        LOCAL_ZONE
    ).time() < time(8):
        return 0
    deliveries: list[tuple[str, str, dict[str, object], str]] = []
    with Session(auth.engine) as db, db.begin():
        auth.environment_verified(db)
        locked_mutation(db)
        context = db.get(OwnershipContext, CONTEXT)
        users = list(
            db.scalars(
                select(User).where(
                    User.state == "active",
                    User.role.in_(("AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF")),
                )
            )
        )
        for recipient in users:
            if recipient.role == "VALIDATEUR_DEFINITIF" and (
                not context or context.validator_recipient_id != recipient.id
            ):
                continue
            rows = _candidate_rows(db, auth, recipient)
            if not rows:
                continue
            visible_rows = rows[:MAX_ITEMS]
            delivery = _claim(db, auth, recipient, local_date, visible_rows, len(rows))
            if delivery is None:
                continue
            deliveries.append(
                (
                    recipient.email,
                    recipient.full_name,
                    {
                        "recipient_name": recipient.full_name,
                        "reviewer_role": "Superviseur"
                        if recipient.role == "AGENT_VERIFICATEUR"
                        else "Validateur",
                        "summary_date": local_date.strftime("%d/%m/%Y"),
                        "total_count": len(rows),
                        "items": visible_rows,
                        "omitted_count": max(0, len(rows) - len(visible_rows)),
                    },
                    delivery.id,
                )
            )
    for email, _name, context, identifier in deliveries:
        status, _provider_id = attempt_notification_email(
            auth, email, "reviewer_summary", context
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
    engine = make_engine(database_url())
    policy = load_policy()
    print(dispatch_reviewer_summaries(AuthService(engine, policy), args.now))


if __name__ == "__main__":
    main()
