"""Private byte storage for Activity evidence and Partner logos.

The caller owns the transaction and audit. Writes attach bytes to a new document;
reads run only after parent, withdrawal and Partner-sharing checks. Neither
operation commits or deletes evidence. PostgreSQL remains the default; the
validated VM configuration can select the MinIO adapters.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from io import BytesIO
from urllib.parse import urlparse

from minio import Minio
from minio.error import MinioException
from urllib3 import PoolManager
from urllib3.exceptions import HTTPError
from urllib3.util import Retry, Timeout

from app.planning.core.models import ActivityDocument, Partner
from app.planning.operations.documents import MAX_BYTES


class DocumentStorageError(Exception):
    """Bytes are unavailable or do not match the immutable document metadata."""


@dataclass(frozen=True)
class MinioSettings:
    endpoint: str
    access_key: str = field(repr=False)
    secret_key: str = field(repr=False)
    bucket: str
    secure: bool = True
    connect_timeout_seconds: float = 5.0
    read_timeout_seconds: float = 30.0
    max_retries: int = 2

    def client(self) -> Minio:
        parsed = urlparse(
            self.endpoint if "://" in self.endpoint else f"//{self.endpoint}"
        )
        host = parsed.netloc or parsed.path
        if not host or parsed.path not in {"", "/"}:
            raise ValueError("MinIO endpoint must be a host and optional port")
        http_client = PoolManager(
            timeout=Timeout(
                connect=self.connect_timeout_seconds,
                read=self.read_timeout_seconds,
            ),
            retries=Retry(
                total=self.max_retries,
                connect=self.max_retries,
                read=self.max_retries,
                redirect=0,
                backoff_factor=0.2,
                raise_on_status=False,
            ),
        )
        return Minio(
            host,
            access_key=self.access_key,
            secret_key=self.secret_key,
            secure=self.secure,
            http_client=http_client,
        )


@dataclass(frozen=True)
class ObjectReference:
    key: str
    version: str


class MinioObjectStore:
    """Small injected adapter; callers own authorization and transactions."""

    def __init__(self, settings: MinioSettings) -> None:
        self.settings = settings
        self.client = settings.client()

    def write(self, key: str, content: bytes, media_type: str) -> ObjectReference:
        if not content:
            raise DocumentStorageError
        try:
            result = self.client.put_object(
                self.settings.bucket,
                key,
                BytesIO(content),
                len(content),
                content_type=media_type,
            )
            version = result.version_id
            if not version:
                raise DocumentStorageError
            stat = self.client.stat_object(
                self.settings.bucket, key, version_id=version
            )
            if stat.size != len(content):
                raise DocumentStorageError
            return ObjectReference(key, version)
        except (MinioException, HTTPError, OSError, ValueError) as error:
            raise DocumentStorageError from error

    def read(
        self, key: str, version: str, expected_size: int, expected_sha256: str
    ) -> bytes:
        try:
            response = self.client.get_object(
                self.settings.bucket, key, version_id=version
            )
            try:
                content = response.read(expected_size + 1)
            finally:
                response.close()
                response.release_conn()
        except (MinioException, HTTPError, OSError, ValueError) as error:
            raise DocumentStorageError from error
        if (
            len(content) != expected_size
            or hashlib.sha256(content).hexdigest() != expected_sha256
        ):
            raise DocumentStorageError
        return content


class PostgresActivityDocumentStore:
    def write(self, document: ActivityDocument, content: bytes) -> None:
        # Format/name validation has already run at the upload boundary.
        if not content or len(content) > MAX_BYTES:
            raise DocumentStorageError
        document.content = content
        document.storage_backend = "postgres"
        document.storage_key = None
        document.storage_version = None
        document.byte_size = len(content)
        document.sha256 = hashlib.sha256(content).hexdigest()

    def read(self, document: ActivityDocument) -> bytes:
        # The caller defers this column until access checks have passed.
        if (
            document.storage_backend not in {None, "postgres"}
            or document.storage_key is not None
        ):
            raise DocumentStorageError
        content = document.content
        if (
            not isinstance(content, bytes)
            or not 0 < len(content) <= MAX_BYTES
            or len(content) != document.byte_size
            or hashlib.sha256(content).hexdigest() != document.sha256
        ):
            raise DocumentStorageError
        return content


def read_activity_document_bytes(
    storage: PostgresActivityDocumentStore | MinioActivityDocumentStore,
    document: ActivityDocument,
) -> bytes:
    if document.storage_backend in {None, "postgres"}:
        if isinstance(storage, PostgresActivityDocumentStore):
            return storage.read(document)
        return PostgresActivityDocumentStore().read(document)
    if document.storage_backend == "minio" and isinstance(
        storage, MinioActivityDocumentStore
    ):
        return storage.read(document)
    raise DocumentStorageError


class MinioActivityDocumentStore:
    """Activity adapter that records an immutable MinIO object reference."""

    def __init__(self, objects: MinioObjectStore) -> None:
        self.objects = objects

    def write(self, document: ActivityDocument, content: bytes) -> None:
        reference = self.prepare(document, content)
        self.attach(document, content, reference)

    def prepare(self, document: ActivityDocument, content: bytes) -> ObjectReference:
        if not content or len(content) > MAX_BYTES:
            raise DocumentStorageError
        return self.objects.write(
            f"activity/{document.id}", content, document.media_type
        )

    def attach(
        self, document: ActivityDocument, content: bytes, reference: ObjectReference
    ) -> None:
        document.content = None
        document.storage_backend = "minio"
        document.storage_key = reference.key
        document.storage_version = reference.version
        document.byte_size = len(content)
        document.sha256 = hashlib.sha256(content).hexdigest()

    def read(self, document: ActivityDocument) -> bytes:
        if (
            document.storage_backend != "minio"
            or not document.storage_key
            or not document.storage_version
        ):
            raise DocumentStorageError
        return self.objects.read(
            document.storage_key,
            document.storage_version,
            document.byte_size,
            document.sha256,
        )


class MinioPartnerLogoStore:
    """Partner-logo adapter; logo authorization remains in its controller."""

    def __init__(self, objects: MinioObjectStore) -> None:
        self.objects = objects

    def write(self, partner: Partner, content: bytes, media_type: str) -> None:
        reference = self.prepare(partner, content, media_type)
        self.attach(partner, content, reference)

    def prepare(
        self, partner: Partner, content: bytes, media_type: str
    ) -> ObjectReference:
        return self.objects.write(f"partner-logo/{partner.id}", content, media_type)

    def attach(
        self, partner: Partner, content: bytes, reference: ObjectReference
    ) -> None:
        partner.logo_content = None
        partner.logo_storage_backend = "minio"
        partner.logo_storage_key = reference.key
        partner.logo_storage_version = reference.version
        partner.logo_byte_size = len(content)
        partner.logo_sha256 = hashlib.sha256(content).hexdigest()

    def read(self, partner: Partner) -> bytes:
        if (
            partner.logo_storage_backend != "minio"
            or not partner.logo_storage_key
            or not partner.logo_storage_version
            or partner.logo_byte_size is None
            or partner.logo_sha256 is None
        ):
            raise DocumentStorageError
        return self.objects.read(
            partner.logo_storage_key,
            partner.logo_storage_version,
            partner.logo_byte_size,
            partner.logo_sha256,
        )


class PostgresPartnerLogoStore:
    """Marker dependency for the current PostgreSQL logo implementation."""

    def read(self, partner: Partner) -> bytes:
        content = partner.logo_content
        if (
            partner.logo_storage_backend not in {None, "postgres"}
            or not isinstance(content, bytes)
            or partner.logo_byte_size != len(content)
            or not partner.logo_sha256
            or hashlib.sha256(content).hexdigest() != partner.logo_sha256
        ):
            raise DocumentStorageError
        return content


def read_partner_logo_bytes(
    storage: PostgresPartnerLogoStore | MinioPartnerLogoStore,
    partner: Partner,
) -> bytes:
    if partner.logo_storage_backend in {None, "postgres"}:
        if isinstance(storage, PostgresPartnerLogoStore):
            return storage.read(partner)
        return PostgresPartnerLogoStore().read(partner)
    if partner.logo_storage_backend == "minio" and isinstance(
        storage, MinioPartnerLogoStore
    ):
        return storage.read(partner)
    raise DocumentStorageError
