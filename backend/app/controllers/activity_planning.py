from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, cast
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.auth.models import User
from app.controllers import activity_review
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityAssignment,
    ActivityContributor,
    ActivityRevision,
    AnnualPTA,
    Operation,
    Project,
    Subtask,
    VirementConfirmation,
    VirementRequest,
)
from app.planning.core.permission_eligibility import responsibility_condition
from app.planning.core.service import (
    CONTEXT,
    activity_item,
    build_revision_snapshot,
    fingerprint,
    get_activity,
    get_activity_for_command,
    has_financial_processing,
    locked_mutation,
    principal,
    require_agent_assignment,
    require_covered_ptas,
    revision_item,
)
from app.planning.core.task_hierarchy import percentage
from app.planning.notifications.assignment_notifications import (
    record_assignment_notification,
)
from app.planning.notifications.workflow_notifications import (
    mark_review_handled,
    record_review_notifications,
)
from app.query.activity_planning import amendment_audits, amendment_projection
from app.serializers.activity_planning import (
    AmendmentInput,
    AssignmentReplace,
    TransferCancellationInput,
    TransferInput,
    TransferTaskDates,
    WithdrawalCancellationInput,
    WithdrawalInput,
)


@dataclass(frozen=True)
class ActivityPlanningResult:
    payload: dict[str, Any]
    location: str | None = None
    workflow_notification_ids: tuple[str, ...] = ()
    assignment_notification_ids: tuple[str, ...] = ()


def _reviewed_transfer_dates(
    base_operations: list[dict[str, Any]],
    submitted: list[TransferTaskDates],
    *,
    source_start: date,
    target_start: date,
    target_end: date,
    manual_dates: bool = False,
    executed_tasks: set[str] | None = None,
    executed_subtasks: set[str] | None = None,
    completed_tasks: set[str] | None = None,
    completed_subtasks: set[str] | None = None,
) -> dict[str, TransferTaskDates]:
    executed_tasks = executed_tasks or set()
    executed_subtasks = executed_subtasks or set()
    completed_tasks = completed_tasks or set()
    completed_subtasks = completed_subtasks or set()
    submitted_by_id = {row.id: row for row in submitted}
    if len(submitted_by_id) != len(submitted) or set(submitted_by_id) != {
        cast(str, row.get("id")) for row in base_operations
    }:
        raise AuthError(409, "transfer_hierarchy_stale")
    delta = target_start - source_start
    for fact in base_operations:
        task_id = cast(str, fact["id"])
        task = submitted_by_id[task_id]
        if manual_dates and task_id in completed_tasks:
            expected_start = fact.get("planned_start")
            expected_end = fact.get("planned_end")
        elif manual_dates and task_id in executed_tasks:
            expected_start = fact.get("planned_start")
            expected_end = task.planned_end
        elif manual_dates:
            expected_start = task.planned_start
            expected_end = task.planned_end
        else:
            expected_start = activity_review.shifted_date(
                fact.get("planned_start"), delta
            )
            expected_end = activity_review.shifted_date(fact.get("planned_end"), delta)
        if (task.planned_start, task.planned_end) != (expected_start, expected_end):
            raise AuthError(422, "transfer_dates_invalid")
        if (
            manual_dates
            and task_id not in executed_tasks
            and (not task.planned_start or not task.planned_end)
        ):
            raise AuthError(422, "transfer_dates_invalid")
        if expected_start and (
            not expected_end
            or expected_start > expected_end
            or expected_start < target_start.isoformat()
            or cast(str, expected_end) > target_end.isoformat()
        ):
            raise AuthError(422, "transfer_dates_outside_activity")
        child_facts = [
            cast(dict[str, Any], child)
            for child in fact.get("subtasks", [])
            if isinstance(child, dict)
        ]
        children_by_id = {row.id: row for row in task.subtasks}
        if len(children_by_id) != len(task.subtasks) or set(children_by_id) != {
            cast(str, child.get("id")) for child in child_facts
        }:
            raise AuthError(409, "transfer_hierarchy_stale")
        for child_fact in child_facts:
            child = children_by_id[cast(str, child_fact["id"])]
            if manual_dates and child.id in completed_subtasks:
                child_start = child_fact.get("planned_start")
                child_end = child_fact.get("planned_end")
            elif manual_dates and child.id in executed_subtasks:
                child_start = child_fact.get("planned_start")
                child_end = child.planned_end
            elif manual_dates:
                child_start = child.planned_start
                child_end = child.planned_end
            else:
                child_start = activity_review.shifted_date(
                    child_fact.get("planned_start"), delta
                )
                child_end = activity_review.shifted_date(
                    child_fact.get("planned_end"), delta
                )
            if (child.planned_start, child.planned_end) != (
                child_start,
                child_end,
            ):
                raise AuthError(422, "transfer_dates_invalid")
            if (
                manual_dates
                and child.id not in executed_subtasks
                and (not child.planned_start or not child.planned_end)
            ):
                raise AuthError(422, "transfer_dates_invalid")
            if child_start and (
                expected_start is None
                or expected_end is None
                or child_end is None
                or child_start > child_end
                or child_start < expected_start
                or cast(str, child_end) > expected_end
            ):
                raise AuthError(422, "transfer_dates_outside_task")
    return submitted_by_id


