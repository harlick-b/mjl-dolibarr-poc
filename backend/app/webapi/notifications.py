from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.security import APIKeyCookie

from app.controllers.notifications import mark_notification_read
from app.query.notifications import list_notifications
from app.serializers.authentication import ErrorResponse
from app.serializers.notifications import (
    NotificationList,
    NotificationRead,
    NotificationReadInput,
)
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1",
    tags=["Notifications"],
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


def notification_list_args(
    limit: Annotated[int, Query(ge=1, le=100)] = 60,
    cursor: str | None = None,
    state: Literal["all", "unread"] = "all",
) -> tuple[int, str | None, Literal["all", "unread"]]:
    return limit, cursor, state


@router.get("/notifications/", response_model=NotificationList)
def listing(
    request: Request,
    auth: Auth,
    args: Annotated[
        tuple[int, str | None, Literal["all", "unread"]],
        Depends(notification_list_args),
    ],
) -> dict[str, object]:
    return list_notifications(auth, evidence(request, auth)[0], *args)


@router.patch(
    "/notifications/{identifier}/",
    response_model=NotificationRead,
    openapi_extra=MUTATION_HEADERS,
)
def mark_read(
    identifier: str,
    body: NotificationReadInput,
    request: Request,
    auth: Auth,
) -> dict[str, object]:
    return mark_notification_read(auth, evidence(request, auth), identifier, body)
