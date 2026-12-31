import re
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import APIKeyCookie

from app.controllers.partner_activity_documents import read_partner_activity_document
from app.core.pagination import list_args
from app.query.partner_activity_documents import list_partner_activity_documents
from app.serializers.authentication import ErrorResponse
from app.serializers.partner_activity_documents import PartnerActivityDocumentList
from app.webapi.activity_documents import DocumentStore
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/partner-portal/activities/{activity_id}/documents",
    tags=["Partner portal"],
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


@router.get("/", response_model=PartnerActivityDocumentList)
def listing(
    activity_id: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, object]:
    return list_partner_activity_documents(
        auth, evidence(request, auth)[0], activity_id, *args
    )


def document_response(
    activity_id: str,
    document_id: str,
    request: Request,
    auth: Auth,
    *,
    inline: bool,
    storage: DocumentStore,
) -> Response:
    artifact = read_partner_activity_document(
        auth,
        evidence(request, auth)[0],
        activity_id,
        document_id,
        inline=inline,
        storage=storage,
    )
    fallback = re.sub(r"[^A-Za-z0-9._-]", "_", artifact.name) or "document"
    disposition = "inline" if inline else "attachment"
    return Response(
        content=artifact.content,
        media_type=artifact.media_type,
        headers={
            "Content-Disposition": (
                f'{disposition}; filename="{fallback}"; '
                f"filename*=UTF-8''{quote(artifact.name)}"
            ),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "Cross-Origin-Resource-Policy": "same-origin",
        },
    )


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
    return document_response(
        activity_id, document_id, request, auth, inline=False, storage=storage
    )


@router.get(
    "/{document_id}/preview/",
    response_class=Response,
    responses={200: {"content": {"image/png": {}, "image/jpeg": {}}}},
)
def preview(
    activity_id: str,
    document_id: str,
    request: Request,
    auth: Auth,
    storage: DocumentStore,
) -> Response:
    return document_response(
        activity_id, document_id, request, auth, inline=True, storage=storage
    )
