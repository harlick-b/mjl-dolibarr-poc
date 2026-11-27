from typing import Any

from sqlalchemy import select

from app.planning.core.models import Activity
from app.planning.core.service import CONTEXT


def visible_pta(pta_id: Any) -> Any:
    return (
        select(Activity.id)
        .where(
            Activity.context_id == CONTEXT,
            Activity.pta_id == pta_id,
            Activity.approved_revision_id.is_not(None),
            Activity.state != "withdrawn",
        )
        .exists()
    )
