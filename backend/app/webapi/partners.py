from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse, Response
from fastapi.security import APIKeyCookie
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.controllers.authentication import AuthError
from app.controllers.partner_logo import (
    MAX_LOGO_BYTES,
    authorize_partner_logo_upload,
    delete_partner_logo,
    read_partner_logo,
    save_partner_logo,
)
from app.controllers.partners import create_partner, update_partner
from app.core.pagination import list_args
from app.planning.operations.document_storage import PostgresPartnerLogoStore
from app.query.partners import list_partners
from app.serializers.authentication import ErrorResponse
from app.serializers.partners import (
    PartnerList,
    PartnerRead,
    PartnerUpdate,
    PartnerWrite,
)
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

LogoStore = Annotated[PostgresPartnerLogoStore, Depends(PostgresPartnerLogoStore)]

router = APIRouter(
    prefix="/api/v1/partners",
    tags=["Partners"],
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


@router.get("/", response_model=PartnerList)
def listing(
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, object]:
    return list_partners(auth, evidence(request, auth)[0], *args)


@router.post(
    "/", status_code=201, response_model=PartnerRead, openapi_extra=MUTATION_HEADERS
)
def create(body: PartnerWrite, request: Request, auth: Auth) -> JSONResponse:
    payload = create_partner(auth, evidence(request, auth), body)
    response = JSONResponse(payload, status_code=201)
    response.headers["Location"] = (
        f"{auth.policy.origin}/api/v1/partners/{payload['id']}/"
    )
    return response


@router.put(
    "/{identifier}/", response_model=PartnerRead, openapi_extra=MUTATION_HEADERS
)
def update(
    identifier: str, body: PartnerUpdate, request: Request, auth: Auth
) -> dict[str, object]:
    return update_partner(auth, evidence(request, auth), identifier, body)


@router.put(
    "/{identifier}/logo/",
    openapi_extra={
        **MUTATION_HEADERS,
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["file"],
                        "properties": {
                            "file": {"type": "string", "format": "binary"},
                        },
                    },
                }
            },
        },
    },
)
async def upload_logo(
    identifier: str,
    request: Request,
    auth: Auth,
    storage: LogoStore,
    expected_version: int = Query(..., ge=1),
) -> dict[str, object]:
    credentials = evidence(request, auth)
    await run_in_threadpool(
        authorize_partner_logo_upload, auth, credentials, identifier
    )
    # Bound the entire multipart envelope before the parser can spool a file.
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > MAX_LOGO_BYTES + 64 * 1024:
            raise AuthError(422, "partner_logo_size_invalid")
        chunks.extend(chunk)

    async def content() -> AsyncGenerator[bytes, None]:
        yield bytes(chunks)

    try:
        form = await MultiPartParser(
            request.headers, content(), max_files=1, max_fields=0
        ).parse()
    except MultiPartException:
        raise AuthError(422, "partner_logo_content_invalid") from None
    try:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise AuthError(422, "partner_logo_content_invalid")
        body = await file.read(MAX_LOGO_BYTES + 1)
        media_type = file.content_type or ""
    finally:
        await form.close()
    return await run_in_threadpool(
        save_partner_logo,
        auth,
        credentials,
        identifier,
        media_type,
        body,
        expected_version,
        storage=storage,
    )


@router.delete("/{identifier}/logo/", status_code=204, openapi_extra=MUTATION_HEADERS)
def remove_logo(
    identifier: str,
    request: Request,
    auth: Auth,
    expected_version: int = Query(..., ge=1),
) -> None:
    delete_partner_logo(auth, evidence(request, auth), identifier, expected_version)


@router.get("/{identifier}/logo/", response_class=Response)
def logo(identifier: str, request: Request, auth: Auth, storage: LogoStore) -> Response:
    body, media_type = read_partner_logo(
        auth, evidence(request, auth)[0], identifier, storage=storage
    )
    return Response(
        body,
        media_type=media_type,
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
