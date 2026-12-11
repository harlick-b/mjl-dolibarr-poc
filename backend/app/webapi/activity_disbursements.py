from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Request
from fastapi.security import APIKeyCookie
from starlette.concurrency import run_in_threadpool
from starlette.responses import Response

from app.controllers.activity_disbursements import (
    ActivityDisbursementResult,
    cancel_activity_disbursement,
    decide_activity_disbursement,
    submit_activity_disbursement,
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
from app.query.activity_disbursements import (
    list_activity_disbursements,
    retrieve_activity_disbursement,
    retrieve_activity_disbursement_attachment,
)
from app.serializers.activity_disbursements import (
    DisbursementCancellation,
    DisbursementDecision,
    DisbursementList,
    DisbursementMutationRead,
    DisbursementSubmit,
)
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/activities/{identifier}/disbursement-requests",
    tags=["PTA disbursement authorization"],
    dependencies=[
        Depends(APIKeyCookie(name="mjl_local", auto_error=False)),
        Depends(APIKeyCookie(name="__Host-mjl", auto_error=False)),
    ],
    responses={
        status: {"model": ErrorResponse}
        for status in (401, 403, 404, 409, 422, 429, 503)
    },
)


def mutation_response(
    request: Request,
    auth: Auth,
    background_tasks: BackgroundTasks,
    result: ActivityDisbursementResult,
) -> Response:
    for notification_id in result.notification_ids:
        background_tasks.add_task(deliver_financial_notification, auth, notification_id)
    activity_id = result.payload["activity_id"]
    payload = DisbursementMutationRead.model_validate(result.payload).model_dump()
    return created(
        request,
        f"/api/v1/activities/{activity_id}/disbursement-requests/{payload['id']}/",
        payload,
    )


@router.get("/", response_model=DisbursementList)
def listing(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    return list_activity_disbursements(
        auth, evidence(request, auth)[0], identifier, *args
    )


@router.post(
    "/",
    status_code=201,
    response_model=DisbursementMutationRead,
    openapi_extra=MUTATION_HEADERS,
)
def submit(
    identifier: str,
    body: DisbursementSubmit,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = submit_activity_disbursement(
        auth, evidence(request, auth), identifier, body
    )
    return mutation_response(request, auth, background_tasks, result)


@router.post(
    "/with-attachment/",
    status_code=201,
    response_model=DisbursementMutationRead,
    openapi_extra={**MUTATION_HEADERS, **REQUEST_ATTACHMENT_OPENAPI},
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
    x_expected_approved_revision_id: Annotated[
        str, Header(alias="X-Expected-Approved-Revision-Id")
    ],
    x_request_amount: Annotated[
        str, Header(alias="X-Request-Amount", pattern=r"^[1-9][0-9]*$")
    ],
) -> Response:
    upload = await read_request_attachment(request, x_request_metadata_length)
    body = DisbursementSubmit(
        expected_version=x_expected_version,
        expected_approved_revision_id=x_expected_approved_revision_id,
        amount=x_request_amount,
        observation=upload.observation,
    )
    result = await run_in_threadpool(
        submit_activity_disbursement,
        auth,
        evidence(request, auth),
        identifier,
        body,
        upload.attachment,
        storage,
    )
    return mutation_response(request, auth, background_tasks, result)


@router.get("/{request_id}/", response_model=DisbursementMutationRead)
def detail(
    identifier: str, request_id: str, request: Request, auth: Auth
) -> dict[str, Any]:
    return retrieve_activity_disbursement(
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
        retrieve_activity_disbursement_attachment(
            auth, evidence(request, auth)[0], identifier, request_id, storage
        )
    )


@router.post(
    "/{request_id}/decisions/",
    status_code=201,
    response_model=DisbursementMutationRead,
    openapi_extra=MUTATION_HEADERS,
)
def decide(
    identifier: str,
    request_id: str,
    body: DisbursementDecision,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = decide_activity_disbursement(
        auth,
        evidence(request, auth),
        identifier,
        request_id,
        body,
    )
    return mutation_response(request, auth, background_tasks, result)


@router.post(
    "/{request_id}/cancellation/",
    status_code=201,
    response_model=DisbursementMutationRead,
    openapi_extra=MUTATION_HEADERS,
)
def cancel(
    identifier: str,
    request_id: str,
    body: DisbursementCancellation,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    result = cancel_activity_disbursement(
        auth, evidence(request, auth), identifier, request_id, body
    )
    return mutation_response(request, auth, background_tasks, result)
