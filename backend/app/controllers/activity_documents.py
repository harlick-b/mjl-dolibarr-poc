from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, defer, load_only

from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    ActivityDocument,
    ActivityDocumentWithdrawal,
    identifier,
)
from app.planning.core.service import (
    CONTEXT,
    can_manage_reversement,
    is_assigned_agent,
    locked_mutation,
    locked_read,
    principal,
    require_agent_assignment,
)
from app.planning.operations.document_storage import (
    DocumentStorageError,
    MinioActivityDocumentStore,
    PostgresActivityDocumentStore,
    read_activity_document_bytes,
)
from app.planning.operations.execution import reversement_status
from app.query.activity_documents import (
    activity_parent,
    document_output,
    sharing_eligible,
)
from app.serializers.activity_documents import (
    ActivityDocumentSharing,
)
from app.serializers.activity_documents import (
    ActivityDocumentWithdrawal as ActivityDocumentWithdrawalInput,
)


@dataclass(frozen=True)
class StoredActivityDocument:
    payload: dict[str, Any]
    document_id: str


@dataclass(frozen=True)
class ActivityDocumentContent:
    content: bytes
    media_type: str
    name: str


def _require_upload_access(
    db: Session, parent: Any, actor: Any, purpose: str | None
) -> None:
    if purpose not in {None, "reversement"}:
        raise AuthError(422, "document_purpose_invalid")
    if actor.role != "AGENT_SAISIE" or is_assigned_agent(db, parent.id, actor.id):
        return
    if purpose != "reversement" or not can_manage_reversement(
        db, parent, actor.role, actor.id, lock=True
    ):
        raise AuthError(403, "activity_assignment_required")
    if reversement_status(db, parent, lock=True) != "declared":
        raise AuthError(409, "reversement_required")


def authorize_activity_document_upload(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    activity_id: str,
    purpose: str | None = None,
) -> None:
    with Session(auth.engine) as db, db.begin():
        actor = principal(
            db,
            auth,
            *credentials,
            roles={"AGENT_SAISIE", "AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"},
            mutation=True,
        )
        parent = activity_parent(db, activity_id, actor)
        _require_upload_access(db, parent, actor, purpose)


def store_activity_document(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    activity_id: str,
    name: str,
    media_type: str,
    body: bytes,
    purpose: str | None = None,
    *,
    storage: PostgresActivityDocumentStore,
) -> StoredActivityDocument:
    prepared = None
    prepared_item = None
    if isinstance(storage, MinioActivityDocumentStore):
        authorize_activity_document_upload(auth, credentials, activity_id, purpose)
        prepared_item = ActivityDocument(id=identifier(), media_type=media_type)
        prepared = storage.prepare(prepared_item, body)
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            *credentials,
            roles={"AGENT_SAISIE", "AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"},
            mutation=True,
        )
        parent = activity_parent(db, activity_id, actor)
        _require_upload_access(db, parent, actor, purpose)
        item = ActivityDocument(
            id=prepared_item.id if prepared_item else identifier(),
            context_id=CONTEXT,
            activity_id=activity_id,
            display_name=name,
            media_type=media_type,
            uploaded_by_id=actor.id,
            uploaded_at=auth.now(db),
        )
        if prepared is not None:
            assert isinstance(storage, MinioActivityDocumentStore)
            storage.attach(item, body, prepared)
        else:
            storage.write(item, body)
        db.add(item)
        db.flush()
        auth.audit(
            db,
            "document.upload",
            actor.id,
            item.id,
            details={
                "activity_id": activity_id,
                "media_type": media_type,
                "byte_size": len(body),
                "sha256": item.sha256,
            },
        )
        return StoredActivityDocument(
            document_output(
                item,
                role=actor.role,
                assigned=is_assigned_agent(db, activity_id, actor.id),
                actor_id=actor.id,
                activity_state=parent.state,
            ),
            item.id,
        )


def withdraw_activity_document(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    activity_id: str,
    document_id: str,
    body: ActivityDocumentWithdrawalInput,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            *credentials,
            roles={"AGENT_SAISIE", "VALIDATEUR_DEFINITIF"},
            mutation=True,
        )
        parent = activity_parent(db, activity_id, actor)
        require_agent_assignment(db, activity_id, actor)
        item = db.get(ActivityDocument, document_id, with_for_update=True)
        if not item or item.activity_id != activity_id or item.context_id != CONTEXT:
            raise AuthError(404, "document_not_found")
        if db.get(ActivityDocumentWithdrawal, item.id):
            raise AuthError(409, "document_withdrawn")
        if actor.role == "AGENT_SAISIE" and (
            item.uploaded_by_id != actor.id or parent.state == "closed"
        ):
            raise AuthError(403, "document_withdrawal_forbidden")
        replacement = None
        if body.replacement_document_id:
            replacement = db.get(
                ActivityDocument, body.replacement_document_id, with_for_update=True
            )
            if (
                not replacement
                or replacement.context_id != CONTEXT
                or replacement.activity_id != activity_id
            ):
                raise AuthError(404, "document_replacement_not_found")
            if (
                replacement.id == item.id
                or replacement.uploaded_at <= item.uploaded_at
                or db.get(ActivityDocumentWithdrawal, replacement.id) is not None
            ):
                raise AuthError(409, "document_replacement_ineligible")
        withdrawal = ActivityDocumentWithdrawal(
            document_id=item.id,
            replacement_document_id=replacement.id if replacement else None,
            reason=body.reason,
            withdrawn_by_id=actor.id,
            withdrawn_at=auth.now(db),
        )
        db.add(withdrawal)
        db.flush()
        auth.audit(
            db,
            "document.withdraw",
            actor.id,
            item.id,
            details={
                "activity_id": activity_id,
                **({"replacement_document_id": replacement.id} if replacement else {}),
            },
        )
        return document_output(
            item,
            withdrawal,
            replacement,
            role=actor.role,
            assigned=is_assigned_agent(db, activity_id, actor.id),
            actor_id=actor.id,
            activity_state=parent.state,
        )


