"""Historical identities selected by the real shared report projection."""

from datetime import UTC, datetime
from types import SimpleNamespace as Record

import pytest

from app.query.activity_fiche import template_projection


@pytest.mark.parametrize(
    "creator_kind", ["content", "supervisor_creation", "validator_creation"]
)
def test_signatories_follow_creator_and_approved_revision_not_current_assignments(
    creator_kind,
):
    now = datetime(2026, 12, 3, tzinfo=UTC)
    revisions = [
        Record(
            id=f"revision-{index}",
            revision_number=index,
            submitted_at=now,
            submitter_id=f"agent-{index}",
            snapshot={
                "name": "Activité",
                "allocation": "100",
                "operations": [],
                "submitter": {"id": f"agent-{index}", "role": "AGENT_SAISIE"},
            },
        )
        for index in (1, 2, 3)
    ]
    decisions = [
        Record(
            id=f"decision-{index}-{stage}",
            revision_id=f"revision-{index}",
            stage=stage,
            outcome=outcome,
            actor_id=f"{stage}-{index}",
            actor_role=role,
            decided_at=now,
            reason=None,
            requested_amount=None,
        )
        for index in (1, 2)
        for stage, outcome, role in (
            ("supervisor", "prevalidated", "SUPERVISEUR"),
            ("validator", "approved", "VALIDATEUR"),
        )
    ]
    # A later returned candidate must never supply the signature reviewers.
    decisions.append(
        Record(
            id="returned",
            revision_id="revision-3",
            stage="supervisor",
            outcome="returned",
            actor_id="returned-reviewer",
            actor_role="SUPERVISEUR",
            decided_at=now,
            reason="Corriger",
            requested_amount=None,
        )
    )
    identities = ["creator", "new-assignee", "returned-reviewer"] + [
        f"{role}-{index}"
        for index in (1, 2, 3)
        for role in ("agent", "supervisor", "validator")
    ]
    names = {identifier: f"Nom {identifier}" for identifier in identities}
    data = {
        "activity": Record(
            creator_id="creator",
            reference="ACT-TEST",
            approved_revision_id="revision-1",
            effective_spending_amount=None,
            closed_at=None,
        ),
        "project": Record(name="Projet"),
        "pta": Record(year=2026),
        "partner": Record(name="Partenaire"),
        "revisions": revisions,
        "decisions": decisions,
        # Current roles no longer match historical authorship/review roles.
        "actor_facts": {
            identifier: {"name": name, "role": "ADMIN"}
            for identifier, name in names.items()
        },
        "actors": names,
        "contributors": [Record(user_id="creator", kind=creator_kind)],
        "assignments": [Record(agent_id="new-assignee")],
        "operations": {},
        "subtasks": {},
        "document_withdrawals": {},
        "generated_at": now,
        **{
            key: []
            for key in (
                "funding_requests",
                "funding_decisions",
                "disbursements",
                "disbursement_decisions",
                "virements",
                "virement_decisions",
                "zero_declarations",
                "zero_decisions",
                "reversements",
                "documents",
                "audits",
            )
        },
    }
    if creator_kind != "content":
        # A reviewer creator later becoming a contributor must not displace the Agent.
        data["contributors"].append(Record(user_id="creator", kind="content"))
    for index in (1, 2):
        revision = revisions[index - 1]
        data.update(revision=revision, snapshot=revision.snapshot)
        data["activity"].approved_revision_id = revision.id
        result = template_projection(data)
        agent = "creator" if creator_kind == "content" else f"agent-{index}"
        assert result["signatories"] == {
            "Agent de saisie": f"Nom {agent}",
            "Superviseur": f"Nom supervisor-{index}",
            "Validateur": f"Nom validator-{index}",
        }
        assert result["signatory_ids"] == [
            agent,
            f"supervisor-{index}",
            f"validator-{index}",
        ]
