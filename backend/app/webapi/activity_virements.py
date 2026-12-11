from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Request
from fastapi.security import APIKeyCookie
from starlette.concurrency import run_in_threadpool
from starlette.responses import Response

from app.controllers.activity_virements import (
    ActivityVirementResult,
    cancel_activity_virement,
    decide_activity_virement,
    submit_activity_virement,
)
from app.core.api_contracts import MUTATION_HEADERS, created
from app.core.pagination import list_args
from app.planning.finance.attachment_storage import PostgresRequestAttachmentStore
from app.planning.finance.request_attachments import (
    REQUEST_ATTACHMENT_OPENAPI,
    attachment_response,
    read_request_attachment,
)
from app.planning.notifications.financial_notifications import (
    deliver_financial_notification,
)
from app.query.activity_virements import (
    list_activity_virements,
    retrieve_activity_virement,
    retrieve_activity_virement_attachment,
)
from app.serializers.activity_virements import (
    VirementCancellation,
    VirementDecision,
    VirementList,
    VirementMutationRead,
    VirementSubmit,
)
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/activities/{identifier}/virement-requests",
    tags=["PTA virement request authorization"],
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
                "description": "Canonical virement request detail URL",
                "schema": {"type": "string"},
            }
        }
    }
}


def mutation_response(
    request: Request,
    auth: Auth,
    background_tasks: BackgroundTasks,
    result: ActivityVirementResult,
) -> Response:
    for notification_id in result.notification_ids:
        background_tasks.add_task(deliver_financial_notification, auth, notification_id)
    payload = VirementMutationRead.model_validate(result.payload).model_dump()
    return created(
        request,
        f"/api/v1/activities/{payload['activity_id']}/virement-requests/{payload['id']}/",
        payload,
    )


@router.get("/", response_model=VirementList)
def listing(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    return list_activity_virements(auth, evidence(request, auth)[0], identifier, *args)


@router.post(
    "/",
    status_code=201,
    response_model=VirementMutationRead,
    openapi_extra=MUTATION_HEADERS,
    responses=CREATED_RESPONSE,
)
def submit(
    identifier: str,
    body: VirementSubmit,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = submit_activity_virement(auth, evidence(request, auth), identifier, body)
    return mutation_response(request, auth, background_tasks, result)


@router.post(
    "/with-attachment/",
    status_code=201,
    response_model=VirementMutationRead,
    openapi_extra={**MUTATION_HEADERS, **REQUEST_ATTACHMENT_OPENAPI},
    responses=CREATED_RESPONSE,
)
async def submit_with_attachment(
    identifier: str,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
    storage: Annotated[
        PostgresRequestAttachmentStore, Depends(PostgresRequestAttachmentStore)
    ],
    x_request_metadata_length: Annotated[
        int, Header(alias="X-Request-Metadata-Length", ge=2, le=20000)
    ],
    x_expected_version: Annotated[int, Header(alias="X-Expected-Version", gt=0)],
    x_expected_disbursement_request_id: Annotated[
        str, Header(alias="X-Expected-Disbursement-Request-Id")
    ],
    x_request_amount: Annotated[
        str, Header(alias="X-Request-Amount", pattern=r"^[1-9][0-9]*$")
    ],
) -> Response:
    upload = await read_request_attachment(request, x_request_metadata_length)
    body = VirementSubmit(
        expected_version=x_expected_version,
        expected_disbursement_request_id=x_expected_disbursement_request_id,
        amount=x_request_amount,
        observation=upload.observation,
    )
    result = await run_in_threadpool(
        submit_activity_virement,
        auth,
        evidence(request, auth),
        identifier,
        body,
        upload.attachment,
        storage,
    )
    return mutation_response(request, auth, background_tasks, result)


@router.get("/{request_id}/", response_model=VirementMutationRead)
def detail(
    identifier: str, request_id: str, request: Request, auth: Auth
) -> dict[str, Any]:
    return retrieve_activity_virement(
        auth, evidence(request, auth)[0], identifier, request_id
    )


@router.get("/{request_id}/attachment/")
def download_attachment(
    identifier: str,
    request_id: str,
    request: Request,
    auth: Auth,
    storage: Annotated[
        PostgresRequestAttachmentStore, Depends(PostgresRequestAttachmentStore)
    ],
) -> Response:
    return attachment_response(
        retrieve_activity_virement_attachment(
            auth, evidence(request, auth)[0], identifier, request_id, storage
        )
    )


@router.post(
    "/{request_id}/decisions/",
    status_code=201,
    response_model=VirementMutationRead,
    openapi_extra=MUTATION_HEADERS,
    responses=CREATED_RESPONSE,
)
def decide(
    identifier: str,
    request_id: str,
    body: VirementDecision,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = decide_activity_virement(
        auth, evidence(request, auth), identifier, request_id, body
    )
    return mutation_response(request, auth, background_tasks, result)


@router.post(
    "/{request_id}/cancellation/",
    status_code=201,
    response_model=VirementMutationRead,
    openapi_extra=MUTATION_HEADERS,
    responses=CREATED_RESPONSE,
)
def cancel(
    identifier: str,
    request_id: str,
    body: VirementCancellation,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = cancel_activity_virement(
        auth, evidence(request, auth), identifier, request_id, body
    )
    return mutation_response(request, auth, background_tasks, result)
