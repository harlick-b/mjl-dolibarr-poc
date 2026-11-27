from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.planning.core.models import Project


def partner_project_item(item: Project, _role: str) -> dict[str, object]:
    return {
        "id": item.id,
        "reference": item.reference,
        "name": item.name,
        "state": item.state,
    }


class PartnerProjectRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    reference: str
    name: str
    state: Literal["active", "closed"]


class PartnerProjectList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[PartnerProjectRead]
    next: str | None
    previous: str | None
