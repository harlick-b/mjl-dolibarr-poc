from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, defer

from app.controllers.authentication import AuthError, AuthService
from app.partner_portal.access import partner_principal
from app.partner_portal.visibility import shared_document_conditions, visible_activity
from app.planning.core.models import ActivityDocument
from app.planning.core.service import locked_read
from app.planning.operations.document_storage import (
    DocumentStorageError,
    MinioActivityDocumentStore,
    PostgresActivityDocumentStore,
    read_activity_document_bytes,
)


@dataclass(frozen=True)
class PartnerActivityDocumentArtifact:
    content: bytes
    media_type: str
    name: str


def read_partner_activity_document(
    auth: AuthService,
    secret: str | None,
    activity_id: str,
    document_id: str,
    *,
    inline: bool,
    storage: PostgresActivityDocumentStore,
) -> PartnerActivityDocumentArtifact:
    if isinstance(storage, MinioActivityDocumentStore):
        with Session(auth.engine) as db, db.begin():
            locked_read(db)
            actor, partner = partner_principal(
                db, auth, secret, permission="document.download"
            )
            visible_activity(db, partner, activity_id)
            item = db.scalar(
                select(ActivityDocument)
                .options(defer(ActivityDocument.content))
                .where(
                    *shared_document_conditions(activity_id),
                    ActivityDocument.id == document_id,
                )
            )
            if not item:
                raise AuthError(404, "portal_resource_not_found")
            if inline and item.media_type not in {"image/jpeg", "image/png"}:
                raise AuthError(422, "document_preview_unsupported")
            reference = (
                item.storage_backend,
                item.storage_key,
                item.storage_version,
                item.byte_size,
                item.sha256,
                item.media_type,
                item.display_name,
            )
            postgres_content = (
                read_activity_document_bytes(storage, item)
                if item.storage_backend in {None, "postgres"}
                else None
            )
        if postgres_content is not None:
            content = postgres_content
        else:
            if reference[0] != "minio" or not reference[1] or not reference[2]:
                raise DocumentStorageError
            content = storage.objects.read(
                reference[1], reference[2], reference[3], reference[4]
            )
        with Session(auth.engine) as db, db.begin():
            locked_read(db)
            actor, partner = partner_principal(
                db, auth, secret, permission="document.download"
            )
            visible_activity(db, partner, activity_id)
            current = db.scalar(
                select(ActivityDocument)
                .options(defer(ActivityDocument.content))
                .where(
                    *shared_document_conditions(activity_id),
                    ActivityDocument.id == document_id,
                )
            )
            current_reference = (
                (
                    current.storage_backend,
                    current.storage_key,
                    current.storage_version,
                    current.byte_size,
                    current.sha256,
                    current.media_type,
                    current.display_name,
                )
                if current
                else None
            )
            if not current or current_reference != reference:
                raise AuthError(409, "document_changed")
            auth.audit(
                db,
                "document.preview" if inline else "document.download",
                actor.id,
                current.id,
                details={"activity_id": activity_id, "role": actor.role},
            )
            return PartnerActivityDocumentArtifact(
                content=content,
                media_type=current.media_type,
                name=current.display_name,
            )

    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor, partner = partner_principal(
            db, auth, secret, permission="document.download"
        )
        visible_activity(db, partner, activity_id)
        item = db.scalar(
            select(ActivityDocument)
            .options(defer(ActivityDocument.content))
            .where(
                *shared_document_conditions(activity_id),
                ActivityDocument.id == document_id,
            )
        )
        if not item:
            raise AuthError(404, "portal_resource_not_found")
        if inline and item.media_type not in {"image/jpeg", "image/png"}:
            raise AuthError(422, "document_preview_unsupported")
        content = read_activity_document_bytes(storage, item)
        auth.audit(
            db,
            "document.preview" if inline else "document.download",
            actor.id,
            item.id,
            details={"activity_id": activity_id, "role": actor.role},
        )
        return PartnerActivityDocumentArtifact(
            content=content,
            media_type=item.media_type,
            name=item.display_name,
        )
