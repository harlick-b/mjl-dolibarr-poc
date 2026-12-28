from datetime import datetime
from typing import Any, Literal
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import and_, false, func, literal, or_, select, text, tuple_
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.auth.authorization import permissions_for
from app.auth.models import User
from app.auth.permissions import EffectivePermissions
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityAssignmentNotification,
    ActivityReminder,
    ActivityRevision,
    ActivityWorkflowNotification,
    AnnualPTA,
    FinancialWorkflowNotification,
    Project,
)
from app.planning.core.permission_eligibility import (
    FINANCIAL_PERMISSION_KINDS,
    FINANCIAL_REQUEST_ACTIONS,
    RESPONSIBILITY_ACTIONS,
    REVIEW_ACTIONS,
    financial_review_actions,
)
from app.planning.core.service import Cursor, principal, visible_activity_condition
from app.planning.notifications.financial_notifications import REQUEST_MODELS

Notification = (
    ActivityReminder
    | ActivityAssignmentNotification
    | ActivityWorkflowNotification
    | FinancialWorkflowNotification
)


def notification_permission_condition(
    model: type[Notification], rights: EffectivePermissions
) -> ColumnElement[bool]:
    if not rights.allows("business.read"):
        return false()
    responsible = any(rights.allows(action) for action in RESPONSIBILITY_ACTIONS)
    if model is ActivityAssignmentNotification:
        return literal(responsible)
    if model is ActivityWorkflowNotification:
        correction = (
            select(ActivityRevision.id)
            .where(
                ActivityRevision.id == model.revision_id,
                ActivityRevision.snapshot.has_key("expense_correction"),
            )
            .exists()
        )
        return or_(
            and_(
                model.stage == "agent",
                or_(
                    and_(
                        correction, literal(rights.allows("expense.correction_propose"))
                    ),
                    and_(~correction, literal(responsible)),
                ),
            ),
            *(
                and_(
                    model.stage == stage,
                    or_(
                        and_(
                            ~correction,
                            literal(any(rights.allows(action) for action in actions)),
                        ),
                        and_(
                            correction,
                            literal(
                                any(
                                    rights.allows(action)
                                    for action in financial_review_actions(
                                        "expense_correction", stage
                                    )
                                )
                            ),
                        ),
                    ),
                )
                for stage, actions in REVIEW_ACTIONS.items()
            ),
        )
    if model is FinancialWorkflowNotification:
        return or_(
            *(
                and_(
                    model.request_kind == kind,
                    or_(
                        and_(
                            model.stage == "agent",
                            literal(rights.allows(FINANCIAL_REQUEST_ACTIONS[kind])),
                        ),
                        *(
                            and_(
                                model.stage == stage,
                                literal(
                                    any(
                                        rights.allows(key)
                                        for key in financial_review_actions(
                                            permission_kind, stage
                                        )
                                    )
                                ),
                            )
                            for stage in ("supervisor", "validator")
                        ),
                    ),
                )
                for kind, permission_kind in FINANCIAL_PERMISSION_KINDS.items()
            )
        )
    return literal(True)  # F09 deadline reminders remain separate.


def _reminder_outputs(
    db: Session, items: list[ActivityReminder]
) -> dict[str, dict[str, Any]]:
    if not items:
        return {}
    contexts = {
        row.notification_id: row
        for row in db.execute(
            select(
                ActivityReminder.id.label("notification_id"),
                Activity.reference.label("activity_reference"),
                Activity.approved_revision_id.label("approved_revision_id"),
                ActivityRevision.snapshot["name"].astext.label("activity_name"),
                func.jsonb_typeof(ActivityRevision.snapshot["name"]).label(
                    "activity_name_type"
                ),
            )
            .select_from(ActivityReminder)
            .join(Activity, Activity.id == ActivityReminder.activity_id)
            .join(
                ActivityRevision,
                ActivityRevision.id == ActivityReminder.approved_revision_id,
            )
            .where(ActivityReminder.id.in_([item.id for item in items]))
        )
    }
    if len(contexts) != len(items):
        raise AuthError(409, "reminder_source_invalid")
    names: dict[str, str] = {}
    for notification_id, context in contexts.items():
        if context.activity_name_type != "string" or not isinstance(
            context.activity_name, str
        ):
            raise AuthError(409, "reminder_source_invalid")
        names[notification_id] = context.activity_name
    return {
        item.id: {
            "kind": "deadline",
            "id": item.id,
            "activity_id": item.activity_id,
            "activity_reference": contexts[item.id].activity_reference,
            "activity_name": names[item.id],
            "approved_revision_id": contexts[item.id].approved_revision_id,
            "planned_end": item.planned_end.isoformat(),
            "created_at": item.created_at.isoformat(),
            "read_at": item.read_at.isoformat() if item.read_at else None,
            "version": item.version,
        }
        for item in items
    }


