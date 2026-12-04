from typing import Any, cast
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.auth.models import Audit
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityRevision,
    ActivityRevisionDecision,
    DisbursementDecision,
    DisbursementRequest,
    Operation,
    Subtask,
)
from app.planning.core.service import (
    CONTEXT,
    has_approved_transfer_history,
    is_assigned_agent,
)
from app.planning.finance import actor_display_names
from app.planning.finance.request_attachments import (
    attachment_output,
)
from app.planning.operations.execution import (
    approved_operations,
    execution_facts,
)
from app.planning.operations.execution_read_facts import ExecutionReadFacts


def active_request(
    db: Session, activity_id: str, *, lock: bool = False
) -> DisbursementRequest | None:
    statement = (
        select(DisbursementRequest)
        .where(
            DisbursementRequest.activity_id == activity_id,
            DisbursementRequest.state.not_in(("returned", "cancelled")),
        )
        .order_by(
            DisbursementRequest.submitted_at.desc(), DisbursementRequest.id.desc()
        )
        .limit(1)
    )
    if lock:
        statement = statement.with_for_update()
    return db.scalar(statement)


def approved_sources(
    db: Session,
    item: Activity,
    *,
    lock: bool = False,
    read_facts: ExecutionReadFacts | None = None,
) -> list[DisbursementRequest]:
    if read_facts is not None:
        assert not lock
        transferred = any(
            "transfer" in read_facts.revisions[key].snapshot
            for key in read_facts.approved_revision_ids
        )
        return sorted(
            (
                row
                for row in read_facts.disbursements
                if row.state == "approved"
                and (
                    item.effective_spending_amount is not None
                    or transferred
                    or row.approved_revision_id == item.approved_revision_id
                )
            ),
            key=lambda row: row.submitted_at,
        )
    statement = select(DisbursementRequest).where(
        DisbursementRequest.activity_id == item.id,
        DisbursementRequest.state == "approved",
    )
    if item.effective_spending_amount is None and not has_approved_transfer_history(
        db, item
    ):
        statement = statement.where(
            DisbursementRequest.approved_revision_id == item.approved_revision_id
        )
    if lock:
        statement = statement.with_for_update()
    return list(db.scalars(statement.order_by(DisbursementRequest.submitted_at)))


def pending_request(
    db: Session, activity_id: str, *, lock: bool = False
) -> DisbursementRequest | None:
    statement = select(DisbursementRequest).where(
        DisbursementRequest.activity_id == activity_id,
        DisbursementRequest.state.in_(("submitted", "prevalidated")),
    )
    if lock:
        statement = statement.with_for_update()
    return db.scalar(statement)


def approved_amount(
    db: Session, activity_id: str, approved_revision_id: str, *, lock: bool = False
) -> int:
    item = db.get(Activity, activity_id)
    if item is None or item.approved_revision_id != approved_revision_id:
        raise AuthError(409, "financial_basis_stale")
    return sum(row.amount for row in approved_sources(db, item, lock=lock))


def financial_freeze_reason(
    db: Session, activity_id: str, *, lock: bool = False
) -> str | None:
    if active_request(db, activity_id, lock=lock):
        return "disbursement_frozen"
    from app.planning.finance.zero_spending import current_declaration

    if current_declaration(db, activity_id, lock=lock):
        return "zero_spending_frozen"
    return None


def assert_disbursement_unfrozen(db: Session, activity_id: str) -> None:
    reason = financial_freeze_reason(db, activity_id, lock=True)
    if reason:
        raise AuthError(409, reason)


def expense_correction_available(db: Session, item: Activity) -> bool:
    """Whether an approved, untransferred spending basis can be corrected."""
    if (
        item.state != "approved"
        or item.closed_at
        or item.amendment_id
        or item.effective_spending_amount == 0
    ):
        return False
    source = active_request(db, item.id)
    if not source or source.state != "approved":
        return False
    from app.planning.core.models import VirementConfirmation, VirementRequest

    return not db.scalar(
        select(VirementConfirmation.id)
        .join(VirementRequest, VirementRequest.id == VirementConfirmation.request_id)
        .where(VirementRequest.activity_id == item.id)
    )


