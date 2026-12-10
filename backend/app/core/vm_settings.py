"""Validate normalized Vault values; no fetching, environment or startup wiring.

The later Vault adapter must supply this mapping after authenticated retrieval.
This contract covers database/auth/SMTP only, not full deployment readiness.
"""

import re
from collections.abc import Mapping
from ipaddress import IPv4Address
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NameEmail,
    SecretStr,
    TypeAdapter,
    field_validator,
    model_validator,
)
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

from app.auth.policy import Policy, normalize_email


class SMTPSettings(BaseModel):
    model_config = ConfigDict(
        extra="forbid", frozen=True, strict=True, hide_input_in_errors=True
    )

    host: str = Field(min_length=1)
    port: int = Field(ge=1, le=65535)
    security: Literal["starttls", "ssl"]
    username: str | None = Field(default=None, min_length=1)
    password: SecretStr | None = Field(default=None, min_length=1)
    sender: str
    reply_to: str | None = None

    @field_validator("host")
    @classmethod
    def validate_host(cls, value: str) -> str:
        if any(c.isspace() for c in value) or any(c in value for c in "/@?#"):
            raise ValueError("Invalid SMTP host")
        return value

    @field_validator("sender")
    @classmethod
    def validate_sender(cls, value: str) -> str:
        return str(TypeAdapter(NameEmail).validate_python(value))

    @field_validator("reply_to")
    @classmethod
    def validate_reply_to(cls, value: str | None) -> str | None:
        return normalize_email(value) if value is not None else None

    @model_validator(mode="after")
    def validate_credentials(self) -> Self:
        if (self.username is None) != (self.password is None):
            raise ValueError("SMTP username and password must be supplied together")
        return self


class VMSettings(BaseModel):
    model_config = ConfigDict(
        extra="forbid", frozen=True, strict=True, hide_input_in_errors=True
    )

    environment: Literal["vm-preprod", "vm-production"]
    database_url: SecretStr
    app_base_url: str
    auth_key: SecretStr
    gateway_address: str
    smtp: SMTPSettings

    @field_validator("database_url")
    @classmethod
    def validate_database(cls, value: SecretStr) -> SecretStr:
        url = make_url(value.get_secret_value())
        if (
            url.drivername != "postgresql+psycopg"
            or url.host != "postgres"
            or url.port != 5432
            or not url.database
            or not url.username
            or not url.password
            or url.query
        ):
            raise ValueError("Expected the private Compose PostgreSQL database")
        return value

    @field_validator("app_base_url")
    @classmethod
    def validate_origin(cls, value: str) -> str:
        origin = urlsplit(value)
        if (
            origin.scheme != "https"
            or not origin.hostname
            or origin.username is not None
            or origin.password is not None
            or origin.path not in {"", "/"}
            or origin.query
            or origin.fragment
            or origin.port == 0
            or "\\" in value
            or any(c.isspace() or ord(c) < 32 for c in value)
        ):
            raise ValueError("Expected an HTTPS application origin")
        return value.rstrip("/")

    @field_validator("auth_key")
    @classmethod
    def validate_key(cls, value: SecretStr) -> SecretStr:
        if not re.fullmatch(r"[a-f0-9]{64,}", value.get_secret_value()):
            raise ValueError("Invalid authentication key")
        return value

    @field_validator("gateway_address")
    @classmethod
    def validate_gateway(cls, value: str) -> str:
        address = IPv4Address(value)
        if (
            not address.is_private
            or address.is_loopback
            or address.is_unspecified
            or address.is_multicast
        ):
            raise ValueError("Expected a private gateway address")
        return str(address)

    def auth_policy(self) -> Policy:
        """Adapt validated values to the existing auth/mail policy, without IO."""
        return Policy(
            fixture="vm-v1",
            password_min=12,
            invitation_seconds=604800,
            otp_seconds=600,
            otp_attempts=5,
            otp_lock_seconds=600,
            resend_seconds=60,
            resend_max=3,
            context_seconds=900,
            login_window_seconds=900,
            login_limit=10,
            ip_window_seconds=60,
            ip_limit=120,
            concurrent_sessions="independent",
            origin=self.app_base_url,
            key=self.auth_key.get_secret_value(),
            smtp_host=self.smtp.host,
            smtp_port=self.smtp.port,
            smtp_security=self.smtp.security,
            smtp_username=self.smtp.username,
            smtp_password=(
                self.smtp.password.get_secret_value() if self.smtp.password else None
            ),
            email_from=self.smtp.sender,
            email_reply_to=self.smtp.reply_to,
            vm_gateway_address=self.gateway_address,
            lifecycle_database=make_url(self.database_url.get_secret_value()).database,
            recovery_fixture="VM",
            recovery_seconds=600,
            recovery_email_window_seconds=600,
            recovery_email_limit=3,
            recovery_ip_window_seconds=60,
            recovery_ip_limit=20,
        )


def load_vm_settings(values: Mapping[str, object]) -> VMSettings:
    """Validate one retrieved mapping; never fall back to environment or files."""
    try:
        return VMSettings.model_validate(values)
    except (ValueError, TypeError, ArgumentError):
        # Do not expose Pydantic input/context or a URL parser's raw credentials.
        raise ValueError("Invalid VM settings from Vault") from None