def _assignment_outputs(
    db: Session, items: list[ActivityAssignmentNotification]
) -> dict[str, dict[str, Any]]:
    if not items:
        return {}
    contexts = {
        row.notification_id: row
        for row in db.execute(
            select(
                ActivityAssignmentNotification.id.label("notification_id"),
                Activity.reference.label("activity_reference"),
                Activity.name.label("activity_name"),
                Activity.approved_revision_id.label("approved_revision_id"),
                User.full_name.label("assigner_name"),
                User.email.label("assigner_email"),
                AnnualPTA.name.label("pta_name"),
                Project.name.label("project_name"),
            )
            .select_from(ActivityAssignmentNotification)
            .join(Activity, Activity.id == ActivityAssignmentNotification.activity_id)
            .join(User, User.id == ActivityAssignmentNotification.assigned_by_id)
            .join(AnnualPTA, AnnualPTA.id == Activity.pta_id)
            .join(Project, Project.id == AnnualPTA.project_id)
            .where(ActivityAssignmentNotification.id.in_([item.id for item in items]))
        )
    }
    if len(contexts) != len(items):
        raise AuthError(409, "notification_source_invalid")
    return {
        item.id: {
            "kind": "assignment",
            "id": item.id,
            "activity_id": item.activity_id,
            "activity_reference": contexts[item.id].activity_reference,
            "activity_name": contexts[item.id].activity_name,
            "approved_revision_id": contexts[item.id].approved_revision_id,
            "planned_end": None,
            "pta_name": contexts[item.id].pta_name,
            "project_name": contexts[item.id].project_name,
            "assigned_by": contexts[item.id].assigner_name
            or contexts[item.id].assigner_email,
            "created_at": item.created_at.isoformat(),
            "read_at": item.read_at.isoformat() if item.read_at else None,
            "version": item.version,
        }
        for item in items
    }


def _workflow_outputs(
    db: Session, items: list[ActivityWorkflowNotification]
) -> dict[str, dict[str, Any]]:
    if not items:
        return {}
    activities = {
        row.id: row
        for row in db.scalars(
            select(Activity).where(
                Activity.id.in_({item.activity_id for item in items})
            )
        )
    }
    if any(item.activity_id not in activities for item in items):
        raise AuthError(409, "notification_source_invalid")
    return {
        item.id: {
            "kind": item.kind,
            "id": item.id,
            "activity_id": item.activity_id,
            "activity_reference": activities[item.activity_id].reference,
            "activity_name": activities[item.activity_id].name,
            "approved_revision_id": activities[item.activity_id].approved_revision_id,
            "planned_end": None,
            "stage": item.stage,
            "reason": item.reason,
            "handled_at": item.handled_at.isoformat() if item.handled_at else None,
            "created_at": item.created_at.isoformat(),
            "read_at": item.read_at.isoformat() if item.read_at else None,
            "version": item.version,
        }
        for item in items
    }


def _financial_outputs(
    db: Session, items: list[FinancialWorkflowNotification]
) -> dict[str, dict[str, Any]]:
    if not items:
        return {}
    activities = {
        row.id: row
        for row in db.scalars(
            select(Activity).where(
                Activity.id.in_({item.activity_id for item in items})
            )
        )
    }
    if any(item.activity_id not in activities for item in items):
        raise AuthError(409, "notification_source_invalid")
    source_activities: dict[tuple[str, str], str] = {}
    for kind, model in REQUEST_MODELS.items():
        request_ids = {item.request_id for item in items if item.request_kind == kind}
        if request_ids:
            source_activities.update(
                ((kind, row.id), row.activity_id)
                for row in db.execute(
                    select(model.id, model.activity_id).where(model.id.in_(request_ids))
                )
            )
    for item in items:
        if (
            source_activities.get((item.request_kind, item.request_id))
            != item.activity_id
        ):
            raise AuthError(409, "notification_source_invalid")
    return {
        item.id: {
            "kind": item.kind,
            "id": item.id,
            "activity_id": item.activity_id,
            "activity_reference": activities[item.activity_id].reference,
            "activity_name": activities[item.activity_id].name,
            "approved_revision_id": activities[item.activity_id].approved_revision_id,
            "planned_end": None,
            "stage": item.stage,
            "reason": item.reason,
            "handled_at": item.handled_at.isoformat() if item.handled_at else None,
            "request_kind": item.request_kind,
            "created_at": item.created_at.isoformat(),
            "read_at": item.read_at.isoformat() if item.read_at else None,
            "version": item.version,
        }
        for item in items
    }


