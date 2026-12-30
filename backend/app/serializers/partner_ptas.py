from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from app.planning.core.models import AnnualPTA


def partner_pta_item(
    item: AnnualPTA,
    metrics: dict[str, Any],
) -> dict[str, Any]:
    return {
        "id": item.id,
        "year": item.year,
        "metrics": {
            "physical": metrics["physical"],
            "financial": metrics["financial"],
        },
    }


class PartnerPTAPhysicalMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    closed_activities: int
    approved_activities: int


class PartnerPTAFinancialMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    closed_spending: str
    approved_allocation: str


class PartnerPTAMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    physical: PartnerPTAPhysicalMetrics | None
    financial: PartnerPTAFinancialMetrics | None


class PartnerPTARead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    year: int
    metrics: PartnerPTAMetrics


class PartnerPTAList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[PartnerPTARead]
    next: str | None
    previous: str | None
