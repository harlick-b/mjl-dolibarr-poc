import base64
import hashlib
import hmac
import json
from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Any, cast
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import Date, and_, func, or_, select, text, true
from sqlalchemy import cast as sql_cast
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.auth.authorization import permissions_for
from app.auth.models import AuthorizedUser, User
from app.auth.permissions import CATALOGUE, EffectivePermissions, evaluate_permissions
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityAssignment,
    ActivityContributor,
    ActivityRevision,
    ActivityRevisionDecision,
    AnnualPTA,
    DisbursementRequest,
    FundingRequest,
    Operation,
    OperationType,
    Partner,
    Project,
    ReversementRequest,
    Subtask,
    VirementRequest,
    ZeroSpendingDeclaration,
)
from app.planning.core.task_hierarchy import format_percentage, normalize_tasks

CONTEXT = "MJL"
BUSINESS_ROLES = {"AGENT_SAISIE", "AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"}


def approved_activity_dates() -> tuple[ColumnElement[date], ColumnElement[date]]:
    return (
        sql_cast(
            select(ActivityRevision.snapshot["planned_start"].as_string())
            .where(ActivityRevision.id == Activity.approved_revision_id)
            .scalar_subquery(),
            Date,
        ),
        sql_cast(
            select(ActivityRevision.snapshot["planned_end"].as_string())
            .where(ActivityRevision.id == Activity.approved_revision_id)
            .scalar_subquery(),
            Date,
        ),
    )


def activity_in_pta(pta: AnnualPTA) -> ColumnElement[bool]:
    """Match an activity to every PTA covered by its approved period.

    Approved activities can have an editable amendment draft. Read the dates
    from the approved revision so that a draft cannot change annual membership
    before its review is complete.
    """
    year_start = date(pta.year, 1, 1)
    year_end = date(pta.year, 12, 31)
    approved_start, approved_end = approved_activity_dates()
    return or_(
        and_(
            Activity.pta_id == pta.id,
            Activity.approved_revision_id.is_(None),
            Activity.state != "withdrawn",
        ),
        and_(
            Activity.request_project_id == pta.project_id,
            Activity.approved_revision_id.is_not(None),
            Activity.state != "withdrawn",
            approved_start.is_not(None),
            approved_end.is_not(None),
            approved_start <= year_end,
            approved_end >= year_start,
        ),
    )


def has_approved_transfer_history(db: Session, item: Activity) -> bool:
    """Return whether this Activity was ever approved through a transfer."""
    return bool(
        db.scalar(
            select(ActivityRevision.id)
            .join(
                ActivityRevisionDecision,
                ActivityRevisionDecision.revision_id == ActivityRevision.id,
            )
            .where(
                ActivityRevision.activity_id == item.id,
                ActivityRevisionDecision.stage == "validator",
                ActivityRevisionDecision.outcome == "approved",
                ActivityRevision.snapshot.has_key("transfer"),
            )
            .limit(1)
        )
    )


def require_covered_ptas(
    db: Session, project_id: str, planned_start: date, planned_end: date
) -> None:
    """Ensure every calendar year in an activity period has a project PTA."""
    covered_years = set(range(planned_start.year, planned_end.year + 1))
    existing_years = set(
        db.scalars(
            select(AnnualPTA.year).where(
                AnnualPTA.project_id == project_id,
                AnnualPTA.year.in_(covered_years),
            )
        )
    )
    if existing_years != covered_years:
        missing_year = min(covered_years - existing_years)
        raise AuthError(
            409, "pta_required", f"Le PTA {missing_year} doit être créé pour ce projet."
        )


def principal(
    db: Session,
    auth: AuthService,
    secret: str | None,
    csrf: str | None = None,
    *,
    roles: set[str] = BUSINESS_ROLES,
    mutation: bool = False,
    read_only: bool = True,
    permission: str | None = None,
) -> AuthorizedUser:
    actor = auth.principal(
        db,
        secret,
        csrf=csrf,
        mutation=mutation,
        read_only=read_only,
        roles=(BUSINESS_ROLES | {"GARDE_DES_SCEAUX", "OBSERVATEUR", "ADMIN_PLATEFORME"})
        if permission
        else roles,
    )
    auth.environment_verified(db)
    if permission and not permissions_for(db, actor).allows(permission):
        raise AuthError(403, "business_forbidden")
    return actor


def locked_mutation(db: Session) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(1843201)"))


def locked_read(db: Session) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock_shared(1843201)"))


def cutoff_value(db: Session, raw: str | None) -> datetime:
    now = db.scalar(select(func.statement_timestamp()))
    assert isinstance(now, datetime)
    if raw is None:
        return now
    try:
        cutoff = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        raise AuthError(422, "as_of_invalid") from None
    if cutoff.tzinfo is None or cutoff.astimezone(UTC) > now.astimezone(UTC):
        raise AuthError(422, "as_of_invalid")
    return cutoff.astimezone(UTC)


def get_activity(
    db: Session,
    identifier: str,
    *,
    actor: User | None = None,
    lock: bool = False,
    shared: bool = False,
) -> Activity:
    if lock and shared:
        raise ValueError("Activity lock mode must be exclusive or shared")
    lock_mode: bool | dict[str, bool] = {"read": True} if shared else lock
    item = db.get(Activity, identifier, with_for_update=lock_mode)
    if not item or item.context_id != CONTEXT:
        raise AuthError(404, "activity_not_found")
    if actor is not None:
        require_activity_visible(db, item, actor)
    return item


