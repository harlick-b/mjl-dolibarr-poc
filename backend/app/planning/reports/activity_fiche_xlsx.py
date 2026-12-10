from __future__ import annotations

from datetime import date, datetime
from io import BytesIO
from typing import Any
from zoneinfo import ZoneInfo

from reportlab.pdfbase.pdfmetrics import stringWidth  # type: ignore[import-untyped]
from xlsxwriter import Workbook  # type: ignore[import-untyped]

from app.core.branding import APP_NAME
from app.planning.reports.activity_fiche_pdf import _register_fonts

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
COLUMN_POINTS = 155
PAGE_POINTS = 490  # Landscape A4, excluding margins and footer clearance.


def _lines(value: object, columns: int = 1) -> list[str]:
    """Wrap with the workbook font, retaining explicit breaks and long tokens."""
    result = []
    width = columns * COLUMN_POINTS - 16
    for original in str(value if value is not None else "").split("\n"):
        line = original
        while stringWidth(line, "DejaVuSans", 10) > width:
            end = 1
            while (
                end < len(line)
                and stringWidth(line[: end + 1], "DejaVuSans", 10) <= width
            ):
                end += 1
            boundary = line.rfind(" ", 0, end + 1)
            if boundary > 0:
                end = boundary + 1
            result.append(line[:end])
            line = line[end:]
        result.append(line)
    return result


def _display_date(value: object | None) -> str:
    if value in (None, ""):
        return "-"
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    else:
        raw = str(value)
        if len(raw) == 10:
            try:
                return date.fromisoformat(raw).strftime("%d/%m/%Y")
            except ValueError:
                pass
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return str(value)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(ZoneInfo("Africa/Porto-Novo"))
    return parsed.strftime("%d/%m/%Y à %H:%M")


