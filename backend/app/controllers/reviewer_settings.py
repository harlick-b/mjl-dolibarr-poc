from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.controllers.authentication import AuthError, AuthService
from app.controllers.projects import _project_supervisor_ids, _set_project_supervisors
from app.planning.core.models import OwnershipContext, ProjectSupervisor
from app.planning.core.service import CONTEXT, locked_mutation, principal
from app.query.projects import get_project
from app.serializers.projects import ReviewerSettings


def _eligible(db: Session, user_id: str | None, role: str) -> User | None:
    if user_id is None:
        return None
    user = db.get(User, user_id)
    if not user or user.state != "active" or user.role != role:
        raise AuthError(409, "reviewer_ineligible")
    return user


def update_reviewer_settings(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: ReviewerSettings,
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            roles={"VALIDATEUR_DEFINITIF"},
            mutation=True,
        )
        project = get_project(db, identifier, lock=True)
        context = db.get(OwnershipContext, CONTEXT, with_for_update=True)
        if context is None:
            raise AuthError(409, "eligibility_unverified")
        if (
            project.version != body.expected_project_version
            or context.reviewer_version != body.expected_reviewer_version
        ):
            raise AuthError(409, "reviewer_settings_stale")
        if body.supervisor_id != project.supervisor_id:
            _eligible(db, body.supervisor_id, "AGENT_VERIFICATEUR")
        if body.validator_recipient_id != context.validator_recipient_id:
            _eligible(db, body.validator_recipient_id, "VALIDATEUR_DEFINITIF")
        supervisor_id = body.supervisor_id
        previous_supervisor = project.supervisor_id
        previous_validator = context.validator_recipient_id
        changed_project = project.supervisor_id != supervisor_id
        changed_context = context.validator_recipient_id != (
            body.validator_recipient_id
        )
        if changed_project:
            added, removed = _set_project_supervisors(
                db,
                auth,
                actor.id,
                project,
                _project_supervisor_ids(db, project.id)
                | ({supervisor_id} if supervisor_id else set()),
                supervisor_id,
                auth.now(db),
            )
            project.version += 1
            project.updated_at = auth.now(db)
            auth.business_audit(
                db,
                "project.supervisors.update",
                actor.id,
                project.id,
                {
                    "context_id": CONTEXT,
                    "project_id": project.id,
                    "added_supervisor_ids": sorted(added),
                    "removed_supervisor_ids": sorted(removed),
                    "previous_supervisor_recipient_id": previous_supervisor,
                    "supervisor_recipient_id": supervisor_id,
                },
            )
        if changed_context:
            context.validator_recipient_id = body.validator_recipient_id
            context.reviewer_version += 1
        if changed_project or changed_context:
            auth.business_audit(
                db,
                "project.reviewer_settings.update",
                actor.id,
                project.id,
                {
                    "context_id": CONTEXT,
                    "project_id": project.id,
                    "supervisor_id": project.supervisor_id,
                    "validator_recipient_id": context.validator_recipient_id,
                    "previous_validator_recipient_id": previous_validator,
                },
            )
        return {
            "project_id": project.id,
            "supervisor_id": project.supervisor_id,
            "validator_recipient_id": context.validator_recipient_id,
            "project_version": project.version,
            "reviewer_version": context.reviewer_version,
            "supervisor_ids": sorted(_project_supervisor_ids(db, project.id)),
        }


def reviewer_options(
    auth: AuthService, credentials: tuple[str | None, str | None]
) -> dict[str, object]:
    with Session(auth.engine) as db, db.begin():
        principal(
            db, auth, credentials[0], credentials[1], roles={"VALIDATEUR_DEFINITIF"}
        )
        context = db.get(OwnershipContext, CONTEXT)
        if context is None:
            raise AuthError(409, "eligibility_unverified")
        assigned_ids = set(
            db.scalars(
                select(ProjectSupervisor.supervisor_id).where(
                    ProjectSupervisor.context_id == CONTEXT
                )
            )
        )
        users = list(
            db.scalars(
                select(User)
                .where(
                    or_(
                        User.role.in_(("AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF")),
                        User.id.in_(assigned_ids),
                        User.id == context.validator_recipient_id,
                    ),
                )
                .order_by(User.full_name, User.id)
            )
        )
        return {
            "supervisors": [
                {
                    "id": u.id,
                    "full_name": u.full_name,
                    "eligible": u.state == "active" and u.role == "AGENT_VERIFICATEUR",
                }
                for u in users
                if u.role == "AGENT_VERIFICATEUR" or u.id in assigned_ids
            ],
            "validators": [
                {
                    "id": u.id,
                    "full_name": u.full_name,
                    "eligible": u.state == "active"
                    and u.role == "VALIDATEUR_DEFINITIF",
                }
                for u in users
                if u.role == "VALIDATEUR_DEFINITIF"
                or u.id == context.validator_recipient_id
            ],
            "validator_recipient_id": context.validator_recipient_id,
            "reviewer_version": context.reviewer_version,
        }
