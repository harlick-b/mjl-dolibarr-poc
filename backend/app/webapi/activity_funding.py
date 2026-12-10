from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.security import APIKeyCookie
from starlette.responses import Response

from app.controllers.activity_funding import (
    ActivityFundingResult,
    cancel_activity_funding,
    decide_activity_funding,
    submit_activity_funding,
)
from app.core.api_contracts import MUTATION_HEADERS, created
from app.core.pagination import list_args
from app.planning.notifications.financial_notifications import (
    deliver_financial_notification,
)
from app.query.activity_funding import list_activity_funding, retrieve_activity_funding
from app.serializers.activity_funding import (
    FundingCancellation,
    FundingDecisionInput,
    FundingList,
    FundingMutationRead,
    FundingSubmit,
)
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/activities/{identifier}/funding-requests",
    tags=["PTA funding authorization"],
    dependencies=[
        Depends(APIKeyCookie(name="mjl_local", auto_error=False)),
        Depends(APIKeyCookie(name="__Host-mjl", auto_error=False)),
    ],
    responses={
        status: {"model": ErrorResponse}
        for status in (401, 403, 404, 409, 422, 429, 503)
    },
)

CREATED_RESPONSE: dict[int | str, dict[str, Any]] = {
    201: {
        "headers": {
            "Location": {
                "description": "Canonical funding request detail URL",
                "schema": {"type": "string"},
            }
        }
    }
}


def mutation_response(
    request: Request,
    auth: Auth,
    background_tasks: BackgroundTasks,
    result: ActivityFundingResult,
) -> Response:
    for notification_id in result.notification_ids:
        background_tasks.add_task(deliver_financial_notification, auth, notification_id)
    activity_id = result.payload["activity_id"]
    payload = FundingMutationRead.model_validate(result.payload).model_dump()
    return created(
        request,
        f"/api/v1/activities/{activity_id}/funding-requests/{payload['id']}/",
        payload,
    )


@router.get("/", response_model=FundingList)
def listing(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    return list_activity_funding(auth, evidence(request, auth)[0], identifier, *args)


@router.post(
    "/",
    status_code=201,
    response_model=FundingMutationRead,
    openapi_extra=MUTATION_HEADERS,
    responses=CREATED_RESPONSE,
)
def submit(
    identifier: str,
    body: FundingSubmit,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = submit_activity_funding(auth, evidence(request, auth), identifier, body)
    return mutation_response(request, auth, background_tasks, result)


@router.get("/{request_id}/", response_model=FundingMutationRead)
def detail(
    identifier: str, request_id: str, request: Request, auth: Auth
) -> dict[str, Any]:
    return retrieve_activity_funding(
        auth, evidence(request, auth)[0], identifier, request_id
    )


@router.post(
    "/{request_id}/decisions/",
    status_code=201,
    response_model=FundingMutationRead,
    openapi_extra=MUTATION_HEADERS,
    responses=CREATED_RESPONSE,
)
def decide(
    identifier: str,
    request_id: str,
    body: FundingDecisionInput,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = decide_activity_funding(
        auth, evidence(request, auth), identifier, request_id, body
    )
    return mutation_response(request, auth, background_tasks, result)


@router.post(
    "/{request_id}/cancellation/",
    status_code=201,
    response_model=FundingMutationRead,
    openapi_extra=MUTATION_HEADERS,
    responses=CREATED_RESPONSE,
)
def cancel(
    identifier: str,
    request_id: str,
    body: FundingCancellation,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = cancel_activity_funding(
        auth, evidence(request, auth), identifier, request_id, body
    )
    return mutation_response(request, auth, background_tasks, result)