def _apply_reviewed_transfer_dates(
    operations: list[dict[str, Any]], reviewed: dict[str, TransferTaskDates]
) -> None:
    for fact in operations:
        task = reviewed[cast(str, fact["id"])]
        fact["planned_start"] = task.planned_start
        fact["planned_end"] = task.planned_end
        children = {row.id: row for row in task.subtasks}
        for child in fact.get("subtasks", []):
            reviewed_child = children[cast(str, child["id"])]
            child["planned_start"] = reviewed_child.planned_start
            child["planned_end"] = reviewed_child.planned_end


def request_transfer(
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
    identifier: str,
    body: TransferInput,
) -> ActivityPlanningResult:
    import json

    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, secret, csrf, permission="planning.transfer", mutation=True
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        # Transfers preserve existing execution and financial facts; only
        # withdrawal requires an activity with no recorded execution.
        activity_review.lifecycle_eligible(db, auth, item, allow_execution=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if item.approved_revision_id != body.expected_approved_revision_id:
            raise AuthError(409, "transfer_ineligible")
        try:
            planned_end = date.fromisoformat(body.planned_end)
        except ValueError:
            raise AuthError(422, "input_invalid") from None
        manual_dates = body.target_pta_id is not None
        if not manual_dates:
            if item.transfer_id is None:
                raise AuthError(422, "pta_required")
            pending_revision = db.get(ActivityRevision, item.current_revision_id)
            pending_transfer = (
                pending_revision.snapshot.get("transfer") if pending_revision else None
            )
            if isinstance(pending_transfer, dict) and pending_transfer.get(
                "manual_dates"
            ):
                raise AuthError(422, "pta_required")
        operation_rows = list(
            db.scalars(select(Operation).where(Operation.activity_id == item.id))
        )
        subtask_rows = list(
            db.scalars(select(Subtask).where(Subtask.activity_id == item.id))
        )
        execution_rows = cast(
            list[Operation | Subtask], [*operation_rows, *subtask_rows]
        )
        has_execution_record = any(
            row.execution_started_at is not None
            or row.execution_completed
            or row.actual_spent is not None
            or bool(row.execution_observation)
            or row.manual_progress_basis_points is not None
            for row in execution_rows
        )
        project = db.get(Project, item.request_project_id, with_for_update=True)
        if (
            not project
            or project.state != "active"
            or item.amendment_id
            or item.withdrawal_id
        ):
            raise AuthError(409, "transfer_ineligible")
        target = None
        if manual_dates:
            target = db.get(AnnualPTA, body.target_pta_id, with_for_update=True)
            if not target or target.project_id != project.id:
                raise AuthError(409, "pta_required")
            target_year = target.year
            if target_year <= item.placement_year:
                raise AuthError(422, "input_invalid")
            if has_execution_record:
                planned_start = item.planned_start
            else:
                if body.planned_start is None:
                    raise AuthError(422, "input_invalid")
                try:
                    planned_start = date.fromisoformat(body.planned_start)
                except ValueError:
                    raise AuthError(422, "input_invalid") from None
                if planned_start.year != target_year:
                    raise AuthError(422, "input_invalid")
            if planned_start is None or planned_end < planned_start:
                raise AuthError(422, "input_invalid")
            if not planned_start.year <= target_year <= planned_end.year:
                raise AuthError(422, "input_invalid")
        else:
            if body.planned_start is None:
                raise AuthError(422, "input_invalid")
            try:
                planned_start = date.fromisoformat(body.planned_start)
            except ValueError:
                raise AuthError(422, "input_invalid") from None
            target_year = planned_start.year
            if (
                planned_end < planned_start
                or target_year <= item.placement_year
                or target_year > 2200
            ):
                raise AuthError(422, "input_invalid")
            target = db.scalar(
                select(AnnualPTA).where(
                    AnnualPTA.project_id == project.id, AnnualPTA.year == target_year
                )
            )
        if not target:
            raise AuthError(409, "pta_required")
        require_covered_ptas(db, project.id, planned_start, planned_end)
        correcting = item.transfer_id is not None
        prior: ActivityRevision | None = None
        prior_transfer: dict[str, Any] = {}
        if correcting:
            if (
                item.state not in {"returned_supervisor", "returned_validator"}
                or body.transfer_id != item.transfer_id
                or body.expected_revision_id != item.current_revision_id
            ):
                raise AuthError(409, "transfer_stale")
            prior = db.get(ActivityRevision, item.current_revision_id)
            if not prior or not isinstance(prior.snapshot.get("transfer"), dict):
                raise AuthError(409, "transfer_stale")
            prior_transfer = cast(dict[str, Any], prior.snapshot["transfer"])
            transfer_id = item.transfer_id
        else:
            if (
                item.state != "approved"
                or item.transfer_id
                or body.transfer_id is not None
                or body.expected_revision_id is not None
            ):
                raise AuthError(409, "transfer_ineligible")
            transfer_id = str(uuid4())
        approved = db.get(ActivityRevision, item.approved_revision_id)
        if not approved:
            raise AuthError(409, "transfer_base_invalid")
        try:
            source_start = date.fromisoformat(
                cast(str, approved.snapshot["planned_start"])
            )
            base_operations = cast(
                list[dict[str, Any]], approved.snapshot["operations"]
            )
        except (KeyError, TypeError, ValueError):
            raise AuthError(409, "transfer_base_invalid") from None
        executed_tasks = {
            row.id
            for row in operation_rows
            if row.execution_started_at is not None
            or row.execution_completed
            or row.actual_spent is not None
            or bool(row.execution_observation)
            or row.manual_progress_basis_points is not None
        }
        executed_subtasks = {
            row.id
            for row in subtask_rows
            if row.execution_started_at is not None
            or row.execution_completed
            or row.actual_spent is not None
            or bool(row.execution_observation)
            or row.manual_progress_basis_points is not None
        }
        completed_tasks = {row.id for row in operation_rows if row.execution_completed}
        completed_subtasks = {row.id for row in subtask_rows if row.execution_completed}
        reviewed_dates = _reviewed_transfer_dates(
            base_operations,
            body.tasks,
            source_start=source_start,
            target_start=planned_start,
            target_end=planned_end,
            manual_dates=manual_dates,
            executed_tasks=executed_tasks,
            executed_subtasks=executed_subtasks,
            completed_tasks=completed_tasks,
            completed_subtasks=completed_subtasks,
        )
        now = auth.now(db)
        if not db.scalar(
            select(ActivityContributor.id).where(
                ActivityContributor.activity_id == item.id,
                ActivityContributor.user_id == actor.id,
                ActivityContributor.kind == "content",
            )
        ):
            db.add(
                ActivityContributor(
                    context_id=CONTEXT,
                    activity_id=item.id,
                    user_id=actor.id,
                    contributed_at=now,
                )
            )
            db.flush()
        snapshot = build_revision_snapshot(db, item, actor, now)
        for key in (
            "amendment_id",
            "amendment_reason",
            "base_approved_revision_id",
            "withdrawal",
            "transfer",
        ):
            snapshot.pop(key, None)
        snapshot["planned_start"] = body.planned_start
        if manual_dates:
            snapshot["planned_start"] = planned_start.isoformat()
        snapshot["planned_end"] = body.planned_end
        _apply_reviewed_transfer_dates(
            cast(list[dict[str, Any]], snapshot["operations"]), reviewed_dates
        )
        snapshot["pta"] = {"id": None, "year": target_year}
        snapshot["transfer"] = {
            "id": transfer_id,
            "reason": body.reason,
            "base_approved_revision_id": item.approved_revision_id,
            "source_pta": {"id": item.pta_id, "year": item.placement_year},
            "target_year": target_year,
            "target_pta_id": str(target.id),
            "manual_dates": manual_dates,
        }
        if correcting and (
            prior_transfer.get("reason") == body.reason
            and prior_transfer.get("target_pta_id") == str(target.id)
            and prior is not None
            and prior.snapshot.get("planned_start") == body.planned_start
            and prior.snapshot.get("planned_end") == body.planned_end
            and activity_review.transfer_date_facts(prior.snapshot.get("operations"))
            == activity_review.transfer_date_facts(snapshot.get("operations"))
        ):
            raise AuthError(409, "correction_unchanged")
        fingerprint_value = fingerprint(snapshot)
        snapshot["content_fingerprint"] = fingerprint_value
        encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode()
        if len(encoded) > 1_048_576:
            raise AuthError(422, "revision_too_large")
        revision = ActivityRevision(
            context_id=CONTEXT,
            activity_id=item.id,
            revision_number=(
                db.scalar(
                    select(func.max(ActivityRevision.revision_number)).where(
                        ActivityRevision.activity_id == item.id
                    )
                )
                or 0
            )
            + 1,
            snapshot=snapshot,
            fingerprint=fingerprint_value,
            submitter_id=actor.id,
            submitted_at=now,
        )
        db.add(revision)
        db.flush()
        before = activity_item(db, item, actor.role, actor.id)
        item.transfer_id = transfer_id
        item.current_revision_id = revision.id
        item.state = "submitted"
        item.version += 1
        item.updated_at = now
        db.flush()
        after = activity_item(db, item, actor.role, actor.id)
        activity_review.workflow_audit(
            auth, db, "activity.transfer_submit", actor, item, before, after, revision
        )
        notification_ids = record_review_notifications(
            db, auth, item, revision, "supervisor"
        )
        payload = revision_item(db, revision)
        payload["activity_version"] = item.version
        return ActivityPlanningResult(
            payload=payload,
            location=f"/api/v1/activities/{item.id}/revisions/{revision.id}/",
            workflow_notification_ids=tuple(notification_ids),
        )


def cancel_transfer(
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
    identifier: str,
    transfer_id: str,
    body: TransferCancellationInput,
) -> ActivityPlanningResult:
    try:
        transfer_id = str(UUID(transfer_id))
    except ValueError:
        raise AuthError(409, "transfer_stale") from None
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, secret, csrf, permission="planning.cancel_request", mutation=True
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if (
            item.transfer_id != transfer_id
            or item.current_revision_id != body.expected_revision_id
            or item.approved_revision_id != body.expected_approved_revision_id
            or item.state
            not in {
                "submitted",
                "prevalidated",
                "returned_supervisor",
                "returned_validator",
            }
        ):
            raise AuthError(409, "transfer_stale")
        revision = db.get(ActivityRevision, item.current_revision_id)
        if not revision or not isinstance(revision.snapshot.get("transfer"), dict):
            raise AuthError(409, "transfer_stale")
        before = activity_item(db, item, actor.role, actor.id)
        now = auth.now(db)
        mark_review_handled(db, revision.id, "supervisor", now)
        mark_review_handled(db, revision.id, "validator", now)
        item.current_revision_id = item.approved_revision_id
        item.transfer_id = None
        item.state = "approved"
        item.version += 1
        item.updated_at = now
        db.flush()
        after = activity_item(db, item, actor.role, actor.id)
        auth.business_audit(
            db,
            "activity.transfer_cancel",
            actor.id,
            item.id,
            {
                "context_id": CONTEXT,
                "before": before,
                "after": after,
                "transfer": revision.snapshot["transfer"],
                "current_revision_id": revision.id,
                "cancellation": {
                    "reason": body.reason,
                    "actor_id": actor.id,
                    "occurred_at": now.isoformat(),
                },
            },
        )
        return ActivityPlanningResult(payload=after)


def request_withdrawal(
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
    identifier: str,
    body: WithdrawalInput,
) -> ActivityPlanningResult:
    import json

    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, secret, csrf, permission="planning.withdraw", mutation=True
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        activity_review.lifecycle_eligible(db, auth, item)
        if has_financial_processing(db, item.id):
            raise AuthError(409, "withdrawal_ineligible")
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if item.approved_revision_id != body.expected_approved_revision_id:
            raise AuthError(409, "withdrawal_ineligible")
        project = db.scalar(
            select(Project)
            .join(AnnualPTA, AnnualPTA.project_id == Project.id)
            .where(AnnualPTA.id == item.pta_id)
        )
        if (
            not project
            or project.state != "active"
            or item.amendment_id
            or item.transfer_id
        ):
            raise AuthError(409, "withdrawal_ineligible")
        correcting = item.withdrawal_id is not None
        if correcting:
            if (
                item.state not in {"returned_supervisor", "returned_validator"}
                or body.withdrawal_id != item.withdrawal_id
                or body.expected_revision_id != item.current_revision_id
            ):
                raise AuthError(409, "withdrawal_stale")
            prior = db.get(ActivityRevision, item.current_revision_id)
            if not prior:
                raise AuthError(409, "withdrawal_stale")
            prior_request = cast(dict[str, str], prior.snapshot.get("withdrawal"))
            if prior_request.get("reason") == body.reason:
                raise AuthError(409, "correction_unchanged")
            withdrawal_id = item.withdrawal_id
        else:
            if (
                item.state != "approved"
                or item.withdrawal_id
                or body.withdrawal_id is not None
                or body.expected_revision_id is not None
            ):
                raise AuthError(409, "withdrawal_ineligible")
            withdrawal_id = str(uuid4())
        approved = db.get(ActivityRevision, item.approved_revision_id)
        if not approved:
            raise AuthError(409, "withdrawal_base_invalid")
        now = auth.now(db)
        if not db.scalar(
            select(ActivityContributor.id).where(
                ActivityContributor.activity_id == item.id,
                ActivityContributor.user_id == actor.id,
                ActivityContributor.kind == "content",
            )
        ):
            db.add(
                ActivityContributor(
                    context_id=CONTEXT,
                    activity_id=item.id,
                    user_id=actor.id,
                    contributed_at=now,
                )
            )
            db.flush()
        snapshot = build_revision_snapshot(db, item, actor, now)
        snapshot.pop("amendment_id", None)
        snapshot.pop("amendment_reason", None)
        snapshot.pop("base_approved_revision_id", None)
        snapshot["withdrawal"] = {
            "id": withdrawal_id,
            "reason": body.reason,
            "base_approved_revision_id": item.approved_revision_id,
        }
        fingerprint_value = fingerprint(snapshot)
        snapshot["content_fingerprint"] = fingerprint_value
        encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode()
        if len(encoded) > 1_048_576:
            raise AuthError(422, "revision_too_large")
        revision = ActivityRevision(
            context_id=CONTEXT,
            activity_id=item.id,
            revision_number=(
                db.scalar(
                    select(func.max(ActivityRevision.revision_number)).where(
                        ActivityRevision.activity_id == item.id
                    )
                )
                or 0
            )
            + 1,
            snapshot=snapshot,
            fingerprint=fingerprint_value,
            submitter_id=actor.id,
            submitted_at=now,
        )
        db.add(revision)
        db.flush()
        before = activity_item(db, item, actor.role, actor.id)
        item.withdrawal_id = withdrawal_id
        item.current_revision_id = revision.id
        item.state = "submitted"
        item.version += 1
        item.updated_at = now
        db.flush()
        after = activity_item(db, item, actor.role, actor.id)
        activity_review.workflow_audit(
            auth, db, "activity.withdrawal_submit", actor, item, before, after, revision
        )
        notification_ids = record_review_notifications(
            db, auth, item, revision, "supervisor"
        )
        payload = revision_item(db, revision)
        payload["activity_version"] = item.version
        return ActivityPlanningResult(
            payload=payload,
            location=f"/api/v1/activities/{item.id}/revisions/{revision.id}/",
            workflow_notification_ids=tuple(notification_ids),
        )


def cancel_withdrawal(
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
    identifier: str,
    withdrawal_id: str,
    body: WithdrawalCancellationInput,
) -> ActivityPlanningResult:
    try:
        withdrawal_id = str(UUID(withdrawal_id))
    except ValueError:
        raise AuthError(409, "withdrawal_stale") from None
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, secret, csrf, permission="planning.cancel_request", mutation=True
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if (
            item.withdrawal_id != withdrawal_id
            or item.current_revision_id != body.expected_revision_id
            or item.approved_revision_id != body.expected_approved_revision_id
            or item.state
            not in {
                "submitted",
                "prevalidated",
                "returned_supervisor",
                "returned_validator",
            }
        ):
            raise AuthError(409, "withdrawal_stale")
        revision = db.get(ActivityRevision, item.current_revision_id)
        if not revision or not isinstance(revision.snapshot.get("withdrawal"), dict):
            raise AuthError(409, "withdrawal_stale")
        before = activity_item(db, item, actor.role, actor.id)
        now = auth.now(db)
        mark_review_handled(db, revision.id, "supervisor", now)
        mark_review_handled(db, revision.id, "validator", now)
        item.current_revision_id = item.approved_revision_id
        item.withdrawal_id = None
        item.state = "approved"
        item.version += 1
        item.updated_at = now
        db.flush()
        after = activity_item(db, item, actor.role, actor.id)
        auth.business_audit(
            db,
            "activity.withdrawal_cancel",
            actor.id,
            item.id,
            {
                "context_id": CONTEXT,
                "before": before,
                "after": after,
                "withdrawal": revision.snapshot["withdrawal"],
                "current_revision_id": revision.id,
                "cancellation": {
                    "reason": body.reason,
                    "actor_id": actor.id,
                    "occurred_at": now.isoformat(),
                },
            },
        )
        return ActivityPlanningResult(payload=after)


def open_amendment(
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
    identifier: str,
    body: AmendmentInput,
) -> ActivityPlanningResult:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            secret,
            csrf,
            permission="expense_correction.edit"
            if body.expense_changes is not None
            else "planning.amend",
            mutation=True,
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        from app.planning.finance.disbursement import (
            active_request,
            assert_disbursement_unfrozen,
        )

        correction_amount = None
        expense_facts = None
        if body.expense_changes is None:
            assert_disbursement_unfrozen(db, item.id)
        else:
            if item.state == "closed" or db.scalar(
                select(VirementConfirmation.id)
                .join(
                    VirementRequest,
                    VirementRequest.id == VirementConfirmation.request_id,
                )
                .where(VirementRequest.activity_id == item.id)
            ):
                raise AuthError(409, "correction_after_transfer")
            source = active_request(db, item.id, lock=True)
            if not source or source.state != "approved":
                raise AuthError(409, "correction_requires_approved_disbursement")
            from app.planning.finance.expense_correction import proposal

            expense_facts = proposal(db, item, body.expense_changes, actor.id)
            total = int(expense_facts["old_amount"])
            correction_amount = int(expense_facts["new_amount"])
        if (
            item.state != "approved"
            or item.amendment_id
            or item.withdrawal_id
            or item.transfer_id
            or item.approved_revision_id != body.expected_approved_revision_id
        ):
            raise AuthError(409, "amendment_ineligible")
        before = activity_item(db, item, actor.role, actor.id)
        now = auth.now(db)
        amendment_id = str(uuid4())
        item.amendment_id = amendment_id
        item.amendment_reason = body.reason
        item.amendment_correction_amount = correction_amount
        item.amendment_expense_facts = expense_facts
        item.amendment_original_spending_amount = (
            total if correction_amount is not None else None
        )
        item.state = "amendment_draft"
        item.version += 1
        item.updated_at = now
        db.flush()
        after = activity_item(db, item, actor.role, actor.id)
        auth.business_audit(
            db,
            "activity.amendment_open",
            actor.id,
            item.id,
            {
                "context_id": CONTEXT,
                "before": before,
                "after": after,
                "amendment": {
                    "id": amendment_id,
                    "reason": body.reason,
                    "base_approved_revision_id": item.approved_revision_id,
                    "opened_by_id": actor.id,
                    "opened_at": now.isoformat(),
                    **(
                        {
                            "correction_amount": str(correction_amount),
                            "old_amount": str(item.amendment_original_spending_amount),
                        }
                        if correction_amount is not None
                        else {}
                    ),
                },
            },
        )
        return ActivityPlanningResult(
            payload=after,
            location=f"/api/v1/activities/{item.id}/amendments/{amendment_id}/",
        )


def restore_approved_hierarchy(
    db: Session,
    item: Activity,
    approved_tasks: list[dict[str, Any]],
    *,
    actor_id: str,
    now: datetime,
) -> None:
    approved_task_ids = {str(row["id"]) for row in approved_tasks}
    tasks = {
        row.id: row
        for row in db.scalars(
            select(Operation)
            .where(Operation.activity_id == item.id)
            .order_by(Operation.id)
            .with_for_update()
        )
    }
    if not approved_task_ids.issubset(tasks):
        raise AuthError(409, "amendment_base_invalid")
    children = {
        row.id: row
        for row in db.scalars(
            select(Subtask)
            .where(Subtask.activity_id == item.id)
            .order_by(Subtask.id)
            .with_for_update()
        )
    }
    approved_child_ids = {
        str(child["id"])
        for task in approved_tasks
        for child in task.get("subtasks", [])
        if isinstance(child, dict)
    }
    if not approved_child_ids.issubset(children):
        raise AuthError(409, "amendment_base_invalid")
    for task in tasks.values():
        if task.removed_at is None:
            task.position += 1000
    for child in children.values():
        if child.removed_at is None:
            child.position += 1000
    db.flush()

    for position, saved in enumerate(approved_tasks, start=1):
        task = tasks[str(saved["id"])]
        task.type_id = str(saved["type_id"])
        task.name = str(saved["name"])
        task.description = str(saved.get("description", ""))
        task.allocation = int(str(saved["allocation"]))
        task.weight_basis_points = percentage(saved.get("weight"), required=False)
        task.planned_start = (
            date.fromisoformat(str(saved["planned_start"]))
            if saved.get("planned_start")
            else None
        )
        task.planned_end = (
            date.fromisoformat(str(saved["planned_end"]))
            if saved.get("planned_end")
            else None
        )
        task.position = int(saved.get("position", position))
        task.removed_at = None
        task.removed_by_id = None
        task.updated_by_id = actor_id
        task.updated_at = now
        for child_position, child_saved in enumerate(
            cast(list[dict[str, Any]], saved.get("subtasks", [])), start=1
        ):
            child = children[str(child_saved["id"])]
            child.task_id = task.id
            child.name = str(child_saved["name"])
            child.description = str(child_saved.get("description", ""))
            child.allocation = int(str(child_saved["allocation"]))
            child.weight_basis_points = percentage(
                child_saved.get("weight"), required=False
            )
            child.planned_start = (
                date.fromisoformat(str(child_saved["planned_start"]))
                if child_saved.get("planned_start")
                else None
            )
            child.planned_end = (
                date.fromisoformat(str(child_saved["planned_end"]))
                if child_saved.get("planned_end")
                else None
            )
            child.position = int(child_saved.get("position", child_position))
            child.removed_at = None
            child.removed_by_id = None
            child.updated_by_id = actor_id
            child.updated_at = now

    for child in children.values():
        if child.id not in approved_child_ids and child.removed_at is None:
            if child.execution_started_at is not None:
                raise AuthError(409, "amendment_base_invalid")
            child.removed_at = now
            child.removed_by_id = actor_id
    for task in tasks.values():
        if task.id not in approved_task_ids and task.removed_at is None:
            if task.execution_started_at is not None:
                raise AuthError(409, "amendment_base_invalid")
            task.removed_at = now
            task.removed_by_id = actor_id
    activity_review.recalculate_hierarchical_task_facts(db, approved_tasks)


def cancel_amendment(
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
    identifier: str,
    amendment_id: str,
    body: AmendmentInput,
) -> ActivityPlanningResult:
    try:
        amendment_id = str(UUID(amendment_id))
    except ValueError:
        raise AuthError(409, "amendment_stale") from None
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, secret, csrf, permission="activity.read", mutation=True
        )
        item = get_activity(db, identifier, actor=actor, lock=True)
        require_agent_assignment(db, item.id, actor, required=True)
        permission = (
            "expense_correction.cancel_request"
            if item.amendment_expense_facts
            else "planning.cancel_request"
        )
        if not permissions_for(db, actor).allows(permission):
            raise AuthError(403, "business_forbidden")
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if (
            item.amendment_id != amendment_id
            or item.approved_revision_id != body.expected_approved_revision_id
            or item.state
            not in {
                "amendment_draft",
                "submitted",
                "prevalidated",
                "returned_supervisor",
                "returned_validator",
            }
        ):
            raise AuthError(409, "amendment_stale")
        approved = db.get(ActivityRevision, item.approved_revision_id)
        if not approved:
            raise AuthError(409, "amendment_base_invalid")
        before = activity_item(db, item, actor.role, actor.id)
        candidate = amendment_projection(db, item)
        now = auth.now(db)
        approved_operations = cast(
            list[dict[str, Any]], approved.snapshot["operations"]
        )
        restore_approved_hierarchy(
            db, item, approved_operations, actor_id=actor.id, now=now
        )
        item.name = str(approved.snapshot["name"])
        item.description = str(approved.snapshot["description"])
        item.planned_start = date.fromisoformat(str(approved.snapshot["planned_start"]))
        item.planned_end = date.fromisoformat(str(approved.snapshot["planned_end"]))
        item.allocation = int(str(approved.snapshot["allocation"]))
        last_revision_id = (
            item.current_revision_id
            if item.current_revision_id != item.approved_revision_id
            else None
        )
        if last_revision_id:
            mark_review_handled(db, last_revision_id, "supervisor", now)
            mark_review_handled(db, last_revision_id, "validator", now)
        item.current_revision_id = item.approved_revision_id
        item.state = "approved"
        item.amendment_id = None
        item.amendment_reason = None
        item.amendment_correction_amount = None
        item.amendment_original_spending_amount = None
        item.amendment_expense_facts = None
        item.version += 1
        item.updated_at = now
        db.flush()
        after = activity_item(db, item, actor.role, actor.id)
        _opened, cancelled = amendment_audits(db, item, amendment_id)
        if cancelled:
            raise AuthError(409, "amendment_stale")
        auth.business_audit(
            db,
            "activity.amendment_cancel",
            actor.id,
            item.id,
            {
                "context_id": CONTEXT,
                "before": before,
                "after": after,
                "amendment": {
                    "id": amendment_id,
                    "reason": before["amendment"]["reason"],
                    "base_approved_revision_id": item.approved_revision_id,
                },
                "candidate": candidate,
                "last_revision_id": last_revision_id,
                "cancellation": {
                    "reason": body.reason,
                    "actor_id": actor.id,
                    "occurred_at": now.isoformat(),
                },
            },
        )
        return ActivityPlanningResult(payload=after)