def decisions(db: Session, request_id: str) -> list[DisbursementDecision]:
    return list(
        db.scalars(
            select(DisbursementDecision)
            .where(DisbursementDecision.request_id == request_id)
            .order_by(DisbursementDecision.decided_at, DisbursementDecision.id)
        )
    )


def verified_financial_basis(
    db: Session,
    item: Activity,
    *,
    lock: bool = True,
    allow_zero: bool = False,
    read_facts: ExecutionReadFacts | None = None,
) -> tuple[int, list[dict[str, object]], set[str]]:
    from app.planning.finance.funding_basis import funding_reason

    assert not (lock and read_facts is not None)
    reason = funding_reason(db, item, read_facts=read_facts)
    if reason:
        raise AuthError(409, reason)
    revision, approved = approved_operations(db, item, lock=lock, read_facts=read_facts)
    operation_statement = (
        select(Operation).where(Operation.activity_id == item.id).order_by(Operation.id)
    )
    if lock:
        operation_statement = operation_statement.with_for_update()
    all_rows = (
        read_facts.operations
        if read_facts is not None
        else list(db.scalars(operation_statement))
    )
    active_ids = {row.id for row in all_rows if row.removed_at is None}
    approved_ids = {row.id for row, _ in approved}
    approved_child_ids = {
        str(child["id"])
        for _row, fact in approved
        for child in fact.get("subtasks", [])
        if isinstance(child, dict) and isinstance(child.get("id"), str)
    }
    subtask_statement = (
        select(Subtask).where(Subtask.activity_id == item.id).order_by(Subtask.id)
    )
    if lock:
        subtask_statement = subtask_statement.with_for_update()
    all_children = (
        read_facts.subtasks
        if read_facts is not None
        else list(db.scalars(subtask_statement))
    )
    active_child_ids = {child.id for child in all_children if child.removed_at is None}
    removed_children = [child for child in all_children if child.removed_at is not None]
    removed = [row for row in all_rows if row.removed_at is not None]
    if (
        not all_rows
        or active_ids != approved_ids
        or active_child_ids != approved_child_ids
        or any(
            row.execution_started_at is not None
            or row.execution_completed
            or row.actual_spent is not None
            or bool(row.execution_observation)
            for row in removed
        )
        or any(
            child.execution_started_at is not None
            or child.execution_completed
            or child.actual_spent is not None
            or bool(child.execution_observation)
            for child in removed_children
        )
    ):
        raise AuthError(409, "execution_ineligible")
    if any(
        row.execution_started_at is None
        or not row.execution_completed
        or row.actual_spent is None
        for row, _ in approved
    ):
        raise AuthError(409, "execution_incomplete")
    operations = [
        {
            "id": row.id,
            "approved_allocation": cast(str, fact["allocation"]),
            "actual_spent": str(row.actual_spent),
            "execution_completed": row.execution_completed,
        }
        for row, fact in approved
    ]
    total = sum(cast(int, row.actual_spent) for row, _ in approved)
    allocation = int(cast(str, revision.snapshot["allocation"]))
    if total < 0 or total > allocation or (total == 0 and not allow_zero):
        raise AuthError(409, "spending_ineligible")

    events = (
        read_facts.events
        if read_facts is not None
        else list(
            db.scalars(
                select(Audit)
                .where(
                    or_(
                        and_(
                            Audit.target == item.id,
                            Audit.action.in_(
                                {"activity.approve", "activity.transfer_approve"}
                            ),
                        ),
                        and_(
                            Audit.business["activity_id"].as_string() == item.id,
                            Audit.action.in_(
                                {
                                    "operation.execution_started",
                                    "operation.execution_recorded",
                                    "operation.execution_corrected",
                                    "subtask.execution_recorded",
                                    "subtask.execution_corrected",
                                }
                            ),
                        ),
                    ),
                )
                .order_by(Audit.id)
            )
        )
    )
    if not events:
        raise AuthError(409, "execution_history_unverified")
    approved_revision_ids = (
        read_facts.approved_revision_ids
        if read_facts is not None
        else list(
            db.scalars(
                select(ActivityRevisionDecision.revision_id)
                .join(
                    ActivityRevision,
                    ActivityRevision.id == ActivityRevisionDecision.revision_id,
                )
                .where(
                    ActivityRevision.activity_id == item.id,
                    ActivityRevisionDecision.stage == "validator",
                    ActivityRevisionDecision.outcome == "approved",
                )
                .order_by(
                    ActivityRevisionDecision.decided_at,
                    ActivityRevisionDecision.id,
                )
            )
        )
    )
    audited_revision_ids: list[str] = []
    empty_facts: dict[str, object] = {
        "execution_started_at": None,
        "execution_completed": False,
        "actual_spent": None,
        "execution_observation": "",
    }
    empty_task_facts = {**empty_facts, "progress": None}
    carried: dict[str, dict[str, object]] = {}
    child_carried: dict[str, dict[str, object]] = {}
    historical_allocation: int | None = None
    historical_revision_id: str | None = None
    revision_operation_allocations: dict[str, int] = {}
    revision_child_allocations: dict[str, int] = {}
    revision_task_children: dict[str, list[str]] = {}
    revision_child_tasks: dict[str, str] = {}
    authors: set[str] = set()
    started_ids: set[str] = set()
    child_started_ids: set[str] = set()

    def normalized_task_facts(value: object) -> dict[str, object] | None:
        if not isinstance(value, dict):
            return None
        if set(value) == set(empty_facts):
            return {**value, "progress": None}
        if set(value) == set(empty_task_facts):
            return cast(dict[str, object], value)
        return None

    def aggregate_task(task_id: str) -> None:
        child_ids = revision_task_children.get(task_id, [])
        if not child_ids:
            return
        states = [
            child_carried.get(child_id, empty_task_facts) for child_id in child_ids
        ]
        starts = [
            cast(str, state["execution_started_at"])
            for state in states
            if isinstance(state.get("execution_started_at"), str)
        ]
        raw_amounts = [state.get("actual_spent") for state in states]
        amount = (
            str(sum(int(cast(str, value)) for value in raw_amounts))
            if all(isinstance(value, str) for value in raw_amounts)
            else None
        )
        carried[task_id] = {
            "execution_started_at": min(starts) if starts else None,
            "execution_completed": all(
                state.get("execution_completed") is True for state in states
            ),
            "actual_spent": amount,
            "execution_observation": "",
            "progress": None,
        }
        if starts:
            started_ids.add(task_id)
        else:
            started_ids.discard(task_id)

    for event in events:
        facts = event.business
        if not isinstance(facts, dict):
            raise AuthError(409, "execution_history_unverified")
        if event.action.startswith("operation.execution_"):
            operation_id = facts.get("operation_id")
            before = facts.get("before")
            after = facts.get("after")
            revision_id = facts.get("approved_revision_id")
            recorded_allocation = facts.get("approved_allocation")
            expected_before = carried.get(cast(str, operation_id), empty_task_facts)
            normalized_before = normalized_task_facts(before)
            normalized_after = normalized_task_facts(after)
            if (
                not isinstance(operation_id, str)
                or operation_id not in active_ids
                or revision_task_children.get(operation_id)
                or normalized_before is None
                or normalized_after is None
                or normalized_before != expected_before
                or normalized_before == normalized_after
                or revision_id != historical_revision_id
                or not isinstance(recorded_allocation, str)
                or not recorded_allocation.isascii()
                or not recorded_allocation.isdecimal()
                or int(recorded_allocation)
                != revision_operation_allocations.get(operation_id)
            ):
                raise AuthError(409, "execution_history_unverified")
            raw_amount = normalized_after.get("actual_spent")
            if raw_amount is not None and (
                not isinstance(raw_amount, str)
                or not raw_amount.isascii()
                or not raw_amount.isdecimal()
            ):
                raise AuthError(409, "execution_history_unverified")
            if event.action == "operation.execution_started":
                if (
                    operation_id in started_ids
                    or normalized_before != empty_task_facts
                    or not isinstance(normalized_after.get("execution_started_at"), str)
                ):
                    raise AuthError(409, "execution_history_unverified")
                started_ids.add(operation_id)
            elif operation_id not in started_ids:
                if (
                    event.action != "operation.execution_recorded"
                    or normalized_before != empty_task_facts
                    or not isinstance(normalized_after.get("execution_started_at"), str)
                ):
                    raise AuthError(409, "execution_history_unverified")
                started_ids.add(operation_id)
            carried[operation_id] = normalized_after
            authors.add(event.actor)
        elif event.action.startswith("subtask.execution_"):
            task_id = facts.get("task_id")
            child_id = facts.get("subtask_id")
            before = facts.get("before")
            after = facts.get("after")
            revision_id = facts.get("approved_revision_id")
            recorded_allocation = facts.get("approved_allocation")
            expected_before = child_carried.get(cast(str, child_id), empty_task_facts)
            normalized_before = normalized_task_facts(before)
            normalized_after = normalized_task_facts(after)
            if (
                not isinstance(task_id, str)
                or not isinstance(child_id, str)
                or revision_child_tasks.get(child_id) != task_id
                or normalized_before is None
                or normalized_after is None
                or normalized_before != expected_before
                or normalized_before == normalized_after
                or revision_id != historical_revision_id
                or not isinstance(recorded_allocation, str)
                or not recorded_allocation.isascii()
                or not recorded_allocation.isdecimal()
                or int(recorded_allocation) != revision_child_allocations.get(child_id)
            ):
                raise AuthError(409, "execution_history_unverified")
            raw_amount = normalized_after.get("actual_spent")
            if raw_amount is not None and (
                not isinstance(raw_amount, str)
                or not raw_amount.isascii()
                or not raw_amount.isdecimal()
            ):
                raise AuthError(409, "execution_history_unverified")
            if child_id not in child_started_ids:
                if (
                    event.action != "subtask.execution_recorded"
                    or normalized_before != empty_task_facts
                    or not isinstance(normalized_after.get("execution_started_at"), str)
                ):
                    raise AuthError(409, "execution_history_unverified")
                child_started_ids.add(child_id)
            child_carried[child_id] = normalized_after
            aggregate_task(task_id)
            authors.add(event.actor)
        else:
            revision_facts = facts.get("revision")
            if not isinstance(revision_facts, dict) or not isinstance(
                revision_facts.get("id"), str
            ):
                raise AuthError(409, "execution_history_unverified")
            approved_revision = (
                read_facts.revisions.get(revision_facts["id"])
                if read_facts is not None
                else db.get(ActivityRevision, revision_facts["id"])
            )
            if not approved_revision or approved_revision.activity_id != item.id:
                raise AuthError(409, "execution_history_unverified")
            audited_revision_ids.append(approved_revision.id)
            raw_allocation = approved_revision.snapshot.get("allocation")
            raw_operations = approved_revision.snapshot.get("operations")
            if (
                not isinstance(raw_allocation, str)
                or not raw_allocation.isascii()
                or not raw_allocation.isdecimal()
                or not isinstance(raw_operations, list)
            ):
                raise AuthError(409, "execution_history_unverified")
            allocation_map: dict[str, int] = {}
            child_allocation_map: dict[str, int] = {}
            task_children: dict[str, list[str]] = {}
            child_tasks: dict[str, str] = {}
            for operation in raw_operations:
                if not isinstance(operation, dict):
                    raise AuthError(409, "execution_history_unverified")
                operation_id = operation.get("id")
                operation_allocation = operation.get("allocation")
                if (
                    not isinstance(operation_id, str)
                    or not isinstance(operation_allocation, str)
                    or not operation_allocation.isascii()
                    or not operation_allocation.isdecimal()
                    or operation_id in allocation_map
                ):
                    raise AuthError(409, "execution_history_unverified")
                allocation_map[operation_id] = int(operation_allocation)
                raw_children = operation.get("subtasks", [])
                if not isinstance(raw_children, list):
                    raise AuthError(409, "execution_history_unverified")
                child_ids: list[str] = []
                for child in raw_children:
                    if not isinstance(child, dict):
                        raise AuthError(409, "execution_history_unverified")
                    child_id = child.get("id")
                    child_allocation = child.get("allocation")
                    if (
                        not isinstance(child_id, str)
                        or not isinstance(child_allocation, str)
                        or not child_allocation.isascii()
                        or not child_allocation.isdecimal()
                        or child_id in child_allocation_map
                    ):
                        raise AuthError(409, "execution_history_unverified")
                    child_ids.append(child_id)
                    child_allocation_map[child_id] = int(child_allocation)
                    child_tasks[child_id] = operation_id
                task_children[operation_id] = child_ids
            historical_allocation = int(raw_allocation)
            historical_revision_id = approved_revision.id
            revision_operation_allocations = allocation_map
            revision_child_allocations = child_allocation_map
            revision_task_children = task_children
            revision_child_tasks = child_tasks
            correction = cast(
                dict[str, Any] | None,
                approved_revision.snapshot.get("expense_correction"),
            )
            if correction:
                for change in correction["items"]:
                    states = child_carried if change["subtask_id"] else carried
                    key = change["subtask_id"] or change["task_id"]
                    if (
                        key not in states
                        or states[key]["actual_spent"] != change["old_amount"]
                    ):
                        raise AuthError(409, "execution_history_unverified")
                    states[key] = {**states[key], "actual_spent": change["new_amount"]}
                authors.add(approved_revision.submitter_id)
            child_carried = {
                child_id: state
                for child_id, state in child_carried.items()
                if child_id in child_allocation_map
            }
            child_started_ids.intersection_update(child_allocation_map)
            for task_id in task_children:
                aggregate_task(task_id)
    persisted = {row.id: execution_facts(row) for row, _ in approved}
    persisted_children = {
        child.id: execution_facts(child)
        for child in all_children
        if child.removed_at is None
    }
    if (
        audited_revision_ids != approved_revision_ids
        or not approved_revision_ids
        or historical_revision_id != item.approved_revision_id
        or historical_allocation != allocation
        or started_ids != active_ids
        or carried != persisted
        or child_carried != persisted_children
    ):
        raise AuthError(409, "execution_history_unverified")
    if item.effective_spending_amount is not None:
        if item.effective_spending_amount != total:
            raise AuthError(409, "financial_basis_stale")
        total = item.effective_spending_amount
    return total, operations, authors


