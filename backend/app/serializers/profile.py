from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.auth.policy import normalize_full_name


class Names(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, max_length=200)
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)


class ProfileRead(Names):
    email: str
    role: str


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    expected: Names

    @field_validator("first_name", "last_name")
    @classmethod
    def normalize(cls, value: str) -> str:
        return normalize_full_name(value)

    @model_validator(mode="after")
    def combined_name(self) -> "ProfileUpdate":
        normalize_full_name(f"{self.first_name} {self.last_name}")
        return self
