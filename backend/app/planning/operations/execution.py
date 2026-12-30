from datetime import date
from typing import Any, Literal, cast

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.auth.models import User
from app.controllers.authentication import AuthError
from app.planning.core.models import (
    Activity,
    ActivityRevision,
    DisbursementRequest,
    Operation,
    Project,
    ReversementDeclaration,
    Subtask,
    VirementConfirmation,
    VirementRequest,
    ZeroSpendingDeclaration,
)
from app.planning.core.service import (
    is_assigned_agent,
)
from app.planning.core.task_hierarchy import (
    activity_progress,
    format_percentage,
    manual_task_progress,
    percentage,
)
from app.planning.operations.execution_read_facts import ExecutionReadFacts


def execution_facts(operation: Operation | Subtask) -> dict[str, object]:
    return {
        "execution_started_at": (
            operation.execution_started_at.isoformat()
            if operation.execution_started_at
            else None
        ),
        "execution_completed": operation.execution_completed,
        "actual_spent": (
            str(operation.actual_spent) if operation.actual_spent is not None else None
        ),
        "execution_observation": operation.execution_observation,
        "progress": format_percentage(operation.manual_progress_basis_points),
    }


def approved_operations(
    db: Session,
    item: Activity,
    *,
    lock: bool = False,
    read_facts: ExecutionReadFacts | None = None,
) -> tuple[ActivityRevision, list[tuple[Operation, dict[str, Any]]]]:
    if not item.approved_revision_id:
        raise AuthError(409, "execution_ineligible")
    assert not (lock and read_facts is not None)
    revision = (
        read_facts.revisions.get(item.approved_revision_id)
        if read_facts is not None
        else db.get(ActivityRevision, item.approved_revision_id)
    )
    if not revision or revision.activity_id != item.id:
        raise AuthError(409, "execution_ineligible")
    snapshot = revision.snapshot
    raw = snapshot.get("operations")
    if not isinstance(raw, list) or not raw:
        raise AuthError(409, "execution_ineligible")
    facts = [cast(dict[str, Any], value) for value in raw if isinstance(value, dict)]
    ids = [value.get("id") for value in facts]
    if len(facts) != len(raw) or any(not isinstance(value, str) for value in ids):
        raise AuthError(409, "execution_ineligible")
    statement = select(Operation).where(
        Operation.activity_id == item.id, Operation.id.in_(cast(list[str], ids))
    )
    if lock:
        statement = statement.order_by(Operation.id).with_for_update()
    rows = (
        {row.id: row for row in read_facts.operations if row.id in ids}
        if read_facts is not None
        else {row.id: row for row in db.scalars(statement)}
    )
    if len(rows) != len(ids) or len(set(ids)) != len(ids):
        raise AuthError(409, "execution_ineligible")
    result: list[tuple[Operation, dict[str, Any]]] = []
    for fact in sorted(facts, key=lambda value: int(value.get("position", 0))):
        operation = rows[cast(str, fact["id"])]
        if operation.removed_at is not None:
            raise AuthError(409, "execution_ineligible")
        result.append((operation, fact))
    return revision, result


def approved_planned_start(revision: ActivityRevision) -> date:
    raw_start = revision.snapshot.get("planned_start")
    if not isinstance(raw_start, str):
        raise AuthError(409, "execution_ineligible")
    try:
        return date.fromisoformat(raw_start)
    except ValueError:
        raise AuthError(409, "execution_ineligible") from None


def pause_reason(
    db: Session,
    item: Activity,
    project: Project | None,
    *,
    funding: bool = True,
    allow_amendment_draft: bool = False,
    read_facts: ExecutionReadFacts | None = None,
) -> str | None:
    if not project or project.state != "active":
        return "project_inactive"
    if item.state == "withdrawn":
        return "activity_withdrawn"
    if item.state == "closed":
        return "activity_closed"
    if item.amendment_id and not (
        allow_amendment_draft and item.state == "amendment_draft"
    ):
        return "amendment_pending"
    if item.withdrawal_id:
        return "withdrawal_pending"
    if item.transfer_id:
        return "transfer_pending"
    if item.state != "approved" and not (
        allow_amendment_draft and item.state == "amendment_draft"
    ):
        return "activity_not_approved"
    if funding:
        from app.planning.finance.funding_basis import funding_reason

        return funding_reason(db, item, read_facts=read_facts)
    return None


