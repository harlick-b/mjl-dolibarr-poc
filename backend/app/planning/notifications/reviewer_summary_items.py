"""Current review work, independent of historical notification recipients."""

from collections import defaultdict
from collections.abc import Callable
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.auth.models import User
from app.auth.permissions import EffectivePermissions
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityContributor,
    ActivityRevision,
    ActivityRevisionDecision,
    AnnualPTA,
    OwnershipContext,
    Project,
    ProjectSupervisor,
    VirementRequest,
)
from app.planning.core.permission_eligibility import (
    FINANCIAL_KINDS,
    REVIEW_ACTIONS,
    financial_review_actions,
)
from app.planning.core.service import CONTEXT, allowed
from app.planning.finance import (
    disbursement,
    funding,
    reversement_request,
    virement,
    zero_spending,
)
from app.planning.finance.reviewer_eligibility import expense_correction_excludes
from app.planning.notifications.financial_notifications import (
    DECISION_MODELS,
    REQUEST_LABELS,
    REQUEST_MODELS,
    FinancialRequest,
    _request_amount,
)
from app.planning.notifications.notification_delivery import activity_action_url
from app.planning.notifications.workflow_notifications import _activity_action
from app.planning.operations.execution import pause_reason

FINANCIAL_ACTIONS: dict[str, Callable[..., list[str]]] = {
    "funding": funding.allowed_actions,
    "disbursement": disbursement.allowed_actions,
    "virement": virement.allowed_actions,
    "zero_spending": zero_spending.allowed_actions,
    "reversement": reversement_request.allowed_actions,
}


def candidate_rows(
    db: Session, auth: AuthService, recipient: User
) -> list[dict[str, object]]:
    rights = permissions_for(db, recipient)
    if recipient.role is None or not rights.allows("activity.read"):
        return []
    context = db.get(OwnershipContext, CONTEXT)
    rows = []
    for stage in ("supervisor", "validator"):
        if stage == "validator" and (
            not context or context.validator_recipient_id != recipient.id
        ):
            continue
        programming = any(rights.allows(key) for key in REVIEW_ACTIONS[stage])
        finance = any(
            rights.allows(key)
            for kind in FINANCIAL_KINDS
            for key in financial_review_actions(kind, stage)
        )
        programming = programming or any(
            rights.allows(key)
            for key in financial_review_actions("expense_correction", stage)
        )
        if programming or finance:
            rows.extend(
                _stage_rows(db, auth, recipient, stage, rights, programming, finance)
            )
    return rows


