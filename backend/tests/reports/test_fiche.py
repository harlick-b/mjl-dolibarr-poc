# ruff: noqa: F401, F811
import hashlib
import re
from datetime import UTC, datetime, timedelta
from io import BytesIO
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Audit
from app.query import activity_fiche as fiche
from tests.execution.test_closure import close_path, settled_activity
from tests.execution.test_disbursement import collection, finish_activity
from tests.execution.test_execution import approved_execution_activity, execution_path
from tests.execution.test_funding import decide as decide_funding
from tests.execution.test_funding import increase
from tests.execution.test_funding import submit as submit_funding
from tests.execution.test_reversement import confirmed_virement, reversement_path
from tests.execution.test_reversement_requests import approve_reversement
from tests.planning.test_amendments import (
    approved_activity,
    cancel_amendment,
    edit_amendment,
    open_amendment,
)
from tests.planning.test_planning import admin, patch, plan, planning, post, references
from tests.planning.test_withdrawals import enable_withdrawals


def fiche_path(activity):
    return f"/api/v1/activities/{activity['id']}/fiche.pdf"


def pdf_text(response):
    return "\n".join(
        page.extract_text() or "" for page in PdfReader(BytesIO(response.content)).pages
    )


def test_closed_activity_fiche_contains_authoritative_history_and_is_audited(planning):
    activity, _request, version = settled_activity(planning)
    closed = post(
        planning["agent"], close_path(activity), {"expected_version": version}
    )
    assert closed.status_code == 200, closed.text

    response = planning["agent"].get(fiche_path(activity))
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == (
        f'attachment; filename="sigre-fiche-{activity["reference"]}.pdf"'
    )
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.content.startswith(b"%PDF")
    content = pdf_text(response)
    for expected in (
        "FICHE DE SUIVI ADMINISTRATIF",
        "ET FINANCIER DE L’ACTIVITÉ",
        activity["reference"],
        "Programmation",
        "Partenaire test",
        "Projet test",
        "Budget prévisionnel",
        "Montant autorisé",
        "Montant dépensé",
        "Tâches et dépenses",
        "300 000 F CFA",
        "80 000 F CFA",
        "120 000 F CFA",
        "200 000 F CFA",
        "100 000 F CFA",
        "Virement externe confirmé",
        "Reversement déclaré",
        "Activité clôturée",
    ):
        assert expected in content
    assert re.search(r"Solde non dépensé\s+100 000 F CFA", content)
    assert re.search(r"Montant reversé \(enregistré\)\s+100 000 F CFA", content)
    normalized = re.sub(r"\s+", " ", content)
    assert "activity." not in normalized
    assert "Identité de l’activité" not in normalized
    assert "Personne non disponible" not in normalized
    assert normalized.count("Programmation soumise") == 1
    assert "Révision approuvée" not in normalized
    # Audit milestones have no frozen role; current account roles are not history.
    assert "Agent de saisie" in normalized
    assert "Pièces justificatives" not in normalized

    with Session(planning["auth"].engine) as db:
        audit = db.scalar(
            select(Audit).where(
                Audit.action == "activity.fiche_generated",
                Audit.target == activity["id"],
            )
        )
        assert audit is not None
        assert audit.details["role"] == "AGENT_SAISIE"
        assert audit.details["version"] == closed.json()["version"]
        assert audit.details["format"] == "pdf"
        assert audit.details["byte_size"] == len(response.content)
        assert audit.business["document_ids"] == []
        assert len(audit.business["signatory_ids"]) == 3
        assert audit.details["event_count"] == len(audit.business["event_ids"])


