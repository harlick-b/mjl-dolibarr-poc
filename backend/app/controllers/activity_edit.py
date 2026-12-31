from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    ActivityContributor,
    ActivityRevision,
    ActivityRevisionDecision,
    AnnualPTA,
    Operation,
    Subtask,
)
from app.planning.core.service import (
    CONTEXT,
    activity_item,
    assert_types,
    get_activity,
    has_approved_transfer_history,
    locked_mutation,
    principal,
    require_agent_assignment,
    structural_content,
    validate_draft,
)
from app.serializers.activity_edit import ActivityEdit
from app.serializers.activity_planning import planning_payload


def edit_activity(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: ActivityEdit,
) -> dict[str, Any]:
    payload = planning_payload(body)
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db, auth, *credentials, permission="planning.edit", mutation=True
        )
        item = get_activity(db, identifier, actor=actor, lock=True)
        require_agent_assignment(db, item.id, actor, required=True)
        pta = db.get(AnnualPTA, item.pta_id)
        assert pta
        if item.version != body.expected_version:
            raise AuthError(
                409,
                "activity_stale",
                (
                    "Cette activité a été modifiée depuis l’ouverture du "
                    "formulaire. Conservez vos modifications puis rouvrez "
                    "l’activité pour vérifier sa dernière version."
                ),
            )
        if item.withdrawal_id:
            raise AuthError(
                409,
                "withdrawal_pending",
                (
                    "Une demande de retrait est en cours. La programmation "
                    "ne peut pas être modifiée pendant son examen."
                ),
            )
        if item.transfer_id:
            raise AuthError(
                409,
                "transfer_pending",
                (
                    "Une demande de transfert est en cours. La programmation "
                    "ne peut pas être modifiée pendant son examen."
                ),
            )
        if item.amendment_correction_amount is not None:
            raise AuthError(
                409,
                "disbursement_frozen",
                (
                    "Cette modification porte sur les dépenses. La programmation "
                    "ne peut pas être modifiée dans cette demande."
                ),
            )
        if item.state not in {
            "draft",
            "amendment_draft",
            "returned_supervisor",
            "returned_validator",
        }:
            raise AuthError(
                409,
                "activity_not_editable",
                (
                    "Cette activité ne peut plus être modifiée dans ce formulaire. "
                    "Consultez son état actuel."
                ),
            )
        transferred_activity = has_approved_transfer_history(db, item)
        plan, incoming = validate_draft(
            payload,
            pta.year,
            allow_cross_year_start=transferred_activity,
        )
        assert_types(db, incoming)
        current = {
            row.id: row
            for row in db.scalars(
                select(Operation)
                .where(Operation.activity_id == item.id, Operation.removed_at.is_(None))
                .with_for_update()
            )
        }
        current_subtasks = {
            row.id: row
            for row in db.scalars(
                select(Subtask)
                .where(
                    Subtask.activity_id == item.id,
                    Subtask.removed_at.is_(None),
                )
                .with_for_update()
            )
        }
        current_subtasks_by_task: dict[str, list[Subtask]] = {}
        for child in current_subtasks.values():
            current_subtasks_by_task.setdefault(child.task_id, []).append(child)
        before_structure = structural_content(db, item)
        before = activity_item(db, item, actor.role, actor.id)
        if item.current_revision_id:
            revision = db.get(ActivityRevision, item.current_revision_id)
            assert revision
            submitted_operations = cast(
                list[dict[str, Any]], revision.snapshot["operations"]
            )
            submitted_ids = {str(row["id"]) for row in submitted_operations}
            submitted_subtask_ids = {
                str(child["id"])
                for row in submitted_operations
                for child in row.get("subtasks", [])
                if isinstance(child, dict) and child.get("id")
            }
            submitted_allocation = int(cast(str, revision.snapshot["allocation"]))
            incoming_ids = {row["id"] for row in incoming if row["id"]}
            if not submitted_ids.issubset(incoming_ids):
                raise AuthError(409, "submitted_operation_removal_forbidden")
            incoming_subtask_ids = {
                child["id"]
                for row in incoming
                for child in row["subtasks"]
                if child["id"]
            }
            if not submitted_subtask_ids.issubset(incoming_subtask_ids):
                raise AuthError(409, "submitted_subtask_removal_forbidden")
            if (
                item.state == "returned_supervisor"
                and plan["allocation"] != submitted_allocation
            ):
                raise AuthError(409, "correction_total_locked")
            if item.state == "returned_validator":
                returned = db.scalar(
                    select(ActivityRevisionDecision).where(
                        ActivityRevisionDecision.revision_id == revision.id,
                        ActivityRevisionDecision.stage == "validator",
                        ActivityRevisionDecision.outcome == "returned",
                    )
                )
                assert returned
                if (
                    returned.requested_amount is None
                    and plan["allocation"] != submitted_allocation
                ):
                    raise AuthError(409, "correction_total_locked")
        if all(getattr(item, key) == value for key, value in plan.items()) and (
            len(incoming) == len(current)
            and all(
                row["id"] in current
                and all(
                    getattr(current[row["id"]], key) == row[key]
                    for key in (
                        "type_id",
                        "name",
                        "description",
                        "allocation",
                        "weight_basis_points",
                        "planned_start",
                        "planned_end",
                        "position",
                    )
                )
                and len(row["subtasks"])
                == len(current_subtasks_by_task.get(row["id"], []))
                and all(
                    child["id"] in current_subtasks
                    and current_subtasks[child["id"]].task_id == row["id"]
                    and all(
                        getattr(current_subtasks[child["id"]], key) == child[key]
                        for key in (
                            "name",
                            "description",
                            "allocation",
                            "weight_basis_points",
                            "planned_start",
                            "planned_end",
                            "position",
                        )
                    )
                    for child in row["subtasks"]
                )
                for row in incoming
            )
        ):
            return before
        now = auth.now(db)
        original_positions = {
            operation.id: operation.position for operation in current.values()
        }
        for existing_operation in current.values():
            existing_operation.position += 1000
        for existing_subtask in current_subtasks.values():
            existing_subtask.position += 1000
        db.flush()
        used: set[str] = set()
        removed_operations: list[dict[str, Any]] = []
        for row in incoming:
            current_operation = current.get(row["id"]) if row["id"] else None
            if row["id"] and not current_operation:
                raise AuthError(409, "operation_stale")
            if not current_operation:
                operation = Operation(
                    context_id=CONTEXT,
                    activity_id=item.id,
                    creator_id=actor.id,
                    created_at=now,
                )
                db.add(operation)
            else:
                operation = current_operation
                used.add(operation.id)
            operation.type_id = row["type_id"]
            operation.name = row["name"]
            operation.description = row["description"]
            operation.allocation = row["allocation"]
            operation.weight_basis_points = row["weight_basis_points"]
            operation.planned_start = row["planned_start"]
            operation.planned_end = row["planned_end"]
            operation.position = row["position"]
            operation.updated_by_id = actor.id
            operation.updated_at = now
            if current_operation is None:
                db.flush()
            previous_children = current_subtasks_by_task.get(operation.id, [])
            if (
                row["subtasks"]
                and not previous_children
                and (
                    operation.execution_started_at is not None
                    or operation.actual_spent is not None
                    or operation.manual_progress_basis_points is not None
                )
            ):
                raise AuthError(409, "started_task_subtasks_forbidden")
            child_used: set[str] = set()
            for child_row in row["subtasks"]:
                candidate_child = (
                    current_subtasks.get(child_row["id"]) if child_row["id"] else None
                )
                if child_row["id"] and (
                    not candidate_child or candidate_child.task_id != operation.id
                ):
                    raise AuthError(409, "subtask_stale")
                if candidate_child is None:
                    candidate_child = Subtask(
                        context_id=CONTEXT,
                        activity_id=item.id,
                        task_id=operation.id,
                        creator_id=actor.id,
                        created_at=now,
                    )
                    db.add(candidate_child)
                else:
                    child_used.add(candidate_child.id)
                candidate_child.name = child_row["name"]
                candidate_child.description = child_row["description"]
                candidate_child.allocation = child_row["allocation"]
                candidate_child.weight_basis_points = child_row["weight_basis_points"]
                candidate_child.planned_start = child_row["planned_start"]
                candidate_child.planned_end = child_row["planned_end"]
                candidate_child.position = child_row["position"]
                candidate_child.updated_by_id = actor.id
                candidate_child.updated_at = now
            for child in previous_children:
                if child.id not in child_used:
                    if child.execution_started_at is not None:
                        raise AuthError(409, "started_subtask_removal_forbidden")
                    child.removed_at = now
                    child.removed_by_id = actor.id
        for operation in current.values():
            if operation.id not in used:
                if operation.execution_started_at is not None:
                    raise AuthError(409, "started_operation_removal_forbidden")
                operation.removed_at = now
                operation.removed_by_id = actor.id
                operation.position = original_positions[operation.id]
                removed_operations.append(
                    {
                        "id": operation.id,
                        "position": operation.position,
                        "removed_at": now.isoformat(),
                        "removed_by_id": actor.id,
                    }
                )
        for key, value in plan.items():
            setattr(item, key, value)
        item.version += 1
        item.updated_at = now
        db.flush()
        after_structure = structural_content(db, item)
        if after_structure != before_structure and not db.scalar(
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
        after = activity_item(db, item, actor.role, actor.id)
        auth.business_audit(
            db,
            "activity.replace",
            actor.id,
            item.id,
            {
                "context_id": CONTEXT,
                "before": before,
                "after": after,
                "removed_operations": removed_operations,
            },
        )
        return after