def closure_blockers(
    db: Session,
    item: Activity,
    *,
    lock: bool = False,
    read_facts: ExecutionReadFacts | None = None,
) -> list[str]:
    """Return server-owned closure blockers; every uncertainty fails closed."""
    if item.state == "closed":
        return []
    blockers: list[str] = []
    assert not (lock and read_facts is not None)
    project = (
        read_facts.project
        if read_facts is not None
        else db.get(Project, item.request_project_id, with_for_update=lock)
    )
    if pause_reason(db, item, project, read_facts=read_facts) is not None:
        blockers.append("planning_not_approved")
    try:
        from app.planning.finance.disbursement import verified_financial_basis

        spent, operation_facts, _authors = verified_financial_basis(
            db, item, lock=lock, allow_zero=True, read_facts=read_facts
        )
    except AuthError as error:
        blockers.append(error.code)
        return list(dict.fromkeys(blockers))
    if spent == 0:
        if item.effective_spending_amount == 0:
            return list(dict.fromkeys(blockers))
        zero_statement = select(ZeroSpendingDeclaration).where(
            ZeroSpendingDeclaration.activity_id == item.id,
            ZeroSpendingDeclaration.state == "approved",
        )
        if lock:
            zero_statement = zero_statement.with_for_update()
        zero_declaration = (
            next(
                (row for row in read_facts.zero_spending if row.state == "approved"),
                None,
            )
            if read_facts is not None
            else db.scalar(zero_statement)
        )
        if (
            zero_declaration is None
            or zero_declaration.snapshot.get("total") != "0"
            or zero_declaration.snapshot.get("operations") != operation_facts
        ):
            blockers.append("zero_spending_not_approved")
        return list(dict.fromkeys(blockers))
    from app.planning.finance.disbursement import approved_sources

    sources = approved_sources(db, item, lock=lock, read_facts=read_facts)
    source_ids = {source.id for source in sources}
    source_total = sum(source.amount for source in sources)
    pending_source_statement = select(DisbursementRequest).where(
        DisbursementRequest.activity_id == item.id,
        DisbursementRequest.state.in_(("submitted", "prevalidated")),
    )
    virement_statement = select(VirementRequest).where(
        VirementRequest.activity_id == item.id,
        VirementRequest.state == "approved",
    )
    pending_virement_statement = select(VirementRequest).where(
        VirementRequest.activity_id == item.id,
        VirementRequest.state.in_(("submitted", "prevalidated")),
    )
    if lock:
        pending_source_statement = pending_source_statement.with_for_update()
        virement_statement = virement_statement.with_for_update()
        pending_virement_statement = pending_virement_statement.with_for_update()
    pending_source = (
        next(
            (
                row
                for row in read_facts.disbursements
                if row.state in {"submitted", "prevalidated"}
            ),
            None,
        )
        if read_facts is not None
        else db.scalar(pending_source_statement)
    )
    virements = (
        [row for row in read_facts.virements if row.state == "approved"]
        if read_facts is not None
        else list(db.scalars(virement_statement))
    )
    pending_virement = (
        next(
            (
                row
                for row in read_facts.virements
                if row.state in {"submitted", "prevalidated"}
            ),
            None,
        )
        if read_facts is not None
        else db.scalar(pending_virement_statement)
    )
    effective_source_total = (
        min(spent, source_total)
        if item.effective_spending_amount is not None
        else source_total
    )
    if pending_source is not None or not sources or effective_source_total != spent:
        blockers.append("disbursement_not_settled")
    if (
        pending_virement is not None
        or not virements
        or any(row.disbursement_request_id not in source_ids for row in virements)
        or sum(row.amount for row in virements) != effective_source_total
    ):
        blockers.append("virement_not_settled")
        return list(dict.fromkeys(blockers))
    confirmations: dict[str, VirementConfirmation] = {}
    for financial in virements:
        confirmation_statement = (
            select(VirementConfirmation)
            .where(VirementConfirmation.request_id == financial.id)
            .order_by(VirementConfirmation.revision.desc())
            .limit(1)
        )
        if lock:
            confirmation_statement = confirmation_statement.with_for_update()
        confirmation = (
            read_facts.confirmations.get(financial.id)
            if read_facts is not None
            else db.scalar(confirmation_statement)
        )
        if not confirmation or confirmation.amount != financial.amount:
            blockers.append("virement_confirmation_required")
            return list(dict.fromkeys(blockers))
        confirmations[financial.id] = confirmation
    assert item.allocation is not None  # verified approved financial basis above
    required = item.allocation - spent
    if required < 0:
        blockers.append("financial_insufficiency_unresolved")
    return list(dict.fromkeys(blockers))


