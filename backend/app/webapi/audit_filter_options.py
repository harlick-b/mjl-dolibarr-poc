from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.audit.vocabulary import ACTION_LABELS
from app.controllers.authentication import AuthError
from app.core.pagination import list_args
from app.planning.core.service import principal
from app.query.audit_filter_options import (
    FilterKind,
    authorized_history_actions,
    filter_options_page,
)
from app.serializers.audit_filter_options import FilterOptions
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/audit-events/filter-options",
    tags=["Audit history"],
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
        status: {"model": ErrorResponse} for status in (401, 403, 422, 429, 503)
    },
)


@router.get("/", response_model=FilterOptions)
def listing(
    request: Request,
    auth: Auth,
    pagination: Annotated[tuple[int, str | None], Depends(list_args)],
    kind: FilterKind,
    q: Annotated[str, Query(max_length=200)] = "",
    selected: Annotated[str, Query(max_length=80)] = "",
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(
            db,
            auth,
            evidence(request, auth)[0],
            roles={
                "ADMIN_PLATEFORME",
                "GARDE_DES_SCEAUX",
                "OBSERVATEUR",
                "AGENT_SAISIE",
                "AGENT_VERIFICATEUR",
                "VALIDATEUR_DEFINITIF",
            },
            read_only=True,
        )
        actions = authorized_history_actions(db, actor)
        if not actions:
            raise AuthError(403, "business_forbidden")
        return filter_options_page(
            db,
            auth,
            actor,
            kind,
            pagination,
            actions,
            ACTION_LABELS,
            q=q,
            selected=selected,
        )