def get_activity_for_command(
    db: Session, identifier: str, actor: User, *, assigned: bool | None = None
) -> Activity:
    item = get_activity(db, identifier, actor=actor)
    project = db.scalar(
        select(Project)
        .join(AnnualPTA, AnnualPTA.project_id == Project.id)
        .where(AnnualPTA.id == item.pta_id)
        .with_for_update()
    )
    if not project:
        raise AuthError(404, "activity_not_found")
    db.refresh(item, with_for_update=True)
    if assigned is not False:
        require_agent_assignment(db, item.id, actor, required=bool(assigned))
    return item


def is_assigned_agent(db: Session, activity_id: str, actor_id: str | None) -> bool:
    return (
        actor_id is not None
        and db.scalar(
            select(ActivityAssignment.id)
            .where(
                ActivityAssignment.context_id == CONTEXT,
                ActivityAssignment.activity_id == activity_id,
                ActivityAssignment.agent_id == actor_id,
                ActivityAssignment.ended_at.is_(None),
            )
            .limit(1)
        )
        is not None
    )


def is_closure_agent(
    db: Session, item: Activity, actor_id: str | None, *, lock: bool = False
) -> bool:
    """Return whether the Agent held responsibility when the Activity closed."""
    if actor_id is None or item.state != "closed" or item.closed_at is None:
        return False
    statement = (
        select(ActivityAssignment.id)
        .where(
            ActivityAssignment.context_id == CONTEXT,
            ActivityAssignment.activity_id == item.id,
            ActivityAssignment.agent_id == actor_id,
            ActivityAssignment.assigned_at <= item.closed_at,
            ActivityAssignment.ended_at == item.closed_at,
        )
        .limit(1)
    )
    if lock:
        statement = statement.with_for_update()
    return db.scalar(statement) is not None


def can_manage_reversement(
    db: Session, item: Activity, role: str, actor_id: str | None, *, lock: bool = False
) -> bool:
    return is_assigned_agent(db, item.id, actor_id) or is_closure_agent(
        db, item, actor_id, lock=lock
    )


def visible_activity_condition(actor_id: str) -> Any:
    """Hide initial drafts from everyone except their creator and assignees."""
    assigned = (
        select(ActivityAssignment.id)
        .where(
            ActivityAssignment.context_id == CONTEXT,
            ActivityAssignment.activity_id == Activity.id,
            ActivityAssignment.agent_id == actor_id,
            ActivityAssignment.ended_at.is_(None),
        )
        .exists()
    )
    from app.planning.core.reader_projection import oversight_actor

    protected = oversight_actor(actor_id)
    return or_(
        protected & Activity.current_revision_id.is_not(None),
        ~protected
        & or_(Activity.state != "draft", Activity.creator_id == actor_id, assigned),
    )


def require_activity_visible(db: Session, item: Activity, actor: User) -> None:
    if (
        actor.role_profile in {"GARDE_DES_SCEAUX", "OBSERVATEUR"}
        and not item.current_revision_id
    ):
        raise AuthError(404, "activity_not_found")
    if (
        item.state == "draft"
        and item.creator_id != actor.id
        and not is_assigned_agent(db, item.id, actor.id)
    ):
        raise AuthError(404, "activity_not_found")


def require_agent_assignment(
    db: Session, activity_id: str, actor: User, *, required: bool = False
) -> None:
    # Command callers hold the mutation lock until commit, including reassignment.
    if (required or actor.role_profile == "AGENT_SAISIE") and not is_assigned_agent(
        db, activity_id, actor.id
    ):
        raise AuthError(403, "activity_assignment_required")


def clean(value: str, maximum: int) -> str:
    result = value.strip()
    if not result or len(result) > maximum:
        raise AuthError(422, "input_invalid")
    return result


def xof(value: str) -> int:
    if (
        not value
        or not value.isascii()
        or not value.isdecimal()
        or (len(value) > 1 and value[0] == "0")
    ):
        raise AuthError(422, "input_invalid")
    result = int(value)
    if result > 9_223_372_036_854_775_807:
        raise AuthError(422, "input_invalid")
    return result


def reference(db: Session, sequence: str, prefix: str) -> str:
    number = db.scalar(text(f"SELECT nextval('{sequence}')"))
    return f"{prefix}-{number:06d}"


