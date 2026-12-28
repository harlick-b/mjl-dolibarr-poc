from typing import Any
from urllib.parse import urlencode

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.controllers.authentication import AuthError, AuthService
from app.planning.core.models import ReversementDeclaration, VirementConfirmation
from app.planning.core.service import Cursor, get_activity, principal
from app.planning.finance.reversement import output as reversement_output
from app.planning.finance.virement import exact_request
from app.planning.finance.virement_confirmation import output as confirmation_output


def list_virement_confirmation_history(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    request_id: str,
    limit: int,
    token: str | None,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="business.read")
        item = get_activity(db, identifier, actor=actor, shared=True)
        financial = exact_request(db, item.id, request_id)
        cursor = Cursor(auth, "virement-confirmations", financial.id, limit)
        marker, direction = cursor.decode(token)
        conditions = [VirementConfirmation.request_id == financial.id]
        if marker:
            try:
                marker_revision = int(marker)
            except (TypeError, ValueError):
                raise AuthError(422, "cursor_invalid") from None
            conditions.append(
                VirementConfirmation.revision < marker_revision
                if direction == "next"
                else VirementConfirmation.revision > marker_revision
            )
        order = (
            VirementConfirmation.revision.desc()
            if direction == "next"
            else VirementConfirmation.revision.asc()
        )
        rows = list(
            db.scalars(
                select(VirementConfirmation)
                .where(*conditions)
                .order_by(order)
                .limit(limit + 1)
            )
        )
        total = (
            db.scalar(
                select(func.count())
                .select_from(VirementConfirmation)
                .where(VirementConfirmation.request_id == financial.id)
            )
            or 0
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()
        actor_ids = {row.actor_id for row in rows}
        actors = (
            {
                user.id: user.full_name or user.email
                for user in db.scalars(select(User).where(User.id.in_(actor_ids)))
            }
            if actor_ids
            else {}
        )

        def link(row: VirementConfirmation, move: str) -> str:
            query = urlencode(
                {"limit": limit, "cursor": cursor.encode(str(row.revision), move)}
            )
            base = (
                f"{auth.policy.origin}/api/v1/activities/{item.id}/"
                f"virement-requests/{financial.id}/confirmation/history/"
            )
            return f"{base}?{query}"

        return {
            "object": "list",
            "count": total,
            "data": [
                {
                    **confirmation_output(row),
                    "actor_name": actors.get(row.actor_id, "Utilisateur indisponible"),
                }
                for row in rows
            ],
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }


def list_reversement_history(
    auth: AuthService,
    session_id: str | None,
    identifier: str,
    request_id: str,
    limit: int,
    token: str | None,
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        actor = principal(db, auth, session_id, permission="business.read")
        item = get_activity(db, identifier, actor=actor, shared=True)
        financial = exact_request(db, item.id, request_id)
        cursor = Cursor(auth, "reversement-declarations", financial.id, limit)
        marker, direction = cursor.decode(token)
        conditions = [ReversementDeclaration.request_id == financial.id]
        if marker:
            try:
                marker_revision = int(marker)
            except (TypeError, ValueError):
                raise AuthError(422, "cursor_invalid") from None
            conditions.append(
                ReversementDeclaration.revision < marker_revision
                if direction == "next"
                else ReversementDeclaration.revision > marker_revision
            )
        order = (
            ReversementDeclaration.revision.desc()
            if direction == "next"
            else ReversementDeclaration.revision.asc()
        )
        rows = list(
            db.scalars(
                select(ReversementDeclaration)
                .where(*conditions)
                .order_by(order)
                .limit(limit + 1)
            )
        )
        total = (
            db.scalar(
                select(func.count())
                .select_from(ReversementDeclaration)
                .where(ReversementDeclaration.request_id == financial.id)
            )
            or 0
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()
        actor_ids = {row.actor_id for row in rows}
        actors = (
            {
                user.id: user.full_name or user.email
                for user in db.scalars(select(User).where(User.id.in_(actor_ids)))
            }
            if actor_ids
            else {}
        )

        def link(row: ReversementDeclaration, move: str) -> str:
            query = urlencode(
                {"limit": limit, "cursor": cursor.encode(str(row.revision), move)}
            )
            base = (
                f"{auth.policy.origin}/api/v1/activities/{item.id}/"
                f"virement-requests/{financial.id}/reversement/history/"
            )
            return f"{base}?{query}"

        return {
            "object": "list",
            "count": total,
            "data": [
                {
                    **reversement_output(row),
                    "actor_name": actors.get(row.actor_id, "Utilisateur indisponible"),
                }
                for row in rows
            ],
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }
