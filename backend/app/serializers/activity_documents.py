from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ActivityDocumentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ActivityDocumentWithdrawalRead(ActivityDocumentInput):
    reason: str
    withdrawn_by_id: str = Field(exclude=True)
    withdrawn_at: str
    replacement_document_id: str | None = Field(exclude=True)
    replacement_document_name: str | None


class ActivityDocumentRead(ActivityDocumentInput):
    id: str
    activity_id: str = Field(exclude=True)
    name: str
    media_type: str
    size: int
    uploaded_by_id: str
    uploaded_at: str
    withdrawal: ActivityDocumentWithdrawalRead | None
    partner_shared: bool
    sharing_version: int
    allowed_actions: list[str]


class ActivityDocumentWithdrawal(ActivityDocumentInput):
    reason: str = Field(min_length=1, max_length=4000)
    replacement_document_id: str | None = Field(default=None, max_length=36)

    @field_validator("reason", mode="before")
    @classmethod
    def reason_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("replacement_document_id")
    @classmethod
    def replacement_uuid(cls, value: str | None) -> str | None:
        return str(UUID(value)) if value is not None else None


class ActivityDocumentList(ActivityDocumentInput):
    object: Literal["list"]
    count: int
    data: list[ActivityDocumentRead]
    next: str | None
    previous: str | None


class ActivityDocumentSharing(ActivityDocumentInput):
    shared: bool = Field(strict=True)
    expected_version: int = Field(ge=0, strict=True)


class ActivityDocumentSharingRead(ActivityDocumentInput):
    shared: bool
    version: int