def _stage_rows(
    db: Session,
    auth: AuthService,
    recipient: User,
    stage: str,
    rights: EffectivePermissions,
    programming: bool,
    finance: bool,
) -> list[dict[str, object]]:
    supervisor = stage == "supervisor"
    target_state = "submitted" if supervisor else "prevalidated"
    action = "prevalidate" if supervisor else "approve"
    statement = (
        select(Activity, AnnualPTA, Project)
        .join(AnnualPTA, AnnualPTA.id == Activity.pta_id)
        .join(Project, Project.id == AnnualPTA.project_id)
        .where(Activity.context_id == CONTEXT, Activity.state != "withdrawn")
    )
    if supervisor:
        statement = statement.where(
            Project.supervisor_id == recipient.id,
            select(ProjectSupervisor.project_id)
            .where(
                ProjectSupervisor.project_id == Project.id,
                ProjectSupervisor.supervisor_id == recipient.id,
            )
            .exists(),
        )
    scoped_ids = statement.with_only_columns(Activity.id).subquery()
    content_author = (
        select(ActivityContributor.id)
        .where(
            ActivityContributor.activity_id == Activity.id,
            ActivityContributor.user_id == recipient.id,
            ActivityContributor.kind == "content",
        )
        .exists()
    )
    previous_reviewer = (
        select(ActivityRevisionDecision.id)
        .where(
            ActivityRevisionDecision.revision_id == Activity.current_revision_id,
            ActivityRevisionDecision.stage == "supervisor",
            ActivityRevisionDecision.actor_id == recipient.id,
            ActivityRevisionDecision.outcome == "prevalidated",
        )
        .exists()
    )
    revisions = (
        select(
            Activity,
            AnnualPTA,
            Project,
            ActivityRevision,
            content_author,
            previous_reviewer,
        )
        .join(AnnualPTA, AnnualPTA.id == Activity.pta_id)
        .join(Project, Project.id == AnnualPTA.project_id)
        .outerjoin(
            ActivityRevision, ActivityRevision.id == Activity.current_revision_id
        )
        .where(Activity.state == target_state, Activity.id.in_(select(scoped_ids.c.id)))
    )
    rows: list[dict[str, object]] = []
    for activity, pta, project, revision, contributed, prevalidated in db.execute(
        revisions
    ):
        if not programming or not {action, "return"}.intersection(
            allowed(
                cast(str, recipient.role),
                resource="activity",
                state=activity.state,
                contributor=contributed,
                prevalidator=prevalidated,
                permissions=rights,
                expense_correction=bool(
                    revision and revision.snapshot.get("expense_correction")
                ),
            )
        ):
            continue
        if revision is None:
            raise AuthError(409, "eligibility_unverified")
        if expense_correction_excludes(activity, revision.snapshot, recipient.id):
            continue
        rows.append(
            {
                **_item_context(auth, activity, pta, project),
                "id": f"activity:{revision.id}:{stage}",
                "request_label": _activity_action(revision).capitalize(),
            }
        )
    if not finance:
        return rows
    for kind, model in REQUEST_MODELS.items():
        pending = list(
            db.execute(
                select(model, Activity, AnnualPTA, Project)
                .select_from(model)
                .join(Activity, Activity.id == model.activity_id)
                .join(AnnualPTA, AnnualPTA.id == Activity.pta_id)
                .join(Project, Project.id == AnnualPTA.project_id)
                .where(
                    model.state == target_state,
                    Activity.id.in_(select(scoped_ids.c.id)),
                )
            )
        )
        if not pending:
            continue
        decision_model = DECISION_MODELS[kind]
        key = (
            decision_model.declaration_id
            if kind == "zero_spending"
            else decision_model.request_id
        )
        decisions: dict[str, list[Any]] = defaultdict(list)
        for decision, request_id in db.execute(
            select(decision_model, key).where(
                key.in_([cast(FinancialRequest, row[0]).id for row in pending])
            )
        ):
            decisions[cast(str, request_id)].append(decision)
        for source, activity, pta, project in pending:
            request = cast(FinancialRequest, source)
            if kind == "reversement":
                if not reversement_request.processing_allowed(activity):
                    continue
            elif activity.state in {"closed", "withdrawn"} or activity.transfer_id:
                continue
            if kind == "funding":
                if pause_reason(db, activity, project, funding=False):
                    continue
                if disbursement.financial_freeze_reason(db, activity.id):
                    continue
            if isinstance(request, VirementRequest):
                try:
                    virement.verified_source(
                        db, activity, request.disbursement_request_id
                    )
                except AuthError as error:
                    if error.status not in {404, 409}:
                        raise
                    continue
            if not {action, "return"}.intersection(
                FINANCIAL_ACTIONS[kind](
                    rights, recipient.id, request, decisions[request.id]
                )
            ):
                continue
            amount = _request_amount(db, request)
            rows.append(
                {
                    **_item_context(auth, activity, pta, project),
                    "id": f"{kind}:{request.id}:{stage}",
                    "request_label": (
                        f"{REQUEST_LABELS[kind]} - {amount:,} F CFA"
                    ).replace(",", " "),
                }
            )
    return rows


def _item_context(
    auth: AuthService, activity: Activity, pta: AnnualPTA, project: Project
) -> dict[str, object]:
    return {
        "project_name": project.name,
        "pta_name": pta.name,
        "activity_reference": activity.reference,
        "activity_name": activity.name,
        "action_url": activity_action_url(auth, activity),
    }