def allowed(
    role: str,
    *,
    resource: str,
    state: str = "active",
    contributor: bool = False,
    prevalidator: bool = False,
    amendment: bool = False,
    withdrawal: bool = False,
    transfer: bool = False,
    permissions: EffectivePermissions | None = None,
    expense_correction: bool = False,
) -> list[str]:
    # Untouched consumers retain native defaults until their slice is migrated.
    rights = permissions or evaluate_permissions(
        profile=role,
        grants={key for key, item in CATALOGUE.items() if role in item.defaults},
        exceptions={},
    )
    review_kind = "expense_correction" if expense_correction else "planning"
    actions = ["read"]
    if resource in {"partner", "project", "type"}:
        create = "category.create" if resource == "type" else f"{resource}.create"
        if rights.allows(create):
            actions.append("create")
        if resource != "type" and rights.allows(f"{resource}.edit"):
            actions.append("edit")
        if (
            resource == "project"
            and state == "active"
            and rights.allows("project.close")
        ):
            actions.append("close")
        return actions
    if (
        resource == "pta"
        and state == "active"
        and rights.allows("activity.create")
        and (rights.allows("planning.edit") or rights.allows("activity.assign"))
    ):
        actions.append("create_activity")
    if resource != "activity":
        return actions
    if (
        not withdrawal
        and not transfer
        and state
        in {"draft", "amendment_draft", "returned_supervisor", "returned_validator"}
    ):
        if not expense_correction and rights.allows("planning.edit"):
            actions.append("edit")
        if rights.allows(
            "expense_correction.submit" if expense_correction else "planning.submit"
        ):
            actions.append("submit")
    if state == "approved":
        for action, permission in (
            ("open_amendment", "planning.amend"),
            ("request_withdrawal", "planning.withdraw"),
            ("request_transfer", "planning.transfer"),
        ):
            if rights.allows(permission) or (
                action == "open_amendment" and rights.allows("expense_correction.edit")
            ):
                actions.append(action)
    if amendment and rights.allows(
        "expense_correction.cancel_request"
        if expense_correction
        else "planning.cancel_request"
    ):
        actions.append("cancel_amendment")
    if withdrawal and state not in {"withdrawn", "closed"}:
        if rights.allows("planning.cancel_request"):
            actions.append("cancel_withdrawal")
        if state in {"returned_supervisor", "returned_validator"} and rights.allows(
            "planning.withdraw"
        ):
            actions.append("request_withdrawal")
    if transfer:
        if rights.allows("planning.cancel_request"):
            actions.append("cancel_transfer")
        if state in {"returned_supervisor", "returned_validator"} and rights.allows(
            "planning.transfer"
        ):
            actions.append("request_transfer")
    if state not in {"withdrawn", "closed"} and rights.allows("activity.assign"):
        actions.append("assign_agents")
    if not contributor and state == "submitted":
        if rights.allows(f"{review_kind}.prevalidate"):
            actions.append("prevalidate")
        if rights.allows(f"{review_kind}.return_first"):
            actions.append("return")
    if not contributor and not prevalidator and state == "prevalidated":
        if rights.allows(f"{review_kind}.approve"):
            actions.append("approve")
        if rights.allows(f"{review_kind}.return_final"):
            actions.append("return")
    return actions


def has_financial_processing(db: Session, activity_id: str) -> bool:
    """Whether the activity has entered any financial workflow."""
    return bool(
        db.scalar(
            select(DisbursementRequest.id)
            .where(DisbursementRequest.activity_id == activity_id)
            .limit(1)
        )
        or db.scalar(
            select(VirementRequest.id)
            .where(VirementRequest.activity_id == activity_id)
            .limit(1)
        )
        or db.scalar(
            select(ZeroSpendingDeclaration.id)
            .where(ZeroSpendingDeclaration.activity_id == activity_id)
            .limit(1)
        )
        or db.scalar(
            select(FundingRequest.id)
            .where(FundingRequest.activity_id == activity_id)
            .limit(1)
        )
        or db.scalar(
            select(ReversementRequest.id)
            .where(ReversementRequest.activity_id == activity_id)
            .limit(1)
        )
    )


