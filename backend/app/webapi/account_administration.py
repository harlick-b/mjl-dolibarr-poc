from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.auth.models import User
from app.controllers.account_administration import (
    change_application_access,
    change_invitation,
    change_lifecycle,
    create_invitation,
    link_partner,
)
from app.controllers.authentication import AuthError
from app.controllers.user_permissions import change_permissions, permission_view
from app.core.pagination import list_args
from app.planning.core.models import Partner
from app.planning.core.service import CONTEXT, list_rows, principal
from app.query import account_administration as account_query
from app.serializers.account_administration import (
    ApplicationAccess,
    Deactivation,
    InvitationFilters,
    InvitationItem,
    Invitations,
    Invite,
    PartnerLink,
    PartnerOptions,
    RoleChange,
    UserFilters,
    UserItem,
    Users,
    Version,
)
from app.serializers.authentication import ErrorResponse
from app.serializers.user_permissions import PermissionChanges, UserPermissions
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/access",
    tags=["account administration"],
    dependencies=[
        Depends(
            APIKeyCookie(
                name="mjl_local",
                scheme_name="LocalSession",
                auto_error=False,
                description="OTP-verified Admin; loopback HTTP is local-only.",
            )
        ),
        Depends(
            APIKeyCookie(
                name="__Host-mjl",
                scheme_name="SecureSession",
                auto_error=False,
                description="Active OTP-verified Admin session over HTTPS.",
            )
        ),
    ],
    responses={
        status: {"model": ErrorResponse}
        for status in (401, 403, 404, 409, 422, 429, 503)
    },
)

MUTATION_HEADERS = {
    "parameters": [
        {
            "in": "header",
            "name": name,
            "required": True,
            "schema": {"type": "string"},
            "description": description,
        }
        for name, description in (
            ("X-CSRF-Token", "Token bound to the current A1 session."),
            ("Origin", "Must exactly match the configured browser origin."),
        )
    ]
}


@router.get("/users", response_model=Users)
def users(
    request: Request, auth: Auth, filters: Annotated[UserFilters, Query()]
) -> Users:
    secret, csrf = evidence(request, auth)
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, secret, permission="accounts.read")
        result = account_query.users(db, filters)
        if actor.role != "ADMIN_PLATEFORME":
            for item in result.items:
                item.allowed_actions = ["permissions"]
                if item.invitation:
                    item.invitation.allowed_actions = []
        return result


@router.get("/invitations", response_model=Invitations)
def invitations(
    request: Request, auth: Auth, filters: Annotated[InvitationFilters, Query()]
) -> Invitations:
    secret, csrf = evidence(request, auth)
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, secret, permission="accounts.read")
        result = account_query.invitations(db, filters)
        if actor.role != "ADMIN_PLATEFORME":
            for item in result.items:
                item.allowed_actions = []
        return result


@router.post(
    "/invitations",
    status_code=201,
    response_model=InvitationItem,
    openapi_extra=MUTATION_HEADERS,
)
def invite(body: Invite, request: Request, auth: Auth) -> InvitationItem:
    return create_invitation(body, auth, *evidence(request, auth))


@router.post(
    "/invitations/{identifier}/resend",
    response_model=InvitationItem,
    openapi_extra=MUTATION_HEADERS,
)
def resend(
    identifier: str, body: Version, request: Request, auth: Auth
) -> InvitationItem:
    return change_invitation(
        identifier, body, auth, *evidence(request, auth), revoke=False
    )


@router.post(
    "/invitations/{identifier}/revoke",
    response_model=InvitationItem,
    openapi_extra=MUTATION_HEADERS,
)
def revoke(
    identifier: str, body: Version, request: Request, auth: Auth
) -> InvitationItem:
    return change_invitation(
        identifier, body, auth, *evidence(request, auth), revoke=True
    )


@router.patch(
    "/users/{identifier}",
    response_model=UserItem,
    openapi_extra=MUTATION_HEADERS,
    description=(
        "Restricted active standard accounts only. Business-role assignment or "
        "deactivation. 409 for stale/ineligible state or "
        "eligibility_unverified. "
        "Requires the exact operator-verified PTA schema and rejects current "
        "assignments."
    ),
)
def lifecycle(
    identifier: str,
    body: RoleChange | Deactivation,
    request: Request,
    auth: Auth,
) -> UserItem:
    return change_lifecycle(identifier, body, auth, *evidence(request, auth))


@router.patch(
    "/users/{identifier}/application-access",
    response_model=UserItem,
    openapi_extra=MUTATION_HEADERS,
)
def application_access(
    identifier: str, body: ApplicationAccess, request: Request, auth: Auth
) -> UserItem:
    return change_application_access(identifier, body, auth, *evidence(request, auth))


@router.get("/users/{identifier}/permissions", response_model=UserPermissions)
def permission_details(identifier: str, request: Request, auth: Auth) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(
            db, auth, evidence(request, auth)[0], permission="accounts.read"
        )
        user = db.get(User, identifier)
        if not user:
            raise AuthError(404, "account_not_found")
        return permission_view(db, user, editable=actor.role == "ADMIN_PLATEFORME")


@router.patch(
    "/users/{identifier}/permissions",
    response_model=UserPermissions,
    openapi_extra=MUTATION_HEADERS,
)
def permissions_update(
    identifier: str, body: PermissionChanges, request: Request, auth: Auth
) -> dict[str, Any]:
    return change_permissions(identifier, body, auth, *evidence(request, auth))


@router.post(
    "/users/{identifier}/permissions/preview",
    response_model=UserPermissions,
    openapi_extra=MUTATION_HEADERS,
)
def permissions_preview(
    identifier: str, body: PermissionChanges, request: Request, auth: Auth
) -> dict[str, Any]:
    return change_permissions(
        identifier, body, auth, *evidence(request, auth), preview=True
    )


@router.post(
    "/users/{identifier}/partner", status_code=204, openapi_extra=MUTATION_HEADERS
)
def partner_link(
    identifier: str, body: PartnerLink, request: Request, auth: Auth
) -> None:
    link_partner(
        identifier,
        body.partner_id,
        body.expected_version,
        auth,
        *evidence(request, auth),
    )


@router.get("/partner-options/", response_model=PartnerOptions)
def partner_options(
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
    q: Annotated[str, Query(max_length=200)] = "",
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(
            db, auth, evidence(request, auth)[0], permission="accounts.link_partner"
        )
        return list_rows(
            db,
            auth,
            Partner,
            "access/partner-options/",
            q,
            actor.role,
            *args,
            serializer=lambda row, role: {"id": row.id, "name": row.name},
            where=(
                Partner.context_id == CONTEXT,
                Partner.active.is_(True),
                Partner.name.ilike(
                    "%"
                    + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                    + "%"
                ),
            ),
        )
