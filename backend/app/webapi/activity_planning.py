from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response
from fastapi.security import APIKeyCookie

from app.controllers import activity_planning
from app.core.api_contracts import created
from app.core.pagination import list_args
from app.planning.notifications.assignment_notifications import (
    deliver_assignment_notification,
)
from app.planning.notifications.workflow_notifications import (
    deliver_workflow_notification,
)
from app.query import activity_planning as activity_planning_query
from app.serializers.activity_detail import ActivityOutput
from app.serializers.activity_planning import (
    AmendmentInput,
    AssignmentReplace,
    ListOutput,
    TransferCancellationInput,
    TransferInput,
    WithdrawalCancellationInput,
    WithdrawalInput,
)
from app.serializers.activity_revision import (
    AmendmentDetailOutput,
    HistoryOutput,
    RevisionOutput,
)
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1/activities/{identifier}",
    tags=["Activities"],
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


def _response(
    result: activity_planning.ActivityPlanningResult,
    auth: Auth,
    background_tasks: BackgroundTasks,
) -> dict[str, Any]:
    for notification_id in result.workflow_notification_ids:
        background_tasks.add_task(deliver_workflow_notification, auth, notification_id)
    for notification_id in result.assignment_notification_ids:
        background_tasks.add_task(
            deliver_assignment_notification, auth, notification_id
        )
    return result.payload


def _created_response(
    request: Request,
    result: activity_planning.ActivityPlanningResult,
    auth: Auth,
    background_tasks: BackgroundTasks,
) -> Response:
    payload = _response(result, auth, background_tasks)
    assert result.location is not None
    return created(request, result.location, payload)


@router.get("/revisions/", response_model=ListOutput[HistoryOutput])
def revisions(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    return activity_planning_query.activity_revisions(
        auth, evidence(request, auth)[0], identifier, args
    )


@router.get(
    "/revisions/{revision_id}/",
    response_model=RevisionOutput,
    response_model_exclude_unset=True,
)
def revision_detail(
    identifier: str, revision_id: str, request: Request, auth: Auth
) -> dict[str, Any]:
    return activity_planning_query.activity_revision_detail(
        auth, evidence(request, auth)[0], identifier, revision_id
    )


@router.put(
    "/assignments/", response_model=ActivityOutput, openapi_extra=MUTATION_HEADERS
)
def replace_assignments(
    identifier: str,
    body: AssignmentReplace,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> dict[str, Any]:
    result = activity_planning.replace_assignments(
        auth, *evidence(request, auth), identifier, body
    )
    return _response(result, auth, background_tasks)


@router.post(
    "/amendments/",
    status_code=201,
    response_model=ActivityOutput,
    openapi_extra=MUTATION_HEADERS,
)
def open_amendment(
    identifier: str,
    body: AmendmentInput,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = activity_planning.open_amendment(
        auth, *evidence(request, auth), identifier, body
    )
    return _created_response(request, result, auth, background_tasks)


@router.get("/amendments/{amendment_id}/", response_model=AmendmentDetailOutput)
def amendment_detail(
    identifier: str, amendment_id: str, request: Request, auth: Auth
) -> dict[str, Any]:
    return activity_planning_query.amendment_detail(
        auth, evidence(request, auth)[0], identifier, amendment_id
    )


@router.post(
    "/amendments/{amendment_id}/cancellation/",
    response_model=ActivityOutput,
    openapi_extra=MUTATION_HEADERS,
)
def cancel_amendment(
    identifier: str,
    amendment_id: str,
    body: AmendmentInput,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> dict[str, Any]:
    result = activity_planning.cancel_amendment(
        auth, *evidence(request, auth), identifier, amendment_id, body
    )
    return _response(result, auth, background_tasks)


@router.post(
    "/withdrawals/",
    status_code=201,
    response_model=RevisionOutput,
    openapi_extra=MUTATION_HEADERS,
)
def request_withdrawal(
    identifier: str,
    body: WithdrawalInput,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = activity_planning.request_withdrawal(
        auth, *evidence(request, auth), identifier, body
    )
    return _created_response(request, result, auth, background_tasks)


@router.post(
    "/withdrawals/{withdrawal_id}/cancellation/",
    response_model=ActivityOutput,
    openapi_extra=MUTATION_HEADERS,
)
def cancel_withdrawal(
    identifier: str,
    withdrawal_id: str,
    body: WithdrawalCancellationInput,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> dict[str, Any]:
    result = activity_planning.cancel_withdrawal(
        auth, *evidence(request, auth), identifier, withdrawal_id, body
    )
    return _response(result, auth, background_tasks)


@router.post(
    "/transfers/",
    status_code=201,
    response_model=RevisionOutput,
    openapi_extra=MUTATION_HEADERS,
)
def request_transfer(
    identifier: str,
    body: TransferInput,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = activity_planning.request_transfer(
        auth, *evidence(request, auth), identifier, body
    )
    return _created_response(request, result, auth, background_tasks)


@router.post(
    "/transfers/{transfer_id}/cancellation/",
    response_model=ActivityOutput,
    openapi_extra=MUTATION_HEADERS,
)
def cancel_transfer(
    identifier: str,
    transfer_id: str,
    body: TransferCancellationInput,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> dict[str, Any]:
    result = activity_planning.cancel_transfer(
        auth, *evidence(request, auth), identifier, transfer_id, body
    )
    return _response(result, auth, background_tasks)