def activity_item(
    db: Session,
    item: Activity,
    role: str,
    actor_id: str | None = None,
    *,
    presentation: bool = False,
    permissions: EffectivePermissions | None = None,
) -> dict[str, Any]:
    operations = list(
        db.scalars(
            select(Operation)
            .where(Operation.activity_id == item.id, Operation.removed_at.is_(None))
            .order_by(Operation.position)
        )
    )
    type_labels = {
        row.id: row.label
        for row in db.scalars(
            select(OperationType).where(
                OperationType.id.in_(
                    [row.type_id for row in operations if row.type_id is not None]
                )
            )
        )
    }
    subtasks = (
        list(
            db.scalars(
                select(Subtask)
                .where(
                    Subtask.task_id.in_([row.id for row in operations]),
                    Subtask.removed_at.is_(None),
                )
                .order_by(Subtask.task_id, Subtask.position)
            )
        )
        if operations
        else []
    )
    subtasks_by_task: dict[str, list[Subtask]] = {}
    for subtask in subtasks:
        subtasks_by_task.setdefault(subtask.task_id, []).append(subtask)
    execution_filter = or_(
        Operation.execution_started_at.is_not(None),
        Operation.execution_completed.is_(True),
        Operation.actual_spent.is_not(None),
        Operation.execution_observation != "",
        Operation.manual_progress_basis_points.is_not(None),
    )
    subtask_execution_filter = or_(
        Subtask.execution_started_at.is_not(None),
        Subtask.execution_completed.is_(True),
        Subtask.actual_spent.is_not(None),
        Subtask.execution_observation != "",
        Subtask.manual_progress_basis_points.is_not(None),
    )
    has_execution = bool(
        db.scalar(
            select(Operation.id)
            .where(Operation.activity_id == item.id, execution_filter)
            .limit(1)
        )
        or db.scalar(
            select(Subtask.id)
            .where(Subtask.activity_id == item.id, subtask_execution_filter)
            .limit(1)
        )
    )
    agent_ids = list(
        db.scalars(
            select(ActivityAssignment.agent_id)
            .where(
                ActivityAssignment.activity_id == item.id,
                ActivityAssignment.ended_at.is_(None),
            )
            .order_by(ActivityAssignment.agent_id)
        )
    )
    contributor = bool(
        actor_id
        and db.scalar(
            select(ActivityContributor.id)
            .where(
                ActivityContributor.activity_id == item.id,
                ActivityContributor.user_id == actor_id,
                ActivityContributor.kind == "content",
            )
            .limit(1)
        )
    )
    prevalidator = bool(
        actor_id
        and item.current_revision_id
        and db.scalar(
            select(ActivityRevisionDecision.id)
            .where(
                ActivityRevisionDecision.revision_id == item.current_revision_id,
                ActivityRevisionDecision.stage == "supervisor",
                ActivityRevisionDecision.outcome == "prevalidated",
                ActivityRevisionDecision.actor_id == actor_id,
            )
            .limit(1)
        )
    )
    approved_projection = None
    if item.approved_revision_id:
        approved = db.get(ActivityRevision, item.approved_revision_id)
        if approved:
            approved_projection = snapshot_projection(approved.snapshot)
    correction = None
    if item.current_revision_id and item.state in {
        "returned_supervisor",
        "returned_validator",
    }:
        returned = db.scalar(
            select(ActivityRevisionDecision)
            .where(
                ActivityRevisionDecision.revision_id == item.current_revision_id,
                ActivityRevisionDecision.outcome == "returned",
            )
            .order_by(ActivityRevisionDecision.decided_at.desc())
        )
        if returned:
            correction = {
                "actor_id": returned.actor_id,
                "actor_role": returned.actor_role,
                "reason": returned.reason,
                "requested_amount": str(returned.requested_amount)
                if returned.requested_amount is not None
                else None,
            }
    candidate_projection = None
    if item.amendment_id:
        candidate_projection = structural_content(db, item)
        candidate_projection["tasks"] = candidate_projection.pop("operations")
    withdrawal = None
    if item.withdrawal_id and item.current_revision_id:
        request_revision = db.get(ActivityRevision, item.current_revision_id)
        if request_revision and isinstance(
            request_revision.snapshot.get("withdrawal"), dict
        ):
            request_facts = cast(
                dict[str, str], request_revision.snapshot["withdrawal"]
            )
            final_decision_at: datetime | None = None
            if item.state == "withdrawn":
                final_decision_at = db.scalar(
                    select(ActivityRevisionDecision.decided_at).where(
                        ActivityRevisionDecision.revision_id == request_revision.id,
                        ActivityRevisionDecision.stage == "validator",
                        ActivityRevisionDecision.outcome == "approved",
                    )
                )
            withdrawal = {
                **request_facts,
                "current_revision_id": request_revision.id,
                "status": "withdrawn" if item.state == "withdrawn" else "pending",
                "final_decision_at": (
                    final_decision_at.isoformat() if final_decision_at else None
                ),
            }
    transfer = None
    if item.transfer_id and item.current_revision_id:
        request_revision = db.get(ActivityRevision, item.current_revision_id)
        if request_revision and isinstance(
            request_revision.snapshot.get("transfer"), dict
        ):
            facts = cast(dict[str, Any], request_revision.snapshot["transfer"])
            transfer = {**facts, "current_revision_id": request_revision.id}
    if permissions is None and actor_id is not None:
        actor = db.get(User, actor_id)
        if actor is not None:
            permissions = permissions_for(db, actor)
    actions = allowed(
        role,
        resource="activity",
        state=item.state,
        contributor=contributor,
        prevalidator=prevalidator,
        amendment=item.amendment_id is not None,
        withdrawal=item.withdrawal_id is not None,
        transfer=item.transfer_id is not None,
        permissions=permissions,
        expense_correction=bool(item.amendment_expense_facts),
    )
    if "submit" in actions:
        try:
            transferred_activity = has_approved_transfer_history(db, item)
            _, normalized = validate_plan(
                structural_content(db, item),
                item.placement_year,
                allow_cross_year_start=transferred_activity,
            )
            assert_types(db, normalized)
        except AuthError:
            actions = [action for action in actions if action != "submit"]
    if actor_id not in agent_ids:
        assigned_actions = {
            "edit",
            "submit",
            "open_amendment",
            "cancel_amendment",
            "request_withdrawal",
            "cancel_withdrawal",
            "request_transfer",
            "cancel_transfer",
        }
        actions = [action for action in actions if action not in assigned_actions]
    if has_execution:
        # A withdrawal abandons an activity that has not started. A transfer
        # may still move the whole activity while preserving recorded work.
        actions = [action for action in actions if action != "request_withdrawal"]
    if has_financial_processing(db, item.id):
        actions = [action for action in actions if action != "request_withdrawal"]
    from app.planning.finance.disbursement import (
        expense_correction_available,
        financial_freeze_reason,
    )

    if (
        not expense_correction_available(db, item)
        and permissions
        and not permissions.allows("planning.amend")
    ):
        actions = [action for action in actions if action != "open_amendment"]
    if financial_freeze_reason(db, item.id):
        if (
            not expense_correction_available(db, item)
            or not permissions
            or not permissions.allows("expense_correction.edit")
        ):
            actions = [action for action in actions if action != "open_amendment"]
    if item.amendment_expense_facts:
        actions = [action for action in actions if action != "edit"]
        if actor_id in cast(
            list[str], item.amendment_expense_facts.get("excluded_reviewer_ids", [])
        ):
            actions = [
                action
                for action in actions
                if action not in {"prevalidate", "approve", "return"}
            ]
    result: dict[str, Any] = {
        "id": item.id,
        "pta_id": item.pta_id,
        "project_id": item.request_project_id,
        "reference": item.reference,
        "name": item.name,
        "description": item.description,
        "planned_start": (
            item.planned_start.isoformat() if item.planned_start else None
        ),
        "planned_end": (item.planned_end.isoformat() if item.planned_end else None),
        "allocation": str(item.allocation) if item.allocation is not None else None,
        "state": item.state,
        "version": item.version,
        "current_revision_id": item.current_revision_id,
        "approved_revision_id": item.approved_revision_id,
        "approved_allocation": (
            approved_projection["allocation"] if approved_projection else None
        ),
        "approved": approved_projection,
        "candidate": candidate_projection,
        "amendment": (
            {
                "id": item.amendment_id,
                "reason": item.amendment_reason,
                "expense_items": (item.amendment_expense_facts or {}).get("items", []),
                "original_spending_amount": (
                    str(item.amendment_original_spending_amount)
                    if item.amendment_original_spending_amount is not None
                    else None
                ),
                "correction_amount": (
                    str(item.amendment_correction_amount)
                    if item.amendment_correction_amount is not None
                    else None
                ),
            }
            if item.amendment_id
            else None
        ),
        "withdrawal": withdrawal,
        "transfer": transfer,
        "placement_year": item.placement_year,
        "execution_paused": (
            item.amendment_id is not None and item.state != "amendment_draft"
        )
        or (item.withdrawal_id is not None and item.state != "withdrawn")
        or item.transfer_id is not None,
        "correction": correction,
        "tasks": [
            {
                "id": row.id,
                "type_id": row.type_id,
                "type_label": (
                    type_labels.get(row.type_id) if row.type_id is not None else None
                ),
                "name": row.name,
                "description": row.description,
                "allocation": str(row.allocation),
                "weight": format_percentage(row.weight_basis_points),
                "planned_start": row.planned_start.isoformat()
                if row.planned_start
                else None,
                "planned_end": row.planned_end.isoformat() if row.planned_end else None,
                "position": row.position,
                "subtasks": [
                    {
                        "id": child.id,
                        "name": child.name,
                        "description": child.description,
                        "allocation": str(child.allocation),
                        "weight": format_percentage(child.weight_basis_points),
                        "planned_start": child.planned_start.isoformat()
                        if child.planned_start
                        else None,
                        "planned_end": child.planned_end.isoformat()
                        if child.planned_end
                        else None,
                        "position": child.position,
                    }
                    for child in subtasks_by_task.get(row.id, [])
                ],
            }
            for row in operations
        ],
        "agent_ids": agent_ids,
        "allowed_actions": actions,
        "closure": (
            {
                "closed_by_id": item.closed_by_id,
                "closed_at": item.closed_at.isoformat(),
            }
            if item.closed_by_id and item.closed_at
            else None
        ),
    }
    from app.planning.core.reader_projection import OVERSIGHT

    if (db.get_one(User, actor_id).role_profile if actor_id else role) in OVERSIGHT:
        submitted = db.get(ActivityRevision, item.current_revision_id)
        if not submitted:
            raise AuthError(404, "activity_not_found")
        safe_plan = snapshot_projection(submitted.snapshot)
        result.update(safe_plan)
        result["allowed_actions"] = ["read"]
        if item.state == "amendment_draft":
            result.update(state="approved", amendment=None, candidate=None)
        else:
            result["candidate"] = safe_plan if item.amendment_id else None
            if item.amendment_id:
                result["amendment"] = {
                    "id": submitted.snapshot.get("amendment_id"),
                    "reason": submitted.snapshot.get("amendment_reason", ""),
                    "expense_items": [],
                    "original_spending_amount": None,
                    "correction_amount": None,
                }
    if (
        permissions
        and not permissions.allows("finance.read")
        and item.amendment_expense_facts
    ):
        result.update(
            state="approved",
            amendment=None,
            candidate=None,
            correction=None,
            current_revision_id=item.approved_revision_id,
            execution_paused=False,
        )
    if permissions and not permissions.allows("expense.read"):
        if result["amendment"]:
            result["amendment"].update(
                expense_items=[], original_spending_amount=None, correction_amount=None
            )
    if presentation:
        from app.planning.finance.expense_correction import correction_context

        result["expense_correction_context"] = (
            correction_context(db, item)
            if permissions
            and permissions.allows("expense_correction.edit")
            and actor_id in agent_ids
            else None
        )
        agents = list(
            db.execute(
                select(User.id, User.email, User.full_name)
                .where(User.id.in_(agent_ids))
                .order_by(User.id)
            )
        )
        creator = db.execute(
            select(User.id, User.email, User.full_name).where(
                User.id == item.creator_id
            )
        ).one()
        current_revision = (
            db.execute(
                select(
                    ActivityRevision.revision_number,
                    User.id,
                    User.email,
                    User.full_name,
                )
                .join(User, User.id == ActivityRevision.submitter_id)
                .where(ActivityRevision.id == result["current_revision_id"])
            ).one_or_none()
            if result["current_revision_id"]
            else None
        )
        latest_decision_actor = (
            db.execute(
                select(User.id, User.email, User.full_name)
                .join(
                    ActivityRevisionDecision,
                    ActivityRevisionDecision.actor_id == User.id,
                )
                .where(
                    ActivityRevisionDecision.revision_id
                    == result["current_revision_id"]
                )
                .order_by(
                    ActivityRevisionDecision.decided_at.desc(),
                    ActivityRevisionDecision.id.desc(),
                )
                .limit(1)
            ).one_or_none()
            if result["current_revision_id"]
            else None
        )
        context = db.execute(
            select(AnnualPTA.name, Project.name, Partner.name)
            .join(Project, Project.id == AnnualPTA.project_id)
            .join(Partner, Partner.id == Project.partner_id)
            .where(AnnualPTA.id == item.pta_id)
        ).one()
        result.update(
            {
                "agents": [
                    {
                        "id": agent.id,
                        "email": agent.email,
                        "full_name": agent.full_name,
                    }
                    for agent in agents
                ],
                "creator": {
                    "id": creator.id,
                    "email": creator.email,
                    "full_name": creator.full_name,
                },
                "current_revision_number": (
                    current_revision.revision_number if current_revision else None
                ),
                "current_submitter": (
                    {
                        "id": current_revision.id,
                        "email": current_revision.email,
                        "full_name": current_revision.full_name,
                    }
                    if current_revision
                    else None
                ),
                "latest_decision_actor": (
                    {
                        "id": latest_decision_actor.id,
                        "email": latest_decision_actor.email,
                        "full_name": latest_decision_actor.full_name,
                    }
                    if latest_decision_actor
                    else None
                ),
                "project_name": context[1],
                "partner_name": context[2],
                "pta_name": context[0],
            }
        )
    return result