def allowed_actions(
    role: str,
    actor_id: str,
    request: DisbursementRequest,
    rows: list[DisbursementDecision],
) -> list[str]:
    result = ["read"]
    excluded = set(cast(list[str], request.snapshot.get("excluded_reviewer_ids", [])))
    if role == "AGENT_SAISIE" and request.state in {
        "submitted",
        "prevalidated",
    }:
        result.append("cancel")
    if actor_id in excluded:
        return result
    if role == "AGENT_VERIFICATEUR" and request.state == "submitted":
        result.extend(["prevalidate", "return"])
    if role == "VALIDATEUR_DEFINITIF" and request.state == "prevalidated":
        prevalidation = next((row for row in rows if row.stage == "supervisor"), None)
        if prevalidation and prevalidation.actor_id != actor_id:
            result.extend(["approve", "return"])
    return result


def _output(
    request: DisbursementRequest,
    role: str,
    actor_id: str,
    rows: list[DisbursementDecision],
    actors: dict[str, str],
    *,
    assigned: bool | None = None,
) -> dict[str, Any]:
    return {
        "id": request.id,
        "activity_id": request.activity_id,
        "approved_revision_id": request.approved_revision_id,
        "amount": str(request.amount),
        "observation": request.observation,
        "attachment": attachment_output(request),
        "state": request.state,
        "submitter_id": request.submitter_id,
        "submitter_name": actors.get(request.submitter_id, "Utilisateur indisponible"),
        "submitted_at": request.submitted_at.isoformat(),
        "cancellation": (
            {
                "actor_id": request.cancelled_by_id,
                "occurred_at": request.cancelled_at.isoformat()
                if request.cancelled_at
                else None,
                "reason": request.cancellation_reason,
            }
            if request.state == "cancelled"
            else None
        ),
        "decisions": [
            {
                "id": row.id,
                "stage": row.stage,
                "outcome": row.outcome,
                "actor_id": row.actor_id,
                "actor_name": actors.get(row.actor_id, "Utilisateur indisponible"),
                "actor_role": row.actor_role,
                "decided_at": row.decided_at.isoformat(),
                "reason": row.reason,
                "prevalidation_decision_id": row.prevalidation_decision_id,
            }
            for row in rows
        ],
        "allowed_actions": (
            ["read"]
            if role == "AGENT_SAISIE" and assigned is False
            else allowed_actions(role, actor_id, request, rows)
        ),
    }