def reversement_status(
    db: Session,
    item: Activity,
    *,
    lock: bool = False,
    blockers: list[str] | None = None,
    spent: int | None = None,
    confirmation_ids: dict[str, str] | None = None,
    read_facts: ExecutionReadFacts | None = None,
) -> Literal["not_required", "required", "declared"] | None:
    """Return the external-return state once every prerequisite is settled."""
    if item.state == "closed":
        return closed_reversement_statuses(db, [item], lock=lock)[item.id]
    if closure_blockers(db, item, lock=lock) if blockers is None else blockers:
        return None
    if spent is None:
        from app.planning.finance.disbursement import verified_financial_basis

        spent, _operation_facts, _authors = verified_financial_basis(
            db, item, lock=lock, allow_zero=True
        )
    if spent == 0:
        return "not_required"
    assert item.allocation is not None
    required = item.allocation - spent
    if required <= 0:
        return "not_required"
    if confirmation_ids is None:
        virements_statement = select(VirementRequest).where(
            VirementRequest.activity_id == item.id,
            VirementRequest.state == "approved",
        )
        if lock:
            virements_statement = virements_statement.with_for_update()
        virements = list(db.scalars(virements_statement))
        confirmation_ids = {}
        for financial in virements:
            statement = (
                select(VirementConfirmation)
                .where(VirementConfirmation.request_id == financial.id)
                .order_by(VirementConfirmation.revision.desc())
                .limit(1)
            )
            if lock:
                statement = statement.with_for_update()
            confirmation = db.scalar(statement)
            if confirmation is not None:
                confirmation_ids[financial.id] = confirmation.id
    declaration_statement = (
        select(ReversementDeclaration)
        .where(ReversementDeclaration.activity_id == item.id)
        .order_by(
            ReversementDeclaration.recorded_at.desc(),
            ReversementDeclaration.id.desc(),
        )
        .limit(1)
    )
    if lock:
        declaration_statement = declaration_statement.with_for_update()
    assert not (lock and read_facts is not None)
    declaration = (
        read_facts.reversement
        if read_facts is not None
        else db.scalar(declaration_statement)
    )
    if (
        declaration is not None
        and confirmation_ids.get(declaration.request_id) == declaration.confirmation_id
        and declaration.amount == required
    ):
        return "declared"
    return "required"