def replace_assignments(
    auth: AuthService,
    secret: str | None,
    csrf: str | None,
    identifier: str,
    body: AssignmentReplace,
) -> ActivityPlanningResult:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            secret,
            csrf,
            permission="activity.assign",
            mutation=True,
        )
        targets = (
            list(
                db.scalars(
                    select(User)
                    .where(User.id.in_(body.agent_ids), responsibility_condition())
                    .order_by(User.id)
                    .with_for_update()
                )
            )
            if body.agent_ids
            else []
        )
        if len(targets) != len(body.agent_ids):
            raise AuthError(409, "assignment_ineligible")
        item = get_activity(db, identifier, actor=actor, lock=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if item.state in {"withdrawn", "closed"}:
            raise AuthError(409, "assignment_ineligible")
        current = {
            row.agent_id: row
            for row in db.scalars(
                select(ActivityAssignment)
                .where(
                    ActivityAssignment.activity_id == item.id,
                    ActivityAssignment.ended_at.is_(None),
                )
                .with_for_update()
            )
        }
        before = activity_item(db, item, actor.role, actor.id)
        if set(current) == set(body.agent_ids):
            return ActivityPlanningResult(payload=before)
        now = auth.now(db)
        for agent_id, assignment in current.items():
            if agent_id not in body.agent_ids:
                assignment.ended_at = now
                assignment.ended_by_id = actor.id
        notification_ids: list[str] = []
        for agent_id in body.agent_ids:
            if agent_id not in current:
                assignment = ActivityAssignment(
                    context_id=CONTEXT,
                    activity_id=item.id,
                    agent_id=agent_id,
                    assigned_by_id=actor.id,
                    assigned_at=now,
                )
                db.add(assignment)
                db.flush()
                notification_ids.append(
                    record_assignment_notification(db, auth, assignment)
                )
        item.version += 1
        item.updated_at = now
        db.flush()
        result = activity_item(db, item, actor.role, actor.id)
        auth.business_audit(
            db,
            "activity.assign_agents",
            actor.id,
            item.id,
            {"context_id": CONTEXT, "before": before, "after": result},
        )
        return ActivityPlanningResult(
            payload=result,
            assignment_notification_ids=tuple(notification_ids),
        )
