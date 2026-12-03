# ruff: noqa: F401, F811

from tests.planning.test_planning import admin as admin
from tests.planning.test_planning import planning as planning_fixture
from tests.planning.test_planning import post, put


def test_validator_can_assign_reviewers_and_other_roles_cannot(planning_fixture):
    validator = planning_fixture["validator"]
    partner = post(validator, "/api/v1/partners/", {"name": "Review Partner"}).json()
    project = post(
        validator,
        "/api/v1/projects/",
        {"partner_id": partner["id"], "name": "Review Project"},
    ).json()

    options = validator.get("/api/v1/projects/reviewer-options/")
    assert options.status_code == 200, options.text
    supervisor_id = options.json()["supervisors"][0]["id"]
    validator_id = options.json()["validators"][0]["id"]
    body = {
        "supervisor_id": supervisor_id,
        "validator_recipient_id": validator_id,
        "expected_project_version": project["version"],
        "expected_reviewer_version": options.json()["reviewer_version"],
    }
    denied = put(
        planning_fixture["agent"],
        f"/api/v1/projects/{project['id']}/reviewer-settings/",
        body,
    )
    assert denied.status_code == 403
    saved = put(validator, f"/api/v1/projects/{project['id']}/reviewer-settings/", body)
    assert saved.status_code == 200, saved.text
    assert saved.json()["supervisor_id"] == supervisor_id
    assert (
        validator.get(f"/api/v1/projects/{project['id']}/").json()["supervisor_id"]
        == supervisor_id
    )


def test_reviewer_settings_reject_ineligible_and_stale_writes(planning_fixture):
    validator = planning_fixture["validator"]
    partner = post(validator, "/api/v1/partners/", {"name": "Stale Partner"}).json()
    project = post(
        validator,
        "/api/v1/projects/",
        {"partner_id": partner["id"], "name": "Stale Project"},
    ).json()
    options = validator.get("/api/v1/projects/reviewer-options/").json()
    body = {
        "supervisor_id": "inactive-or-missing",
        "validator_recipient_id": None,
        "expected_project_version": project["version"],
        "expected_reviewer_version": options["reviewer_version"],
    }
    assert (
        put(
            validator, f"/api/v1/projects/{project['id']}/reviewer-settings/", body
        ).status_code
        == 409
    )
    body["supervisor_id"] = None
    body["expected_project_version"] = project["version"] + 1
    assert (
        put(
            validator, f"/api/v1/projects/{project['id']}/reviewer-settings/", body
        ).status_code
        == 409
    )


def test_project_edit_updates_name_and_reviewers_atomically(planning_fixture):
    validator = planning_fixture["validator"]
    partner = post(validator, "/api/v1/partners/", {"name": "Atomic Partner"}).json()
    project = post(
        validator,
        "/api/v1/projects/",
        {"partner_id": partner["id"], "name": "Atomic Project"},
    ).json()
    options = validator.get("/api/v1/projects/reviewer-options/").json()
    edit = {
        "action": "edit",
        "name": "Renamed Project",
        "expected_version": project["version"],
        "supervisor_id": options["supervisors"][0]["id"],
        "validator_recipient_id": options["validators"][0]["id"],
        "expected_reviewer_version": options["reviewer_version"],
    }
    saved = put(validator, f"/api/v1/projects/{project['id']}/", edit)
    assert saved.status_code == 200, saved.text
    assert saved.json()["name"] == "Renamed Project"
    current = validator.get(f"/api/v1/projects/{project['id']}/").json()
    assert current["supervisor_id"] == edit["supervisor_id"]
    assert (
        validator.get("/api/v1/projects/reviewer-options/").json()[
            "validator_recipient_id"
        ]
        == edit["validator_recipient_id"]
    )

    reviewer_version = validator.get("/api/v1/projects/reviewer-options/").json()[
        "reviewer_version"
    ]
    rename = dict(
        edit,
        name="Renamed Again",
        expected_version=saved.json()["version"],
        expected_reviewer_version=reviewer_version,
    )
    renamed = put(validator, f"/api/v1/projects/{project['id']}/", rename)
    assert renamed.status_code == 200, renamed.text
    assert (
        validator.get("/api/v1/projects/reviewer-options/").json()["reviewer_version"]
        == reviewer_version
    )

    stale = dict(rename, name="Should Not Persist")
    stale["expected_version"] = saved.json()["version"]
    rejected = put(validator, f"/api/v1/projects/{project['id']}/", stale)
    assert rejected.status_code == 409
    assert (
        validator.get(f"/api/v1/projects/{project['id']}/").json()["name"]
        == "Renamed Again"
    )
    stale_shared = dict(
        rename,
        name="Must roll back",
        expected_version=renamed.json()["version"],
        validator_recipient_id=None,
        expected_reviewer_version=options["reviewer_version"],
    )
    rejected_shared = put(validator, f"/api/v1/projects/{project['id']}/", stale_shared)
    assert rejected_shared.status_code == 409, rejected_shared.text
    assert (
        validator.get(f"/api/v1/projects/{project['id']}/").json()["name"]
        == "Renamed Again"
    )


