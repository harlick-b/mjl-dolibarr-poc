from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.security import APIKeyCookie

from app.core.pagination import list_args
from app.query.assignment_agents import list_assignment_agents
from app.serializers.assignment_agents import AssignmentAgentList
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/assignment-agents",
    tags=["Assignment agents"],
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


@router.get("/", response_model=AssignmentAgentList)
def listing(
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
    q: Annotated[str, Query(max_length=200)] = "",
    role: Annotated[
        Literal["AGENT_SAISIE", "AGENT_VERIFICATEUR"], Query()
    ] = "AGENT_SAISIE",
) -> dict[str, object]:
    return list_assignment_agents(auth, evidence(request, auth)[0], *args, q, role)
