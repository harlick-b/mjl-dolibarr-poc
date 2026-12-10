from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityAssignment,
    ActivityContributor,
    AnnualPTA,
    Operation,
    Subtask,
)
from app.planning.core.service import (
    CONTEXT,
    activity_item,
    assert_types,
    fingerprint,
    locked_mutation,
    principal,
    reference,
    validate_draft,
)
from app.planning.notifications.assignment_notifications import (
    record_assignment_notification,
)
from app.query.projects import get_project
from app.serializers.activity_creation import (
    ActivityBriefCreate,
    ActivityCreate,
)
from app.serializers.activity_planning import planning_payload


@dataclass(frozen=True)
class ActivityCreationResult:
    payload: dict[str, Any]
    identifier: str
    notification_ids: list[str]
    status: int


def create_activity(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    year: int,
    body: ActivityCreate | ActivityBriefCreate,
) -> ActivityCreationResult:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            *credentials,
            roles={"AGENT_SAISIE", "AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"},
            mutation=True,
        )
        project = get_project(db, identifier, lock=True)
        if project.state != "active":
            raise AuthError(409, "project_closed")
        plan: dict[str, Any]
        operations: list[dict[str, Any]]
        brief = isinstance(body, ActivityBriefCreate)
        if brief == (actor.role == "AGENT_SAISIE"):
            raise AuthError(403, "business_forbidden")
        if isinstance(body, ActivityBriefCreate):
            try:
                start = (
                    date.fromisoformat(body.planned_start)
                    if body.planned_start
                    else None
                )
                end = date.fromisoformat(body.planned_end) if body.planned_end else None
            except ValueError:
                raise AuthError(422, "input_invalid") from None
            if (
                not 2000 <= year <= 2200
                or (start and start.year != year)
                or (start and end and end < start)
            ):
                raise AuthError(422, "input_invalid")
            plan = {
                "name": body.name,
                "description": body.description,
                "planned_start": start,
                "planned_end": end,
                "allocation": None,
            }
            operations = []
            agent_ids = body.agent_ids
        else:
            plan, operations = validate_draft(planning_payload(body), year)
            if any(row["id"] for row in operations):
                raise AuthError(422, "input_invalid")
            agent_ids = [actor.id]
        canonical = {
            **plan,
            "planned_start": (
                plan["planned_start"].isoformat() if plan["planned_start"] else None
            ),
            "planned_end": (
                plan["planned_end"].isoformat() if plan["planned_end"] else None
            ),
            "allocation": str(plan["allocation"])
            if plan["allocation"] is not None
            else None,
            "tasks": [
                {
                    "type_id": row["type_id"],
                    "name": row["name"],
                    "description": row["description"],
                    "allocation": str(row["allocation"]),
                    "weight_basis_points": row["weight_basis_points"],
                    "planned_start": row["planned_start"].isoformat()
                    if row["planned_start"]
                    else None,
                    "planned_end": row["planned_end"].isoformat()
                    if row["planned_end"]
                    else None,
                    "position": row["position"],
                    "subtasks": [
                        {
                            **child,
                            "allocation": str(child["allocation"]),
                            "planned_start": child["planned_start"].isoformat()
                            if child["planned_start"]
                            else None,
                            "planned_end": child["planned_end"].isoformat()
                            if child["planned_end"]
                            else None,
                        }
                        for child in row["subtasks"]
                    ],
                }
                for row in operations
            ],
        }
        if brief:
            canonical["agent_ids"] = agent_ids
        digest = fingerprint(canonical)
        existing = db.scalar(
            select(Activity).where(
                Activity.context_id == CONTEXT,
                Activity.request_actor_id == actor.id,
                Activity.request_project_id == project.id,
                Activity.request_year == year,
                Activity.request_key == body.request_key,
            )
        )
        if existing:
            if existing.request_fingerprint != digest:
                raise AuthError(409, "request_key_conflict")
            return ActivityCreationResult(
                payload=activity_item(db, existing, actor.role, actor.id),
                identifier=existing.id,
                notification_ids=[],
                status=200,
            )
        targets = list(
            db.scalars(
                select(User)
                .where(User.id.in_(agent_ids))
                .order_by(User.id)
                .with_for_update()
            )
        )
        if len(targets) != len(agent_ids) or any(
            user.role != "AGENT_SAISIE" or user.state != "active" for user in targets
        ):
            raise AuthError(409, "assignment_ineligible")
        assert_types(db, operations)
        pta = db.scalar(
            select(AnnualPTA)
            .where(AnnualPTA.project_id == project.id, AnnualPTA.year == year)
            .with_for_update()
        )
        now = auth.now(db)
        if not pta:
            raise AuthError(409, "pta_required")
        item = Activity(
            context_id=CONTEXT,
            pta_id=pta.id,
            reference=reference(db, "pta_activity_reference_seq", "ACT"),
            **plan,
            state="draft",
            version=1,
            creator_id=actor.id,
            request_actor_id=actor.id,
            request_project_id=project.id,
            request_year=year,
            placement_year=year,
            request_key=body.request_key,
            request_fingerprint=digest,
            created_at=now,
            updated_at=now,
        )
        db.add(item)
        db.flush()
        for row in operations:
            task = Operation(
                context_id=CONTEXT,
                activity_id=item.id,
                type_id=row["type_id"],
                name=row["name"],
                description=row["description"],
                allocation=row["allocation"],
                weight_basis_points=row["weight_basis_points"],
                planned_start=row["planned_start"],
                planned_end=row["planned_end"],
                position=row["position"],
                creator_id=actor.id,
                updated_by_id=actor.id,
                created_at=now,
                updated_at=now,
            )
            db.add(task)
            db.flush()
            for child in row["subtasks"]:
                db.add(
                    Subtask(
                        context_id=CONTEXT,
                        activity_id=item.id,
                        task_id=task.id,
                        name=child["name"],
                        description=child["description"],
                        allocation=child["allocation"],
                        weight_basis_points=child["weight_basis_points"],
                        planned_start=child["planned_start"],
                        planned_end=child["planned_end"],
                        position=child["position"],
                        creator_id=actor.id,
                        updated_by_id=actor.id,
                        created_at=now,
                        updated_at=now,
                    )
                )
        db.flush()
        db.add(
            ActivityContributor(
                context_id=CONTEXT,
                activity_id=item.id,
                user_id=actor.id,
                contributed_at=now,
                kind=(
                    "supervisor_creation"
                    if actor.role == "AGENT_VERIFICATEUR"
                    else "validator_creation"
                )
                if brief
                else "content",
            )
        )
        notification_ids: list[str] = []
        for agent_id in agent_ids:
            assignment = ActivityAssignment(
                context_id=CONTEXT,
                activity_id=item.id,
                agent_id=agent_id,
                assigned_by_id=actor.id,
                assigned_at=now,
            )
            db.add(assignment)
            db.flush()
            if brief:
                notification_ids.append(
                    record_assignment_notification(db, auth, assignment)
                )
        db.flush()
        result = activity_item(db, item, actor.role, actor.id)
        auth.business_audit(
            db,
            "activity.create",
            actor.id,
            item.id,
            {"context_id": CONTEXT, "after": result},
        )
        return ActivityCreationResult(
            payload=result,
            identifier=item.id,
            notification_ids=notification_ids,
            status=201,
        )