def workbook_artifact(fiche: dict[str, Any]) -> bytes:
    _register_fonts()
    output = BytesIO()
    with Workbook(
        output,
        {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False},
    ) as workbook:
        workbook.formats[0].set_font_name("DejaVu Sans")
        workbook.formats[0].set_font_size(10)
        workbook.set_properties(
            {"title": f"Fiche {fiche['reference']}", "author": APP_NAME}
        )
        sheet = workbook.add_worksheet("Fiche récapitulative")
        sheet.set_paper(9)
        sheet.set_landscape()
        sheet.set_margins(0.5, 0.5, 0.7, 0.6)
        sheet.set_print_scale(100)
        sheet.set_column("A:D", 30)
        sheet.set_default_row(20)
        sheet.set_header("&L" + APP_NAME)
        generated = fiche.get("generated_at")
        stamp = ""
        if generated:
            parsed = datetime.fromisoformat(str(generated).replace("Z", "+00:00"))
            stamp = parsed.astimezone(ZoneInfo("Africa/Porto-Novo")).strftime(
                "%d/%m/%Y à %H:%M"
            )
        sheet.set_footer(f"&LÉdité le {stamp}&RPage &P/&N")
        base = {
            "font_name": "DejaVu Sans",
            "font_size": 10,
            "text_wrap": True,
            "valign": "top",
        }
        text = workbook.add_format(base)
        number = workbook.add_format({**base, "num_format": '#,##0" F CFA"'})
        section = workbook.add_format(
            {**base, "bold": True, "bg_color": "#f3f7f9", "font_color": "#16324f"}
        )
        signature = workbook.add_format({**base, "border": 1})
        row = 0
        used = 0.0
        breaks: list[int] = []

        def reserve(height: float) -> None:
            nonlocal used
            if used and used + height > PAGE_POINTS:
                breaks.append(row)
                used = 0
            sheet.set_row(row, height)
            used += height

        def emit(
            cells: list[tuple[int, int, object]],
            *,
            money: bool = False,
            style: Any = None,
        ) -> None:
            nonlocal row
            amounts = [
                str(value)
                if money
                and span == 1
                and value is not None
                and str(value).removeprefix("-").isdigit()
                else None
                for _, span, value in cells
            ]
            # Measure display text, but never insert layout breaks into money.
            wrapped = [
                _lines(f"{amount} F CFA" if amount is not None else value, span)
                for (_, span, value), amount in zip(cells, amounts, strict=True)
            ]
            # Bounded rows avoid Excel's row-height limit and permit page breaks.
            for offset in range(0, max(map(len, wrapped)), 12):
                pieces = [lines[offset : offset + 12] for lines in wrapped]
                reserve(max(20, max(map(len, pieces)) * 14 + 6))
                for (col, span, _value), lines, amount in zip(
                    cells, pieces, amounts, strict=True
                ):
                    rendered = "\n".join(lines)
                    fmt = style or text
                    if amount is not None:
                        if offset:
                            sheet.write_blank(row, col, None, text)
                        elif len(amount.removeprefix("-")) <= 15:
                            sheet.write_number(row, col, int(amount), number)
                        else:
                            sheet.write_string(row, col, f"{amount} F CFA", text)
                    elif span > 1:
                        sheet.merge_range(row, col, row, col + span - 1, rendered, fmt)
                    else:
                        sheet.write_string(row, col, rendered, fmt)
                row += 1

        def heading(title: str) -> None:
            nonlocal used
            if used and used + 194 > PAGE_POINTS:
                breaks.append(row)
                used = 0
            emit([(0, 4, title)], style=section)

        heading("FICHE DE SUIVI ADMINISTRATIF ET FINANCIER")
        emit(
            [
                (0, 1, "Référence"),
                (1, 1, fiche["reference"]),
                (2, 1, "Version"),
                (3, 1, str(fiche["version"]).upper()),
            ]
        )
        heading("01 - Situation de l’activité")
        for label, value in (
            ("Activité", fiche["name"]),
            ("Contexte", fiche["subtitle"]),
            ("Programmation", fiche["programming"]),
            ("Réalisation", fiche["realization"]),
            (
                "Période",
                f"{_display_date(fiche['period_start'])} - "
                f"{_display_date(fiche['period_end'])}",
            ),
        ):
            emit([(0, 1, label), (1, 3, value)])
        heading("02 - Synthèse financière")
        for label, key in (
            ("Budget prévisionnel", "budget"),
            ("Montant autorisé", "authorized"),
            ("Montant dépensé", "spent"),
            ("Solde non dépensé", "balance"),
            ("Montant reversé", "returned"),
        ):
            emit([(0, 1, label), (1, 1, fiche[key])], money=True)
        heading("03 - Tâches et dépenses")
        emit(
            [(0, 2, "Tâche / Sous-tâche"), (2, 1, "Autorisé"), (3, 1, "Dépensé")],
            style=section,
        )
        for task in fiche["operations"]:
            emit(
                [
                    (0, 2, task["name"]),
                    (2, 1, task["authorized"]),
                    (3, 1, task["spent"]),
                ],
                money=True,
            )
            for child in task.get("subtasks", []):
                emit(
                    [
                        (0, 2, child["name"]),
                        (2, 1, child.get("allocation")),
                        (3, 1, child.get("final_spending")),
                    ],
                    money=True,
                )
        heading("04 - Demandes de financement")
        for request in fiche["requests"] or [
            {"date": None, "label": "Aucune demande enregistrée.", "state": ""}
        ]:
            emit(
                [
                    (0, 1, _display_date(request["date"])),
                    (1, 2, request["label"]),
                    (3, 1, request["state"]),
                ]
            )
        heading("05 - Événements significatifs")
        for event in fiche["events"] or [
            {"date": None, "title": "Aucun événement enregistré.", "detail": ""}
        ]:
            emit(
                [
                    (0, 1, _display_date(event["date"])),
                    (1, 1, event["title"]),
                    (2, 2, event["detail"]),
                ]
            )
        if fiche["documents"]:
            heading("06 - Pièces justificatives")
            for document in fiche["documents"]:
                emit([(0, 2, document["name"]), (2, 2, document.get("detail"))])

        roles = ("Agent de saisie", "Superviseur", "Validateur")
        names = [
            "\n".join(_lines(fiche.get("signatories", {}).get(role))) for role in roles
        ]
        name_height = max(20, max(name.count("\n") + 1 for name in names) * 14 + 6)
        block_height = 20 + 20 + 108 + name_height
        if used + block_height > PAGE_POINTS:
            breaks.append(row)
            used = 0
        gap = PAGE_POINTS - used - block_height
        if gap >= 1:
            sheet.set_row(row, gap)
            row += 1
        sheet.merge_range(row, 0, row, 3, "Signatures", section)
        sheet.set_row(row, 20)
        for col, role in enumerate(roles):
            sheet.write_string(row + 1, col, role, signature)
            sheet.write_blank(row + 2, col, None, signature)
            sheet.write_string(row + 3, col, names[col], signature)
        sheet.set_row(row + 1, 20)
        sheet.set_row(row + 2, 108)
        sheet.set_row(row + 3, name_height)
        sheet.print_area(0, 0, row + 3, 3)
        sheet.set_h_pagebreaks(breaks)
    return output.getvalue()
