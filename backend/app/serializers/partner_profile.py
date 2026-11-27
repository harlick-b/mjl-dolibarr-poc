from pydantic import BaseModel, ConfigDict


class PartnerProfileRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
