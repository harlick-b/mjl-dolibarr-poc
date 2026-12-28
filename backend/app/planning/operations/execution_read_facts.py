"""Page-loaded execution evidence for read-only situation projections."""

from collections import defaultdict
from dataclasses import dataclass

from sqlalchemy import and_, or_, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.auth.models import Audit
from app.planning.core.models import (
    Activity,
    ActivityRevision,
    ActivityRevisionDecision,
    DisbursementRequest,
    FundingRequest,
    Operation,
    Project,
    ReversementDeclaration,
    Subtask,
    VirementConfirmation,
    VirementRequest,
    ZeroSpendingDeclaration,
)


@dataclass
class ExecutionReadFacts:
    project: Project | None
    revisions: dict[str, ActivityRevision]
    approved_revision_ids: list[str]
    funding_revisions: list[ActivityRevision]
    events: list[Audit]
    operations: list[Operation]
    subtasks: list[Subtask]
    funding: list[FundingRequest]
    disbursements: list[DisbursementRequest]
    virements: list[VirementRequest]
    confirmations: dict[str, VirementConfirmation]
    zero_spending: list[ZeroSpendingDeclaration]
    reversement: ReversementDeclaration | None


def execution_read_facts(
    db: Session, items: list[Activity]
) -> dict[str, ExecutionReadFacts]:
    ids = {
        item.id
        for item in items
        if item.approved_revision_id and item.state not in {"withdrawn", "closed"}
    }
    if not ids:
        return {}
    projects = {
        row.id: row
        for row in db.scalars(
            select(Project).where(
                Project.id.in_(
                    {item.request_project_id for item in items if item.id in ids}
                )
            )
        )
    }
    revisions: dict[str, dict[str, ActivityRevision]] = defaultdict(dict)
    for revision in db.scalars(
        select(ActivityRevision).where(
            ActivityRevision.activity_id.in_(ids),
            or_(
                ActivityRevision.id.in_(
                    [item.approved_revision_id for item in items if item.id in ids]
                ),
                select(ActivityRevisionDecision.id)
                .where(
                    ActivityRevisionDecision.revision_id == ActivityRevision.id,
                    ActivityRevisionDecision.stage == "validator",
                    ActivityRevisionDecision.outcome == "approved",
                )
                .exists(),
            ),
        )
    ):
        revisions[revision.activity_id][revision.id] = revision
    decisions = defaultdict(list)
    for activity_id, revision_id in db.execute(
        select(ActivityRevision.activity_id, ActivityRevisionDecision.revision_id)
        .join(
            ActivityRevisionDecision,
            ActivityRevisionDecision.revision_id == ActivityRevision.id,
        )
        .where(
            ActivityRevision.activity_id.in_(ids),
            ActivityRevisionDecision.stage == "validator",
            ActivityRevisionDecision.outcome == "approved",
        )
        .order_by(ActivityRevisionDecision.decided_at, ActivityRevisionDecision.id)
    ):
        decisions[activity_id].append(revision_id)
    events = defaultdict(list)
    for event in db.scalars(
        select(Audit)
        .where(
            or_(
                and_(
                    Audit.target.in_(ids),
                    Audit.action.in_({"activity.approve", "activity.transfer_approve"}),
                ),
                and_(
                    Audit.business["activity_id"].as_string().in_(ids),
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
            )
        )
        .order_by(Audit.id)
    ):
        key = (
            event.target
            if event.action.startswith("activity.")
            else (event.business or {})["activity_id"]
        )
        events[key].append(event)
    operations = defaultdict(list)
    for operation in db.scalars(
        select(Operation).where(Operation.activity_id.in_(ids)).order_by(Operation.id)
    ):
        operations[operation.activity_id].append(operation)
    subtasks = defaultdict(list)
    for subtask in db.scalars(
        select(Subtask).where(Subtask.activity_id.in_(ids)).order_by(Subtask.id)
    ):
        subtasks[subtask.activity_id].append(subtask)
    funding = defaultdict(list)
    for funding_request in db.scalars(
        select(FundingRequest).where(FundingRequest.activity_id.in_(ids))
    ):
        funding[funding_request.activity_id].append(funding_request)
    disbursements = defaultdict(list)
    for disbursement in db.scalars(
        select(DisbursementRequest).where(DisbursementRequest.activity_id.in_(ids))
    ):
        disbursements[disbursement.activity_id].append(disbursement)
    virements = defaultdict(list)
    for virement in db.scalars(
        select(VirementRequest).where(VirementRequest.activity_id.in_(ids))
    ):
        virements[virement.activity_id].append(virement)
    confirmations: dict[str, dict[str, VirementConfirmation]] = defaultdict(dict)
    for confirmation in db.scalars(
        select(VirementConfirmation)
        .where(VirementConfirmation.activity_id.in_(ids))
        .ext(distinct_on(VirementConfirmation.request_id))
        .order_by(VirementConfirmation.request_id, VirementConfirmation.revision.desc())
    ):
        confirmations[confirmation.activity_id].setdefault(
            confirmation.request_id, confirmation
        )
    zero = defaultdict(list)
    for declaration in db.scalars(
        select(ZeroSpendingDeclaration).where(
            ZeroSpendingDeclaration.activity_id.in_(ids)
        )
    ):
        zero[declaration.activity_id].append(declaration)
    reversements: dict[str, ReversementDeclaration] = {}
    for reversement in db.scalars(
        select(ReversementDeclaration)
        .where(ReversementDeclaration.activity_id.in_(ids))
        .ext(distinct_on(ReversementDeclaration.activity_id))
        .order_by(
            ReversementDeclaration.activity_id,
            ReversementDeclaration.recorded_at.desc(),
            ReversementDeclaration.id.desc(),
        )
    ):
        reversements.setdefault(reversement.activity_id, reversement)
    return {
        item.id: ExecutionReadFacts(
            project=projects.get(item.request_project_id),
            revisions=revisions[item.id],
            approved_revision_ids=decisions[item.id],
            funding_revisions=sorted(
                (
                    revisions[item.id][key]
                    for key in decisions[item.id]
                    if "withdrawal" not in revisions[item.id][key].snapshot
                ),
                key=lambda row: row.revision_number,
            ),
            events=events[item.id],
            operations=operations[item.id],
            subtasks=subtasks[item.id],
            funding=funding[item.id],
            disbursements=disbursements[item.id],
            virements=virements[item.id],
            confirmations=confirmations[item.id],
            zero_spending=zero[item.id],
            reversement=reversements.get(item.id),
        )
        for item in items
        if item.id in ids
    }
