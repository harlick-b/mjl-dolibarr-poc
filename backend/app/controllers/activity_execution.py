from typing import Any, cast
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import ActivityAssignment, Operation, Project, Subtask
from app.planning.core.service import (
    CONTEXT,
    get_activity_for_command,
    locked_mutation,
    principal,
)
from app.planning.core.task_hierarchy import manual_task_progress, percentage
from app.planning.operations.execution import (
    approved_operations,
    approved_planned_start,
    closure_blockers,
    execution_detail,
    execution_facts,
    pause_reason,
)
from app.serializers.activity_execution import ClosureInput, ExecutionMutation

PORTO_NOVO = ZoneInfo("Africa/Porto-Novo")
MAX_XOF = 9_223_372_036_854_775_807


def close_activity_execution(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: ClosureInput,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, *credentials, permission="execution.read", mutation=True
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if not permissions_for(db, actor).allows("activity.close"):
            raise AuthError(403, "business_forbidden")
        blockers = closure_blockers(db, item, lock=True)
        if blockers:
            raise AuthError(409, blockers[0])
        now = auth.now(db)
        assignments = list(
            db.scalars(
                select(ActivityAssignment)
                .where(
                    ActivityAssignment.activity_id == item.id,
                    ActivityAssignment.ended_at.is_(None),
                )
                .order_by(ActivityAssignment.id)
                .with_for_update()
            )
        )
        before_version = item.version
        item.state = "closed"
        item.closed_by_id = actor.id
        item.closed_at = now
        item.version += 1
        item.updated_at = now
        for assignment in assignments:
            assignment.ended_at = now
            assignment.ended_by_id = actor.id
        db.flush()
        auth.business_audit(
            db,
            "activity.closed",
            actor.id,
            item.id,
            {
                "context_id": CONTEXT,
                "activity_id": item.id,
                "approved_revision_id": item.approved_revision_id,
                "before_version": before_version,
                "version": item.version,
                "closed_by_id": actor.id,
                "closed_at": now.isoformat(),
                "ended_assignment_ids": [row.id for row in assignments],
            },
        )
        return execution_detail(db, item, actor.role, actor.id)


def record_task_execution(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    task_id: str,
    body: ExecutionMutation,
) -> dict[str, Any]:
    try:
        task_id = str(UUID(task_id))
    except ValueError:
        raise AuthError(404, "task_not_found") from None
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, *credentials, permission="execution.read", mutation=True
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if item.approved_revision_id != body.expected_approved_revision_id:
            raise AuthError(409, "approved_revision_stale")
        from app.planning.finance.disbursement import assert_disbursement_unfrozen

        assert_disbursement_unfrozen(db, item.id)
        project = db.get(Project, item.request_project_id, with_for_update=True)
        reason = pause_reason(db, item, project, allow_amendment_draft=True)
        if reason and reason != "funding_required":
            raise AuthError(409, reason)
        revision, operations = approved_operations(db, item, lock=True)
        approved_ids = {row.id for row, _fact in operations}
        active_ids = set(
            db.scalars(
                select(Operation.id)
                .where(
                    Operation.activity_id == item.id,
                    Operation.id.in_(approved_ids),
                    Operation.removed_at.is_(None),
                )
                .order_by(Operation.id)
                .with_for_update()
            )
        )
        if active_ids != approved_ids:
            raise AuthError(409, "execution_ineligible")
        selected = next(
            ((row, fact) for row, fact in operations if row.id == task_id), None
        )
        if not selected:
            raise AuthError(404, "task_not_found")
        operation, approved_fact = selected
        if approved_fact.get("subtasks"):
            raise AuthError(409, "task_progress_derived")
        assert body.execution_completed is not None
        assert body.execution_observation is not None
        weighted_task = approved_fact.get("weight") is not None
        manual_progress = percentage(
            body.progress,
            required=weighted_task,
            allow_zero=True,
            integer_only=True,
        )
        completed = (
            manual_progress == 10000 if weighted_task else body.execution_completed
        )
        if weighted_task and body.execution_completed != completed:
            raise AuthError(422, "execution_progress_inconsistent")
        if "actual_spent" not in body.model_fields_set:
            body.actual_spent = (
                str(operation.actual_spent)
                if operation.actual_spent is not None
                else None
            )
        current_progress = manual_task_progress(
            operation.manual_progress_basis_points,
            completed=operation.execution_completed,
            weighted=weighted_task,
        )
        progress_not_advanced = (
            manual_progress <= (current_progress or 0)
            if weighted_task and manual_progress is not None
            else not completed or operation.execution_completed
        )
        if reason == "funding_required" and not (
            body.correction_reason
            and operation.actual_spent is not None
            and body.actual_spent is not None
            and int(body.actual_spent) <= operation.actual_spent
            and progress_not_advanced
        ):
            raise AuthError(409, reason)
        rights = permissions_for(db, actor)
        expense_action = (
            "expense.record" if operation.actual_spent is None else "expense.correct"
        )
        if not (rights.allows("execution.progress") or rights.allows(expense_action)):
            raise AuthError(403, "business_forbidden")
        progress_changed = (
            (manual_progress or 0) != (current_progress or 0)
            or completed != operation.execution_completed
            or body.execution_observation != operation.execution_observation
        )
        expense_changed = (
            int(body.actual_spent) if body.actual_spent is not None else None
        ) != operation.actual_spent
        if (progress_changed and not rights.allows("execution.progress")) or (
            expense_changed and not rights.allows(expense_action)
        ):
            raise AuthError(403, "business_forbidden")
        if not rights.allows("execution.progress"):
            manual_progress = operation.manual_progress_basis_points
        before = execution_facts(operation)
        now = auth.now(db)
        correction_reason = body.correction_reason
        had_existing_execution = operation.execution_started_at is not None
        if operation.execution_started_at is None:
            if (
                body.actual_spent is None
                and not completed
                and manual_progress in (None, 0)
                and not body.execution_observation.strip()
            ):
                raise AuthError(422, "execution_progress_required")
            if now.astimezone(PORTO_NOVO).date() < approved_planned_start(revision):
                raise AuthError(409, "execution_too_early")
            operation.execution_started_at = now
        actual = int(body.actual_spent) if body.actual_spent is not None else None
        if actual is not None and actual > MAX_XOF:
            raise AuthError(422, "input_invalid")
        changed_existing = had_existing_execution and (
            actual != operation.actual_spent
            or body.execution_observation != operation.execution_observation
            or completed != operation.execution_completed
            or manual_progress != operation.manual_progress_basis_points
        )
        if changed_existing and not correction_reason:
            raise AuthError(422, "correction_reason_required")
        if correction_reason and not changed_existing:
            raise AuthError(422, "correction_reason_unexpected")
        operation.actual_spent = actual
        operation.execution_completed = completed
        operation.manual_progress_basis_points = manual_progress
        operation.execution_observation = body.execution_observation
        after_values = execution_facts(operation)
        if before == after_values:
            raise AuthError(409, "execution_unchanged")
        aggregate = sum(row.actual_spent or 0 for row, _fact in operations)
        if aggregate > MAX_XOF:
            raise AuthError(422, "amount_overflow")
        action = (
            "operation.execution_corrected"
            if changed_existing
            else "operation.execution_recorded"
        )
        item.version += 1
        item.updated_at = now
        db.flush()
        after = execution_facts(operation)
        auth.business_audit(
            db,
            action,
            actor.id,
            operation.id,
            {
                "context_id": CONTEXT,
                "activity_id": item.id,
                "operation_id": operation.id,
                "approved_revision_id": revision.id,
                "approved_allocation": cast(str, approved_fact["allocation"]),
                "before": before,
                "after": after,
                "correction_reason": correction_reason,
            },
        )
        return execution_detail(db, item, actor.role, actor.id)


def record_subtask_execution(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    task_id: str,
    subtask_id: str,
    body: ExecutionMutation,
) -> dict[str, Any]:
    try:
        task_id = str(UUID(task_id))
        subtask_id = str(UUID(subtask_id))
    except ValueError:
        raise AuthError(404, "subtask_not_found") from None
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, *credentials, permission="execution.read", mutation=True
        )
        item = get_activity_for_command(db, identifier, actor, assigned=True)
        if item.version != body.expected_version:
            raise AuthError(409, "activity_stale")
        if item.approved_revision_id != body.expected_approved_revision_id:
            raise AuthError(409, "approved_revision_stale")
        from app.planning.finance.disbursement import assert_disbursement_unfrozen

        assert_disbursement_unfrozen(db, item.id)
        project = db.get(Project, item.request_project_id, with_for_update=True)
        reason = pause_reason(db, item, project, allow_amendment_draft=True)
        if reason and reason != "funding_required":
            raise AuthError(409, reason)
        revision, tasks = approved_operations(db, item, lock=True)
        selected = next(((row, fact) for row, fact in tasks if row.id == task_id), None)
        if not selected:
            raise AuthError(404, "task_not_found")
        task, task_fact = selected
        approved_children = {
            cast(str, child["id"]): cast(dict[str, Any], child)
            for child in task_fact.get("subtasks", [])
            if isinstance(child, dict) and isinstance(child.get("id"), str)
        }
        child_fact = approved_children.get(subtask_id)
        if child_fact is None:
            raise AuthError(404, "subtask_not_found")
        children = list(
            db.scalars(
                select(Subtask)
                .where(
                    Subtask.task_id == task.id,
                    Subtask.removed_at.is_(None),
                )
                .order_by(Subtask.id)
                .with_for_update()
            )
        )
        if {row.id for row in children if row.id in approved_children} != set(
            approved_children
        ):
            raise AuthError(409, "execution_ineligible")
        child = next(row for row in children if row.id == subtask_id)
        assert body.execution_completed is not None
        assert body.execution_observation is not None
        manual_progress = percentage(
            body.progress, required=True, allow_zero=True, integer_only=True
        )
        assert manual_progress is not None
        completed = manual_progress == 10000
        if body.execution_completed != completed:
            raise AuthError(422, "execution_progress_inconsistent")
        if "actual_spent" not in body.model_fields_set:
            body.actual_spent = (
                str(child.actual_spent) if child.actual_spent is not None else None
            )
        current_progress = manual_task_progress(
            child.manual_progress_basis_points,
            completed=child.execution_completed,
            weighted=True,
        )
        assert current_progress is not None
        if reason == "funding_required" and not (
            body.correction_reason
            and child.actual_spent is not None
            and body.actual_spent is not None
            and int(body.actual_spent) <= child.actual_spent
            and manual_progress <= current_progress
        ):
            raise AuthError(409, reason)
        rights = permissions_for(db, actor)
        expense_action = (
            "expense.record" if child.actual_spent is None else "expense.correct"
        )
        if not (rights.allows("execution.progress") or rights.allows(expense_action)):
            raise AuthError(403, "business_forbidden")
        progress_changed = (
            (manual_progress or 0) != (current_progress or 0)
            or completed != child.execution_completed
            or body.execution_observation != child.execution_observation
        )
        expense_changed = (
            int(body.actual_spent) if body.actual_spent is not None else None
        ) != child.actual_spent
        if (progress_changed and not rights.allows("execution.progress")) or (
            expense_changed and not rights.allows(expense_action)
        ):
            raise AuthError(403, "business_forbidden")
        if not rights.allows("execution.progress"):
            manual_progress = child.manual_progress_basis_points
        before = execution_facts(child)
        now = auth.now(db)
        had_existing_execution = child.execution_started_at is not None
        if child.execution_started_at is None:
            if (
                body.actual_spent is None
                and manual_progress == 0
                and not body.execution_observation.strip()
            ):
                raise AuthError(422, "execution_progress_required")
            if now.astimezone(PORTO_NOVO).date() < approved_planned_start(revision):
                raise AuthError(409, "execution_too_early")
            child.execution_started_at = now
        actual = int(body.actual_spent) if body.actual_spent is not None else None
        if actual is not None and actual > MAX_XOF:
            raise AuthError(422, "input_invalid")
        changed_existing = had_existing_execution and (
            actual != child.actual_spent
            or body.execution_observation != child.execution_observation
            or completed != child.execution_completed
            or manual_progress != child.manual_progress_basis_points
        )
        if changed_existing and not body.correction_reason:
            raise AuthError(422, "correction_reason_required")
        if body.correction_reason and not changed_existing:
            raise AuthError(422, "correction_reason_unexpected")
        child.actual_spent = actual
        child.execution_completed = completed
        child.manual_progress_basis_points = manual_progress
        child.execution_observation = body.execution_observation
        if before == execution_facts(child):
            raise AuthError(409, "execution_unchanged")
        approved_children_rows = [
            row for row in children if row.id in approved_children
        ]
        known = [row.actual_spent for row in approved_children_rows]
        task_spending = (
            sum(cast(int, value) for value in known)
            if all(value is not None for value in known)
            else None
        )
        if task_spending is not None and task_spending > MAX_XOF:
            raise AuthError(422, "amount_overflow")
        task.actual_spent = task_spending
        task.execution_completed = all(
            row.execution_completed for row in approved_children_rows
        )
        starts = [
            row.execution_started_at
            for row in approved_children_rows
            if row.execution_started_at
        ]
        task.execution_started_at = min(starts) if starts else None
        aggregate = sum(row.actual_spent or 0 for row, _fact in tasks)
        if aggregate > MAX_XOF:
            raise AuthError(422, "amount_overflow")
        item.version += 1
        item.updated_at = now
        db.flush()
        auth.business_audit(
            db,
            "subtask.execution_corrected"
            if changed_existing
            else "subtask.execution_recorded",
            actor.id,
            child.id,
            {
                "context_id": CONTEXT,
                "activity_id": item.id,
                "task_id": task.id,
                "subtask_id": child.id,
                "approved_revision_id": revision.id,
                "approved_allocation": cast(str, child_fact["allocation"]),
                "before": before,
                "after": execution_facts(child),
                "correction_reason": body.correction_reason,
            },
        )
        return execution_detail(db, item, actor.role, actor.id)
