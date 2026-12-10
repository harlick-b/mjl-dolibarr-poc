"""Page-loaded execution evidence for read-only situation projections."""

from dataclasses import dataclass

from app.auth.models import Audit
from app.planning.core.models import (
    ActivityRevision,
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