def closed_reversement_statuses(
    db: Session, items: list[Activity], *, lock: bool = False
) -> dict[str, Literal["not_required", "required", "declared"]]:
    """Project immutable closed-Activity return states in bounded queries.

    Closure verifies confirmed virements == payable authority == final spending
    (including reviewed corrections). Database closure guards enforce the same
    equality; spending and confirmations cannot change after closure. Thus these
    frozen confirmations also supply the final-spending total without per-row
    execution queries. Approved zero spending has no confirmations or return.
    """
    closed = {item.id: item for item in items if item.state == "closed"}
    if not closed:
        return {}
    confirmation_statement = (
        select(VirementConfirmation)
        .join(
            VirementRequest,
            VirementRequest.id == VirementConfirmation.request_id,
        )
        .where(
            VirementConfirmation.activity_id.in_(closed),
            VirementRequest.state == "approved",
        )
        .order_by(
            VirementConfirmation.request_id,
            VirementConfirmation.revision.desc(),
        )
    )
    if lock:
        confirmation_statement = confirmation_statement.with_for_update()
    else:
        confirmation_statement = confirmation_statement.ext(
            distinct_on(VirementConfirmation.request_id)
        )
    confirmations = list(db.scalars(confirmation_statement))
    declaration_statement = (
        select(ReversementDeclaration)
        .where(ReversementDeclaration.activity_id.in_(closed))
        .order_by(
            ReversementDeclaration.activity_id,
            ReversementDeclaration.recorded_at.desc(),
            ReversementDeclaration.id.desc(),
        )
    )
    if lock:
        declaration_statement = declaration_statement.with_for_update()
    else:
        declaration_statement = declaration_statement.ext(
            distinct_on(ReversementDeclaration.activity_id)
        )
    declarations: dict[str, ReversementDeclaration] = {}
    for row in db.scalars(declaration_statement):
        declarations.setdefault(row.activity_id, row)
    confirmed_totals: dict[str, int] = {}
    confirmation_ids: dict[str, dict[str, str]] = {}
    for confirmation in confirmations:
        activity_confirmations = confirmation_ids.setdefault(
            confirmation.activity_id, {}
        )
        if confirmation.request_id in activity_confirmations:
            continue
        confirmed_totals[confirmation.activity_id] = (
            confirmed_totals.get(confirmation.activity_id, 0) + confirmation.amount
        )
        activity_confirmations[confirmation.request_id] = confirmation.id
    result: dict[str, Literal["not_required", "required", "declared"]] = {}
    for activity_id, item in closed.items():
        confirmed = confirmed_totals.get(activity_id, 0)
        assert item.allocation is not None
        required = item.allocation - confirmed
        if confirmed == 0 or required <= 0:
            result[activity_id] = "not_required"
            continue
        declaration = declarations.get(activity_id)
        result[activity_id] = (
            "declared"
            if declaration is not None
            and confirmation_ids.get(activity_id, {}).get(declaration.request_id)
            == declaration.confirmation_id
            and declaration.amount == required
            else "required"
        )
    return result


def matches_verified_closure_state(
    db: Session, item: Activity, state: Literal["reversal", "ready"]
) -> bool:
    if state == "ready":
        return not closure_blockers(db, item)
    return reversement_status(db, item) == "required"