def list_notifications(
    auth: AuthService,
    session_id: str | None,
    limit: int,
    token: str | None,
    state: Literal["all", "unread"],
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        actor = principal(db, auth, session_id, permission="business.read")
        if actor.role in {"GARDE_DES_SCEAUX", "OBSERVATEUR", "PARTENAIRE"}:
            raise AuthError(403, "business_forbidden")
        rights = permissions_for(db, actor)
        cursor = Cursor(auth, "notifications", f"{actor.id}:{state}", limit)
        marker, direction = cursor.decode(token)
        marker_time: datetime | None = None
        marker_id: str | None = None
        if marker:
            try:
                marker_time_raw, marker_id_raw = marker.split("|", 1)
                marker_time = datetime.fromisoformat(marker_time_raw)
                marker_id = str(UUID(marker_id_raw))
            except (ValueError, TypeError):
                raise AuthError(422, "cursor_invalid") from None
        rows: list[
            ActivityReminder
            | ActivityAssignmentNotification
            | ActivityWorkflowNotification
            | FinancialWorkflowNotification
        ] = []
        total = 0
        for model, recipient_column in (
            (ActivityReminder, ActivityReminder.agent_id),
            (ActivityAssignmentNotification, ActivityAssignmentNotification.agent_id),
            (ActivityWorkflowNotification, ActivityWorkflowNotification.recipient_id),
            (
                FinancialWorkflowNotification,
                FinancialWorkflowNotification.recipient_id,
            ),
        ):
            visible_source = (
                select(Activity.id)
                .where(
                    Activity.id == model.activity_id,
                    visible_activity_condition(actor.id),
                )
                .exists()
            )
            base_conditions = [
                recipient_column == actor.id,
                visible_source,
                notification_permission_condition(model, rights),
            ]
            if state == "unread":
                base_conditions.append(model.read_at.is_(None))
            conditions = list(base_conditions)
            if marker_time and marker_id:
                pair = tuple_(model.created_at, model.id)
                conditions.append(
                    pair < tuple_(marker_time, marker_id)
                    if direction == "next"
                    else pair > tuple_(marker_time, marker_id)
                )
            order = (
                (model.created_at.desc(), model.id.desc())
                if direction == "next"
                else (model.created_at.asc(), model.id.asc())
            )
            rows.extend(
                db.scalars(
                    select(model).where(*conditions).order_by(*order).limit(limit + 1)
                )
            )
            total += int(
                db.scalar(
                    select(func.count()).select_from(model).where(*base_conditions)
                )
                or 0
            )
        rows.sort(
            key=lambda item: (item.created_at, item.id),
            reverse=direction == "next",
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(
            row: ActivityReminder
            | ActivityAssignmentNotification
            | ActivityWorkflowNotification
            | FinancialWorkflowNotification,
            move: str,
        ) -> str:
            mark = f"{row.created_at.isoformat()}|{row.id}"
            query = urlencode(
                {"limit": limit, "state": state, "cursor": cursor.encode(mark, move)}
            )
            return f"{auth.policy.origin}/api/v1/notifications/?{query}"

        assignment_outputs = _assignment_outputs(
            db,
            [row for row in rows if isinstance(row, ActivityAssignmentNotification)],
        )
        workflow_outputs = _workflow_outputs(
            db,
            [row for row in rows if isinstance(row, ActivityWorkflowNotification)],
        )
        financial_outputs = _financial_outputs(
            db,
            [row for row in rows if isinstance(row, FinancialWorkflowNotification)],
        )
        reminder_outputs = _reminder_outputs(
            db, [row for row in rows if isinstance(row, ActivityReminder)]
        )
        return {
            "object": "list",
            "count": total,
            "data": [
                reminder_outputs[row.id]
                if isinstance(row, ActivityReminder)
                else assignment_outputs[row.id]
                if isinstance(row, ActivityAssignmentNotification)
                else workflow_outputs[row.id]
                if isinstance(row, ActivityWorkflowNotification)
                else financial_outputs[row.id]
                for row in rows
            ],
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }


def notification_item(db: Session, item: Notification) -> dict[str, object]:
    if isinstance(item, ActivityReminder):
        return _reminder_outputs(db, [item])[item.id]
    if isinstance(item, ActivityAssignmentNotification):
        return _assignment_outputs(db, [item])[item.id]
    if isinstance(item, ActivityWorkflowNotification):
        return _workflow_outputs(db, [item])[item.id]
    return _financial_outputs(db, [item])[item.id]