def outputs(
    db: Session,
    requests: list[DisbursementRequest],
    role: str,
    actor_id: str,
    *,
    assigned: bool,
) -> list[dict[str, Any]]:
    if not requests:
        return []
    request_ids = [request.id for request in requests]
    decision_rows = list(
        db.scalars(
            select(DisbursementDecision)
            .where(DisbursementDecision.request_id.in_(request_ids))
            .order_by(DisbursementDecision.decided_at, DisbursementDecision.id)
        )
    )
    rows_by_request: dict[str, list[DisbursementDecision]] = {
        request_id: [] for request_id in request_ids
    }
    for row in decision_rows:
        rows_by_request[row.request_id].append(row)
    actors = actor_display_names(
        db,
        [
            *(request.submitter_id for request in requests),
            *(row.actor_id for row in decision_rows),
        ],
    )
    return [
        _output(
            request,
            role,
            actor_id,
            rows_by_request[request.id],
            actors,
            assigned=assigned,
        )
        for request in requests
    ]


def output(
    db: Session,
    request: DisbursementRequest,
    role: str,
    actor_id: str,
    *,
    assigned: bool | None = None,
) -> dict[str, Any]:
    is_assigned = (
        is_assigned_agent(db, request.activity_id, actor_id)
        if role == "AGENT_SAISIE" and assigned is None
        else bool(assigned)
    )
    return outputs(db, [request], role, actor_id, assigned=is_assigned)[0]


