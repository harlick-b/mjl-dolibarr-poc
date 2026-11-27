from typing import Literal

from pydantic import BaseModel, ConfigDict


class PartnerPTAExportInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Literal["csv"]
