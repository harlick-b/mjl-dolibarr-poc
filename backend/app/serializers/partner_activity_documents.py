from typing import Literal

from pydantic import BaseModel, ConfigDict


class PartnerActivityDocumentRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    media_type: str
    size: int


class PartnerActivityDocumentList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[PartnerActivityDocumentRead]
    next: str | None
    previous: str | None
