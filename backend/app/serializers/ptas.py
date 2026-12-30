from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.auth.permissions import EffectivePermissions
from app.planning.core.models import AnnualPTA
from app.serializers.projects import ProjectContextRead


def pta_item(
    item: AnnualPTA, role: str, *, permissions: EffectivePermissions | None = None
) -> dict[str, object]:
    return {
        "id": item.id,
        "project_id": item.project_id,
        "year": item.year,
        "name": item.name,
        "description": item.description,
        "version": item.version,
        "allowed_actions": ["read", "edit"]
        if (
            permissions.allows("pta.edit")
            if permissions is not None
            else role in {"AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"}
        )
        else ["read"],
    }


def pta_list_item(
    item: AnnualPTA, role: str, *, permissions: EffectivePermissions | None = None
) -> dict[str, object]:
    value = pta_item(item, role, permissions=permissions)
    value.pop("version")
    return value


class PTAFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)

    @field_validator("name", mode="before")
    @classmethod
    def normalized_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("description", mode="before")
    @classmethod
    def normalized_description(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class PTACreate(PTAFields):
    year: int = Field(ge=2000, le=2200, strict=True)


class PTAUpdate(PTAFields):
    expected_version: int = Field(gt=0, strict=True)


class PTARead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    description: str | None
    version: int
    project_name: str | None = None
    partner_name: str | None = None
    project_state: str | None = None
    summary: dict[str, int | str] | None = None
    id: str
    project_id: str
    year: int
    allowed_actions: list[str] = Field(default_factory=lambda: ["read"])


class PTAMetadataContextRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    description: str | None
    version: int
    id: str
    project_id: str
    year: int
    allowed_actions: list[str] = Field(default_factory=lambda: ["read"])


class PTAListRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    description: str | None
    project_name: str | None = None
    partner_name: str | None = None
    project_state: str | None = None
    summary: dict[str, int | str] | None = None
    id: str
    project_id: str
    year: int
    allowed_actions: list[str] = Field(default_factory=lambda: ["read"])


class PTAList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[PTAListRead]
    next: str | None
    previous: str | None


class PTAActivityAgentRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str


class PTAActivityAgentList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[PTAActivityAgentRead]
    next: str | None
    previous: str | None


class ApprovedPlanRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    as_of: str
    activity_count: int = Field(ge=0)
    allocation: str = Field(pattern=r"^(0|[1-9][0-9]*)$")


class PTAContextRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: dict[str, int | str] | None
    project: ProjectContextRead
    year: int
    pta: PTAMetadataContextRead | None
    allowed_actions: list[str]
    approved_plan: ApprovedPlanRead | None


class PhysicalMetricOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    closed_activities: int = Field(ge=0)
    approved_activities: int = Field(ge=0)


class FinancialMetricOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    closed_spending: str = Field(pattern=r"^(0|[1-9][0-9]*)$")
    approved_allocation: str = Field(pattern=r"^(0|[1-9][0-9]*)$")


class AnnualMetricsOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pta_id: str
    as_of: str
    physical: PhysicalMetricOutput | None
    financial: FinancialMetricOutput | None


class DashboardFinanceOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approved_allocation: str = Field(pattern=r"^(0|[1-9][0-9]*)$")
    recorded_spending: str | None = Field(pattern=r"^(0|[1-9][0-9]*)$")
    recorded_tasks: int = Field(ge=0)
    approved_tasks: int = Field(ge=0)
    closed_spending: str = Field(pattern=r"^(0|[1-9][0-9]*)$")
    reversement_due: str | None = Field(pattern=r"^(0|[1-9][0-9]*)$")
    reversement_confirmed: str | None = Field(pattern=r"^(0|[1-9][0-9]*)$")


class DashboardAttentionItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    activity_id: str
    reference: str
    name: str
    reason: Literal[
        "draft_to_complete",
        "correction_requested",
        "planning_prevalidation",
        "planning_approval",
        "funding_prevalidation",
        "funding_approval",
        "disbursement_prevalidation",
        "disbursement_approval",
        "zero_spending_prevalidation",
        "zero_spending_approval",
        "virement_prevalidation",
        "virement_approval",
        "reversement_required",
    ]
    action: Literal["review_planning", "review_finance", "declare_reversement"]
    destination: Literal["planning", "execution"]


class DashboardAttentionOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    count: int = Field(ge=0)
    items: list[DashboardAttentionItem] = Field(max_length=3)


class DashboardOutput(AnnualMetricsOutput):
    pta_id: str = Field(exclude=True)
    as_of: str = Field(exclude=True)
    finance: DashboardFinanceOutput | None
    attention: DashboardAttentionOutput
