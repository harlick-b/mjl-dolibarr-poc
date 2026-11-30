from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie

from app.auth.dto import ErrorResponse
from app.auth.routes import Auth, evidence
from app.controllers.activity_execution import (
    record_subtask_execution,
    record_task_execution,
)
from app.core.api_contracts import MUTATION_HEADERS
from app.query.activity_execution import retrieve_activity_execution
from app.serializers.activity_execution import ExecutionDetailOutput, ExecutionMutation

router = APIRouter(
    prefix="/api/v1/activities/{identifier}",
    tags=["PTA execution"],
    dependencies=[
        Depends(
            APIKeyCookie(name="mjl_local", scheme_name="LocalSession", auto_error=False)
        ),
        Depends(
            APIKeyCookie(
                name="__Host-mjl", scheme_name="SecureSession", auto_error=False
            )
        ),
    ],
    responses={
        status: {"model": ErrorResponse}
        for status in (401, 403, 404, 409, 422, 429, 503)
    },
)


@router.get("/execution/", response_model=ExecutionDetailOutput)
def retrieve(identifier: str, request: Request, auth: Auth) -> dict[str, Any]:
    return retrieve_activity_execution(auth, evidence(request, auth)[0], identifier)


@router.patch(
    "/tasks/{task_id}/execution/",
    response_model=ExecutionDetailOutput,
    openapi_extra=MUTATION_HEADERS,
)
def record_task(
    identifier: str,
    task_id: str,
    body: ExecutionMutation,
    request: Request,
    auth: Auth,
) -> dict[str, Any]:
    return record_task_execution(
        auth, evidence(request, auth), identifier, task_id, body
    )


@router.patch(
    "/tasks/{task_id}/subtasks/{subtask_id}/execution/",
    response_model=ExecutionDetailOutput,
    openapi_extra=MUTATION_HEADERS,
)
def record_subtask(
    identifier: str,
    task_id: str,
    subtask_id: str,
    body: ExecutionMutation,
    request: Request,
    auth: Auth,
) -> dict[str, Any]:
    return record_subtask_execution(
        auth, evidence(request, auth), identifier, task_id, subtask_id, body
    )