def snapshot_projection(snapshot: dict[str, object]) -> dict[str, Any]:
    operations = snapshot.get("operations")
    assert isinstance(operations, list)
    return {
        "name": snapshot["name"],
        "description": snapshot["description"],
        "planned_start": snapshot["planned_start"],
        "planned_end": snapshot["planned_end"],
        "allocation": snapshot["allocation"],
        "tasks": [
            {
                "id": row["id"],
                "type_id": row["type_id"],
                "name": row["name"],
                "description": row.get("description", ""),
                "allocation": row["allocation"],
                "weight": row.get("weight"),
                "planned_start": row.get("planned_start"),
                "planned_end": row.get("planned_end"),
                "position": row["position"],
                "subtasks": row.get("subtasks", []),
            }
            for row in operations
            if isinstance(row, dict)
        ],
    }


def structural_content(db: Session, item: Activity) -> dict[str, Any]:
    operations = list(
        db.scalars(
            select(Operation)
            .where(Operation.activity_id == item.id, Operation.removed_at.is_(None))
            .order_by(Operation.position)
        )
    )
    subtasks = (
        list(
            db.scalars(
                select(Subtask)
                .where(
                    Subtask.task_id.in_([row.id for row in operations]),
                    Subtask.removed_at.is_(None),
                )
                .order_by(Subtask.task_id, Subtask.position)
            )
        )
        if operations
        else []
    )
    by_task: dict[str, list[Subtask]] = {}
    for child in subtasks:
        by_task.setdefault(child.task_id, []).append(child)
    return {
        "name": item.name,
        "description": item.description,
        "planned_start": (
            item.planned_start.isoformat() if item.planned_start else None
        ),
        "planned_end": (item.planned_end.isoformat() if item.planned_end else None),
        "allocation": str(item.allocation) if item.allocation is not None else None,
        "operations": [
            {
                "id": row.id,
                "type_id": row.type_id,
                "name": row.name,
                "description": row.description,
                "allocation": str(row.allocation),
                "weight": format_percentage(row.weight_basis_points),
                "planned_start": row.planned_start.isoformat()
                if row.planned_start
                else None,
                "planned_end": row.planned_end.isoformat() if row.planned_end else None,
                "position": row.position,
                "subtasks": [
                    {
                        "id": child.id,
                        "name": child.name,
                        "description": child.description,
                        "allocation": str(child.allocation),
                        "weight": format_percentage(child.weight_basis_points),
                        "planned_start": child.planned_start.isoformat()
                        if child.planned_start
                        else None,
                        "planned_end": child.planned_end.isoformat()
                        if child.planned_end
                        else None,
                        "position": child.position,
                    }
                    for child in by_task.get(row.id, [])
                ],
            }
            for row in operations
        ],
    }


