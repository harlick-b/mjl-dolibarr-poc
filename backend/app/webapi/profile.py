from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie

from app.controllers.profile import profile
from app.serializers.authentication import ErrorResponse
from app.serializers.profile import ProfileRead, ProfileUpdate
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1/auth/profile",
    tags=["Profile"],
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
        status: {"model": ErrorResponse} for status in (401, 403, 409, 422, 429, 503)
    },
)


@router.get("/", response_model=ProfileRead)
def retrieve(request: Request, auth: Auth) -> ProfileRead:
    return profile(auth, evidence(request, auth)[0])


@router.patch("/", response_model=ProfileRead, openapi_extra=MUTATION_HEADERS)
def update(body: ProfileUpdate, request: Request, auth: Auth) -> ProfileRead:
    return profile(auth, *evidence(request, auth), update=body)
