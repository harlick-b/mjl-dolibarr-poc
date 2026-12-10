from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie

from app.controllers.activity_edit import edit_activity
from app.serializers.activity_detail import ActivityOutput
from app.serializers.activity_edit import ActivityEdit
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


@router.patch(
    "/",
    response_model=ActivityOutput,
    openapi_extra=MUTATION_HEADERS,
)
def edit(
    identifier: str,
    body: ActivityEdit,
    request: Request,
    auth: Auth,
) -> dict[str, Any]:
    return edit_activity(auth, evidence(request, auth), identifier, body)
