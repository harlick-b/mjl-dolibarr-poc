# ruff: noqa: F401, F811
import pytest

from app.planning.operations.document_storage import (
    MinioActivityDocumentStore,
    ObjectReference,
    PostgresActivityDocumentStore,
)
from tests.execution.test_documents import activity, upload, withdraw
from tests.planning.test_planning import admin, planning
from tests.webapi.test_programming_permissions import grant


@pytest.fixture(params=["postgres", "minio"])
def document_backend(request, planning, monkeypatch):
    if request.param == "postgres":
        return

    class Objects:
        def __init__(self):
            self.data = {}

        def write(self, key, content, media_type):
            self.data[key] = content
            return ObjectReference(key, "isolated-version")

        def read(self, key, version, size, digest):
            return self.data[key]

    store = MinioActivityDocumentStore(Objects())
    monkeypatch.setitem(
        planning["agent"].app.dependency_overrides,
        PostgresActivityDocumentStore,
        lambda: store,
    )


def test_document_permissions_apply_to_delivery_and_withdrawal_in_same_session(
    planning,
    document_backend,
):
    item = activity(planning)
    path = f"/api/v1/activities/{item['id']}/documents/"
    uploaded = upload(planning["agent"], item["id"])
    assert uploaded.status_code == 201, uploaded.text
    document = uploaded.json()
    grant(planning, "agent", "document.read", "deny")
    for suffix in (
        "",
        document["id"],
        f"{document['id']}/download",
        f"{document['id']}/preview",
    ):
        assert planning["agent"].get(path + suffix).status_code == 403
    grant(planning, "agent", "document.read")
    grant(planning, "agent", "document.withdraw_own", "deny")
    detail = planning["agent"].get(path + document["id"])
    assert detail.status_code == 200, detail.text
    assert detail.json()["allowed_actions"] == ["download"]
    assert withdraw(planning["agent"], item["id"], document["id"]).status_code == 403
    grant(planning, "agent", "document.withdraw_own")
    assert withdraw(planning["agent"], item["id"], document["id"]).status_code == 201
    grant(planning, "agent", "document.upload", "deny")
    assert upload(planning["agent"], item["id"]).status_code == 403


