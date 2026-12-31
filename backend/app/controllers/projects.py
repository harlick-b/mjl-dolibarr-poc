from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.auth.models import User
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    OwnershipContext,
    Partner,
    Project,
    ProjectSupervisor,
)
from app.planning.core.permission_eligibility import review_condition
from app.planning.core.service import (
    CONTEXT,
    clean,
    locked_mutation,
    principal,
    reference,
)
from app.query.projects import get_project
from app.serializers.projects import (
    ProjectClose,
    ProjectCreate,
    ProjectEdit,
    project_item,
)


def _project_supervisor_ids(db: Session, project_id: str) -> set[str]:
    return set(
        db.scalars(
            select(ProjectSupervisor.supervisor_id).where(
                ProjectSupervisor.context_id == CONTEXT,
                ProjectSupervisor.project_id == project_id,
            )
        )
    )


def _eligible_supervisors(
    db: Session, ids: set[str], existing: set[str]
) -> dict[str, User]:
    users = {user.id: user for user in db.scalars(select(User).where(User.id.in_(ids)))}
    eligible = set(
        db.scalars(
            select(User.id).where(User.id.in_(ids), review_condition("supervisor"))
        )
    )
    if ids - existing - eligible:
        raise AuthError(409, "reviewer_ineligible")
    return users


def _set_project_supervisors(
    db: Session,
    auth: AuthService,
    actor_id: str,
    project: Project,
    supervisor_ids: set[str],
    recipient_id: str | None,
    now: datetime,
) -> tuple[set[str], set[str]]:
    existing = _project_supervisor_ids(db, project.id)
    _eligible_supervisors(db, supervisor_ids, existing)
    if recipient_id is not None and recipient_id not in supervisor_ids:
        raise AuthError(409, "reviewer_recipient_not_assigned")
    if recipient_id is not None and recipient_id != project.supervisor_id:
        if not db.scalar(
            select(User.id).where(
                User.id == recipient_id, review_condition("supervisor")
            )
        ):
            raise AuthError(409, "reviewer_ineligible")
    added = supervisor_ids - existing
    removed = existing - supervisor_ids
    for supervisor_id in removed:
        db.query(ProjectSupervisor).filter_by(
            context_id=CONTEXT, project_id=project.id, supervisor_id=supervisor_id
        ).delete(synchronize_session=False)
    for supervisor_id in added:
        db.add(
            ProjectSupervisor(
                context_id=CONTEXT,
                project_id=project.id,
                supervisor_id=supervisor_id,
                assigned_at=now,
            )
        )
    project.supervisor_id = recipient_id
    return added, removed


def create_project(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    body: ProjectCreate,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            permission="project.create",
            mutation=True,
        )
        partner = db.get(Partner, body.partner_id, with_for_update=True)
        if not partner or partner.context_id != CONTEXT:
            raise AuthError(404, "partner_not_found")
        if not partner.active:
            raise AuthError(409, "partner_inactive")
        if db.scalar(
            select(Project.id).where(
                Project.partner_id == partner.id, Project.state == "active"
            )
        ):
            raise AuthError(409, "active_project_exists")
        now = auth.now(db)
        item = Project(
            context_id=CONTEXT,
            partner_id=partner.id,
            reference=reference(db, "pta_project_reference_seq", "PRJ"),
            name=clean(body.name, 200),
            state="active",
            version=1,
            creator_id=actor.id,
            created_at=now,
            updated_at=now,
        )
        db.add(item)
        db.flush()
        if body.supervisor_ids or body.supervisor_recipient_id:
            _set_project_supervisors(
                db,
                auth,
                actor.id,
                item,
                set(body.supervisor_ids),
                body.supervisor_recipient_id,
                now,
            )
        audit_payload = project_item(
            item, actor.role, permissions=permissions_for(db, actor)
        )
        payload = dict(audit_payload)
        payload["supervisor_id"] = item.supervisor_id
        payload["supervisor_ids"] = sorted(_project_supervisor_ids(db, item.id))
        payload["supervisor_recipient_id"] = item.supervisor_id
        auth.business_audit(
            db,
            "project.create",
            actor.id,
            item.id,
            {"context_id": CONTEXT, "after": audit_payload},
        )
        if body.supervisor_ids:
            auth.business_audit(
                db,
                "project.supervisors.update",
                actor.id,
                item.id,
                {
                    "context_id": CONTEXT,
                    "project_id": item.id,
                    "added_supervisor_ids": sorted(set(body.supervisor_ids)),
                    "removed_supervisor_ids": [],
                    "previous_supervisor_recipient_id": None,
                    "supervisor_recipient_id": item.supervisor_id,
                },
            )
        return payload