def execution_detail(
    db: Session,
    item: Activity,
    role: str,
    actor_id: str,
    *,
    assigned: bool | None = None,
    precomputed_reversement_status: Literal["not_required", "required", "declared"]
    | None = None,
) -> dict[str, Any]:
    rights = permissions_for(db, db.get_one(User, actor_id))
    can_work = (
        is_assigned_agent(db, item.id, actor_id) if assigned is None else assigned
    )
    revision, operations = approved_operations(db, item)
    project = db.get(Project, item.request_project_id)
    planning_reason = pause_reason(db, item, project, allow_amendment_draft=True)
    financial_reason = pause_reason(
        db, item, project, allow_amendment_draft=bool(item.amendment_expense_facts)
    )
    reason = planning_reason
    nonterminal_disbursements = list(
        db.scalars(
            select(DisbursementRequest)
            .where(
                DisbursementRequest.activity_id == item.id,
                DisbursementRequest.state.not_in(("returned", "cancelled")),
            )
            .order_by(
                DisbursementRequest.submitted_at.desc(),
                DisbursementRequest.id.desc(),
            )
        )
    )
    financial = next(
        (
            row
            for row in nonterminal_disbursements
            if row.state in {"submitted", "prevalidated"}
        ),
        nonterminal_disbursements[0] if nonterminal_disbursements else None,
    )
    zero_declaration = db.scalar(
        select(ZeroSpendingDeclaration).where(
            ZeroSpendingDeclaration.activity_id == item.id,
            ZeroSpendingDeclaration.state.not_in(("returned", "cancelled")),
        )
    )
    approved_disbursements = [
        row for row in nonterminal_disbursements if row.state == "approved"
    ]
    nonterminal_virements = list(
        db.scalars(
            select(VirementRequest)
            .where(
                VirementRequest.activity_id == item.id,
                VirementRequest.state.not_in(("returned", "cancelled")),
            )
            .order_by(VirementRequest.submitted_at.desc(), VirementRequest.id.desc())
        )
    )
    pending_virement = next(
        (
            row
            for row in nonterminal_virements
            if row.state in {"submitted", "prevalidated"}
        ),
        None,
    )
    confirmed_virement_ids = (
        set(
            db.scalars(
                select(VirementConfirmation.request_id).where(
                    VirementConfirmation.request_id.in_(
                        [row.id for row in nonterminal_virements]
                    )
                )
            )
        )
        if nonterminal_virements
        else set()
    )
    unconfirmed_virement = next(
        (
            row
            for row in nonterminal_virements
            if row.state == "approved" and row.id not in confirmed_virement_ids
        ),
        None,
    )
    current_virement = (
        pending_virement
        or unconfirmed_virement
        or (nonterminal_virements[0] if nonterminal_virements else None)
    )
    approved_virement_by_source: dict[str, int] = {}
    for row in nonterminal_virements:
        if row.state == "approved":
            approved_virement_by_source[row.disbursement_request_id] = (
                approved_virement_by_source.get(row.disbursement_request_id, 0)
                + row.amount
            )
    available_source = next(
        (
            source
            for source in reversed(approved_disbursements)
            if source.amount - approved_virement_by_source.get(source.id, 0) > 0
        ),
        None,
    )
    available_virement_amount = (
        available_source.amount
        - approved_virement_by_source.get(available_source.id, 0)
        if available_source
        else 0
    )
    approved_disbursement_total = sum(row.amount for row in approved_disbursements)
    approved_virement_total = sum(
        row.amount for row in nonterminal_virements if row.state == "approved"
    )
    if item.effective_spending_amount is not None:
        effective_remaining = max(
            0, item.effective_spending_amount - approved_virement_total
        )
        available_virement_amount = min(available_virement_amount, effective_remaining)
        available_source = available_source if available_virement_amount > 0 else None
    all_virements_confirmed = True
    latest_confirmation_ids: dict[str, str] = {}
    for row in nonterminal_virements:
        if row.state != "approved":
            continue
        latest = db.scalar(
            select(VirementConfirmation)
            .where(VirementConfirmation.request_id == row.id)
            .order_by(VirementConfirmation.revision.desc())
            .limit(1)
        )
        if not latest or latest.amount != row.amount:
            all_virements_confirmed = False
            break
        latest_confirmation_ids[row.id] = latest.id
    current_confirmation = (
        db.scalar(
            select(VirementConfirmation)
            .where(VirementConfirmation.request_id == current_virement.id)
            .order_by(VirementConfirmation.revision.desc())
            .limit(1)
        )
        if current_virement
        else None
    )
    if reason is None and financial is not None:
        reason = "disbursement_frozen"
    if reason is None and zero_declaration is not None:
        reason = "zero_spending_frozen"
    today = db.scalar(
        select(text("(clock_timestamp() AT TIME ZONE 'Africa/Porto-Novo')::date"))
    )
    can_record = can_work and (
        rights.allows("execution.progress")
        or rights.allows("expense.record")
        or rights.allows("expense.correct")
    )
    can_mutate = can_record and reason is None
    can_start = today is not None and today >= approved_planned_start(revision)
    unavailable_reason = "activity_assignment_required" if not can_work else reason
    if unavailable_reason is None and not can_record:
        unavailable_reason = "reviewer_read_only"
    elif (
        unavailable_reason is None
        and not can_start
        and not any(
            operation.execution_started_at is not None
            or operation.manual_progress_basis_points is not None
            for operation, _fact in operations
        )
    ):
        unavailable_reason = "before_planned_start"
    projected: list[dict[str, Any]] = []
    approved_subtask_facts = {
        cast(str, child["id"]): child
        for _task, fact in operations
        for child in fact.get("subtasks", [])
        if isinstance(child, dict) and isinstance(child.get("id"), str)
    }
    subtask_rows = {
        row.id: row
        for row in db.scalars(
            select(Subtask).where(Subtask.id.in_(approved_subtask_facts))
        )
    }
    if len(subtask_rows) != len(approved_subtask_facts):
        raise AuthError(409, "execution_ineligible")
    complete = 0
    known_total = 0
    all_known = True
    weighted_progress: list[tuple[int, int]] = []
    progress_available = True
    for operation, fact in operations:
        if operation.execution_completed:
            complete += 1
        if operation.actual_spent is None:
            all_known = False
        else:
            known_total += operation.actual_spent
        allocation = int(cast(str, fact["allocation"]))
        child_facts = [
            cast(dict[str, Any], value)
            for value in fact.get("subtasks", [])
            if isinstance(value, dict)
        ]
        children: list[dict[str, Any]] = []
        task_progress = manual_task_progress(
            operation.manual_progress_basis_points,
            completed=operation.execution_completed,
            weighted=fact.get("weight") is not None,
        )
        if child_facts:
            child_weighted: list[tuple[int, int]] = []
            for child_fact in child_facts:
                child = subtask_rows[cast(str, child_fact["id"])]
                child_weight = percentage(child_fact.get("weight"), required=True)
                assert child_weight is not None
                child_progress = manual_task_progress(
                    child.manual_progress_basis_points,
                    completed=child.execution_completed,
                    weighted=True,
                )
                assert child_progress is not None
                child_weighted.append((child_weight, child_progress))
                child_actions: list[str] = []
                if (
                    can_mutate
                    and (child.execution_started_at is not None or can_start)
                    and (
                        rights.allows("execution.progress")
                        or rights.allows(
                            "expense.record"
                            if child.actual_spent is None
                            else "expense.correct"
                        )
                    )
                ):
                    child_actions.append("record")
                if (
                    can_work
                    and rights.allows("expense.correct")
                    and reason == "funding_required"
                    and financial is None
                    and zero_declaration is None
                    and child.execution_started_at is not None
                    and child.actual_spent is not None
                ):
                    child_actions.append("record")
                children.append(
                    {
                        "id": child.id,
                        "name": cast(str, child_fact["name"]),
                        "description": cast(str, child_fact.get("description", "")),
                        "approved_allocation": cast(str, child_fact["allocation"]),
                        "weight": cast(str, child_fact["weight"]),
                        "planned_start": cast(str, child_fact["planned_start"]),
                        "planned_end": cast(str, child_fact["planned_end"]),
                        **execution_facts(child),
                        "progress": format_percentage(child_progress),
                        "allowed_actions": child_actions,
                    }
                )
            task_progress = activity_progress(child_weighted)
        task_weight = percentage(fact.get("weight"), required=False)
        if task_weight is None or task_progress is None:
            progress_available = False
        else:
            weighted_progress.append((task_weight, task_progress))
        actions: list[str] = []
        if (
            not child_facts
            and can_mutate
            and (operation.execution_started_at is not None or can_start)
            and (
                rights.allows("execution.progress")
                or rights.allows(
                    "expense.record"
                    if operation.actual_spent is None
                    else "expense.correct"
                )
            )
        ):
            actions.append("record")
        if (
            can_work
            and rights.allows("expense.correct")
            and reason == "funding_required"
            and financial is None
            and zero_declaration is None
            and operation.execution_started_at is not None
            and operation.actual_spent is not None
        ):
            actions.append("record")
        projected.append(
            {
                "id": operation.id,
                "type_id": cast(str, fact["type_id"]),
                "type_label": cast(str, fact.get("type_label", "")),
                "name": cast(str, fact["name"]),
                "description": cast(str, fact.get("description", "")),
                "approved_allocation": str(allocation),
                "weight": cast(str | None, fact.get("weight")),
                "planned_start": cast(str | None, fact.get("planned_start")),
                "planned_end": cast(str | None, fact.get("planned_end")),
                "position": cast(int, fact["position"]),
                **execution_facts(operation),
                "progress": format_percentage(task_progress),
                "variance": (
                    str(operation.actual_spent - allocation)
                    if operation.actual_spent is not None
                    else None
                ),
                "allowed_actions": actions,
                "subtasks": children,
            }
        )
    if all_known and item.effective_spending_amount is not None:
        known_total = item.effective_spending_amount
        approved_disbursement_total = min(approved_disbursement_total, known_total)
    blockers = closure_blockers(db, item)
    return_status = precomputed_reversement_status
    if return_status is None and not blockers:
        return_status = reversement_status(
            db,
            item,
            blockers=blockers,
            spent=known_total,
            confirmation_ids=latest_confirmation_ids,
        )
    approved_zero = (
        zero_declaration is not None and zero_declaration.state == "approved"
    ) or item.effective_spending_amount == 0
    realization_validated = approved_zero or (
        all_known and known_total > 0 and approved_disbursement_total == known_total
    )
    has_started = any(
        operation.execution_started_at is not None
        or operation.actual_spent is not None
        or operation.execution_completed
        or operation.manual_progress_basis_points is not None
        for operation, _fact in operations
    )
    realization_status = (
        "validated"
        if realization_validated
        else "completed_pending_validation"
        if complete == len(projected) and all_known
        else "in_progress"
        if has_started
        else "not_started"
    )
    allocation_total = int(cast(str, revision.snapshot["allocation"]))
    balance = allocation_total - known_total if all_known else None
    required_reversement: int | None = None
    if approved_zero:
        required_reversement = 0
    elif (
        approved_disbursements
        and all_known
        and approved_disbursement_total == known_total
        and approved_virement_total == known_total
        and all_virements_confirmed
    ):
        frozen_allocation = approved_disbursements[0].snapshot.get("allocation")
        if (
            not isinstance(frozen_allocation, str)
            or not frozen_allocation.isascii()
            or not frozen_allocation.isdecimal()
        ):
            raise AuthError(409, "financial_basis_stale")
        required_reversement = int(frozen_allocation) - known_total
        if required_reversement < 0:
            raise AuthError(409, "financial_insufficiency_unresolved")
    closure = None
    if item.closed_by_id and item.closed_at:
        closer = db.get(User, item.closed_by_id)
        closure = {
            "closed_by_id": item.closed_by_id,
            "closed_by_name": (
                closer.full_name
                if closer and closer.full_name
                else "Utilisateur indisponible"
            ),
            "closed_at": item.closed_at.isoformat(),
        }
    actions = ["read"]
    if (
        can_work
        and rights.allows("activity.close")
        and item.state == "approved"
        and not blockers
    ):
        actions.append("close")
    result: dict[str, Any] = {
        "id": item.id,
        "reference": item.reference,
        "name": cast(str, revision.snapshot["name"]),
        "description": cast(str, revision.snapshot["description"]),
        "planned_start": cast(str, revision.snapshot["planned_start"]),
        "planned_end": cast(str, revision.snapshot["planned_end"]),
        "approved_allocation": cast(str, revision.snapshot["allocation"]),
        "approved_revision_id": revision.id,
        "version": item.version,
        "state": item.state,
        "closure": closure,
        "closure_blockers": blockers,
        "execution_paused": reason is not None,
        "pause_reason": reason,
        "mutation_unavailable_reason": unavailable_reason,
        "completed_tasks": complete,
        "task_count": len(projected),
        "progress": format_percentage(activity_progress(weighted_progress))
        if progress_available
        else None,
        "works_completed": complete == len(projected),
        "spending_total": str(known_total) if all_known else None,
        "disbursement_remaining_amount": (
            str(max(0, known_total - approved_disbursement_total))
            if all_known
            else None
        ),
        "disbursement_can_submit": can_work
        and rights.allows("disbursement.request")
        and all_known
        and known_total > approved_disbursement_total
        and not any(
            row.state in {"submitted", "prevalidated"}
            for row in nonterminal_disbursements
        )
        and financial_reason is None,
        "balance": str(balance) if balance is not None else None,
        "required_reversement": (
            str(required_reversement) if required_reversement is not None else None
        ),
        "reversement_status": return_status,
        "realization_status": realization_status,
        "tasks": projected,
        "virement_context": {
            "disbursement_request_id": available_source.id
            if available_source
            else None,
            "disbursement_state": financial.state if financial else None,
            "amount": str(available_virement_amount) if available_source else None,
            "authorized_amount": (
                str(approved_disbursement_total)
                if approved_disbursement_total > 0
                else None
            ),
            "transferred_amount": (
                str(approved_virement_total) if approved_virement_total > 0 else None
            ),
            "current_request_id": current_virement.id if current_virement else None,
            "current_state": current_virement.state if current_virement else None,
            "can_submit": can_work
            and rights.allows("transfer.request")
            and available_source is not None
            and pending_virement is None
            and financial_reason is None,
            "unavailable_reason": (
                "disbursement_required"
                if available_source is None
                else "virement_exists"
                if pending_virement is not None
                else financial_reason
                if financial_reason is not None
                else "reviewer_read_only"
                if not can_work or not rights.allows("transfer.request")
                else None
            ),
            "confirmation_revision": current_confirmation.revision
            if current_confirmation
            else None,
        },
        "allowed_actions": actions,
    }
    # Response projections are shared by reads, list rows and mutation responses.
    result["readable_sections"] = [
        section
        for section in ("execution", "expense", "finance")
        if rights.allows(f"{section}.read")
    ]
    if not rights.allows("execution.read"):
        for key in (
            "progress",
            "completed_tasks",
            "works_completed",
            "realization_status",
            "closure_blockers",
        ):
            result[key] = None
        for task in projected:
            for row in (task, *task["subtasks"]):
                for key in (
                    "progress",
                    "execution_started_at",
                    "execution_completed",
                    "execution_observation",
                ):
                    row[key] = None
    if not rights.allows("expense.read"):
        result["closure_blockers"] = None
        result["spending_total"] = None
        result["balance"] = None
        result["realization_status"] = None
        for task in result["tasks"]:
            task["actual_spent"] = None
            task["variance"] = None
            for child in task.get("subtasks", []):
                child["actual_spent"] = None
    if not rights.allows("finance.read"):
        for key in (
            "disbursement_remaining_amount",
            "required_reversement",
            "reversement_status",
            "virement_context",
        ):
            result[key] = None
        result["realization_status"] = None
        result["disbursement_can_submit"] = False
        result["closure_blockers"] = None
        # Processing reasons disclose the existence of a financial request.
        result["pause_reason"] = None
        result["execution_paused"] = False
        result["mutation_unavailable_reason"] = (
            "reviewer_read_only" if not can_record else None
        )
    return result


def assert_never_started(db: Session, item: Activity) -> None:
    _revision, approved = approved_operations(db, item, lock=True)
    all_rows = list(
        db.scalars(
            select(Operation)
            .where(Operation.activity_id == item.id)
            .order_by(Operation.id)
            .with_for_update()
        )
    )
    approved_ids = {row.id for row, _fact in approved}
    active_ids = {row.id for row in all_rows if row.removed_at is None}
    if not all_rows or active_ids != approved_ids:
        raise AuthError(409, "eligibility_unverified")
    if any(
        row.execution_started_at is not None
        or row.execution_completed
        or row.actual_spent is not None
        or bool(row.execution_observation)
        or row.manual_progress_basis_points is not None
        for row in all_rows
    ):
        raise AuthError(409, "execution_already_started")
    subtask_rows = list(
        db.scalars(
            select(Subtask)
            .where(Subtask.activity_id == item.id)
            .order_by(Subtask.id)
            .with_for_update()
        )
    )
    if any(
        row.execution_started_at is not None
        or row.execution_completed
        or row.actual_spent is not None
        or bool(row.execution_observation)
        or row.manual_progress_basis_points is not None
        for row in subtask_rows
    ):
        raise AuthError(409, "execution_already_started")
