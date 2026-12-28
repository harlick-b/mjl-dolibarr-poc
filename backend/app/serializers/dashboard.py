from datetime import date
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DashboardFilters(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    view: Literal["pta", "period"] = "pta"
    year: int | None = Field(default=None, ge=2000, le=2200)
    start: date | None = Field(default=None, alias="from")
    end: date | None = Field(default=None, alias="to")
    partner: UUID | None = None
    project: UUID | None = None
    pta: UUID | None = None
    group_by: Literal["project", "partner"] = "project"
    limit: int = Field(default=60, ge=1, le=100)
    cursor: str | None = Field(default=None, max_length=2048)


class Metric(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value: str | None
    availability: Literal["complete", "partial", "unavailable", "not_calculable"]
    reason: str | None
    coverage: dict[str, int | str] | None = None
    numerator: str | None = None
    denominator: str | None = None
    sum_basis_points: str | None = None
    activity_count: int | None = None


class ComparisonColumn(BaseModel):
    id: str
    name: str
    partner_name: str | None = None
    metrics: dict[str, Metric]


class ComparisonPage(BaseModel):
    object: Literal["list"] = "list"
    count: int
    data: list[ComparisonColumn]
    next: str | None
    previous: str | None


class DashboardReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    object: Literal["dashboard_report"] = "dashboard_report"
    scope: dict[str, Any]
    metrics: dict[str, Metric]
    total: dict[str, Metric]
    comparison: ComparisonPage
    physical: dict[str, int] | None = None
    can_group_by_partner: bool


class DashboardOptions(DashboardFilters):
    kind: Literal["partner", "project", "year"] = "project"
    q: str = Field(default="", max_length=200)
    selected: str | None = Field(default=None, max_length=36)


class DashboardContributions(DashboardFilters):
    metric: str = Field(max_length=40)
    group: UUID | None = None


class AttentionFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(default=60, ge=1, le=100)
    cursor: str | None = Field(default=None, max_length=2048)


class OptionItem(BaseModel):
    id: str
    label: str


class OptionPage(BaseModel):
    object: Literal["list"] = "list"
    count: int
    data: list[OptionItem]
    next: str | None
    previous: str | None


class AttentionItem(BaseModel):
    activity_id: str
    reference: str
    name: str
    reason: str
    action: str
    destination: Literal["planning", "execution"]


class AttentionPage(BaseModel):
    object: Literal["list"] = "list"
    count: int
    data: list[AttentionItem]
    next: str | None
    previous: str | None


class ContributionItem(BaseModel):
    id: str
    activity_id: str
    name: str
    metric: Metric
    business_date: date | None = None
    state: str | None = None


class ContributionPage(BaseModel):
    object: Literal["list"] = "list"
    count: int
    data: list[ContributionItem]
    next: str | None
    previous: str | None
    summary: Metric | None = None