def revision_item(
    db: Session, revision: ActivityRevision, *, include_snapshot: bool = True
) -> dict[str, Any]:
    decisions = list(
        db.scalars(
            select(ActivityRevisionDecision)
            .where(ActivityRevisionDecision.revision_id == revision.id)
            .order_by(ActivityRevisionDecision.decided_at, ActivityRevisionDecision.id)
        )
    )
    result: dict[str, Any] = {
        "id": revision.id,
        "activity_id": revision.activity_id,
        "revision_number": revision.revision_number,
        "fingerprint": revision.fingerprint,
        "submitter_id": revision.submitter_id,
        "submitted_at": revision.submitted_at.isoformat(),
        "decisions": [
            {
                "id": row.id,
                "stage": row.stage,
                "outcome": row.outcome,
                "actor_id": row.actor_id,
                "actor_role": row.actor_role,
                "decided_at": row.decided_at.isoformat(),
                "reason": row.reason,
                "requested_amount": str(row.requested_amount)
                if row.requested_amount is not None
                else None,
                "prevalidation_revision_id": row.prevalidation_revision_id,
            }
            for row in decisions
        ],
    }
    if include_snapshot:
        snapshot = dict(revision.snapshot)
        snapshot["tasks"] = snapshot.pop("operations", [])
        result["snapshot"] = snapshot
    return result


