from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyCookie

from app.auth.dto import ErrorResponse
from app.auth.routes import Auth, evidence
from app.controllers.partners import create_partner, update_partner
from app.core.pagination import list_args
from app.query.partners import list_partners
from app.serializers.partners import (
    PartnerList,
    PartnerRead,
    PartnerUpdate,
    PartnerWrite,
)

MUTATION_HEADERS = {
    "parameters": [
        {"in": "header", "name": name, "required": True, "schema": {"type": "string"}}
        for name in ("X-CSRF-Token", "Origin")
    ]
}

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