def test_fiche_exports_structured_subtasks_and_complete_long_history(planning):
    from xml.etree import ElementTree
    from zipfile import ZipFile

    from app.planning.core.models import Activity

    activity = approved_execution_activity(planning, with_subtasks=True)
    with Session(planning["auth"].engine) as db, db.begin():
        actor = planning["agent"].get("/api/v1/auth/session").json()["user"]["id"]
        history = [
            Audit(
                occurred_at=planning["auth"].now(db),
                action="activity.amendment_open",
                actor=actor,
                target=activity["id"],
                outcome="ok",
                request_id=str(uuid4()),
                business={"reason": f"Motif historique {index}"},
            )
            for index in range(500)
        ]
        db.add_all(history)
        db.flush()
        identifiers = {str(item.id) for item in history}
        template = fiche.template_projection(
            fiche.projection(
                db, db.get(Activity, activity["id"]), planning["auth"].now(db)
            )
        )
        assert "Dépense détaillée" not in template["operations"][0]["name"]
        assert "Dépense détaillée" in template["operations"][0]["subtasks"][0]["name"]

    for extension in ("pdf", "xlsx"):
        response = planning["agent"].get(
            fiche_path(activity).replace(".pdf", f".{extension}")
        )
        assert response.status_code == 200, response.text
        assert "no-store" in response.headers["cache-control"]
        if extension == "pdf":
            content = pdf_text(response)
        else:
            assert (
                response.headers["content-type"]
                == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            with ZipFile(BytesIO(response.content)) as archive:
                content = " ".join(
                    ElementTree.fromstring(
                        archive.read("xl/sharedStrings.xml")
                    ).itertext()
                )
        assert "Dépense détaillée" in content
        assert "Motif historique 499" in content
        with Session(planning["auth"].engine) as db:
            audit = db.scalar(
                select(Audit)
                .where(
                    Audit.action == "activity.fiche_generated",
                    Audit.target == activity["id"],
                )
                .order_by(Audit.id.desc())
            )
            assert identifiers <= set(audit.business["event_ids"])
            assert audit.details["format"] == extension
            assert (
                audit.details["sha256"] == hashlib.sha256(response.content).hexdigest()
            )


@pytest.mark.parametrize("extension", ["pdf", "xlsx"])
def test_fiche_access_requires_an_approved_activity_and_business_role(
    planning, extension
):
    activity = approved_execution_activity(planning)
    for role in ("agent", "supervisor", "validator"):
        assert (
            planning[role]
            .get(fiche_path(activity).replace(".pdf", f".{extension}"))
            .status_code
            == 200
        )
    assert (
        planning["admin"]
        .get(fiche_path(activity).replace(".pdf", f".{extension}"))
        .status_code
        == 403
    )
    assert (
        planning["agent"]
        .get(f"/api/v1/activities/{uuid4()}/fiche.{extension}")
        .status_code
        == 404
    )

    _partner, operation_type, project = references(planning)
    draft = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {**plan(operation_type), "request_key": str(uuid4())},
    )
    assert draft.status_code == 201, draft.text
    unavailable = planning["agent"].get(
        fiche_path(draft.json()).replace(".pdf", f".{extension}")
    )
    assert unavailable.status_code == 409
    assert unavailable.json()["code"] == "fiche_unavailable"


def test_fiche_keeps_returned_resubmission_in_initial_programming_cycle(planning):
    _partner, operation_type, project = references(planning)
    next_pta = post(
        planning["validator"],
        f"/api/v1/projects/{project['id']}/ptas/",
        {"year": 2028, "name": "PTA 2028"},
    )
    assert next_pta.status_code == 201, next_pta.text
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {**plan(operation_type), "request_key": str(uuid4())},
    ).json()
    first = post(
        planning["agent"],
        f"/api/v1/activities/{created['id']}/submissions/",
        {"expected_version": created["version"]},
    ).json()
    returned = post(
        planning["supervisor"],
        f"/api/v1/activities/{created['id']}/revisions/{first['id']}/decisions/",
        {
            "expected_version": first["activity_version"],
            "decision": "return",
            "reason": "Préciser le résultat attendu.",
        },
    ).json()
    detail = planning["agent"].get(f"/api/v1/activities/{created['id']}/").json()
    corrected = patch(
        planning["agent"],
        f"/api/v1/activities/{created['id']}",
        plan(
            operation_type,
            description="Planification initiale corrigée",
            expected_version=returned["activity_version"],
            tasks=[
                {key: value for key, value in row.items() if key != "position"}
                for row in detail["tasks"]
            ],
        ),
    ).json()
    second = post(
        planning["agent"],
        f"/api/v1/activities/{created['id']}/submissions/",
        {"expected_version": corrected["version"]},
    ).json()
    prevalidated = post(
        planning["supervisor"],
        f"/api/v1/activities/{created['id']}/revisions/{second['id']}/decisions/",
        {
            "expected_version": second["activity_version"],
            "decision": "prevalidate",
        },
    ).json()
    approved = post(
        planning["validator"],
        f"/api/v1/activities/{created['id']}/revisions/{second['id']}/decisions/",
        {
            "expected_version": prevalidated["activity_version"],
            "decision": "approve",
        },
    )
    assert approved.status_code == 201, approved.text

    content = re.sub(
        r"\s+", " ", pdf_text(planning["validator"].get(fiche_path(created)))
    )
    assert "Programmation corrigée et soumise" in content
    assert "Programmation approuvée" in content
    assert "Révision approuvée" not in content
    assert "Agent superviseur et prévalidateur" in content
    assert "Validateur définitif" in content


