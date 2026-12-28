"""Financial events by their business date, independent of annual PTA placement."""

from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.planning.core.models import (
    Activity,
    ActivityRevision,
    DisbursementDecision,
    DisbursementRequest,
    ReversementDeclaration,
    VirementConfirmation,
    VirementDecision,
    VirementRequest,
)
from app.planning.reporting import amount, unavailable

PERIOD_KEYS = (
    "authorized_disbursements",
    "authorized_transfers",
    "confirmed_transfers",
    "recorded_spending",
    "accepted_spending",
    "completed_returns",
)


def period_events(
    db: Session, items: list[Activity], start: date, end: date
) -> list[dict[str, Any]]:
    activities = {item.id: item for item in items}
    if not activities:
        return []
    lower = datetime.combine(start, time.min, ZoneInfo("Africa/Porto-Novo"))
    upper = datetime.combine(
        end + timedelta(days=1), time.min, ZoneInfo("Africa/Porto-Novo")
    )
    approved_names: dict[str, str | None] = dict(
        db.execute(
            select(
                ActivityRevision.activity_id,
                ActivityRevision.snapshot["name"].as_string(),
            ).where(
                ActivityRevision.id.in_([item.approved_revision_id for item in items])
            )
        ).all()
    )
    events = []

    def add(
        identifier: str,
        activity_id: str,
        key: str,
        value: int,
        business_date: date,
        created_at: datetime,
        state: str,
    ) -> None:
        activity = activities[activity_id]
        events.append(
            {
                "id": identifier,
                "activity_id": activity_id,
                "name": approved_names.get(activity_id) or activity.name,
                "project_id": activity.request_project_id,
                "metric": key,
                "amount": value,
                "business_date": business_date.isoformat(),
                "created_at": created_at.isoformat(),
                "state": state,
            }
        )

    # Immutable approval events keep their original amount even if authority is
    # later capped or cancelled. These are not net/current payable balances.
    for request_id, activity_id, value, decided_at, submitted_at, state in db.execute(
        select(
            DisbursementRequest.id,
            DisbursementRequest.activity_id,
            DisbursementRequest.amount,
            DisbursementDecision.decided_at,
            DisbursementRequest.submitted_at,
            DisbursementRequest.state,
        )
        .join(
            DisbursementDecision,
            DisbursementDecision.request_id == DisbursementRequest.id,
        )
        .where(
            DisbursementRequest.activity_id.in_(activities),
            DisbursementDecision.stage == "validator",
            DisbursementDecision.outcome == "approved",
            DisbursementDecision.decided_at >= lower,
            DisbursementDecision.decided_at < upper,
        )
    ):
        add(
            request_id,
            activity_id,
            "authorized_disbursements",
            value,
            decided_at.astimezone(ZoneInfo("Africa/Porto-Novo")).date(),
            submitted_at,
            state,
        )
    for request_id, activity_id, value, decided_at, submitted_at, state in db.execute(
        select(
            VirementRequest.id,
            VirementRequest.activity_id,
            VirementRequest.amount,
            VirementDecision.decided_at,
            VirementRequest.submitted_at,
            VirementRequest.state,
        )
        .join(VirementDecision, VirementDecision.request_id == VirementRequest.id)
        .where(
            VirementRequest.activity_id.in_(activities),
            VirementDecision.stage == "validator",
            VirementDecision.outcome == "approved",
            VirementDecision.decided_at >= lower,
            VirementDecision.decided_at < upper,
        )
    ):
        add(
            request_id,
            activity_id,
            "authorized_transfers",
            value,
            decided_at.astimezone(ZoneInfo("Africa/Porto-Novo")).date(),
            submitted_at,
            state,
        )
    # Select the latest version first; filtering earlier would resurrect an old date.
    for confirmation in db.scalars(
        select(VirementConfirmation)
        .where(VirementConfirmation.activity_id.in_(activities))
        .ext(distinct_on(VirementConfirmation.request_id))
        .order_by(VirementConfirmation.request_id, VirementConfirmation.revision.desc())
    ):
        if start <= confirmation.transfer_date <= end:
            add(
                confirmation.id,
                confirmation.activity_id,
                "confirmed_transfers",
                confirmation.amount,
                confirmation.transfer_date,
                confirmation.recorded_at,
                "confirmed",
            )
    for declaration in db.scalars(
        select(ReversementDeclaration)
        .where(ReversementDeclaration.activity_id.in_(activities))
        .ext(distinct_on(ReversementDeclaration.activity_id))
        .order_by(
            ReversementDeclaration.activity_id,
            ReversementDeclaration.recorded_at.desc(),
            ReversementDeclaration.id.desc(),
        )
    ):
        if start <= declaration.return_date <= end:
            add(
                declaration.id,
                declaration.activity_id,
                "completed_returns",
                declaration.amount,
                declaration.return_date,
                declaration.recorded_at,
                "declared",
            )
    return events


def aggregate_period(events: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        key: unavailable("historical_data_unavailable")
        if key in ("recorded_spending", "accepted_spending")
        else amount(sum(event["amount"] for event in events if event["metric"] == key))
        for key in PERIOD_KEYS
    }
