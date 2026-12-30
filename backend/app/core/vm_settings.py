"""Validate normalized Vault values; no fetching, environment or startup wiring.

The Vault adapter supplies this mapping after authenticated retrieval.
This contract covers database/auth/SMTP/storage, not full deployment readiness.
"""

import base64
import binascii
import re
from collections.abc import Mapping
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
from app.planning.operations.document_storage import MinioSettings

# Deployment-owned identity of the gateway on the private Compose network.
# Keep aligned with deploy/vm/compose.vm.vault.example.yaml; never supplied by Vault.
VM_GATEWAY_ADDRESS = "192.168.240.254"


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


class ObjectStorageSettings(BaseModel):
    """Validated storage settings supplied by the Vault loader."""

    model_config = ConfigDict(
        extra="forbid", frozen=True, strict=True, hide_input_in_errors=True
    )

    backend: Literal["postgres", "minio"]
    endpoint: str | None = None
    bucket: str | None = Field(default=None, min_length=1, max_length=63)
    access_key: SecretStr | None = Field(default=None, min_length=1)
    secret_key: SecretStr | None = Field(default=None, min_length=1)
    secure: bool = True
    connect_timeout_seconds: float = Field(default=5.0, gt=0, le=60)
    read_timeout_seconds: float = Field(default=30.0, gt=0, le=300)
    max_retries: int = Field(default=2, ge=0, le=3)

    @model_validator(mode="after")
    def validate_backend(self) -> Self:
        supplied = (
            self.endpoint,
            self.bucket,
            self.access_key,
            self.secret_key,
        )
        if self.backend == "postgres":
            if any(value is not None for value in supplied):
                raise ValueError("PostgreSQL storage cannot include MinIO settings")
            return self
        if any(value is None for value in supplied):
            raise ValueError("MinIO storage requires endpoint, bucket and credentials")
        if not self.secure:
            raise ValueError("MinIO TLS verification is required for VM settings")
        assert self.endpoint is not None
        parsed = urlsplit(self.endpoint)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or any(c.isspace() or ord(c) < 32 for c in self.endpoint)
        ):
            raise ValueError("MinIO endpoint must be an HTTPS host")
        return self

    def minio_settings(self) -> MinioSettings | None:
        """Build the storage adapter settings without fetching or logging secrets."""
        if self.backend != "minio":
            return None
        assert (
            self.endpoint is not None
            and self.bucket is not None
            and self.access_key is not None
            and self.secret_key is not None
        )
        return MinioSettings(
            endpoint=self.endpoint,
            bucket=self.bucket,
            access_key=self.access_key.get_secret_value(),
            secret_key=self.secret_key.get_secret_value(),
            secure=self.secure,
            connect_timeout_seconds=self.connect_timeout_seconds,
            read_timeout_seconds=self.read_timeout_seconds,
            max_retries=self.max_retries,
        )


class KeycloakSettings(BaseModel):
    """Validated Keycloak client settings supplied by the VM Vault record."""

    model_config = ConfigDict(
        extra="forbid", frozen=True, strict=True, hide_input_in_errors=True
    )

    client_id: str = Field(min_length=1)
    client_secret: SecretStr = Field(min_length=1)
    realm: str = Field(min_length=1)
    redirect_uri: str
    url: str

    @field_validator("client_id", "realm")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        if any(char.isspace() or ord(char) < 32 for char in value):
            raise ValueError("Invalid Keycloak identifier")
        return value

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or any(char.isspace() or ord(char) < 32 for char in value)
        ):
            raise ValueError("Expected an HTTPS Keycloak URL")
        return value.rstrip("/")

    @field_validator("redirect_uri")
    @classmethod
    def validate_redirect_uri(cls, value: str) -> str:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or any(char.isspace() or ord(char) < 32 for char in value)
        ):
            raise ValueError("Expected an HTTPS Keycloak redirect URI")
        return value


class VMSettings(BaseModel):
    model_config = ConfigDict(
        extra="forbid", frozen=True, strict=True, hide_input_in_errors=True
    )

    environment: Literal["vm-preprod", "vm-production"]
    database_url: SecretStr
    app_base_url: str
    auth_key: SecretStr
    smtp: SMTPSettings
    storage: ObjectStorageSettings
    keycloak: KeycloakSettings

    @field_validator("database_url")
    @classmethod
    def validate_database(cls, value: SecretStr) -> SecretStr:
        url = make_url(value.get_secret_value())
        if (
            url.drivername != "postgresql+psycopg"
            or not url.host
            or url.port is None
            or not 1 <= url.port <= 65535
            or not url.database
            or not url.username
            or not url.password
            or set(url.query) != {"sslmode"}
            or url.query.get("sslmode") != "disable"
        ):
            raise ValueError("Expected the ministry PostgreSQL connection mode")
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
        key = value.get_secret_value()
        if re.fullmatch(r"[a-f0-9]{64,}", key):
            return value
        try:
            decoded = base64.b64decode(key, altchars=b"-_", validate=True)
        except (binascii.Error, ValueError):
            decoded = b""
        canonical_base64 = {
            base64.b64encode(decoded).decode("ascii"),
            base64.urlsafe_b64encode(decoded).decode("ascii"),
        }
        if len(decoded) < 32 or key not in canonical_base64:
            raise ValueError("Invalid authentication key")
        return value

    def auth_policy(self) -> Policy:
        """Adapt validated values to the existing auth/mail policy, without IO."""
        key = self.auth_key.get_secret_value()
        if not re.fullmatch(r"[a-f0-9]{64,}", key):
            key = base64.b64decode(key, altchars=b"-_", validate=True).hex()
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
            key=key,
            standard_login_enabled=False,
            smtp_host=self.smtp.host,
            smtp_port=self.smtp.port,
            smtp_security=self.smtp.security,
            smtp_username=self.smtp.username,
            smtp_password=(
                self.smtp.password.get_secret_value() if self.smtp.password else None
            ),
            email_from=self.smtp.sender,
            email_reply_to=self.smtp.reply_to,
            vm_gateway_address=VM_GATEWAY_ADDRESS,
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
