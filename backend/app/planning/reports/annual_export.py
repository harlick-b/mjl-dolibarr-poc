from __future__ import annotations

import csv
from io import StringIO
from typing import Any

from app.planning.core.models import (
    AnnualPTA,
    Partner,
    Project,
)

CSV_COLUMNS = (
    ("Identifiant activité", "id"),
    ("Référence activité", "reference"),
    ("Nom activité", "name"),
    ("Début approuvé", "start"),
    ("Fin approuvée", "end"),
    ("État actuel", "state"),
    ("Allocation approuvée XOF", "allocation"),
    ("Dépense finale XOF", "spending"),
    ("Virement externe confirmé XOF", "confirmation_amount"),
    ("Date du virement externe", "confirmation_date"),
    ("Reversement requis XOF", "reversement_required"),
    ("Reversement déclaré XOF", "reversement_amount"),
    ("Date du reversement", "reversement_date"),
    ("Date de clôture UTC", "closed_at"),
)


def csv_cell(value: object | None) -> str:
    result = "" if value is None else str(value)
    if result.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + result
    return result


def rate(numerator: int, denominator: int) -> str:
    if denominator == 0:
        return "Non calculable"
    tenths = (numerator * 1000 + denominator // 2) // denominator
    whole, decimal = divmod(tenths, 10)
    return f"{whole}{f',{decimal}' if decimal else ''} %"


def export_metadata(
    *,
    export_id: str,
    generated_at: str,
    actor_email: str,
    partner: Partner,
    project: Project,
    pta: AnnualPTA,
    metrics: dict[str, Any],
    rows: list[dict[str, Any]],
) -> tuple[tuple[str, object], ...]:
    physical = metrics["physical"]
    financial = metrics["financial"]
    return (
        ("Identifiant export", export_id),
        ("Généré par", actor_email),
        ("Date de génération UTC", generated_at),
        ("Données capturées UTC", metrics["as_of"]),
        ("Partenaire", partner.name),
        ("Référence projet", project.reference),
        ("Projet", project.name),
        ("Identifiant PTA", pta.id),
        ("Exercice", pta.year),
        ("Activités clôturées", physical["closed_activities"]),
        ("Activités approuvées", physical["approved_activities"]),
        (
            "Exécution physique",
            rate(physical["closed_activities"], physical["approved_activities"]),
        ),
        ("Dépenses finales clôturées XOF", financial["closed_spending"]),
        ("Allocation approuvée XOF", financial["approved_allocation"]),
        (
            "Exécution financière",
            rate(
                int(financial["closed_spending"]),
                int(financial["approved_allocation"]),
            ),
        ),
    )


def artifact(
    metadata: tuple[tuple[str, object], ...], rows: list[dict[str, Any]]
) -> bytes:
    output = StringIO(newline="")
    writer = csv.writer(output, delimiter=";", lineterminator="\r\n")
    writer.writerows((csv_cell(key), csv_cell(value)) for key, value in metadata)
    writer.writerow(())
    writer.writerow(label for label, _key in CSV_COLUMNS)
    for row in rows:
        writer.writerow(csv_cell(row[key]) for _label, key in CSV_COLUMNS)
    return ("\ufeff" + output.getvalue()).encode("utf-8")
