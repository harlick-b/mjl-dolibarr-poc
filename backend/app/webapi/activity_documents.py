import re
from typing import Annotated, Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, Header, Request
from fastapi.security import APIKeyCookie
from starlette.concurrency import run_in_threadpool
from starlette.responses import Response

from app.controllers.activity_documents import (
    ActivityDocumentContent,
    authorize_activity_document_upload,
    read_activity_document_content,
    share_activity_document,
    store_activity_document,
    withdraw_activity_document,
)
from app.core.api_contracts import MUTATION_HEADERS, created
from app.core.pagination import list_args
from app.planning.operations import documents as document_service
from app.planning.operations.document_storage import PostgresActivityDocumentStore
from app.query.activity_documents import (
    get_activity_document,
    list_activity_documents,
)
from app.serializers.activity_documents import (
    ActivityDocumentList,
    ActivityDocumentRead,
    ActivityDocumentSharing,
    ActivityDocumentSharingRead,
    ActivityDocumentWithdrawal,
)
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

# Shared by internal and Partner delivery; no runtime backend selector yet.
DocumentStore = Annotated[
    PostgresActivityDocumentStore, Depends(PostgresActivityDocumentStore)
]

router = APIRouter(
    prefix="/api/v1/activities/{activity_id}/documents",
    tags=["PTA documents"],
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
                "description": "Canonical Activity document URL",
                "schema": {"type": "string"},
            }
        }
    }
}


@router.get("/", response_model=ActivityDocumentList)
def listing(
    activity_id: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    return list_activity_documents(auth, evidence(request, auth)[0], activity_id, *args)


@router.get("/{document_id}/", response_model=ActivityDocumentRead)
def detail(
    activity_id: str, document_id: str, request: Request, auth: Auth
) -> dict[str, Any]:
    return get_activity_document(
        auth, evidence(request, auth)[0], activity_id, document_id
    )


@router.post(
    "/",
    response_model=ActivityDocumentRead,
    status_code=201,
    responses=CREATED_RESPONSE,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                media_type: {"schema": {"type": "string", "format": "binary"}}
                for media_type in ("application/pdf", "image/jpeg", "image/png")
            },
        }
    },
)
async def upload(
    activity_id: str,
    request: Request,
    auth: Auth,
    storage: DocumentStore,
    x_file_name: Annotated[str, Header(alias="X-File-Name")],
    x_document_purpose: Annotated[
        str | None, Header(alias="X-Document-Purpose")
    ] = None,
) -> Response:
    media_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
    credentials = evidence(request, auth)
    await run_in_threadpool(
        authorize_activity_document_upload,
        auth,
        credentials,
        activity_id,
        x_document_purpose,
    )
    name = document_service.filename(x_file_name)
    body = await document_service.bounded_content(request)
    await run_in_threadpool(document_service.validate, body, name, media_type)
    result = await run_in_threadpool(
        store_activity_document,
        auth,
        credentials,
        activity_id,
        name,
        media_type,
        body,
        x_document_purpose,
        storage=storage,
    )
    payload = ActivityDocumentRead.model_validate(result.payload).model_dump()
    return created(
        request,
        f"/api/v1/activities/{activity_id}/documents/{result.document_id}/",
        payload,
    )


@router.post(
    "/{document_id}/withdrawal/",
    response_model=ActivityDocumentRead,
    status_code=201,
    responses=CREATED_RESPONSE,
    openapi_extra=MUTATION_HEADERS,
)
def withdraw(
    activity_id: str,
    document_id: str,
    body: ActivityDocumentWithdrawal,
    request: Request,
    auth: Auth,
) -> Response:
    payload = withdraw_activity_document(
        auth, evidence(request, auth), activity_id, document_id, body
    )
    response_payload = ActivityDocumentRead.model_validate(payload).model_dump()
    return created(
        request,
        f"/api/v1/activities/{activity_id}/documents/{document_id}/",
        response_payload,
    )


def _file_response(item: ActivityDocumentContent, *, preview: bool) -> Response:
    fallback = re.sub(r"[^A-Za-z0-9._-]", "_", item.name) or (
        "image" if preview else "document"
    )
    disposition = "inline" if preview else "attachment"
    headers = {
        "Content-Disposition": (
            f'{disposition}; filename="{fallback}"; '
            f"filename*=UTF-8''{quote(item.name)}"
        ),
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
    }
    if preview:
        headers.update(
            {
                "Content-Security-Policy": "default-src 'none'; sandbox",
                "Cross-Origin-Resource-Policy": "same-origin",
            }
        )
    return Response(content=item.content, media_type=item.media_type, headers=headers)


@router.get(
    "/{document_id}/download/",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
)
def download(
    activity_id: str,
    document_id: str,
    request: Request,
    auth: Auth,
    storage: DocumentStore,
) -> Response:
    return _file_response(
        read_activity_document_content(
            auth,
            evidence(request, auth)[0],
            activity_id,
            document_id,
            preview=False,
            storage=storage,
        ),
        preview=False,
    )


@router.get(
    "/{document_id}/preview/",
    response_class=Response,
    responses={200: {"content": {"image/jpeg": {}, "image/png": {}}}},
)
def preview(
    activity_id: str,
    document_id: str,
    request: Request,
    auth: Auth,
    storage: DocumentStore,
) -> Response:
    return _file_response(
        read_activity_document_content(
            auth,
            evidence(request, auth)[0],
            activity_id,
            document_id,
            preview=True,
            storage=storage,
        ),
        preview=True,
    )


@router.patch(
    "/{document_id}/sharing/",
    response_model=ActivityDocumentSharingRead,
    openapi_extra=MUTATION_HEADERS,
)
def sharing(
    activity_id: str,
    document_id: str,
    body: ActivityDocumentSharing,
    request: Request,
    auth: Auth,
) -> dict[str, Any]:
    return share_activity_document(
        auth, evidence(request, auth), activity_id, document_id, body
    )
