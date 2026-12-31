from app.auth.permissions import evaluate_permissions


def test_project_creator_cannot_edit_and_finance_denial_keeps_programming_readable():
    rights = evaluate_permissions(
        profile="AGENT_SAISIE",
        grants={
            "partner.read",
            "project.read",
            "pta.read",
            "activity.read",
            "execution.read",
            "expense.read",
            "finance.read",
            "project.create",
            "planning.edit",
            "disbursement.request",
        },
        exceptions={"finance.read": "deny"},
    )
    assert rights.allows("project.create")
    assert not rights.allows("project.edit")
    assert rights.allows("activity.read")
    assert rights.allows("planning.edit")
    assert not rights.allows("disbursement.request")
    assert rights.reason("disbursement.request") == "dependency_denied"
