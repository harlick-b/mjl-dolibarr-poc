from typing import Any, cast
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.models import Audit
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import Activity, ActivityRevision, OperationType
from app.planning.core.reader_projection import OVERSIGHT
from app.planning.core.service import (
    Cursor,
    get_activity,
    principal,
    revision_item,
    snapshot_projection,
    structural_content,
)


def amendment_audits(
    db: Session, item: Activity, amendment_id: str
) -> tuple[Audit, Audit | None]:
    rows = list(
        db.scalars(
            select(Audit)
            .where(
                Audit.target == item.id,
                Audit.action.in_(
                    ["activity.amendment_open", "activity.amendment_cancel"]
                ),
            )
            .order_by(Audit.occurred_at, Audit.id)
        )
    )
    matches = [
        row
        for row in rows
        if isinstance(row.business, dict)
        and isinstance(row.business.get("amendment"), dict)
        and row.business["amendment"].get("id") == amendment_id
    ]
    opened = next(
        (row for row in matches if row.action == "activity.amendment_open"), None
    )
    if not opened:
        raise AuthError(404, "amendment_not_found")
    cancelled = next(
        (row for row in matches if row.action == "activity.amendment_cancel"), None
    )
    return opened, cancelled


def amendment_projection(db: Session, item: Activity) -> dict[str, Any]:
    projection = structural_content(db, item)
    labels = {
        row.id: row.label
        for row in db.scalars(
            select(OperationType).where(
                OperationType.id.in_(
                    [
                        row["type_id"]
                        for row in projection["operations"]
                        if row["type_id"] is not None
                    ]
                )
            )
        )
    }
    for operation in projection["operations"]:
        operation["type_label"] = labels.get(operation["type_id"])
    projection["tasks"] = projection.pop("operations")
    return projection


def amendment_snapshot_projection(snapshot: dict[str, Any]) -> dict[str, Any]:
    projection = snapshot_projection(snapshot)
    snapshot_operations = {
        str(row["id"]): row
        for row in cast(list[dict[str, Any]], snapshot["operations"])
    }
    for operation in projection["tasks"]:
        operation["type_label"] = str(
            snapshot_operations[operation["id"]]["type_label"]
        )
    return projection


def amendment_detail(
    auth: AuthService,
    secret: str | None,
    identifier: str,
    amendment_id: str,
) -> dict[str, Any]:
    try:
        amendment_id = str(UUID(amendment_id))
    except ValueError:
        raise AuthError(404, "amendment_not_found") from None
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, secret, permission="business.read")
        item = get_activity(db, identifier, actor=actor, shared=True)
        submitted = None
        if actor.role in OVERSIGHT:
            submitted = db.scalar(
                select(ActivityRevision)
                .where(
                    ActivityRevision.activity_id == item.id,
                    ActivityRevision.snapshot["amendment_id"].as_string()
                    == amendment_id,
                )
                .order_by(ActivityRevision.revision_number.desc())
                .limit(1)
            )
            if not submitted:
                raise AuthError(404, "amendment_not_found")
        opened, cancelled = amendment_audits(db, item, amendment_id)
        opened_business = cast(dict[str, Any], opened.business)
        cancelled_business = (
            cast(dict[str, Any], cancelled.business) if cancelled else None
        )
        amendment = cast(dict[str, Any], opened_business["amendment"])
        cancellation = None
        last_revision_id = None
        if cancelled_business:
            candidate = cast(dict[str, Any], cancelled_business["candidate"])
            status = "cancelled"
            facts = cast(dict[str, Any], cancelled_business["cancellation"])
            cancellation = facts
            last_revision_id = cast(str | None, cancelled_business["last_revision_id"])
        elif item.amendment_id == amendment_id:
            candidate = amendment_projection(db, item)
            status = "active"
            if item.current_revision_id != item.approved_revision_id:
                last_revision_id = item.current_revision_id
        else:
            completed = next(
                (
                    row
                    for row in db.scalars(
                        select(ActivityRevision)
                        .where(ActivityRevision.activity_id == item.id)
                        .order_by(ActivityRevision.revision_number.desc())
                    )
                    if cast(dict[str, Any], row.snapshot).get("amendment_id")
                    == amendment_id
                ),
                None,
            )
            if not completed:
                raise AuthError(404, "amendment_not_found")
            candidate = amendment_snapshot_projection(
                cast(dict[str, Any], completed.snapshot)
            )
            status = "approved"
            last_revision_id = completed.id
        if submitted:
            candidate = amendment_snapshot_projection(submitted.snapshot)
            last_revision_id = submitted.id
        return {
            "id": amendment_id,
            "activity_id": item.id,
            "reason": amendment["reason"],
            "base_approved_revision_id": amendment["base_approved_revision_id"],
            "opened_by_id": amendment["opened_by_id"],
            "opened_at": amendment["opened_at"],
            "status": status,
            "candidate": candidate,
            "last_revision_id": last_revision_id,
            "cancellation": cancellation,
        }


