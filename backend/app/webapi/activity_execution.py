from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie

from app.auth.dto import ErrorResponse
from app.auth.routes import Auth, evidence
from app.query.activity_execution import retrieve_activity_execution
from app.serializers.activity_execution import ExecutionDetailOutput

router = APIRouter(
    prefix="/api/v1/activities/{identifier}/execution",
    tags=["PTA execution"],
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


@router.get("/", response_model=ExecutionDetailOutput)
def retrieve(identifier: str, request: Request, auth: Auth) -> dict[str, Any]:
    return retrieve_activity_execution(auth, evidence(request, auth)[0], identifier)