def read_activity_document_content(
    auth: AuthService,
    session_id: str | None,
    activity_id: str,
    document_id: str,
    *,
    preview: bool,
    storage: PostgresActivityDocumentStore,
) -> ActivityDocumentContent:
    if isinstance(storage, MinioActivityDocumentStore):
        with Session(auth.engine) as db, db.begin():
            locked_read(db)
            actor = principal(db, auth, session_id)
            activity_parent(db, activity_id, actor)
            item = db.get(
                ActivityDocument, document_id, options=[defer(ActivityDocument.content)]
            )
            if (
                not item
                or item.activity_id != activity_id
                or item.context_id != CONTEXT
            ):
                raise AuthError(404, "document_not_found")
            if db.get(ActivityDocumentWithdrawal, item.id):
                raise AuthError(409, "document_withdrawn")
            if preview and item.media_type not in {"image/jpeg", "image/png"}:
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
            actor = principal(db, auth, session_id)
            activity_parent(db, activity_id, actor)
            current = db.get(
                ActivityDocument, document_id, options=[defer(ActivityDocument.content)]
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
            withdrawn = (
                db.get(ActivityDocumentWithdrawal, current.id) is not None
                if current
                else False
            )
            if (
                not current
                or current.activity_id != activity_id
                or current.context_id != CONTEXT
                or withdrawn
                or current_reference != reference
            ):
                raise AuthError(409, "document_changed")
            auth.audit(
                db,
                "document.preview" if preview else "document.download",
                actor.id,
                current.id,
                details={"activity_id": activity_id},
            )
            return ActivityDocumentContent(
                content, current.media_type, current.display_name
            )

    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id)
        activity_parent(db, activity_id, actor)
        item = db.get(
            ActivityDocument, document_id, options=[defer(ActivityDocument.content)]
        )
        if not item or item.activity_id != activity_id or item.context_id != CONTEXT:
            raise AuthError(404, "document_not_found")
        if db.get(ActivityDocumentWithdrawal, item.id):
            raise AuthError(409, "document_withdrawn")
        if preview and item.media_type not in {"image/jpeg", "image/png"}:
            raise AuthError(422, "document_preview_unsupported")
        content = read_activity_document_bytes(storage, item)
        auth.audit(
            db,
            "document.preview" if preview else "document.download",
            actor.id,
            item.id,
            details={"activity_id": activity_id},
        )
        return ActivityDocumentContent(content, item.media_type, item.display_name)


def share_activity_document(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    activity_id: str,
    document_id: str,
    body: ActivityDocumentSharing,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_mutation(db)
        actor = principal(
            db,
            auth,
            *credentials,
            roles={"VALIDATEUR_DEFINITIF"},
            mutation=True,
        )
        parent = activity_parent(db, activity_id, actor)
        item = db.scalar(
            select(ActivityDocument)
            .options(
                load_only(
                    ActivityDocument.id,
                    ActivityDocument.activity_id,
                    ActivityDocument.context_id,
                    ActivityDocument.partner_shared,
                    ActivityDocument.sharing_version,
                    raiseload=True,
                )
            )
            .where(ActivityDocument.id == document_id)
            .with_for_update()
        )
        if not item or item.activity_id != activity_id or item.context_id != CONTEXT:
            raise AuthError(404, "document_not_found")
        if item.sharing_version != body.expected_version:
            raise AuthError(409, "version_conflict")
        if body.shared and (
            not sharing_eligible(db, parent)
            or db.get(ActivityDocumentWithdrawal, item.id) is not None
        ):
            raise AuthError(409, "document_sharing_ineligible")
        if item.partner_shared == body.shared:
            raise AuthError(409, "version_conflict")
        item.partner_shared = body.shared
        item.sharing_version += 1
        db.flush()
        auth.audit(
            db,
            "document.share" if body.shared else "document.unshare",
            actor.id,
            item.id,
            details={"activity_id": activity_id, "version": item.sharing_version},
        )
        return {"shared": item.partner_shared, "version": item.sharing_version}
