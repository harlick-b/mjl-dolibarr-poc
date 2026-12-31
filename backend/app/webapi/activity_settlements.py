from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie
from pydantic import BaseModel
from starlette.responses import Response

from app.controllers.activity_settlements import (
    record_reversement,
    record_virement_confirmation,
)
from app.core.api_contracts import MUTATION_HEADERS, created
from app.core.pagination import list_args
from app.query.activity_settlements import (
    list_reversement_history,
    list_virement_confirmation_history,
)
from app.serializers.activity_settlements import (
    ReversementCorrection,
    ReversementDeclaration,
    ReversementList,
    ReversementMutationRead,
    VirementConfirmationCorrection,
    VirementConfirmationDeclaration,
    VirementConfirmationList,
    VirementConfirmationMutationRead,
)
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/activities/{identifier}/virement-requests/{request_id}",
    tags=["PTA external settlement"],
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
                "description": "Canonical settlement resource URL",
                "schema": {"type": "string"},
            }
        }
    }
}


def settlement_response(
    request: Request,
    result: dict[str, Any],
    resource: str,
    serializer: type[BaseModel],
) -> Response:
    activity_id = result["activity_id"]
    request_id = result["request_id"]
    payload = serializer.model_validate(result).model_dump()
    return created(
        request,
        f"/api/v1/activities/{activity_id}/virement-requests/{request_id}/{resource}/",
        payload,
    )


@router.post(
    "/confirmation/",
    status_code=201,
    response_model=VirementConfirmationMutationRead,
    openapi_extra=MUTATION_HEADERS,
    responses=CREATED_RESPONSE,
)
def declare_confirmation(
    identifier: str,
    request_id: str,
    body: VirementConfirmationDeclaration,
    request: Request,
    auth: Auth,
) -> Response:
    result = record_virement_confirmation(
        auth,
        evidence(request, auth),
        identifier,
        request_id,
        body,
        correction=False,
    )
    return settlement_response(
        request, result, "confirmation", VirementConfirmationMutationRead
    )


@router.post(
    "/confirmation/corrections/",
    status_code=201,
    response_model=VirementConfirmationMutationRead,
    openapi_extra=MUTATION_HEADERS,
    responses=CREATED_RESPONSE,
)
def correct_confirmation(
    identifier: str,
    request_id: str,
    body: VirementConfirmationCorrection,
    request: Request,
    auth: Auth,
) -> Response:
    result = record_virement_confirmation(
        auth,
        evidence(request, auth),
        identifier,
        request_id,
        body,
        correction=True,
    )
    return settlement_response(
        request, result, "confirmation", VirementConfirmationMutationRead
    )


@router.get(
    "/confirmation/history/",
    response_model=VirementConfirmationList,
)
def confirmation_history(
    identifier: str,
    request_id: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    return list_virement_confirmation_history(
        auth, evidence(request, auth)[0], identifier, request_id, *args
    )


@router.post(
    "/reversement/",
    status_code=201,
    response_model=ReversementMutationRead,
    openapi_extra=MUTATION_HEADERS,
    responses=CREATED_RESPONSE,
)
def declare_reversement(
    identifier: str,
    request_id: str,
    body: ReversementDeclaration,
    request: Request,
    auth: Auth,
) -> Response:
    result = record_reversement(
        auth,
        evidence(request, auth),
        identifier,
        request_id,
        body,
        correction=False,
    )
    return settlement_response(request, result, "reversement", ReversementMutationRead)


@router.post(
    "/reversement/corrections/",
    status_code=201,
    response_model=ReversementMutationRead,
    openapi_extra=MUTATION_HEADERS,
    responses=CREATED_RESPONSE,
)
def correct_reversement(
    identifier: str,
    request_id: str,
    body: ReversementCorrection,
    request: Request,
    auth: Auth,
) -> Response:
    result = record_reversement(
        auth,
        evidence(request, auth),
        identifier,
        request_id,
        body,
        correction=True,
    )
    return settlement_response(request, result, "reversement", ReversementMutationRead)


@router.get("/reversement/history/", response_model=ReversementList)
def reversement_history(
    identifier: str,
    request_id: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    return list_reversement_history(
        auth, evidence(request, auth)[0], identifier, request_id, *args
    )
