# ruff: noqa: F401, F811
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Audit
from app.planning.core.models import ActivityDocument, Partner
from app.planning.operations.document_storage import (
    DocumentStorageError,
    MinioActivityDocumentStore,
    MinioPartnerLogoStore,
    ObjectReference,
    PostgresActivityDocumentStore,
)
from tests.auth.test_access import admin
from tests.execution.test_documents import activity, png, upload
from tests.planning.test_planning import planning


def test_failed_storage_write_rolls_back_upload_and_allows_fresh_retry(planning):
    item = activity(planning)

    class UnavailableStore(PostgresActivityDocumentStore):
        def write(self, document, content):
            super().write(document, content)
            raise DocumentStorageError("private storage failure")

    app = planning["agent"].app
    app.dependency_overrides[PostgresActivityDocumentStore] = UnavailableStore
    try:
        assert upload(planning["admin"], item["id"]).status_code == 403
        assert (
            upload(planning["agent"], item["id"], content=b"not an image").status_code
            == 422
        )
        response = upload(planning["agent"], item["id"])
        assert response.status_code == 503
        assert response.json()["code"] == "document_storage_unavailable"
        assert "private storage failure" not in response.text
        assert response.headers["cache-control"] == "no-store"
        with Session(planning["auth"].engine) as db:
            assert db.query(ActivityDocument).count() == 0
            assert not db.scalar(
                select(Audit.id).where(Audit.action == "document.upload")
            )
    finally:
        app.dependency_overrides.pop(PostgresActivityDocumentStore)

    response = upload(planning["agent"], item["id"])
    assert response.status_code == 201
    document = response.json()
    response = planning["agent"].get(
        f"/api/v1/activities/{item['id']}/documents/{document['id']}/download/"
    )
    assert response.status_code == 200 and response.content == png()


def test_failed_storage_read_returns_no_bytes_or_delivery_audit(planning):
    item = activity(planning)
    created = upload(planning["agent"], item["id"])
    assert created.status_code == 201
    document = created.json()
    reads = []

    class UnavailableStore(PostgresActivityDocumentStore):
        def read(self, document):
            reads.append(document.id)
            raise DocumentStorageError("private object location")

    app = planning["agent"].app
    app.dependency_overrides[PostgresActivityDocumentStore] = UnavailableStore
    path = f"/api/v1/activities/{item['id']}/documents/{document['id']}"
    try:
        assert planning["admin"].get(f"{path}/download/").status_code == 403
        assert reads == []
        for action in ("download", "preview"):
            response = planning["agent"].get(f"{path}/{action}/")
            assert response.status_code == 503
            assert response.json()["code"] == "document_storage_unavailable"
            assert response.headers["cache-control"] == "no-store"
            assert "private object location" not in response.text
            assert png() not in response.content
        assert reads == [document["id"], document["id"]]
        with Session(planning["auth"].engine) as db:
            actions = list(
                db.scalars(select(Audit.action).where(Audit.target == document["id"]))
            )
            assert actions == ["document.upload"]
    finally:
        app.dependency_overrides.pop(PostgresActivityDocumentStore)
    response = planning["agent"].get(f"{path}/download/")
    assert response.status_code == 200 and response.content == png()


@pytest.mark.parametrize("content,size", [(None, 3), (b"ab", 3), (b"abd", 3)])
def test_postgres_storage_rejects_missing_truncated_or_corrupted_bytes(content, size):
    # Known digest of b"abc"; same-size corruption must also be detected.
    document = ActivityDocument(
        content=content,
        byte_size=size,
        sha256="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    )
    with pytest.raises(DocumentStorageError):
        PostgresActivityDocumentStore().read(document)


def test_minio_activity_store_records_and_verifies_immutable_reference():
    class Objects:
        def __init__(self):
            self.data = {}

        def write(self, key, content, media_type):
            self.data[key] = (content, media_type)
            return ObjectReference(key, "version-1")

        def read(self, key, version, size, digest):
            content, _media_type = self.data[key]
            assert version == "version-1"
            assert len(content) == size
            import hashlib

            assert hashlib.sha256(content).hexdigest() == digest
            return content

    document = ActivityDocument(id="activity-1", media_type="image/png")
    store = MinioActivityDocumentStore(Objects())
    store.write(document, b"png-bytes")

    assert document.content is None
    assert document.storage_backend == "minio"
    assert document.storage_key == "activity/activity-1"
    assert store.read(document) == b"png-bytes"


def test_minio_logo_store_keeps_logo_bytes_out_of_postgres():
    class Objects:
        def write(self, key, content, media_type):
            self.value = (key, content, media_type)
            return ObjectReference(key, "version-2")

        def read(self, key, version, size, digest):
            assert (key, version, size) == (
                self.value[0],
                "version-2",
                len(self.value[1]),
            )
            return self.value[1]

    partner = Partner(id="partner-1")
    store = MinioPartnerLogoStore(Objects())
    store.write(partner, b"logo-bytes", "image/png")

    assert partner.logo_content is None
    assert partner.logo_storage_backend == "minio"
    assert store.read(partner) == b"logo-bytes"