def update_project(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: ProjectEdit | ProjectClose,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            permission="project.close"
            if isinstance(body, ProjectClose)
            else "project.edit",
            mutation=True,
        )
        item = get_project(db, identifier, lock=True)
        if item.version != body.expected_version:
            raise AuthError(409, "project_stale")
        if isinstance(body, ProjectEdit):
            context = None
            if "validator_recipient_id" in body.model_fields_set:
                context = db.get(OwnershipContext, CONTEXT, with_for_update=True)
                if context is None:
                    raise AuthError(409, "eligibility_unverified")
                if body.expected_reviewer_version != context.reviewer_version:
                    raise AuthError(409, "reviewer_settings_stale")
                if body.validator_recipient_id != context.validator_recipient_id:
                    if body.validator_recipient_id is not None:
                        if not db.scalar(
                            select(User.id).where(
                                User.id == body.validator_recipient_id,
                                review_condition("validator"),
                            )
                        ):
                            raise AuthError(409, "reviewer_ineligible")
                    previous_validator = context.validator_recipient_id
                    context.validator_recipient_id = body.validator_recipient_id
                    context.reviewer_version += 1
                    auth.business_audit(
                        db,
                        "project.reviewer_settings.update",
                        actor.id,
                        item.id,
                        {
                            "context_id": CONTEXT,
                            "project_id": item.id,
                            "supervisor_id": item.supervisor_id,
                            "validator_recipient_id": context.validator_recipient_id,
                            "previous_validator_recipient_id": previous_validator,
                        },
                    )
            added: set[str] = set()
            removed: set[str] = set()
            assignment_changed = False
            new_assignment = bool(
                {
                    "supervisor_ids",
                    "supervisor_recipient_id",
                    "supervisor_id",
                }
                & body.model_fields_set
            )
            if new_assignment:
                current_ids = _project_supervisor_ids(db, item.id)
                requested_ids = (
                    set(body.supervisor_ids or [])
                    if "supervisor_ids" in body.model_fields_set
                    else (
                        (
                            current_ids
                            | ({body.supervisor_id} if body.supervisor_id else set())
                        )
                        if "supervisor_id" in body.model_fields_set
                        else current_ids
                    )
                )
                recipient_id = (
                    body.supervisor_recipient_id
                    if "supervisor_recipient_id" in body.model_fields_set
                    else (
                        body.supervisor_id
                        if "supervisor_id" in body.model_fields_set
                        else item.supervisor_id
                    )
                )
                previous_recipient_id = item.supervisor_id
                added, removed = _set_project_supervisors(
                    db, auth, actor.id, item, requested_ids, recipient_id, auth.now(db)
                )
                assignment_changed = bool(
                    added or removed or previous_recipient_id != recipient_id
                )
                item.supervisor_id = recipient_id
            changed = item.name != body.name or assignment_changed
            if changed:
                before = project_item(
                    item, actor.role, permissions=permissions_for(db, actor)
                )
                item.name = body.name
                item.version += 1
                item.updated_at = auth.now(db)
                auth.business_audit(
                    db,
                    "project.update",
                    actor.id,
                    item.id,
                    {
                        "context_id": CONTEXT,
                        "before": before,
                        "after": project_item(
                            item, actor.role, permissions=permissions_for(db, actor)
                        ),
                    },
                )
                if assignment_changed:
                    auth.business_audit(
                        db,
                        "project.supervisors.update",
                        actor.id,
                        item.id,
                        {
                            "context_id": CONTEXT,
                            "project_id": item.id,
                            "added_supervisor_ids": sorted(added),
                            "removed_supervisor_ids": sorted(removed),
                            "previous_supervisor_recipient_id": previous_recipient_id,
                            "supervisor_recipient_id": item.supervisor_id,
                        },
                    )
            payload = project_item(
                item, actor.role, permissions=permissions_for(db, actor)
            )
            payload["supervisor_id"] = item.supervisor_id
            payload["supervisor_ids"] = sorted(_project_supervisor_ids(db, item.id))
            payload["supervisor_recipient_id"] = item.supervisor_id
            return payload
        if item.state != "active":
            raise AuthError(409, "project_closed")
        if db.scalar(
            select(Activity.id)
            .where(
                Activity.request_project_id == item.id,
                Activity.state.notin_(("closed", "withdrawn")),
            )
            .limit(1)
        ):
            raise AuthError(409, "project_not_empty")
        before = project_item(item, actor.role, permissions=permissions_for(db, actor))
        item.state = "closed"
        item.version += 1
        item.updated_at = auth.now(db)
        auth.business_audit(
            db,
            "project.close",
            actor.id,
            item.id,
            {
                "context_id": CONTEXT,
                "before": before,
                "after": project_item(
                    item, actor.role, permissions=permissions_for(db, actor)
                ),
            },
        )
        payload = project_item(item, actor.role, permissions=permissions_for(db, actor))
        payload["supervisor_id"] = item.supervisor_id
        payload["supervisor_ids"] = sorted(_project_supervisor_ids(db, item.id))
        payload["supervisor_recipient_id"] = item.supervisor_id
        return payload
