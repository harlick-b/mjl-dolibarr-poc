"""Activity-document bytes in PostgreSQL; authorization belongs to the caller.

The caller owns the transaction and audit. Writes attach bytes to a new document;
reads run only after parent, withdrawal and Partner-sharing checks. Neither
operation commits or deletes evidence. MinIO references and external IO are a
later slice; this implementation retains the existing database layout.
"""

import hashlib

from app.planning.core.models import ActivityDocument
from app.planning.operations.documents import MAX_BYTES


class DocumentStorageError(Exception):
    """Bytes are unavailable or do not match the immutable document metadata."""


class PostgresActivityDocumentStore:
    def write(self, document: ActivityDocument, content: bytes) -> None:
        # Format/name validation has already run at the upload boundary.
        if not content or len(content) > MAX_BYTES:
            raise DocumentStorageError
        document.content = content
        document.byte_size = len(content)
        document.sha256 = hashlib.sha256(content).hexdigest()

    def read(self, document: ActivityDocument) -> bytes:
        # The caller defers this column until access checks have passed.
        content = document.content
        if (
            not isinstance(content, bytes)
            or not 0 < len(content) <= MAX_BYTES
            or len(content) != document.byte_size
            or hashlib.sha256(content).hexdigest() != document.sha256
        ):
            raise DocumentStorageError
        return content
