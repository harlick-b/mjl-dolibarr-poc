from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from app.planning.core.models import Activity


def partner_activity_item(activity: Activity, revision: Any) -> dict[str, object]:
    return {
        "id": activity.id,
        "reference": activity.reference,
        "name": revision.name,
        "planned_start": revision.planned_start,
        "planned_end": revision.planned_end,
        "allocation": revision.allocation,
        "state": "closed" if activity.state == "closed" else "approved",
        "approved_revision": revision.revision_number,
    }


class PartnerActivityRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    reference: str
    name: str
    planned_start: str
    planned_end: str
    allocation: str
    state: Literal["approved", "closed"]
    approved_revision: int


class PartnerActivityList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[PartnerActivityRead]
    next: str | None
    previous: str | None
