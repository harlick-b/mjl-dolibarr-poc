from typing import Literal

from pydantic import BaseModel, ConfigDict


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FilterOption(Output):
    id: str
    label: str


class FilterOptions(Output):
    object: Literal["list"]
    count: int
    data: list[FilterOption]
    next: str | None
    previous: str | None