def test_multiple_assignments_survive_recipient_changes_and_other_project_edits(
    planning_fixture, auth_env
):
    from contextlib import ExitStack

    from tests.planning.test_planning import invite

    validator = planning_fixture["validator"]
    with ExitStack() as stack:
        second = invite(
            planning_fixture["admin"],
            auth_env,
            stack,
            "second-supervisor@example.test",
            "AGENT_VERIFICATEUR",
        )
        auth = validator.app.state.auth
        auth.policy = auth.policy.model_copy(
            update={"lifecycle_database": auth.engine.url.database}
        )
        ids = [
            planning_fixture["supervisor"]
            .get("/api/v1/auth/session")
            .json()["user"]["id"],
            second.get("/api/v1/auth/session").json()["user"]["id"],
        ]
        partner = post(validator, "/api/v1/partners/", {"name": "Multi Partner"}).json()
        response = post(
            validator,
            "/api/v1/projects/",
            {
                "partner_id": partner["id"],
                "name": "Multi Project",
                "supervisor_ids": ids,
                "supervisor_recipient_id": ids[0],
            },
        )
        assert response.status_code == 201, response.text
        project = response.json()
        options = validator.get("/api/v1/projects/reviewer-options/").json()
        changed = put(
            validator,
            f"/api/v1/projects/{project['id']}/reviewer-settings/",
            {
                "supervisor_id": ids[1],
                "validator_recipient_id": None,
                "expected_project_version": project["version"],
                "expected_reviewer_version": options["reviewer_version"],
            },
        )
        assert changed.status_code == 200, changed.text
        current = validator.get(f"/api/v1/projects/{project['id']}/").json()
        assert set(current["supervisor_ids"]) == set(ids)
        assert current["supervisor_recipient_id"] == ids[1]
        assert (
            validator.get("/api/v1/projects/reviewer-options/").json()[
                "reviewer_version"
            ]
            == options["reviewer_version"]
        )
        invalid = put(
            validator,
            f"/api/v1/projects/{project['id']}/",
            {
                "action": "edit",
                "name": "Must not change",
                "expected_version": current["version"],
                "supervisor_ids": None,
            },
        )
        assert invalid.status_code == 422, invalid.text
        from sqlalchemy.orm import Session

        from app.auth.models import User

        with Session(auth.engine) as db, db.begin():
            db.get(User, ids[1]).state = "inactive"
        retained = put(
            validator,
            f"/api/v1/projects/{project['id']}/",
            {
                "action": "edit",
                "name": "Retain unavailable recipient",
                "expected_version": current["version"],
                "supervisor_ids": ids,
                "supervisor_recipient_id": ids[1],
            },
        )
        assert retained.status_code == 200, retained.text
        assert retained.json()["supervisor_recipient_id"] == ids[1]
        current = retained.json()
        closed = put(
            validator,
            f"/api/v1/projects/{project['id']}/",
            {"action": "close", "expected_version": current["version"]},
        )
        assert closed.status_code == 200, closed.text
        assert set(closed.json()["supervisor_ids"]) == set(ids)
        assert closed.json()["supervisor_recipient_id"] == ids[1]
        current = closed.json()
        clear = put(
            validator,
            f"/api/v1/projects/{project['id']}/",
            {
                "action": "edit",
                "name": "No assignment required",
                "expected_version": current["version"],
                "supervisor_ids": [],
                "supervisor_recipient_id": None,
            },
        )
        assert clear.status_code == 200, clear.text
        assert clear.json()["supervisor_ids"] == []
