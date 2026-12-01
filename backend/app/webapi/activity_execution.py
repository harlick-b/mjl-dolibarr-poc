from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie

from app.controllers.activity_execution import (
    close_activity_execution,
    record_subtask_execution,
    record_task_execution,
)
from app.core.api_contracts import MUTATION_HEADERS
from app.core.pagination import list_args
from app.query.activity_execution import (
    list_activity_execution_history,
    retrieve_activity_execution,
)
from app.serializers.activity_execution import (
    ClosureInput,
    ExecutionDetailOutput,
    ExecutionHistoryList,
    ExecutionMutation,
)
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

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


@router.get("/execution/history/", response_model=ExecutionHistoryList)
def history(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, object]:
    return list_activity_execution_history(
        auth, evidence(request, auth)[0], identifier, *args
    )


@router.post(
    "/closure/",
    response_model=ExecutionDetailOutput,
    openapi_extra=MUTATION_HEADERS,
)
def close(
    identifier: str,
    body: ClosureInput,
    request: Request,
    auth: Auth,
) -> dict[str, Any]:
    return close_activity_execution(auth, evidence(request, auth), identifier, body)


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
