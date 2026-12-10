from typing import Literal

from pydantic import BaseModel, ConfigDict


class AnnualPTAExport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Literal["csv", "xlsx", "pdf"]
