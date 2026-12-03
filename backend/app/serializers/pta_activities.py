from typing import Literal

from pydantic import BaseModel, ConfigDict


class PTAActivityRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    planned_start: str | None
    planned_end: str | None
    approved_planned_start: str | None
    approved_planned_end: str | None
    approved_allocation: str | None
    is_multi_year: bool
    state: str
    operation_count: int
    agents: list[str]
    revision_number: int | None
    id: str
    reference: str
    name: str
    allocation: str | None
    approved_revision_id: str | None
    review_action: Literal["prevalidate", "approve"] | None


class PTAActivityList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[PTAActivityRead]
    next: str | None
    previous: str | None
