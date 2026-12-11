import hashlib
from io import BytesIO

from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.controllers.authentication import AuthError, AuthService
from app.partner_portal.access import partner_principal
from app.planning.core.models import Partner
from app.planning.core.service import CONTEXT, locked_mutation, principal
from app.planning.operations.document_storage import (
    DocumentStorageError,
    MinioPartnerLogoStore,
    PostgresPartnerLogoStore,
    read_partner_logo_bytes,
)

MAX_LOGO_BYTES = 5 * 1024 * 1024
ALLOWED_TYPES = {"image/png", "image/jpeg"}


def _validate(media_type: str, body: bytes) -> None:
    if media_type not in ALLOWED_TYPES:
        raise AuthError(422, "partner_logo_type_invalid")
    if not body or len(body) > MAX_LOGO_BYTES:
        raise AuthError(422, "partner_logo_size_invalid")
    try:
        with Image.open(BytesIO(body)) as image:
            expected = "PNG" if media_type == "image/png" else "JPEG"
            if image.format != expected or image.width * image.height > 40_000_000:
                raise ValueError
            image.verify()
        with Image.open(BytesIO(body)) as image:
            image.load()
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError, ValueError):
        raise AuthError(422, "partner_logo_content_invalid") from None


def authorize_partner_logo_upload(
    auth: AuthService, credentials: tuple[str | None, str | None], identifier: str
) -> None:
    with Session(auth.engine) as db, db.begin():
        principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            roles={"VALIDATEUR_DEFINITIF"},
            mutation=True,
        )
        item = db.get(Partner, identifier)
        if not item or item.context_id != CONTEXT:
            raise AuthError(404, "partner_not_found")


def save_partner_logo(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    media_type: str,
    body: bytes,
    expected_version: int | None = None,
    *,
    storage: PostgresPartnerLogoStore | MinioPartnerLogoStore | None = None,
) -> dict[str, object]:
    _validate(media_type, body)
    if isinstance(storage, MinioPartnerLogoStore):
        with Session(auth.engine) as db, db.begin():
            actor = principal(
                db,
                auth,
                credentials[0],
                credentials[1],
                roles={"VALIDATEUR_DEFINITIF"},
                mutation=True,
            )
            item = db.get(Partner, identifier)
            if not item or item.context_id != CONTEXT:
                raise AuthError(404, "partner_not_found")
            if expected_version is not None and item.logo_version != expected_version:
                raise AuthError(409, "partner_logo_stale")
            digest = hashlib.sha256(body).hexdigest()
            if item.logo_sha256 == digest and item.logo_media_type == media_type:
                return {"has_logo": True, "version": item.logo_version}
            partner_id = item.id
        prepared = storage.prepare(Partner(id=partner_id), body, media_type)
        with Session(auth.engine) as db, db.begin():
            locked_mutation(db)
            actor = principal(
                db,
                auth,
                credentials[0],
                credentials[1],
                roles={"VALIDATEUR_DEFINITIF"},
                mutation=True,
            )
            item = db.get(Partner, identifier, with_for_update=True)
            if not item or item.context_id != CONTEXT:
                raise AuthError(404, "partner_not_found")
            if expected_version is not None and item.logo_version != expected_version:
                raise AuthError(409, "partner_logo_stale")
            storage.attach(item, body, prepared)
            item.logo_media_type = media_type
            item.logo_version = (item.logo_version or 0) + 1
            item.updated_at = auth.now(db)
            auth.business_audit(
                db,
                "partner.logo.update",
                actor.id,
                item.id,
                {
                    "context_id": CONTEXT,
                    "media_type": media_type,
                    "byte_size": len(body),
                    "sha256": item.logo_sha256,
                },
            )
            return {"has_logo": True, "version": item.logo_version}
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            roles={"VALIDATEUR_DEFINITIF"},
            mutation=True,
        )
        item = db.get(Partner, identifier, with_for_update=True)
        if not item or item.context_id != CONTEXT:
            raise AuthError(404, "partner_not_found")
        if expected_version is not None and item.logo_version != expected_version:
            raise AuthError(409, "partner_logo_stale")
        digest = hashlib.sha256(body).hexdigest()
        if item.logo_sha256 == digest and item.logo_media_type == media_type:
            return {"has_logo": True, "version": item.logo_version}
        item.logo_content = body
        item.logo_media_type = media_type
        item.logo_byte_size = len(body)
        item.logo_sha256 = digest
        item.logo_version = (item.logo_version or 0) + 1
        item.updated_at = auth.now(db)
        auth.business_audit(
            db,
            "partner.logo.update",
            actor.id,
            item.id,
            {
                "context_id": CONTEXT,
                "media_type": media_type,
                "byte_size": len(body),
                "sha256": item.logo_sha256,
            },
        )
        return {"has_logo": True, "version": item.logo_version}