def test_fiche_keeps_historical_amounts_for_successive_amendments(planning):
    activity, operation_type = approved_activity(planning)

    for allocation in (350_000, 400_000):
        opened = open_amendment(planning, activity, f"Porter le budget à {allocation}.")
        operations = [
            {
                **{key: value for key, value in row.items() if key != "position"},
                "allocation": str(allocation - 200_000 if index == 0 else 200_000),
            }
            for index, row in enumerate(opened["tasks"])
        ]
        changed = patch(
            planning["agent"],
            f"/api/v1/activities/{activity['id']}",
            plan(
                operation_type,
                allocation=str(allocation),
                tasks=operations,
                expected_version=opened["version"],
            ),
        ).json()
        revision = post(
            planning["agent"],
            f"/api/v1/activities/{activity['id']}/submissions/",
            {"expected_version": changed["version"]},
        ).json()
        prevalidated = post(
            planning["supervisor"],
            f"/api/v1/activities/{activity['id']}/revisions/{revision['id']}/decisions/",
            {
                "expected_version": revision["activity_version"],
                "decision": "prevalidate",
            },
        ).json()
        approved = post(
            planning["validator"],
            f"/api/v1/activities/{activity['id']}/revisions/{revision['id']}/decisions/",
            {
                "expected_version": prevalidated["activity_version"],
                "decision": "approve",
            },
        )
        assert approved.status_code == 201, approved.text
        activity = planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()

    content = re.sub(
        r"\s+", " ", pdf_text(planning["validator"].get(fiche_path(activity)))
    )
    assert "Révision 2 · Montant autorisé : 350 000 F CFA" in content
    assert "Révision 3 · Montant autorisé : 400 000 F CFA" in content


def test_fiche_preserves_approved_baseline_and_unknown_spending(planning):
    approved, operation_type = approved_activity(planning)
    opened = open_amendment(planning, approved, "Adapter le contenu.")
    candidate = edit_amendment(
        planning,
        opened,
        operation_type,
        "CONTENU CANDIDAT NON APPROUVÉ",
    )

    response = planning["supervisor"].get(fiche_path(candidate))
    assert response.status_code == 200, response.text
    content = pdf_text(response)
    assert "Situation de l’activité" in content
    assert "Synthèse financière" in content
    assert "Tâches et dépenses" in content
    assert "CONTENU CANDIDAT NON APPROUVÉ" not in content
    assert "Montant dépensé" in content
    assert "Solde non dépensé" in content
    assert "Montant reversé (enregistré)" in content
    assert content.count("-") >= 3


def test_fiche_uses_approved_operation_type_during_pending_amendment(planning):
    approved, _operation_type = approved_activity(planning)
    candidate_type = post(
        planning["validator"],
        "/api/v1/task-categories/",
        {"label": "Type candidat non approuvé"},
    ).json()
    opened = open_amendment(planning, approved, "Changer le type d’opération.")
    changed = patch(
        planning["agent"],
        f"/api/v1/activities/{approved['id']}",
        plan(
            candidate_type,
            description="CONTENU CANDIDAT NON APPROUVÉ",
            allocation=approved["allocation"],
            tasks=[
                {
                    **{key: value for key, value in row.items() if key != "position"},
                    "type_id": candidate_type["id"],
                }
                for row in approved["tasks"]
            ],
            expected_version=opened["version"],
        ),
    )
    assert changed.status_code == 200, changed.text

    content = pdf_text(planning["supervisor"].get(fiche_path(approved)))
    for operation in approved["tasks"]:
        assert operation["name"] in content
    assert "Type candidat non approuvé" not in content