def build_revision_snapshot(
    db: Session, item: Activity, actor: User, submitted_at: datetime
) -> dict[str, Any]:
    pta = db.get(AnnualPTA, item.pta_id)
    assert pta
    project = db.get(Project, pta.project_id)
    assert project
    partner = db.get(Partner, project.partner_id)
    assert partner
    content = structural_content(db, item)
    agent_ids = list(
        db.scalars(
            select(ActivityAssignment.agent_id)
            .where(
                ActivityAssignment.activity_id == item.id,
                ActivityAssignment.ended_at.is_(None),
            )
            .order_by(ActivityAssignment.agent_id)
        )
    )
    assignment_users = {
        user.id: user for user in db.scalars(select(User).where(User.id.in_(agent_ids)))
    }
    type_ids = {row["type_id"] for row in content["operations"]}
    type_labels = {
        row.id: row.label
        for row in db.scalars(
            select(OperationType).where(OperationType.id.in_(type_ids))
        )
    }
    snapshot_operations = [
        {**row, "type_label": type_labels[row["type_id"]]}
        for row in content["operations"]
    ]
    contributor_ids = list(
        db.scalars(
            select(ActivityContributor.user_id)
            .distinct()
            .where(ActivityContributor.activity_id == item.id)
            .order_by(ActivityContributor.user_id)
        )
    )
    users = {
        user.id: user
        for user in db.scalars(
            select(User).where(User.id.in_(set(contributor_ids + [actor.id])))
        )
    }
    result: dict[str, Any] = {
        "context_id": CONTEXT,
        "partner": {"id": partner.id, "name": partner.name},
        "project": {
            "id": project.id,
            "reference": project.reference,
            "name": project.name,
        },
        "pta": {"id": pta.id, "year": pta.year},
        "activity": {"id": item.id, "reference": item.reference},
        **content,
        "operations": snapshot_operations,
        "agent_ids": agent_ids,
        "agents": [
            {
                "id": identifier,
                "email": assignment_users[identifier].email,
                "role": assignment_users[identifier].role,
            }
            for identifier in agent_ids
        ],
        "submitter": {"id": actor.id, "email": actor.email, "role": actor.role},
        "submitted_at": submitted_at.isoformat(),
        "contributors": [
            {
                "id": identifier,
                "email": users[identifier].email,
                "role": users[identifier].role,
            }
            for identifier in contributor_ids
        ],
    }
    if item.amendment_id:
        result.update(
            {
                "amendment_id": item.amendment_id,
                "amendment_reason": item.amendment_reason,
                "base_approved_revision_id": item.approved_revision_id,
            }
        )
        if item.amendment_correction_amount is not None:
            result["expense_correction"] = item.amendment_expense_facts
    return result


class Cursor:
    def __init__(self, auth: AuthService, resource: str, parent: str, limit: int):
        self.auth, self.resource, self.parent, self.limit = (
            auth,
            resource,
            parent,
            limit,
        )

    def encode(self, value: str, direction: str) -> str:
        raw = json.dumps(
            {
                "v": 1,
                "r": self.resource,
                "p": self.parent,
                "l": self.limit,
                "i": value,
                "d": direction,
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode()
        sig = (
            hmac.new(
                bytes.fromhex(self.auth.policy.key),
                b"pta-cursor:" + raw,
                hashlib.sha256,
            )
            .hexdigest()
            .encode()
        )
        return base64.urlsafe_b64encode(raw + b"." + sig).decode().rstrip("=")

    def decode(self, token: str | None) -> tuple[str | None, str]:
        if not token:
            return None, "next"
        try:
            payload = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))
            raw, sig = payload.rsplit(b".", 1)
            expected = (
                hmac.new(
                    bytes.fromhex(self.auth.policy.key),
                    b"pta-cursor:" + raw,
                    hashlib.sha256,
                )
                .hexdigest()
                .encode()
            )
            data = json.loads(raw)
            if (
                not hmac.compare_digest(sig, expected)
                or not isinstance(data, dict)
                or set(data) != {"v", "r", "p", "l", "i", "d"}
                or data["v"] != 1
                or data["r"] != self.resource
                or data["p"] != self.parent
                or data["l"] != self.limit
                or data["d"] not in {"next", "previous"}
            ):
                raise ValueError
            if not isinstance(data["i"], str) or not 1 <= len(data["i"]) <= 128:
                raise ValueError
            return data["i"], data["d"]
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            raise AuthError(422, "cursor_invalid") from None


def cursor_page(
    db: Session,
    auth: AuthService,
    model: Any,
    resource: str,
    parent: str,
    limit: int,
    token: str | None,
    where: tuple[Any, ...] = (),
) -> tuple[list[Any], int, str | None, str | None]:
    if not 1 <= limit <= 100:
        raise AuthError(422, "input_invalid")
    cursor = Cursor(auth, resource, parent, limit)
    marker, direction = cursor.decode(token)
    conditions = list(where)
    if marker:
        try:
            marker_created_raw, marker_id_raw = marker.split("|", 1)
            marker_created = datetime.fromisoformat(marker_created_raw)
            marker_id = str(UUID(marker_id_raw))
        except ValueError:
            raise AuthError(422, "cursor_invalid") from None
        conditions.append(
            or_(
                model.created_at < marker_created,
                and_(model.created_at == marker_created, model.id < marker_id),
            )
            if direction == "next"
            else or_(
                model.created_at > marker_created,
                and_(model.created_at == marker_created, model.id > marker_id),
            )
        )
    ordering = (
        (model.created_at.desc(), model.id.desc())
        if direction == "next"
        else (model.created_at.asc(), model.id.asc())
    )
    rows, total = page_rows(db, model, tuple(where), tuple(conditions), ordering, limit)
    more = len(rows) > limit
    rows = rows[:limit]
    if direction == "previous":
        rows.reverse()
    params: dict[str, int | str] = {"limit": limit}
    next_link = previous_link = None
    if rows and ((direction == "next" and more) or direction == "previous"):
        params["cursor"] = cursor.encode(
            f"{rows[-1].created_at.isoformat()}|{rows[-1].id}", "next"
        )
        next_link = f"{auth.policy.origin}/api/v1/{resource}?{urlencode(params)}"
    if rows and (
        (direction == "previous" and more) or (direction == "next" and marker)
    ):
        params["cursor"] = cursor.encode(
            f"{rows[0].created_at.isoformat()}|{rows[0].id}", "previous"
        )
        previous_link = f"{auth.policy.origin}/api/v1/{resource}?{urlencode(params)}"
    return rows, total, next_link, previous_link