def delete_partner_logo(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    expected_version: int | None = None,
) -> None:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            credentials[0],
            credentials[1],
            roles={"VALIDATEUR_DEFINITIF"},
            mutation=True,
        )
        item = db.get(Partner, identifier, with_for_update=True)
        if not item or item.context_id != CONTEXT:
            raise AuthError(404, "partner_not_found")
        if expected_version is not None and item.logo_version != expected_version:
            raise AuthError(409, "partner_logo_stale")
        if item.logo_byte_size is None:
            return
        item.logo_content = None
        item.logo_media_type = None
        item.logo_byte_size = None
        item.logo_sha256 = None
        item.logo_storage_key = None
        item.logo_storage_version = None
        item.logo_storage_backend = "postgres"
        item.logo_version = (item.logo_version or 0) + 1
        item.updated_at = auth.now(db)
        auth.business_audit(
            db, "partner.logo.delete", actor.id, item.id, {"context_id": CONTEXT}
        )


def read_partner_logo(
    auth: AuthService,
    secret: str | None,
    identifier: str,
    *,
    storage: PostgresPartnerLogoStore | MinioPartnerLogoStore | None = None,
) -> tuple[bytes, str | None]:
    if isinstance(storage, MinioPartnerLogoStore):
        with Session(auth.engine) as db, db.begin():
            principal(
                db,
                auth,
                secret,
                roles={
                    "ADMIN_PLATEFORME",
                    "AGENT_SAISIE",
                    "AGENT_VERIFICATEUR",
                    "VALIDATEUR_DEFINITIF",
                },
            )
            item = db.get(Partner, identifier)
            if not item or item.context_id != CONTEXT or item.logo_byte_size is None:
                raise AuthError(404, "partner_logo_not_found")
            if item.logo_storage_backend in {None, "postgres"}:
                return read_partner_logo_bytes(storage, item), item.logo_media_type
            reference = (
                item.id,
                item.logo_storage_key,
                item.logo_storage_version,
                item.logo_byte_size,
                item.logo_sha256,
                item.logo_media_type,
                item.logo_version,
            )
        if reference[1] is None or reference[2] is None or reference[4] is None:
            raise DocumentStorageError
        # Only captured values survive transaction commit and session closure.
        content = storage.objects.read(
            reference[1], reference[2], reference[3], reference[4]
        )
        with Session(auth.engine) as db, db.begin():
            principal(
                db,
                auth,
                secret,
                roles={
                    "ADMIN_PLATEFORME",
                    "AGENT_SAISIE",
                    "AGENT_VERIFICATEUR",
                    "VALIDATEUR_DEFINITIF",
                },
            )
            current = db.get(Partner, identifier)
            if (
                not current
                or current.logo_storage_backend != "minio"
                or current.logo_storage_key != reference[1]
                or current.logo_storage_version != reference[2]
                or current.logo_byte_size != reference[3]
                or current.logo_sha256 != reference[4]
                or current.logo_media_type != reference[5]
                or current.logo_version != reference[6]
            ):
                raise AuthError(409, "partner_logo_changed")
        return content, reference[5]
    with Session(auth.engine) as db, db.begin():
        principal(
            db,
            auth,
            secret,
            roles={
                "ADMIN_PLATEFORME",
                "AGENT_SAISIE",
                "AGENT_VERIFICATEUR",
                "VALIDATEUR_DEFINITIF",
            },
        )
        item = db.get(Partner, identifier)
        if not item or item.context_id != CONTEXT or item.logo_content is None:
            raise AuthError(404, "partner_logo_not_found")
        return item.logo_content, item.logo_media_type


def read_own_partner_logo(
    auth: AuthService,
    secret: str | None,
    *,
    storage: PostgresPartnerLogoStore | MinioPartnerLogoStore | None = None,
) -> tuple[bytes, str | None]:
    if isinstance(storage, MinioPartnerLogoStore):
        with Session(auth.engine) as db, db.begin():
            _actor, partner = partner_principal(db, auth, secret)
            if partner.logo_byte_size is None:
                raise AuthError(404, "partner_logo_not_found")
            if partner.logo_storage_backend in {None, "postgres"}:
                return (
                    read_partner_logo_bytes(storage, partner),
                    partner.logo_media_type,
                )
            reference = (
                partner.id,
                partner.logo_storage_backend,
                partner.logo_storage_key,
                partner.logo_storage_version,
                partner.logo_byte_size,
                partner.logo_sha256,
                partner.logo_media_type,
                partner.logo_version,
            )
        if reference[2] is None or reference[3] is None or reference[5] is None:
            raise DocumentStorageError
        # Only captured values survive transaction commit and session closure.
        content = storage.objects.read(
            reference[2], reference[3], reference[4], reference[5]
        )
        with Session(auth.engine) as db, db.begin():
            _actor, current = partner_principal(db, auth, secret)
            if (
                current.logo_storage_backend != reference[1]
                or current.logo_storage_key != reference[2]
                or current.logo_storage_version != reference[3]
                or current.logo_byte_size != reference[4]
                or current.logo_sha256 != reference[5]
                or current.logo_media_type != reference[6]
                or current.logo_version != reference[7]
            ):
                raise AuthError(409, "partner_logo_changed")
        return content, reference[6]
    with Session(auth.engine) as db, db.begin():
        _actor, partner = partner_principal(db, auth, secret)
        if partner.logo_content is None:
            raise AuthError(404, "partner_logo_not_found")
        return partner.logo_content, partner.logo_media_type