def test_fiche_renders_requested_amount_and_audit_reasons_in_french(planning):
    approved, operation_type = approved_activity(planning)
    open_reason = "Adapter le budget après vérification."
    opened = open_amendment(planning, approved, open_reason)
    candidate = edit_amendment(
        planning,
        opened,
        operation_type,
        "Contenu proposé pour correction.",
    )
    revision = post(
        planning["agent"],
        f"/api/v1/activities/{approved['id']}/submissions/",
        {"expected_version": candidate["version"]},
    ).json()
    prevalidated = post(
        planning["supervisor"],
        f"/api/v1/activities/{approved['id']}/revisions/{revision['id']}/decisions/",
        {
            "expected_version": revision["activity_version"],
            "decision": "prevalidate",
        },
    ).json()
    returned = post(
        planning["validator"],
        f"/api/v1/activities/{approved['id']}/revisions/{revision['id']}/decisions/",
        {
            "expected_version": prevalidated["activity_version"],
            "decision": "return",
            "reason": "Réviser le montant proposé.",
            "requested_amount": "350000",
        },
    )
    assert returned.status_code == 201, returned.text

    returned_content = re.sub(
        r"\s+", " ", pdf_text(planning["agent"].get(fiche_path(approved)))
    )
    assert "Montant demandé : 350 000 F CFA" in returned_content

    cancellation_reason = "Abandonner cette correction budgétaire."
    returned_activity = (
        planning["agent"].get(f"/api/v1/activities/{approved['id']}/").json()
    )
    cancelled = cancel_amendment(
        planning, returned_activity, reason=cancellation_reason
    )
    cancelled_content = re.sub(
        r"\s+", " ", pdf_text(planning["agent"].get(fiche_path(cancelled)))
    )
    assert open_reason in cancelled_content
    assert cancellation_reason in cancelled_content
    assert "Ouverture de modification" in cancelled_content
    assert "Annulation de modification" in cancelled_content
    assert "activity." not in cancelled_content


def test_fiche_renders_complementary_funding_decisions(planning):
    activity = increase(planning, approved_execution_activity(planning))
    request = submit_funding(planning, activity)
    prevalidated = decide_funding(
        planning, activity, request, "supervisor", "prevalidate"
    )
    assert prevalidated.status_code == 201, prevalidated.text

    content = re.sub(r"\s+", " ", pdf_text(planning["agent"].get(fiche_path(activity))))
    assert "Financement complémentaire de 20 000 F CFA" in content
    assert "20 000 F CFA" in content
    assert "Financement complémentaire Prévalidé" in content
    assert "Agent superviseur et prévalidateur" in content
    assert "Montant : 20 000 F CFA" in content


def test_fiche_renders_withdrawal_submission_reason(planning):
    approved, _operation_type = approved_activity(planning)
    enable_withdrawals(planning)
    withdrawal_reason = "Le programme annuel ne permet plus cette activité."
    response = post(
        planning["agent"],
        f"/api/v1/activities/{approved['id']}/withdrawals/",
        {
            "expected_version": approved["version"],
            "expected_approved_revision_id": approved["approved_revision_id"],
            "reason": withdrawal_reason,
        },
    )
    assert response.status_code == 201, response.text

    content = re.sub(r"\s+", " ", pdf_text(planning["agent"].get(fiche_path(approved))))
    assert withdrawal_reason in content


