"""Disposable attachment backends for financial workflow tests."""

import pytest

from app.planning.finance.attachment_storage import (
    MinioRequestAttachmentStore,
    PostgresRequestAttachmentStore,
)
from app.planning.operations.document_storage import ObjectReference


@pytest.fixture(params=["postgres", "minio"])
def financial_attachment_store(request, planning, monkeypatch):
    if request.param == "postgres":
        return None

    class Objects:
        def __init__(self):
            self.data = {}
            self.on_read = None
            self.reads = 0

        def write(self, key, content, media_type):
            self.data[key] = content
            return ObjectReference(key, "isolated-version")

        def read(self, key, version, size, digest):
            self.reads += 1
            if self.on_read:
                self.on_read()
            return self.data[key]

    objects = Objects()
    store = MinioRequestAttachmentStore(objects)
    monkeypatch.setitem(
        planning["agent"].app.dependency_overrides,
        PostgresRequestAttachmentStore,
        lambda: store,
    )
    return objects
