"""General programming capabilities for assignment and review candidates.

Record visibility, actual assignment and authorship are checked by each use case.
"""

from sqlalchemy import or_

from app.auth.authorization import permission_condition

RESPONSIBILITY_ACTIONS = (
    "planning.edit",
    "planning.submit",
    "planning.amend",
    "planning.transfer",
    "planning.withdraw",
    "planning.cancel_request",
)
REVIEW_ACTIONS = {
    "supervisor": ("planning.prevalidate", "planning.return_first"),
    "validator": ("planning.approve", "planning.return_final"),
}


def responsibility_condition():
    return or_(*(permission_condition(action) for action in RESPONSIBILITY_ACTIONS))


def review_condition(stage: str):
    return or_(*(permission_condition(action) for action in REVIEW_ACTIONS[stage]))