def test_fiche_renders_execution_corrections_and_financial_return(planning):
    activity = approved_execution_activity(planning, allocations=(100_000, 200_000))
    operation = activity["tasks"][0]
    recorded = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "90000",
            "progress": "100",
            "execution_completed": True,
            "execution_observation": "Première saisie.",
        },
    ).json()
    correction_reason = "Montant corrigé après contrôle."
    corrected = patch(
        planning["agent2"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": recorded["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "80000",
            "progress": "100",
            "execution_completed": True,
            "execution_observation": "Montant vérifié.",
            "correction_reason": correction_reason,
        },
    )
    assert corrected.status_code == 200, corrected.text
    correction_content = pdf_text(planning["validator"].get(fiche_path(activity)))
    assert "Réalisation corrigée" in correction_content
    assert "operation.execution_corrected" not in correction_content
    normalized = re.sub(r"\s+", " ", correction_content)
    assert correction_reason in normalized
    assert "Dépense finale : 90 000 F CFA → 80 000 F CFA" in normalized
    assert "Observation : Première saisie. → Montant vérifié." in normalized
    assert "terminé Oui → Oui" not in normalized
    assert "réalisé - → -" not in normalized

    second_operation = activity["tasks"][1]
    second_recorded = patch(
        planning["agent"],
        execution_path(activity, second_operation),
        {
            "action": "record",
            "expected_version": corrected.json()["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": second_operation["allocation"],
            "progress": "100",
            "execution_completed": True,
            "execution_observation": "Contrôle provisoire.",
        },
    ).json()
    cleared = patch(
        planning["agent2"],
        execution_path(activity, second_operation),
        {
            "action": "record",
            "expected_version": second_recorded["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": second_operation["allocation"],
            "progress": "100",
            "execution_completed": True,
            "execution_observation": "",
            "correction_reason": "Retirer l’observation devenue inutile.",
        },
    )
    assert cleared.status_code == 200, cleared.text
    cleared_content = re.sub(
        r"\s+", " ", pdf_text(planning["validator"].get(fiche_path(activity)))
    )
    assert "Observation supprimée : Contrôle provisoire." in cleared_content

    complete = finish_activity(planning)
    submitted = post(
        planning["agent"],
        collection(complete),
        {
            "expected_version": complete["version"],
            "expected_approved_revision_id": complete["approved_revision_id"],
            "amount": str(complete.get("spending_total") or 1),
        },
    ).json()
    return_reason = "Justifier les dépenses enregistrées."
    returned = post(
        planning["supervisor"],
        f"{collection(complete)}{submitted['id']}/decisions/",
        {
            "expected_version": submitted["activity_version"],
            "decision": "return",
            "reason": return_reason,
        },
    )
    assert returned.status_code == 201, returned.text
    financial_content = pdf_text(planning["agent"].get(fiche_path(complete)))
    financial_content = re.sub(r"\s+", " ", financial_content)
    assert "Retourné" in financial_content
    assert return_reason in financial_content
    assert "Annulation décaissement" not in financial_content


def test_fiche_explains_external_declaration_corrections(planning):
    now = datetime.now(ZoneInfo("Africa/Porto-Novo"))
    yesterday = now - timedelta(days=1)
    planning["auth"].clock = lambda: datetime.now(UTC) - timedelta(days=1)
    activity, _source, request, confirmation, confirmation_path = confirmed_virement(
        planning
    )
    confirmation_reason = "Date et note du virement corrigées."
    corrected_confirmation = post(
        planning["agent2"],
        confirmation_path + "corrections/",
        {
            "expected_version": confirmation["activity_version"],
            "transfer_date": "2026-10-28",
            "note": "Virement externe corrigé",
            "reason": confirmation_reason,
        },
    )
    assert corrected_confirmation.status_code == 201, corrected_confirmation.text
    cleared_confirmation = post(
        planning["agent2"],
        confirmation_path + "corrections/",
        {
            "expected_version": corrected_confirmation.json()["activity_version"],
            "transfer_date": "2026-10-28",
            "note": None,
            "reason": "Retirer la note erronée.",
        },
    )
    assert cleared_confirmation.status_code == 201, cleared_confirmation.text
    closed = post(
        planning["agent"],
        close_path(activity),
        {"expected_version": cleared_confirmation.json()["activity_version"]},
    )
    assert closed.status_code == 200, closed.text

    path = reversement_path(activity, request)
    approved = approve_reversement(planning, activity, closed.json()["version"])
    return_date = yesterday.date().isoformat()
    declared = post(
        planning["agent"],
        path,
        {
            "expected_version": approved["activity_version"],
            "return_date": return_date,
            "note": "Reversement initial",
        },
    )
    assert declared.status_code == 201, declared.text
    planning["auth"].clock = None
    reversement_reason = "Date et note du reversement corrigées."
    corrected_reversement = post(
        planning["agent2"],
        path + "corrections/",
        {
            "expected_version": declared.json()["activity_version"],
            "return_date": now.date().isoformat(),
            "note": "Reversement corrigé",
            "reason": reversement_reason,
        },
    )
    assert corrected_reversement.status_code == 201, corrected_reversement.text

    content = re.sub(
        r"\s+", " ", pdf_text(planning["validator"].get(fiche_path(activity)))
    )
    assert "Confirmation de virement corrigée" in content
    assert "Date effective : 27/10/2026 → 28/10/2026" in content
    assert "Note : Virement externe TEST → Virement externe corrigé" in content
    assert "Note supprimée : Virement externe corrigé" in content
    assert confirmation_reason in content
    assert "Déclaration de reversement corrigée" in content
    assert f"Date du reversement : {yesterday:%d/%m/%Y} → {now:%d/%m/%Y}" in content
    assert "Note : Reversement initial → Reversement corrigé" in content
    assert reversement_reason in content


def test_fiche_splits_valid_maximum_length_description(planning):
    _partner, operation_type, project = references(planning)
    next_pta = post(
        planning["validator"],
        f"/api/v1/projects/{project['id']}/ptas/",
        {"year": 2028, "name": "PTA 2028"},
    )
    assert next_pta.status_code == 201, next_pta.text
    description = "É" * 4000
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {
            **plan(operation_type, description=description),
            "request_key": str(uuid4()),
        },
    ).json()
    revision = post(
        planning["agent"],
        f"/api/v1/activities/{created['id']}/submissions/",
        {"expected_version": created["version"]},
    ).json()
    prevalidated = post(
        planning["supervisor"],
        f"/api/v1/activities/{created['id']}/revisions/{revision['id']}/decisions/",
        {"expected_version": revision["activity_version"], "decision": "prevalidate"},
    ).json()
    approved = post(
        planning["validator"],
        f"/api/v1/activities/{created['id']}/revisions/{revision['id']}/decisions/",
        {"expected_version": prevalidated["activity_version"], "decision": "approve"},
    )
    assert approved.status_code == 201, approved.text
    response = planning["agent"].get(fiche_path(created))
    assert response.status_code == 200, response.text
    assert len(PdfReader(BytesIO(response.content)).pages) > 1


def test_fiche_splits_valid_maximum_length_correction_history(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    recorded = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "100000",
            "progress": "100",
            "execution_completed": True,
            "execution_observation": "A" * 3990 + " OLD-END",
        },
    ).json()
    corrected = patch(
        planning["agent2"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": recorded["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "90000",
            "progress": "100",
            "execution_completed": True,
            "execution_observation": "B" * 3990 + " NEW-END",
            "correction_reason": "C" * 3987 + " REASON-END",
        },
    )
    assert corrected.status_code == 200, corrected.text
    response = planning["validator"].get(fiche_path(activity))
    assert response.status_code == 200, response.text
    content = " ".join(pdf_text(response).split())
    assert all(marker in content for marker in ("OLD-END", "NEW-END", "REASON-END"))


