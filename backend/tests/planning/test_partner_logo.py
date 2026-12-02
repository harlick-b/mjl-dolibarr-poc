# ruff: noqa: F401, F811

from io import BytesIO

from PIL import Image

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
