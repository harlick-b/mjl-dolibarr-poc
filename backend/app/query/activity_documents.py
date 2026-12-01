from datetime import datetime
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session, load_only

from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import (
    Activity,
    ActivityDocument,
    ActivityDocumentWithdrawal,
    AnnualPTA,
    Partner,
    Project,
)
from app.planning.core.service import (
    CONTEXT,
    Cursor,
    is_assigned_agent,
    locked_read,
    principal,
    require_activity_visible,
)


def activity_parent(db: Session, identifier: str, actor: Any) -> Activity:
    item = db.get(Activity, identifier)
    if not item or item.context_id != CONTEXT:
        raise AuthError(404, "activity_not_found")
    require_activity_visible(db, item, actor)
    return item


def sharing_eligible(db: Session, parent: Activity) -> bool:
    if not parent.approved_revision_id or parent.state == "withdrawn":
        return False
    return bool(
        db.scalar(
            select(Partner.id)
            .join(Project, Project.partner_id == Partner.id)
            .join(AnnualPTA, AnnualPTA.project_id == Project.id)
            .where(
                AnnualPTA.id == parent.pta_id,
                Partner.active,
                Partner.context_id == CONTEXT,
                Project.context_id == CONTEXT,
                AnnualPTA.context_id == CONTEXT,
            )
        )
    )


def document_output(
    item: ActivityDocument,
    withdrawal: ActivityDocumentWithdrawal | None = None,
    replacement: ActivityDocument | None = None,
    *,
    role: str | None = None,
    actor_id: str | None = None,
    activity_state: str | None = None,
    share_eligible: bool = False,
    assigned: bool = False,
) -> dict[str, Any]:
    actions: list[str] = []
    if withdrawal is None and (
        role == "VALIDATEUR_DEFINITIF"
        or (
            role == "AGENT_SAISIE"
            and assigned
            and actor_id == item.uploaded_by_id
            and activity_state != "closed"
        )
    ):
        actions.append("withdraw")
    if role == "VALIDATEUR_DEFINITIF" and withdrawal is None:
        if item.partner_shared or share_eligible:
            actions.append("unshare" if item.partner_shared else "share")
    return {
        "partner_shared": item.partner_shared and withdrawal is None,
        "sharing_version": item.sharing_version,
        "id": item.id,
        "activity_id": item.activity_id,
        "name": item.display_name,
        "media_type": item.media_type,
        "size": item.byte_size,
        "uploaded_by_id": item.uploaded_by_id,
        "uploaded_at": item.uploaded_at.isoformat(),
        "withdrawal": {
            "reason": withdrawal.reason,
            "withdrawn_by_id": withdrawal.withdrawn_by_id,
            "withdrawn_at": withdrawal.withdrawn_at.isoformat(),
            "replacement_document_id": withdrawal.replacement_document_id,
            "replacement_document_name": replacement.display_name
            if replacement
            else None,
        }
        if withdrawal
        else None,
        "allowed_actions": actions,
    }


def _related_documents(
    db: Session, rows: list[ActivityDocument]
) -> tuple[dict[str, ActivityDocumentWithdrawal], dict[str, ActivityDocument]]:
    withdrawals = (
        {
            row.document_id: row
            for row in db.scalars(
                select(ActivityDocumentWithdrawal).where(
                    ActivityDocumentWithdrawal.document_id.in_(
                        [item.id for item in rows]
                    )
                )
            )
        }
        if rows
        else {}
    )
    replacement_ids = {
        row.replacement_document_id
        for row in withdrawals.values()
        if row.replacement_document_id
    }
    replacements = (
        {
            row.id: row
            for row in db.scalars(
                select(ActivityDocument)
                .options(
                    load_only(
                        ActivityDocument.id,
                        ActivityDocument.display_name,
                        raiseload=True,
                    )
                )
                .where(ActivityDocument.id.in_(replacement_ids))
            )
        }
        if replacement_ids
        else {}
    )
    return withdrawals, replacements


