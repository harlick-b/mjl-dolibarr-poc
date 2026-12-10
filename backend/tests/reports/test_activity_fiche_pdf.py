import re
from datetime import datetime
from io import BytesIO
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest
from pypdf import PdfReader

from app.planning.reports.activity_fiche_pdf import (
    render_activity_fiche,
    task_fiche_label,
)
from app.planning.reports.activity_fiche_xlsx import workbook_artifact


def test_fiche_progress_rounds_without_showing_incomplete_work_as_complete():
    assert task_fiche_label({"name": "Préparation", "progress": "37.50"}) == (
        "Préparation · Avancement : 38 %"
    )
    assert task_fiche_label({"name": "Finalisation", "progress": "99.99"}) == (
        "Finalisation · Avancement : 99 %"
    )


def test_shared_fiche_template_continues_dynamic_content_and_numbers_pages():
    fiche = {
        "reference": "ACT-2026-001",
        "name": "Activité avec un contenu assez long pour vérifier la pagination",
        "subtitle": "Projet test / PTA 2026 / Partenaire : Partenaire test",
        "version": "interne",
        "programming": "Approuvée",
        "realization": "Validée",
        "period_start": "2026-01-01",
        "period_end": "2026-12-31",
        "budget": "9223372036854775807",
        "authorized": "9223372036854775807",
        "spent": "200000",
        "balance": "100000",
        "returned": "100000",
        "operations": [
            {
                "name": f"Opération {index} - description accentuée et détaillée",
                "authorized": "10000",
                "spent": "8000",
            }
            for index in range(30)
        ],
        "requests": [
            {
                "date": datetime.fromisoformat("2026-04-01T09:00:00+00:00"),
                "label": f"Demande financière {index}",
                "state": "Autorisée",
            }
            for index in range(15)
        ],
        "events": [
            {
                "date": "2026-05-01T10:00:00+00:00",
                "title": f"Événement administratif {index}",
                "detail": "Motif conservé dans la chronologie. " * 5,
            }
            for index in range(35)
        ],
        "documents": [
            {"name": f"Pièce justificative {index}.pdf", "detail": "01/06/2026"}
            for index in range(18)
        ],
        "generated_at": "2026-11-12T14:30:00+00:00",
    }

    document = render_activity_fiche(fiche)
    reader = PdfReader(BytesIO(document))
    assert reader.metadata.author == "SIGRE"
    assert len(reader.pages) >= 4
    extracted = [page.extract_text() or "" for page in reader.pages]
    assert "01" in extracted[0]
    assert "Situation de l’activité" in extracted[0]
    assert any("Événement administratif 34" in page for page in extracted)
    assert any("Pièce justificative 17.pdf" in page for page in extracted)
    normalized = re.sub(r"\s+", " ", " ".join(extracted))
    assert "01 avr." in normalized
    assert "01 mai" in normalized
    assert "apr." not in normalized
    assert "9 223 372 036 854 775 807 F CFA" in normalized
    total = len(reader.pages)
    for number, page in enumerate(extracted, start=1):
        assert f"{number}/{total}" in page
        assert "SIGRE / Fiche de suivi administratif et financier" in page
        if number > 1:
            assert "ACT-2026-001 / INTERNE" in page


def test_internal_fiche_omits_empty_documents_and_includes_signatures():
    fiche = {
        "reference": "ACT-2026-002",
        "name": "Activité",
        "subtitle": "Projet / PTA / Partenaire",
        "version": "interne",
        "programming": "Approuvée",
        "realization": "Validée",
        "period_start": "2026-01-01",
        "period_end": "2026-12-31",
        "budget": "100",
        "authorized": "100",
        "spent": "0",
        "balance": "100",
        "returned": None,
        "operations": [],
        "requests": [],
        "events": [],
        "documents": [],
        "signatories": {
            "Agent de saisie": "Agent Exemple",
            "Superviseur": "Superviseur Exemple",
            "Validateur": "Validateur Exemple",
        },
        "generated_at": "2026-11-12T14:30:00+00:00",
    }
    document = render_activity_fiche(fiche)
    extracted = " ".join(
        (page.extract_text() or "") for page in PdfReader(BytesIO(document)).pages
    )
    assert "Pièces justificatives" not in extracted
    assert "Signatures" not in extracted
    assert "Agent Exemple" in extracted
    assert "Superviseur Exemple" in extracted
    assert "Validateur Exemple" in extracted
    last_page = PdfReader(BytesIO(document)).pages[-1].extract_text()
    assert all(
        value in last_page
        for value in (
            "Agent de saisie",
            "Superviseur",
            "Validateur",
            "Agent Exemple",
            "Superviseur Exemple",
            "Validateur Exemple",
        )
    )


@pytest.mark.parametrize("request_count", [0, 2, 4, 8])
def test_short_fiche_keeps_chronology_with_its_first_event(request_count):
    fiche = {
        "reference": "ACT-2026-006",
        "name": "Activité courte",
        "subtitle": "Projet / PTA / Partenaire",
        "version": "interne",
        "programming": "Approuvée",
        "realization": "En cours",
        "period_start": "2026-01-01",
        "period_end": "2026-12-31",
        "budget": "100",
        "authorized": "100",
        "spent": "0",
        "balance": "100",
        "returned": None,
        "operations": [],
        "requests": [
            {"date": "2026-01-01", "label": f"Demande {i}", "state": "Autorisée"}
            for i in range(request_count)
        ],
        "events": [{"date": "2026-01-01", "title": "Création", "detail": ""}],
        "documents": [],
        "signatories": {
            "Agent de saisie": "Agent Exemple",
            "Superviseur": "Superviseur Exemple",
            "Validateur": "Validateur Exemple",
        },
        "generated_at": "2026-11-12T14:30:00+00:00",
    }
    pages = PdfReader(BytesIO(render_activity_fiche(fiche))).pages
    text = [page.extract_text() or "" for page in pages]
    if request_count == 0:
        assert "Chronologie de l’activité" in text[0]
    chronology_page = next(page for page in text if "Chronologie de l’activité" in page)
    assert "Événements significatifs" in chronology_page
    assert "Création" in chronology_page