def audit(
    auth: AuthService,
    db: Session,
    action: str,
    actor_id: str,
    request: DisbursementRequest,
    before: str | None,
) -> None:
    reason = request.cancellation_reason if request.state == "cancelled" else None
    if request.state == "returned":
        reason = db.scalar(
            select(DisbursementDecision.reason).where(
                DisbursementDecision.request_id == request.id,
                DisbursementDecision.outcome == "returned",
            )
        )
    auth.business_audit(
        db,
        action,
        actor_id,
        request.id,
        {
            "reason": reason,
            "context_id": CONTEXT,
            "activity_id": request.activity_id,
            "request_id": request.id,
            "amount": str(request.amount),
            "before_state": before,
            "after_state": request.state,
        },
    )


def exact_request(
    db: Session, activity_id: str, request_id: str, *, lock: bool = False
) -> DisbursementRequest:
    try:
        request_id = str(UUID(request_id))
    except ValueError:
        raise AuthError(404, "disbursement_not_found") from None
    statement = select(DisbursementRequest).where(
        DisbursementRequest.id == request_id,
        DisbursementRequest.activity_id == activity_id,
    )
    if lock:
        statement = statement.with_for_update()
    result = db.scalar(statement)
    if not result:
        raise AuthError(404, "disbursement_not_found")
    return result
