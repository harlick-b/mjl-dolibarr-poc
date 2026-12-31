"""Private financial attachment bytes; callers own authorization and transactions."""

import hashlib
from dataclasses import replace
from uuid import uuid4

from app.planning.finance.request_attachments import (
    AttachmentDownload,
    RequestAttachment,
)
from app.planning.operations.document_storage import (
    DocumentStorageError,
    MinioObjectStore,
)
from app.planning.operations.documents import MAX_BYTES


class PostgresRequestAttachmentStore:
    def read(self, snapshot: AttachmentDownload) -> AttachmentDownload:
        content = snapshot.attachment_content
        if (
            snapshot.attachment_storage_backend != "postgres"
            or snapshot.attachment_storage_key is not None
            or snapshot.attachment_storage_version is not None
            or not isinstance(content, bytes)
            or not 0 < len(content) <= MAX_BYTES
            or len(content) != snapshot.attachment_size
            or hashlib.sha256(content).hexdigest() != snapshot.attachment_sha256
        ):
            raise DocumentStorageError
        return snapshot


class MinioRequestAttachmentStore(PostgresRequestAttachmentStore):
    def __init__(self, objects: MinioObjectStore) -> None:
        self.objects = objects

    def prepare(self, attachment: RequestAttachment) -> RequestAttachment:
        reference = self.objects.write(
            f"financial-attachment/{uuid4()}", attachment.content, attachment.media_type
        )
        return replace(
            attachment, storage_key=reference.key, storage_version=reference.version
        )

    def read(self, snapshot: AttachmentDownload) -> AttachmentDownload:
        if snapshot.attachment_storage_backend == "postgres":
            return super().read(snapshot)
        if (
            snapshot.attachment_storage_backend != "minio"
            or not snapshot.attachment_storage_key
            or not snapshot.attachment_storage_version
            or snapshot.attachment_size is None
            or not 0 < snapshot.attachment_size <= MAX_BYTES
            or not snapshot.attachment_sha256
        ):
            raise DocumentStorageError
        content = self.objects.read(
            snapshot.attachment_storage_key,
            snapshot.attachment_storage_version,
            snapshot.attachment_size,
            snapshot.attachment_sha256,
        )
        return replace(snapshot, attachment_content=content)
