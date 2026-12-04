from app.serializers.activity_execution import (
    ExecutionDetailOutput,
    ExecutionSubtaskOutput,
    ExecutionTaskOutput,
)
from AppMain.asgi import create_app


def test_activity_execution_openapi_uses_the_canonical_resources() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    resource = "/api/v1/activities/{identifier}/execution/"

    assert set(paths[resource]) == {"get"}
    operation = paths[resource]["get"]
    assert operation.get("security")
    assert {"401", "403", "404", "409", "422", "429", "503"} <= set(
        operation["responses"]
    )
    assert resource.removesuffix("/") not in paths

    history = "/api/v1/activities/{identifier}/execution/history/"
    assert set(paths[history]) == {"get"}
    operation = paths[history]["get"]
    assert operation.get("security")
    assert {"401", "403", "404", "409", "422", "429", "503"} <= set(
        operation["responses"]
    )
    assert {item["name"] for item in operation["parameters"]} >= {
        "cursor",
        "limit",
    }
    assert history.removesuffix("/") not in paths

    task = "/api/v1/activities/{identifier}/tasks/{task_id}/execution/"
    subtask = (
        "/api/v1/activities/{identifier}/tasks/{task_id}/subtasks/"
        "{subtask_id}/execution/"
    )
    for mutation in (task, subtask):
        assert set(paths[mutation]) == {"patch"}
        operation = paths[mutation]["patch"]
        assert operation.get("security")
        assert {"401", "403", "404", "409", "422", "429", "503"} <= set(
            operation["responses"]
        )
        assert {
            parameter["name"]
            for parameter in operation["parameters"]
            if parameter["in"] == "header"
        } == {"Origin", "X-CSRF-Token"}
        assert mutation.removesuffix("/") not in paths

    closure = "/api/v1/activities/{identifier}/closure/"
    assert set(paths[closure]) == {"post"}
    operation = paths[closure]["post"]
    assert operation.get("security")
    assert {"401", "403", "404", "409", "422", "429", "503"} <= set(
        operation["responses"]
    )
    assert {
        parameter["name"]
        for parameter in operation["parameters"]
        if parameter["in"] == "header"
    } == {"Origin", "X-CSRF-Token"}
    assert closure.removesuffix("/") not in paths

    detail = ExecutionDetailOutput.model_construct(
        description="Description",
        planned_start="2028-01-01",
    )
    assert all(
        field not in detail.model_dump()
        for field in (
            "project_name",
            "partner_name",
            "pta_name",
            "agents",
            "description",
            "planned_start",
        )
    )

    task = ExecutionTaskOutput.model_construct(
        description="Internal task note", position=2, variance="-100"
    )
    subtask = ExecutionSubtaskOutput.model_construct(description="Internal note")
    assert "description" not in task.model_dump()
    assert "description" not in subtask.model_dump()
    assert "position" not in task.model_dump()
    assert "variance" not in task.model_dump()
