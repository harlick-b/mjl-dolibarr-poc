from typing import Any

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.auth.permissions import CATALOGUE
from app.controllers.roles import (
    change_role,
    check_version,
    create_role,
    validate_grants,
)
from app.core.pagination import list_args
from app.planning.core.service import principal
from app.query.roles import get_role, role_counts, role_grants, role_item, roles_page
from app.serializers.authentication import ErrorResponse
from app.serializers.roles import (
    PermissionCatalogue,
    RoleCreate,
    RoleImpact,
    RoleList,
    RoleRead,
    RoleStatus,
    RoleUpdate,
    RoleVersion,
)
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1/access",
    tags=["Roles"],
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


@router.get("/permissions/", response_model=PermissionCatalogue)
def catalogue(request: Request, auth: Auth) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        principal(db, auth, evidence(request, auth)[0], permission="accounts.read")
        return {
            "permissions": [
                dict(
                    key=item.key,
                    label=item.label,
                    group=item.group,
                    defaults=sorted(item.defaults),
                    profiles=sorted(item.profiles),
                    dependencies=list(item.dependencies),
                )
                for item in CATALOGUE.values()
            ]
        }


@router.get("/roles/", response_model=RoleList)
def list_roles(
    request: Request,
    auth: Auth,
    pagination: tuple[int, str | None] = Depends(list_args),
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(
            db, auth, evidence(request, auth)[0], permission="accounts.read"
        )
        return roles_page(db, auth, actor, *pagination)


@router.get("/roles/{identifier}/", response_model=RoleRead)
def retrieve(identifier: str, request: Request, auth: Auth) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(
            db, auth, evidence(request, auth)[0], permission="accounts.read"
        )
        return role_item(
            db, get_role(db, identifier), editable=actor.role == "ADMIN_PLATEFORME"
        )


@router.post(
    "/roles/", response_model=RoleRead, status_code=201, openapi_extra=MUTATION_HEADERS
)
def create(
    body: RoleCreate, request: Request, response: Response, auth: Auth
) -> dict[str, Any]:
    result = create_role(body, auth, *evidence(request, auth))
    response.headers["Location"] = (
        f"{auth.policy.origin}/api/v1/access/roles/{result['id']}/"
    )
    return result


@router.post(
    "/roles/{identifier}/impact/",
    response_model=RoleImpact,
    openapi_extra=MUTATION_HEADERS,
)
def impact(
    identifier: str, body: RoleUpdate, request: Request, auth: Auth
) -> dict[str, Any]:
    from app.controllers.account_administration import require_admin
    from app.controllers.authentication import AuthError

    with Session(auth.engine) as db, db.begin():
        require_admin(db, auth, *evidence(request, auth), mutation=True)
        role = get_role(db, identifier)
        if role.profile == "ADMIN_PLATEFORME":
            raise AuthError(403, "role_protected")
        check_version(role, body.expected_version)
        grants = validate_grants(role.profile, body.permissions)
        before = role_grants(db, identifier)
        users, _, exceptions = role_counts(db, identifier)
        return dict(
            version=role.version,
            user_count=users,
            exception_user_count=exceptions,
            added=sorted(grants - before),
            removed=sorted(before - grants),
        )


@router.patch(
    "/roles/{identifier}/", response_model=RoleRead, openapi_extra=MUTATION_HEADERS
)
def update(
    identifier: str, body: RoleUpdate, request: Request, auth: Auth
) -> dict[str, Any]:
    return change_role(
        identifier, body, auth, *evidence(request, auth), action="configure"
    )


@router.post(
    "/roles/{identifier}/restore/",
    response_model=RoleRead,
    openapi_extra=MUTATION_HEADERS,
)
def restore(
    identifier: str, body: RoleVersion, request: Request, auth: Auth
) -> dict[str, Any]:
    return change_role(
        identifier, body, auth, *evidence(request, auth), action="restore"
    )


@router.patch(
    "/roles/{identifier}/status/",
    response_model=RoleRead,
    openapi_extra=MUTATION_HEADERS,
)
def status(
    identifier: str, body: RoleStatus, request: Request, auth: Auth
) -> dict[str, Any]:
    return change_role(
        identifier, body, auth, *evidence(request, auth), action="status"
    )