def test_internal_fiche_xlsx_is_a_workbook_with_literal_text():
    content = workbook_artifact(
        {
            "reference": "ACT-2026-003",
            "name": "=Ne pas calculer",
            "subtitle": "Projet",
            "version": "interne",
            "programming": "Approuvée",
            "realization": "Validée",
            "period_start": "2026-01-01",
            "period_end": "2026-12-31",
            "budget": "9223372036854775807",
            "authorized": "100",
            "spent": None,
            "balance": "-100",
            "returned": None,
            "operations": [
                {
                    "name": task_fiche_label(
                        {
                            "name": "Préparation",
                            "planned_start": "2026-02-01",
                            "planned_end": "2026-03-31",
                        }
                    ),
                    "authorized": "100",
                    "spent": "0",
                }
            ],
            "requests": [],
            "events": [],
            "documents": [],
            "signatories": {},
        }
    )
    assert content[:2] == b"PK"
    with ZipFile(BytesIO(content)) as archive:
        sheet = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        namespace = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        assert sheet.findall(".//x:f", namespace) == []
        strings = " ".join(
            ElementTree.fromstring(archive.read("xl/sharedStrings.xml")).itertext()
        )
        assert "01/01/2026 - 31/12/2026" in strings
        assert "01/02/2026 au 31/03/2026" in strings
        assert "2026-01-01" not in strings
        assert "2026-02-01" not in strings
        assert "=Ne pas calculer" in strings
        assert "9223372036854775807 F CFA" in strings
        negative = next(
            cell
            for cell in sheet.findall(".//x:c", namespace)
            if cell.findtext("x:v", namespaces=namespace) == "-100"
        )
        assert negative.get("t") != "s"
        styles = ElementTree.fromstring(archive.read("xl/styles.xml"))
        formats = styles.find("x:cellXfs", namespace)
        format_id = formats[int(negative.get("s"))].get("numFmtId")
        assert any(
            fmt.get("numFmtId") == format_id and "F CFA" in fmt.get("formatCode", "")
            for fmt in styles.findall("x:numFmts/x:numFmt", namespace)
        )
        assert "Pièces justificatives" not in strings
        assert all(
            role in strings for role in ("Agent de saisie", "Superviseur", "Validateur")
        )


def test_fiche_keeps_many_subtasks_readable_across_pages():
    fiche = {
        "reference": "ACT-2026-004",
        "name": "Activité avec beaucoup de sous-tâches",
        "subtitle": "Projet",
        "version": "interne",
        "programming": "Approuvée",
        "realization": "En cours",
        "period_start": "2026-01-01",
        "period_end": "2026-12-31",
        "budget": "100000",
        "authorized": "100000",
        "spent": "0",
        "balance": "100000",
        "returned": None,
        "operations": [
            {
                "name": "X\n" * 79 + "X",
                "authorized": "100000",
                "spent": "0",
                "subtasks": [
                    {
                        "name": f"Sous-tâche {index} - détail suffisamment long",
                        "allocation": "1000",
                        "final_spending": "0",
                    }
                    for index in range(100)
                ],
            }
        ],
        "requests": [],
        "events": [],
        "documents": [],
        "signatories": {},
        "generated_at": "2026-11-12T14:30:00+00:00",
    }
    pages = PdfReader(BytesIO(render_activity_fiche(fiche))).pages
    extracted = " ".join(page.extract_text() or "" for page in pages)
    assert len(pages) > 1
    assert "Sous-tâche 0" in extracted
    assert "Sous-tâche 99" in extracted


def test_xlsx_sizes_long_merged_detail_rows_and_uses_generation_time():
    content = workbook_artifact(
        {
            "reference": "ACT-2026-005",
            "name": "Activité",
            "subtitle": "Projet",
            "version": "interne",
            "programming": "Approuvée",
            "realization": "Validée",
            "period_start": "2026-01-01",
            "period_end": "2026-12-31",
            "budget": "100",
            "authorized": "100",
            "spent": "0",
            "balance": "100",
            "returned": None,
            "operations": [],
            "requests": [
                {
                    "date": "2026-01-02",
                    "label": "Demande de test",
                    "state": "Autorisée",
                }
            ],
            "events": [
                {
                    "date": "2026-01-01T14:06:04.099304+00:00",
                    "title": "Événement",
                    "detail": "Ligne conservée\n" * 30 + "Dernière ligne",
                }
            ],
            "documents": [],
            "signatories": {},
            "generated_at": "2026-11-12T14:30:00+00:00",
        }
    )
    with ZipFile(BytesIO(content)) as archive:
        sheet = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        namespace = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        strings = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
        values = ["".join(node.itertext()) for node in strings]
        detail_rows = []
        for row in sheet.findall(".//x:row", namespace):
            for cell in row.findall("x:c", namespace):
                if cell.get("t") == "s":
                    value = values[int(cell.find("x:v", namespace).text)]
                    if "Ligne conservée" in value:
                        detail_rows.append(row)
                        assert float(row.attrib["ht"]) >= 14 * (value.count("\n") + 1)
        assert detail_rows
        xml = b"".join(
            archive.read(name) for name in archive.namelist() if name.endswith(".xml")
        )
        assert b"01/01/2026 \xc3\xa0 15:06" in xml
        assert b"02/01/2026" in xml
        assert b"12/11/2026 \xc3\xa0 15:30" in xml