def list_rows(
    db: Session,
    auth: AuthService,
    model: Any,
    resource: str,
    parent: str,
    role: str,
    limit: int,
    token: str | None,
    serializer: Callable[[Any, str], dict[str, Any]],
    where: tuple[Any, ...] = (),
) -> dict[str, Any]:
    rows, total, next_link, previous_link = cursor_page(
        db, auth, model, resource, parent, limit, token, where
    )
    return {
        "object": "list",
        "count": total,
        "data": [serializer(row, role) for row in rows],
        "next": next_link,
        "previous": previous_link,
    }


def page_rows(
    db: Session,
    model: Any,
    base_conditions: tuple[Any, ...],
    page_conditions: tuple[Any, ...],
    ordering: tuple[Any, ...],
    limit: int,
) -> tuple[list[Any], int]:
    """Read authorized count and keyset rows from one PostgreSQL snapshot."""
    page = (
        select(model.id.label("page_id"))
        .where(*page_conditions)
        .order_by(*ordering)
        .limit(limit + 1)
        .cte("authorized_page")
    )
    anchor = select(
        select(func.count())
        .select_from(model)
        .where(*base_conditions)
        .scalar_subquery()
        .label("authorized_count")
    ).subquery("authorized_total")
    statement = (
        select(model, anchor.c.authorized_count)
        .select_from(
            anchor.outerjoin(page, true()).outerjoin(model, model.id == page.c.page_id)
        )
        .order_by(*ordering)
    )
    result = list(db.execute(statement))
    total = int(result[0][1])
    return [row[0] for row in result if row[0] is not None], total


def fingerprint(payload: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def validate_plan(
    payload: dict[str, Any], year: int, *, allow_cross_year_start: bool = False
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    try:
        start = date.fromisoformat(payload["planned_start"])
        end = date.fromisoformat(payload["planned_end"])
    except (ValueError, KeyError, TypeError):
        raise AuthError(422, "input_invalid") from None
    if not allow_cross_year_start and start.year != year:
        raise AuthError(
            422,
            "input_invalid",
            f"La date de début doit se situer en {year}.",
            fields=[
                {
                    "path": ["planned_start"],
                    "code": "input_invalid",
                    "message": f"La date de début doit se situer en {year}.",
                }
            ],
        )
    if end < start:
        raise AuthError(
            422,
            "input_invalid",
            "La date de fin doit être égale ou postérieure à la date de début.",
            fields=[
                {
                    "path": ["planned_end"],
                    "code": "input_invalid",
                    "message": (
                        "La date de fin doit être égale ou postérieure à la "
                        "date de début."
                    ),
                }
            ],
        )
    normalized = normalize_tasks(
        payload.get("tasks", payload.get("operations")),
        activity_start=start,
        activity_end=end,
        submitting=True,
        integer_weights=False,
    )
    total = sum(row["allocation"] for row in normalized)
    allocation = xof(payload.get("allocation", ""))
    if allocation != total:
        raise AuthError(
            422,
            "allocation_mismatch",
            "Le total des montants des tâches doit être égal au budget de l’activité.",
        )
    description = str(payload.get("description") or "").strip()
    if len(description) > 4000:
        raise AuthError(422, "input_invalid")
    try:
        return {
            "name": clean(payload["name"], 200),
            "description": description,
            "planned_start": start,
            "planned_end": end,
            "allocation": allocation,
        }, normalized
    except (KeyError, TypeError):
        raise AuthError(422, "input_invalid") from None


def validate_draft(
    payload: dict[str, Any], year: int, *, allow_cross_year_start: bool = False
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Normalize a resumable initial draft; started Operations stay complete."""
    raw_start = payload.get("planned_start")
    raw_end = payload.get("planned_end")
    try:
        start = date.fromisoformat(raw_start) if raw_start else None
        end = date.fromisoformat(raw_end) if raw_end else None
    except (ValueError, TypeError):
        raise AuthError(422, "input_invalid") from None
    if start and not allow_cross_year_start and start.year != year:
        raise AuthError(
            422,
            "input_invalid",
            f"La date de début doit se situer en {year}.",
            fields=[
                {
                    "path": ["planned_start"],
                    "code": "input_invalid",
                    "message": f"La date de début doit se situer en {year}.",
                }
            ],
        )
    if start and end and end < start:
        raise AuthError(
            422,
            "input_invalid",
            "La date de fin doit être égale ou postérieure à la date de début.",
            fields=[
                {
                    "path": ["planned_end"],
                    "code": "input_invalid",
                    "message": (
                        "La date de fin doit être égale ou postérieure à la "
                        "date de début."
                    ),
                }
            ],
        )
    normalized = normalize_tasks(
        payload.get("tasks", payload.get("operations", [])),
        activity_start=start,
        activity_end=end,
        submitting=False,
    )
    raw_allocation = payload.get("allocation")
    allocation = xof(raw_allocation) if raw_allocation else None
    task_allocation = sum(row["allocation"] for row in normalized)
    if allocation is not None and task_allocation > allocation:
        raise AuthError(
            422,
            "allocation_exceeded",
            "Le total des montants des tâches dépasse le budget de l’activité.",
        )
    try:
        return {
            "name": clean(payload["name"], 200),
            "description": str(payload.get("description") or "").strip(),
            "planned_start": start,
            "planned_end": end,
            "allocation": allocation,
        }, normalized
    except (KeyError, TypeError):
        raise AuthError(422, "input_invalid") from None


def assert_types(db: Session, operations: list[dict[str, Any]]) -> None:
    ids = {row["type_id"] for row in operations if row["type_id"] is not None}
    found = set(
        db.scalars(
            select(OperationType.id).where(
                OperationType.id.in_(ids),
                OperationType.context_id == CONTEXT,
                OperationType.active.is_(True),
            )
        )
    )
    if found != ids:
        raise AuthError(409, "operation_type_ineligible")
