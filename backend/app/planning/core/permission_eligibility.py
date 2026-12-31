"""General business capabilities for assignment and review candidates.

Record visibility, actual assignment and authorship are checked by each use case.
"""

from sqlalchemy.sql.elements import ColumnElement

from app.auth.authorization import any_permission_condition

RESPONSIBILITY_ACTIONS = (
    "planning.edit",
    "planning.submit",
    "planning.amend",
    "planning.transfer",
    "planning.withdraw",
    "planning.cancel_request",
    "execution.progress",
    "expense.record",
    "expense.correct",
    "expense_correction.edit",
    "expense_correction.submit",
    "funding.request",
    "disbursement.request",
    "transfer.request",
    "transfer.declare",
    "transfer.correct_declaration",
    "repayment.request",
    "repayment.declare",
    "repayment.correct_declaration",
    "zero_spending.declare",
    "funding.cancel_request",
    "disbursement.cancel_request",
    "transfer.cancel_request",
    "repayment.cancel_request",
    "zero_spending.cancel_request",
    "expense_correction.cancel_request",
    "activity.close",
)
REVIEW_ACTIONS = {
    "supervisor": ("planning.prevalidate", "planning.return_first"),
    "validator": ("planning.approve", "planning.return_final"),
}


def responsibility_condition() -> ColumnElement[bool]:
    return any_permission_condition(RESPONSIBILITY_ACTIONS)


def review_condition(stage: str, kind: str | None = None) -> ColumnElement[bool]:
    if kind is not None:
        actions = (
            REVIEW_ACTIONS[stage]
            if kind == "planning"
            else financial_review_actions(kind, stage)
        )
    else:
        actions = (
            *REVIEW_ACTIONS[stage],
            *(
                key
                for kind in FINANCIAL_KINDS
                for key in financial_review_actions(kind, stage)
            ),
        )
    return any_permission_condition(actions)


FINANCIAL_KINDS = (
    "funding",
    "disbursement",
    "transfer",
    "repayment",
    "zero_spending",
    "expense_correction",
)


def financial_review_actions(kind: str, stage: str) -> tuple[str, ...]:
    suffixes = (
        ("prevalidate", "return_first")
        if stage == "supervisor"
        else ("approve", "return_final")
    )
    return tuple(f"{kind}.{suffix}" for suffix in suffixes)


FINANCIAL_PERMISSION_KINDS = {
    "funding": "funding",
    "disbursement": "disbursement",
    "virement": "transfer",
    "reversement": "repayment",
    "zero_spending": "zero_spending",
}
FINANCIAL_REQUEST_ACTIONS = {
    "funding": "funding.request",
    "disbursement": "disbursement.request",
    "virement": "transfer.request",
    "reversement": "repayment.request",
    "zero_spending": "zero_spending.declare",
}
