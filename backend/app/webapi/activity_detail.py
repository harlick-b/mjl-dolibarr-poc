from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie

from app.query.activity_detail import retrieve_activity
from app.serializers.activity_detail import ActivityDetailOutput
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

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


@router.get("/", response_model=ActivityDetailOutput)
def retrieve(identifier: str, request: Request, auth: Auth) -> dict[str, Any]:
    return retrieve_activity(auth, evidence(request, auth)[0], identifier)
