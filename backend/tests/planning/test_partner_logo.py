# ruff: noqa: F401, F811

from contextlib import ExitStack
from io import BytesIO

import pytest
from PIL import Image

from app.planning.operations.document_storage import (
    MinioPartnerLogoStore,
    ObjectReference,
    PostgresPartnerLogoStore,
)
from tests.partner_portal.test_partner_portal import invite_partner
from tests.planning.test_planning import (
    admin,
    headers,
    planning,
    post,
)  # noqa: F401


def _png() -> bytes:
    output = BytesIO()
    Image.new("RGB", (2, 2), "white").save(output, "PNG")
    return output.getvalue()


def test_partner_logo_is_validator_only_and_supports_stale_safe_replace(planning):
    validator = planning["validator"]
    agent = planning["agent"]
    partner = post(validator, "/api/v1/partners/", {"name": "Logo partner"}).json()
    path = f"/api/v1/partners/{partner['id']}/logo/"
    files = {"file": ("logo.png", _png(), "image/png")}

    denied = agent.put(
        f"{path}?expected_version=1", headers=headers(agent), files=files
    )
    assert denied.status_code == 403
    saved = validator.put(
        f"{path}?expected_version=1", headers=headers(validator), files=files
    )
    assert saved.status_code == 200, saved.text
    assert saved.json()["version"] == 2
    assert validator.get(path, headers=headers(validator)).status_code == 200
    stale = validator.delete(f"{path}?expected_version=1", headers=headers(validator))
    assert stale.status_code == 409

    invalid = validator.put(
        f"{path}?expected_version=2",
        headers=headers(validator),
        files={"file": ("logo.png", b"not an image", "image/png")},
    )
    assert invalid.status_code == 422
    jpeg = BytesIO()
    Image.new("RGB", (100, 100), "white").save(jpeg, "JPEG")
    truncated = validator.put(
        f"{path}?expected_version=2",
        headers=headers(validator),
        files={"file": ("logo.jpg", jpeg.getvalue()[:-10], "image/jpeg")},
    )
    assert truncated.status_code == 422
    oversized = validator.put(
        f"{path}?expected_version=2",
        headers=headers(validator),
        files={"file": ("logo.png", b"x" * (5 * 1024 * 1024 + 65537), "image/png")},
    )
    assert oversized.status_code == 422
    assert validator.get(path, headers=headers(validator)).content == _png()
    removed = validator.delete(f"{path}?expected_version=2", headers=headers(validator))
    assert removed.status_code == 204
    assert validator.get(path, headers=headers(validator)).status_code == 404


@pytest.mark.parametrize("reader", ["internal", "partner"])
def test_minio_logo_delivery_and_replacement_during_read(
    planning, auth_env, monkeypatch, reader
):
    validator = planning["validator"]
    partner = post(validator, "/api/v1/partners/", {"name": "Private logo"}).json()
    path = f"/api/v1/partners/{partner['id']}/logo/"

    class Objects:
        def __init__(self):
            self.content = {}
            self.during_read = None

        def write(self, key, content, media_type):
            version = str(len(self.content) + 1)
            self.content[key, version] = content
            return ObjectReference(key, version)

        def read(self, key, version, size, digest):
            if self.during_read:
                self.during_read()
            return self.content[key, version]

    objects = Objects()
    with ExitStack() as stack:
        client = validator
        read_path = path
        if reader == "partner":
            client, _, _ = invite_partner(
                planning, auth_env, stack, partner["id"], "logo@example.com"
            )
            read_path = "/api/v1/partner-portal/profile/logo/"
        monkeypatch.setitem(
            validator.app.dependency_overrides,
            PostgresPartnerLogoStore,
            lambda: MinioPartnerLogoStore(objects),
        )
        saved = validator.put(
            f"{path}?expected_version=1",
            headers=headers(validator),
            files={"file": ("logo.png", _png(), "image/png")},
        )
        assert saved.status_code == 200, saved.text
        delivered = client.get(read_path)
        assert delivered.status_code == 200, delivered.text
        assert delivered.content == _png()
        assert delivered.headers["content-type"] == "image/png"
        assert delivered.headers["cache-control"] == "no-store"

        def remove_during_read():
            response = validator.delete(
                f"{path}?expected_version=2", headers=headers(validator)
            )
            assert response.status_code == 204, response.text

        objects.during_read = remove_during_read
        stale = client.get(read_path)
        assert stale.status_code == 409, stale.text
        assert _png() not in stale.content
