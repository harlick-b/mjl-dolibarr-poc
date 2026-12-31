"""Self-service display names; credential and role changes are excluded."""

from sqlalchemy.orm import Session

from app.auth.policy import normalize_full_name
from app.controllers.authentication import AuthError, AuthService
from app.serializers.profile import Names, ProfileRead, ProfileUpdate


def profile(
    auth: AuthService,
    secret: str | None,
    csrf: str | None = None,
    update: ProfileUpdate | None = None,
) -> ProfileRead:
    with Session(auth.engine) as db, db.begin():
        user = auth.principal(
            db, secret, read_only=update is None, mutation=update is not None, csrf=csrf
        )
        if update is not None and user.identity_source != "standard":
            raise AuthError(403, "business_forbidden")
        if update is not None:
            before = Names(
                full_name=user.full_name,
                first_name=user.first_name,
                last_name=user.last_name,
            )
            if before != update.expected:
                raise AuthError(409, "profile_changed")
            if (
                before.first_name == update.first_name
                and before.last_name == update.last_name
            ):
                return ProfileRead(
                    **before.model_dump(), email=user.email, role=user.role
                )
            user.full_name = normalize_full_name(
                f"{update.first_name} {update.last_name}"
            )
            user.first_name, user.last_name = update.first_name, update.last_name
            facts: dict[str, str | int]
            if before.first_name is None or before.last_name is None:
                facts = {
                    "before_full_name": before.full_name or "",
                    "full_name": user.full_name,
                }
            else:
                facts = {}
                for field in ("first_name", "last_name"):
                    old, new = getattr(before, field), getattr(user, field)
                    if old != new:
                        facts[f"before_{field}"] = old
                        facts[field] = new
            auth.audit(db, "profile_update", user.id, user.id, details=facts)

        return ProfileRead(
            full_name=user.full_name,
            first_name=user.first_name,
            last_name=user.last_name,
            email=user.email,
            role=user.role,
        )