def test_oversight_documents_require_publication_and_hide_withdrawal(
    planning, monkeypatch, document_backend
):
    from sqlalchemy import text

    from tests.planning.test_planning import post

    item = activity(planning)
    with monkeypatch.context() as patcher:
        patcher.setattr("app.controllers.activity_documents.origin_key", lambda _: None)
        legacy = upload(planning["agent"], item["id"], name="legacy.png").json()
    document = upload(planning["agent"], item["id"]).json()
    observer = planning["agent2"]
    identifier = observer.get("/api/v1/auth/session").json()["user"]["id"]
    with planning["auth"].engine.begin() as db:
        db.execute(
            text("UPDATE auth_user SET role='OBSERVATEUR' WHERE id=:id"),
            {"id": identifier},
        )
    from sqlalchemy.orm import Session

    from app.auth.models import User

    with Session(planning["auth"].engine) as db, db.begin():
        _, secret = planning["auth"].new_context(db, db.get(User, identifier))
    observer.cookies.set(planning["auth"].policy.cookie_name, secret)
    path = f"/api/v1/activities/{item['id']}/documents/"
    assert observer.get(path).status_code == 404
    options = observer.get(
        "/api/v1/audit-events/filter-options/",
        params={"kind": "activity", "selected": item["id"]},
    )
    assert options.status_code == 200, options.text
    assert options.json()["count"] == 0
    assert options.json()["data"] == []
    created_pta = post(
        planning["validator"],
        f"/api/v1/projects/{item['project_id']}/ptas/",
        {"year": 2028, "name": "PTA 2028"},
    )
    assert created_pta.status_code == 201, created_pta.text
    submitted = post(
        planning["agent"],
        f"/api/v1/activities/{item['id']}/submissions/",
        {"expected_version": item["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    visible = observer.get(path)
    assert visible.status_code == 200, visible.text
    assert [row["id"] for row in visible.json()["data"]] == [document["id"]]
    assert observer.get(path + document["id"] + "/download/").status_code == 200
    assert observer.get(path + legacy["id"] + "/download/").status_code == 404
    assert upload(observer, item["id"]).status_code == 403
    assert withdraw(planning["agent"], item["id"], document["id"]).status_code == 201
    assert observer.get(path).json()["count"] == 0
    assert observer.get(path + document["id"] + "/").status_code == 404
    assert observer.get(path + document["id"] + "/download/").status_code == 404


def test_retained_document_is_published_after_return_and_resubmission(planning):
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.planning.core.models import ActivityDocument
    from app.planning.operations.document_visibility import published_document_condition
    from tests.planning.test_planning import post

    item = activity(planning)
    document = upload(planning["agent"], item["id"]).json()
    post(
        planning["validator"],
        f"/api/v1/projects/{item['project_id']}/ptas/",
        {"year": 2028, "name": "PTA 2028"},
    )
    base = f"/api/v1/activities/{item['id']}"
    first = post(
        planning["agent"], base + "/submissions/", {"expected_version": item["version"]}
    ).json()
    returned = post(
        planning["supervisor"],
        base + f"/revisions/{first['id']}/decisions/",
        {
            "expected_version": first["activity_version"],
            "decision": "return",
            "reason": "À revoir",
        },
    )
    assert returned.status_code == 201, returned.text
    second = post(
        planning["agent"],
        base + "/submissions/",
        {"expected_version": returned.json()["activity_version"]},
    )
    assert second.status_code == 201, second.text
    revision = second.json()
    with Session(planning["auth"].engine) as db:
        assert (
            db.scalar(
                select(ActivityDocument.id).where(
                    ActivityDocument.id == document["id"],
                    published_document_condition(approved=True),
                )
            )
            is None
        )
    prevalidated = post(
        planning["supervisor"],
        base + f"/revisions/{revision['id']}/decisions/",
        {
            "expected_version": revision["activity_version"],
            "decision": "prevalidate",
        },
    )
    assert prevalidated.status_code == 201, prevalidated.text
    approved = post(
        planning["validator"],
        base + f"/revisions/{revision['id']}/decisions/",
        {
            "expected_version": prevalidated.json()["activity_version"],
            "decision": "approve",
        },
    )
    assert approved.status_code == 201, approved.text
    with Session(planning["auth"].engine) as db:
        assert (
            db.scalar(
                select(ActivityDocument.id).where(
                    ActivityDocument.id == document["id"],
                    published_document_condition(approved=True),
                )
            )
            == document["id"]
        )


def test_provenance_migration_preserves_legacy_bytes_and_blocks_destructive_downgrade(
    planning, monkeypatch
):
    import pytest
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text

    from tests.execution.test_documents import png

    item = activity(planning)
    with monkeypatch.context() as patcher:
        patcher.setattr("app.controllers.activity_documents.origin_key", lambda _: None)
        legacy = upload(planning["agent"], item["id"]).json()
    config = Config("alembic.ini")
    command.downgrade(config, "0064_financial_permissions")
    command.upgrade(config, "head")
    with planning["auth"].engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT origin_key FROM pta_activity_document WHERE id=:id"),
                {"id": legacy["id"]},
            )
            is None
        )
        assert db.scalar(text("SELECT count(*) FROM pta_document_publication")) == 0
    response = planning["agent"].get(
        f"/api/v1/activities/{item['id']}/documents/{legacy['id']}/download/"
    )
    assert response.status_code == 200
    assert response.content == png()
    current = upload(planning["agent"], item["id"])
    assert current.status_code == 201, current.text
    with pytest.raises(
        RuntimeError, match="Refusing to discard protected-reader provenance"
    ):
        command.downgrade(config, "0064_financial_permissions")


def test_cancelled_amendment_file_does_not_publish_through_a_later_amendment(planning):
    from tests.planning.test_amendments import (
        approved_activity,
        cancel_amendment,
        edit_amendment,
        open_amendment,
    )
    from tests.planning.test_planning import assign_agents, post
    from tests.webapi.test_reader_permissions import reader

    item, category = approved_activity(planning)
    draft = open_amendment(planning, item)
    draft = assign_agents(planning, draft, planning["agent"], planning["agent2"])
    hidden = upload(planning["agent"], item["id"], name="cancelled.png").json()
    cancelled = cancel_amendment(planning, draft)
    next_draft = open_amendment(planning, cancelled)
    next_draft = edit_amendment(planning, next_draft, category, "Correction soumise")
    visible = upload(planning["agent"], item["id"], name="submitted.png").json()
    response = post(
        planning["agent"],
        f"/api/v1/activities/{item['id']}/submissions/",
        {"expected_version": next_draft["version"]},
    )
    assert response.status_code == 201, response.text
    client = reader(planning)
    path = f"/api/v1/activities/{item['id']}/documents/"
    listing = client.get(path)
    assert listing.status_code == 200, listing.text
    assert [row["id"] for row in listing.json()["data"]] == [visible["id"]]
    assert client.get(path + hidden["id"] + "/download/").status_code == 404