def activity_revisions(
    auth: AuthService,
    secret: str | None,
    identifier: str,
    args: tuple[int, str | None],
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, secret, permission="history.activity_read")
        item = get_activity(db, identifier, actor=actor, shared=True)
        limit, token = args
        cursor = Cursor(auth, "activity-revisions", item.id, limit)
        marker, direction = cursor.decode(token)
        history: list[dict[str, Any]] = []
        for revision in db.scalars(
            select(ActivityRevision).where(ActivityRevision.activity_id == item.id)
        ):
            payload = revision_item(db, revision, include_snapshot=False)
            history.append(
                {
                    "id": revision.id,
                    "kind": "revision",
                    "occurred_at": revision.submitted_at.isoformat(),
                    "activity_id": revision.activity_id,
                    "revision_number": revision.revision_number,
                    "fingerprint": revision.fingerprint,
                    "submitter_id": revision.submitter_id,
                    "submitted_at": revision.submitted_at.isoformat(),
                    "decisions": payload["decisions"],
                    "amendment_id": cast(dict[str, Any], revision.snapshot).get(
                        "amendment_id"
                    ),
                    "withdrawal_id": (
                        cast(dict[str, Any], revision.snapshot)
                        .get("withdrawal", {})
                        .get("id")
                    ),
                    "transfer_id": (
                        cast(dict[str, Any], revision.snapshot)
                        .get("transfer", {})
                        .get("id")
                    ),
                    "reason": None,
                    "actor_id": None,
                }
            )
        for audit in (
            []
            if actor.role in OVERSIGHT
            else db.scalars(
                select(Audit).where(
                    Audit.target == item.id,
                    Audit.action.in_(
                        [
                            "activity.amendment_open",
                            "activity.amendment_cancel",
                            "activity.withdrawal_cancel",
                            "activity.transfer_cancel",
                        ]
                    ),
                )
            )
        ):
            facts = cast(dict[str, Any], audit.business)
            withdrawal_cancel = audit.action == "activity.withdrawal_cancel"
            transfer_cancel = audit.action == "activity.transfer_cancel"
            amendment = cast(
                dict[str, Any],
                facts["transfer"]
                if transfer_cancel
                else facts["withdrawal"]
                if withdrawal_cancel
                else facts["amendment"],
            )
            cancelled = audit.action == "activity.amendment_cancel"
            suffix = (
                "withdrawal-cancel"
                if withdrawal_cancel
                else "transfer-cancel"
                if transfer_cancel
                else "amendment-cancel"
                if cancelled
                else "amendment-open"
            )
            history.append(
                {
                    "id": f"{amendment['id']}:{suffix}",
                    "kind": (
                        "withdrawal_cancel"
                        if withdrawal_cancel
                        else "transfer_cancel"
                        if transfer_cancel
                        else "amendment_cancel"
                        if cancelled
                        else "amendment_open"
                    ),
                    "occurred_at": audit.occurred_at.isoformat(),
                    "revision_number": None,
                    "submitter_id": None,
                    "decisions": [],
                    "amendment_id": (
                        None
                        if withdrawal_cancel or transfer_cancel
                        else amendment["id"]
                    ),
                    "withdrawal_id": amendment["id"] if withdrawal_cancel else None,
                    "transfer_id": amendment["id"] if transfer_cancel else None,
                    "reason": (
                        facts["cancellation"]["reason"]
                        if cancelled or withdrawal_cancel or transfer_cancel
                        else amendment["reason"]
                    ),
                    "actor_id": audit.actor,
                }
            )

        def history_key(row: dict[str, Any]) -> tuple[str, str, str]:
            source = {
                "revision": "r",
                "amendment_open": "o",
                "amendment_cancel": "c",
                "withdrawal_cancel": "w",
                "transfer_cancel": "t",
            }[row["kind"]]
            return (row["occurred_at"], source, row["id"])

        history.sort(key=history_key, reverse=True)
        marker_key = None
        if marker:
            parts = marker.split("|", 2)
            if len(parts) != 3:
                raise AuthError(422, "cursor_invalid")
            marker_key = tuple(parts)
            history = [
                row
                for row in history
                if (
                    history_key(row) < marker_key
                    if direction == "next"
                    else history_key(row) > marker_key
                )
            ]
        if direction == "previous":
            history.reverse()
        total = (
            len(history)
            if marker_key is None
            else (
                db.scalar(
                    select(func.count())
                    .select_from(ActivityRevision)
                    .where(ActivityRevision.activity_id == item.id)
                )
                or 0
            )
            + (
                db.scalar(
                    select(func.count())
                    .select_from(Audit)
                    .where(
                        Audit.target == item.id,
                        Audit.action.in_(
                            [
                                "activity.amendment_open",
                                "activity.amendment_cancel",
                                "activity.withdrawal_cancel",
                                "activity.transfer_cancel",
                            ]
                        ),
                    )
                )
                or 0
            )
        )
        more = len(history) > limit
        rows = history[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: dict[str, Any], move: str) -> str:
            query = urlencode(
                {
                    "limit": limit,
                    "cursor": cursor.encode("|".join(history_key(row)), move),
                }
            )
            return (
                f"{auth.policy.origin}/api/v1/activities/{item.id}/revisions/?{query}"
            )

        return {
            "object": "list",
            "count": int(total or 0),
            "data": rows,
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }


def activity_revision_detail(
    auth: AuthService,
    secret: str | None,
    identifier: str,
    revision_id: str,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, secret, permission="history.activity_read")
        item = get_activity(db, identifier, actor=actor, shared=True)
        revision = db.scalar(
            select(ActivityRevision).where(
                ActivityRevision.id == revision_id,
                ActivityRevision.activity_id == item.id,
            )
        )
        if not revision:
            raise AuthError(404, "revision_not_found")
        return revision_item(db, revision)
