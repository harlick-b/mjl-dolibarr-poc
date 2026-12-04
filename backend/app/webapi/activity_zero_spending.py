from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.security import APIKeyCookie
from starlette.responses import Response

from app.controllers.activity_zero_spending import (
    ActivityZeroSpendingResult,
    cancel_activity_zero_spending,
    decide_activity_zero_spending,
    submit_activity_zero_spending,
)
from app.core.api_contracts import MUTATION_HEADERS, created
from app.core.pagination import list_args
from app.planning.notifications.financial_notifications import (
    deliver_financial_notification,
)
from app.query.activity_zero_spending import (
    get_activity_zero_spending,
    list_activity_zero_spending,
)
from app.serializers.activity_zero_spending import (
    ZeroSpendingCancellation,
    ZeroSpendingDecision,
    ZeroSpendingDeclarationRead,
    ZeroSpendingList,
    ZeroSpendingMutationRead,
    ZeroSpendingSubmit,
)
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/activities/{identifier}/zero-spending-declarations",
    tags=["PTA zero-spending validation"],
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
                "description": "Canonical zero-spending declaration URL",
                "schema": {"type": "string"},
            }
        }
    }
}


def mutation_response(
    request: Request,
    auth: Auth,
    background_tasks: BackgroundTasks,
    result: ActivityZeroSpendingResult,
) -> Response:
    for notification_id in result.notification_ids:
        background_tasks.add_task(deliver_financial_notification, auth, notification_id)
    activity_id = result.payload["activity_id"]
    payload = ZeroSpendingMutationRead.model_validate(result.payload).model_dump()
    return created(
        request,
        f"/api/v1/activities/{activity_id}"
        f"/zero-spending-declarations/{payload['id']}/",
        payload,
    )


@router.get("/", response_model=ZeroSpendingList)
def listing(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    return list_activity_zero_spending(
        auth, evidence(request, auth)[0], identifier, *args
    )


@router.get("/{declaration_id}/", response_model=ZeroSpendingDeclarationRead)
def detail(
    identifier: str,
    declaration_id: str,
    request: Request,
    auth: Auth,
) -> dict[str, Any]:
    return get_activity_zero_spending(
        auth, evidence(request, auth)[0], identifier, declaration_id
    )


@router.post(
    "/",
    status_code=201,
    response_model=ZeroSpendingMutationRead,
    responses=CREATED_RESPONSE,
    openapi_extra=MUTATION_HEADERS,
)
def submit(
    identifier: str,
    body: ZeroSpendingSubmit,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    return mutation_response(
        request,
        auth,
        background_tasks,
        submit_activity_zero_spending(auth, evidence(request, auth), identifier, body),
    )


@router.post(
    "/{declaration_id}/decisions/",
    status_code=201,
    response_model=ZeroSpendingMutationRead,
    responses=CREATED_RESPONSE,
    openapi_extra=MUTATION_HEADERS,
)
def decide(
    identifier: str,
    declaration_id: str,
    body: ZeroSpendingDecision,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    return mutation_response(
        request,
        auth,
        background_tasks,
        decide_activity_zero_spending(
            auth, evidence(request, auth), identifier, declaration_id, body
        ),
    )


@router.post(
    "/{declaration_id}/cancellation/",
    status_code=201,
    response_model=ZeroSpendingMutationRead,
    responses=CREATED_RESPONSE,
    openapi_extra=MUTATION_HEADERS,
)
def cancel(
    identifier: str,
    declaration_id: str,
    body: ZeroSpendingCancellation,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    return mutation_response(
        request,
        auth,
        background_tasks,
        cancel_activity_zero_spending(
            auth, evidence(request, auth), identifier, declaration_id, body
        ),
    )