def test_openapi_describes_the_pdf_success_response(planning):
    contract = planning["agent"].get("/openapi.json").json()
    operation = contract["paths"]["/api/v1/activities/{identifier}/fiche.pdf"]["get"]
    assert "application/pdf" in operation["responses"]["200"]["content"]
    xlsx = contract["paths"]["/api/v1/activities/{identifier}/fiche.xlsx"]["get"]
    assert (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        in xlsx["responses"]["200"]["content"]
    )
    schemes = contract["components"]["securitySchemes"]
    assert schemes["LocalSession"]["name"] == "mjl_local"
    assert schemes["SecureSession"]["name"] == "__Host-mjl"
    assert {tuple(entry) for entry in operation["security"]} == {
        ("LocalSession",),
        ("SecureSession",),
    }


@pytest.mark.parametrize("extension", ["pdf", "xlsx"])
def test_failed_render_rolls_back_generation_audit(planning, monkeypatch, extension):
    activity = approved_execution_activity(planning)

    def fail(_data):
        raise RuntimeError("synthetic render failure")

    from app.controllers import activity_fiche as controller

    monkeypatch.setattr(
        fiche if extension == "pdf" else controller,
        "render_fiche" if extension == "pdf" else "workbook_artifact",
        fail,
    )
    response = planning["agent"].get(
        fiche_path(activity).replace(".pdf", f".{extension}")
    )
    assert response.status_code == 500
    assert response.json()["code"] == "service_unavailable"
    assert response.headers["cache-control"] == "no-store"
    with Session(planning["auth"].engine) as db:
        assert (
            db.scalar(
                select(Audit.id).where(
                    Audit.action == "activity.fiche_generated",
                    Audit.target == activity["id"],
                )
            )
            is None
        )


