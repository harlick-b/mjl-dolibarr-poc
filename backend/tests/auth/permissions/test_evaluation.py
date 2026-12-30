from app.auth.permissions import evaluate_permissions


def test_explicit_denial_of_a_prerequisite_blocks_an_allowed_action():
    result = evaluate_permissions(
        profile="AGENT_SAISIE",
        grants={
            "partner.read",
            "project.read",
            "pta.read",
            "activity.read",
            "execution.read",
            "expense.read",
            "finance.read",
            "planning.edit",
        },
        exceptions={"partner.read": "deny", "planning.edit": "allow"},
    )
    assert not result.allows("partner.read")
    assert not result.allows("planning.edit")
    assert result.reason("planning.edit") == "dependency_denied"
    restored = evaluate_permissions(
        profile="AGENT_SAISIE",
        grants={
            "partner.read",
            "project.read",
            "pta.read",
            "activity.read",
            "execution.read",
            "expense.read",
            "finance.read",
            "planning.edit",
        },
        exceptions={},
    )
    assert restored.allows("planning.edit")
    assert not restored.allows("unrecognized.action")


def test_operational_profiles_can_receive_business_actions_but_never_administration():
    for profile in ["AGENT_SAISIE", "AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"]:
        rights = evaluate_permissions(
            profile=profile,
            grants={
                "partner.read",
                "project.read",
                "pta.read",
                "activity.read",
                "execution.read",
                "expense.read",
                "finance.read",
            },
            exceptions={
                "planning.approve": "allow",
                "expense.record": "allow",
                "roles.manage": "allow",
            },
        )
        assert rights.allows("planning.approve")
        assert rights.allows("expense.record")
        assert not rights.allows("roles.manage")


def test_protected_profiles_cannot_be_promoted_by_individual_or_role_grants():
    for profile in ["GARDE_DES_SCEAUX", "OBSERVATEUR", "PARTENAIRE"]:
        rights = evaluate_permissions(
            profile=profile,
            grants={
                "partner.read",
                "project.read",
                "pta.read",
                "activity.read",
                "execution.read",
                "expense.read",
                "finance.read",
                "planning.approve",
            },
            exceptions={
                "planning.approve": "allow",
                "accounts.manage": "allow",
                "accounts.read": "allow",
            },
        )
        assert rights.allows("partner.read")
        assert not rights.allows("planning.approve")
        assert not rights.allows("accounts.manage")
        assert rights.allows("accounts.read") is (profile == "GARDE_DES_SCEAUX")
    admin = evaluate_permissions(
        profile="ADMIN_PLATEFORME",
        grants={
            "partner.read",
            "project.read",
            "pta.read",
            "activity.read",
            "execution.read",
            "expense.read",
            "finance.read",
        },
        exceptions={"roles.manage": "deny", "partner.read": "allow"},
    )
    assert admin.allows("roles.manage")
    assert admin.allows("history.business_global")
    assert not admin.allows("partner.read")


def test_absent_admission_inactive_or_unknown_profile_cannot_be_repaired_by_grants():
    for settings in [{"admitted": False}, {"active": False}, {"profile": "unknown"}]:
        values = {
            "profile": "AGENT_SAISIE",
            "grants": {"partner.read"},
            "exceptions": {"partner.read": "allow"},
        }
        rights = evaluate_permissions(**(values | settings))
        assert not rights.allows("partner.read")


def test_catalogue_has_complete_supported_dependencies_and_no_cycles():
    from app.auth.permissions import CATALOGUE

    for permission in CATALOGUE.values():
        assert set(permission.dependencies) <= CATALOGUE.keys()
    # A cycle would recurse instead of producing a permission result.
    rights = evaluate_permissions(
        profile="AGENT_SAISIE", grants=set(CATALOGUE), exceptions={}
    )
    assert rights.allows("planning.edit")
    assert not rights.allows("accounts.manage")