def _project(
    db: Session,
    parent: Activity,
    actor: Any,
    rows: list[ActivityDocument],
) -> list[dict[str, Any]]:
    withdrawals, replacements = _related_documents(db, rows)
    assigned = is_assigned_agent(db, parent.id, actor.id)
    can_share = sharing_eligible(db, parent)
    return [
        document_output(
            row,
            withdrawals.get(row.id),
            replacements.get(
                withdrawals[row.id].replacement_document_id or ""
                if row.id in withdrawals
                else ""
            ),
            role=actor.role,
            assigned=assigned,
            actor_id=actor.id,
            activity_state=parent.state,
            share_eligible=can_share,
        )
        for row in rows
    ]


def list_activity_documents(
    auth: AuthService,
    session_id: str | None,
    activity_id: str,
    limit: int,
    token: str | None,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id)
        parent = activity_parent(db, activity_id, actor)
        cursor = Cursor(auth, "activity_documents", f"{actor.id}:{activity_id}", limit)
        marker, direction = cursor.decode(token)
        conditions = [ActivityDocument.activity_id == activity_id]
        if marker:
            try:
                raw_time, raw_id = marker.split("|", 1)
                marked = tuple_(datetime.fromisoformat(raw_time), str(UUID(raw_id)))
            except (ValueError, TypeError):
                raise AuthError(422, "cursor_invalid") from None
            pair = tuple_(ActivityDocument.uploaded_at, ActivityDocument.id)
            conditions.append(pair < marked if direction == "next" else pair > marked)
        order = (
            (ActivityDocument.uploaded_at.desc(), ActivityDocument.id.desc())
            if direction == "next"
            else (ActivityDocument.uploaded_at.asc(), ActivityDocument.id.asc())
        )
        rows = list(
            db.scalars(
                select(ActivityDocument)
                .options(
                    load_only(
                        ActivityDocument.id,
                        ActivityDocument.activity_id,
                        ActivityDocument.display_name,
                        ActivityDocument.media_type,
                        ActivityDocument.byte_size,
                        ActivityDocument.uploaded_by_id,
                        ActivityDocument.uploaded_at,
                        ActivityDocument.partner_shared,
                        ActivityDocument.sharing_version,
                        raiseload=True,
                    )
                )
                .where(*conditions)
                .order_by(*order)
                .limit(limit + 1)
            )
        )
        total = (
            db.scalar(
                select(func.count())
                .select_from(ActivityDocument)
                .where(ActivityDocument.activity_id == activity_id)
            )
            or 0
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: ActivityDocument, move: str) -> str:
            marker_value = f"{row.uploaded_at.isoformat()}|{row.id}"
            query = urlencode(
                {"limit": limit, "cursor": cursor.encode(marker_value, move)}
            )
            path = f"/api/v1/activities/{activity_id}/documents/"
            return f"{auth.policy.origin}{path}?{query}"

        return {
            "object": "list",
            "count": total,
            "data": _project(db, parent, actor, rows),
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }


def get_activity_document(
    auth: AuthService,
    session_id: str | None,
    activity_id: str,
    document_id: str,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(db, auth, session_id)
        parent = activity_parent(db, activity_id, actor)
        item = db.scalar(
            select(ActivityDocument)
            .options(
                load_only(
                    ActivityDocument.id,
                    ActivityDocument.activity_id,
                    ActivityDocument.context_id,
                    ActivityDocument.display_name,
                    ActivityDocument.media_type,
                    ActivityDocument.byte_size,
                    ActivityDocument.uploaded_by_id,
                    ActivityDocument.uploaded_at,
                    ActivityDocument.partner_shared,
                    ActivityDocument.sharing_version,
                    raiseload=True,
                )
            )
            .where(ActivityDocument.id == document_id)
        )
        if not item or item.activity_id != activity_id or item.context_id != CONTEXT:
            raise AuthError(404, "document_not_found")
        return _project(db, parent, actor, [item])[0]