@pytest.mark.parametrize("extension", ["pdf", "xlsx"])
def test_failed_fiche_audit_prevents_delivery(planning, extension):
    from sqlalchemy import event
    from sqlalchemy.exc import OperationalError

    activity = approved_execution_activity(planning)
    engine = planning["auth"].engine

    def reject(_connection, _cursor, statement, parameters, _context, _many):
        if "INSERT INTO auth_audit" in statement and "activity.fiche_generated" in str(
            parameters
        ):
            raise OperationalError(statement, parameters, Exception("synthetic"))

    event.listen(engine, "before_cursor_execute", reject)
    try:
        response = planning["agent"].get(
            fiche_path(activity).replace(".pdf", f".{extension}")
        )
    finally:
        event.remove(engine, "before_cursor_execute", reject)
    assert response.status_code == 503
    with Session(engine) as db:
        assert (
            db.scalar(
                select(Audit.id).where(
                    Audit.action == "activity.fiche_generated",
                    Audit.target == activity["id"],
                )
            )
            is None
        )


def test_custom_reviewer_role_is_readable_in_history_and_exports(planning, auth_env):
    from sqlalchemy import text

    from tests.planning.test_planning import login_existing

    admin_client, reviewer = planning["admin"], planning["supervisor"]
    source = admin_client.get("/api/v1/access/roles/AGENT_VERIFICATEUR/").json()
    role = post(
        admin_client,
        "/api/v1/access/roles/",
        {
            "name": "Contrôle des programmes",
            "source_id": source["id"],
            "source_version": source["version"],
            "permissions": source["permissions"],
        },
    )
    assert role.status_code == 201, role.text
    role = role.json()
    user_id = reviewer.get("/api/v1/auth/session").json()["user"]["id"]
    user = next(
        u
        for u in admin_client.get("/api/v1/access/users").json()["items"]
        if u["id"] == user_id
    )
    assigned = patch(
        admin_client,
        f"/api/v1/access/users/{user_id}",
        {
            "expected_version": user["version"],
            "role": role["id"],
        },
    )
    assert assigned.status_code == 200, assigned.text
    with planning["auth"].engine.begin() as db:
        db.execute(
            text(
                "UPDATE auth_otp SET sent_at=sent_at-interval '2 minutes' "
                "WHERE user_id=:id"
            ),
            {"id": user_id},
        )
    assert reviewer.get("/api/v1/auth/session").status_code == 401
    login_existing(reviewer, auth_env.mailbox, "supervisor@example.test")
    activity, _ = approved_activity(planning)
    content = pdf_text(planning["agent"].get(fiche_path(activity)))
    assert "Contrôle des programmes" in content
    assert role["id"] not in content
    from app.audit.presentation import projected_rows

    with Session(planning["auth"].engine) as db:
        events = list(db.scalars(select(Audit).where(Audit.actor == user_id)))
        history = projected_rows(db, events, include_actor_role=True)
        assert any(e["actor"]["role"] == "Contrôle des programmes" for e in history)
