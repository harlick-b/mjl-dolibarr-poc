from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Request
from fastapi.security import APIKeyCookie
from starlette.concurrency import run_in_threadpool
from starlette.responses import Response

from app.controllers.activity_reversement import Result, cancel, decide, submit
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
from app.query.activity_reversement import listing, retrieve, retrieve_attachment
from app.serializers.activity_reversement import (
    Cancellation,
    Decision,
    List,
    MutationRead,
    Submit,
)
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/activities/{identifier}/reversement-requests",
    tags=["PTA reversement authorization"],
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
    request: Request, auth: Auth, background_tasks: BackgroundTasks, result: Result
) -> Response:
    for notification_id in result.notification_ids:
        background_tasks.add_task(deliver_financial_notification, auth, notification_id)
    activity_id = result.payload["activity_id"]
    payload = MutationRead.model_validate(result.payload).model_dump()
    return created(
        request,
        f"/api/v1/activities/{activity_id}/reversement-requests/{payload['id']}/",
        payload,
    )


@router.get("/", response_model=List)
def index(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, object]:
    return listing(auth, evidence(request, auth)[0], identifier, *args)


@router.post(
    "/", status_code=201, response_model=MutationRead, openapi_extra=MUTATION_HEADERS
)
def create(
    identifier: str,
    body: Submit,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    return mutation_response(
        request,
        auth,
        background_tasks,
        submit(auth, evidence(request, auth), identifier, body),
    )


@router.post(
    "/with-attachment/",
    status_code=201,
    response_model=MutationRead,
    openapi_extra={**MUTATION_HEADERS, **REQUEST_ATTACHMENT_OPENAPI},
)
async def create_with_attachment(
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
) -> Response:
    upload = await read_request_attachment(request, x_request_metadata_length)
    body = Submit(
        expected_version=x_expected_version,
        expected_approved_revision_id=x_expected_approved_revision_id,
        observation=upload.observation,
    )
    result = await run_in_threadpool(
        submit,
        auth,
        evidence(request, auth),
        identifier,
        body,
        upload.attachment,
        storage,
    )
    return mutation_response(request, auth, background_tasks, result)


@router.get("/{request_id}/", response_model=MutationRead)
def detail(
    identifier: str, request_id: str, request: Request, auth: Auth
) -> dict[str, object]:
    return retrieve(auth, evidence(request, auth)[0], identifier, request_id)


@router.get("/{request_id}/attachment/")
def attachment(
    identifier: str,
    request_id: str,
    request: Request,
    auth: Auth,
    storage: Annotated[
        PostgresRequestAttachmentStore, Depends(PostgresRequestAttachmentStore)
    ],
) -> Response:
    return attachment_response(
        retrieve_attachment(
            auth, evidence(request, auth)[0], identifier, request_id, storage
        )
    )


@router.post(
    "/{request_id}/decisions/",
    status_code=201,
    response_model=MutationRead,
    openapi_extra=MUTATION_HEADERS,
)
def decision(
    identifier: str,
    request_id: str,
    body: Decision,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    return mutation_response(
        request,
        auth,
        background_tasks,
        decide(auth, evidence(request, auth), identifier, request_id, body),
    )


@router.post(
    "/{request_id}/cancellation/",
    status_code=201,
    response_model=MutationRead,
    openapi_extra=MUTATION_HEADERS,
)
def cancellation(
    identifier: str,
    request_id: str,
    body: Cancellation,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> Response:
    return mutation_response(
        request,
        auth,
        background_tasks,
        cancel(auth, evidence(request, auth), identifier, request_id, body),
    )
