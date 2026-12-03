from __future__ import annotations

from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from html import escape
from io import BytesIO
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from reportlab.lib import colors  # type: ignore[import-untyped]
from reportlab.lib.enums import TA_RIGHT  # type: ignore[import-untyped]
from reportlab.lib.pagesizes import A4  # type: ignore[import-untyped]
from reportlab.lib.styles import ParagraphStyle  # type: ignore[import-untyped]
from reportlab.pdfbase import pdfmetrics  # type: ignore[import-untyped]
from reportlab.pdfbase.ttfonts import TTFont  # type: ignore[import-untyped]
from reportlab.pdfgen import canvas  # type: ignore[import-untyped]
from reportlab.platypus import (  # type: ignore[import-untyped]
    BaseDocTemplate,
    CondPageBreak,
    Flowable,
    Frame,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from app.core.branding import APP_NAME


def _planned_date(value: object) -> str:
    try:
        return date.fromisoformat(str(value)).strftime("%d/%m/%Y")
    except ValueError:
        return str(value)


def task_fiche_label(task: dict[str, Any]) -> str:
    label = str(task.get("name") or "")
    if task.get("progress") is not None:
        label += f" · Avancement : {_progress(task['progress'])} %"
    dates = [task.get("planned_start"), task.get("planned_end")]
    if all(dates):
        label += f" · {_planned_date(dates[0])} au {_planned_date(dates[1])}"
    children = task.get("subtasks")
    if not isinstance(children, list) or not children:
        return label
    child_labels = []
    for child in children:
        if not isinstance(child, dict):
            continue
        detail = f"{child.get('name') or ''} ({_xof(child.get('allocation'))}"
        if child.get("weight") is not None:
            detail += f", {child['weight']} %"
        if child.get("progress") is not None:
            detail += f", avancement {_progress(child['progress'])} %"
        if child.get("planned_start") and child.get("planned_end"):
            detail += (
                f", {_planned_date(child['planned_start'])}"
                f" au {_planned_date(child['planned_end'])}"
            )
        if child.get("final_spending") is not None:
            detail += f", dépensé {_xof(child['final_spending'])}"
        child_labels.append(detail + ")")
    return label + (
        " · Sous-tâches : " + "; ".join(child_labels) if child_labels else ""
    )


NAVY = colors.HexColor("#16324F")
BODY = colors.HexColor("#202529")
MUTED = colors.HexColor("#5C6870")
GREEN = colors.HexColor("#246A58")
RULE = colors.HexColor("#DBE2E8")
PALE = colors.HexColor("#F3F7F9")
WHITE = colors.white
PAGE_WIDTH, PAGE_HEIGHT = A4
LEFT = 48
RIGHT = 48
CONTENT_WIDTH = PAGE_WIDTH - LEFT - RIGHT
CONTENT_BOTTOM = 64
FONT_DIR = Path(__file__).with_name("fonts")


def _register_fonts() -> None:
    if "DejaVuSans" in pdfmetrics.getRegisteredFontNames():
        return
    pdfmetrics.registerFont(TTFont("DejaVuSans", FONT_DIR / "DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", FONT_DIR / "DejaVuSans-Bold.ttf"))


def _safe(value: object | None) -> str:
    return "-" if value in (None, "") else escape(str(value)).replace("\n", "<br/>")


def _xof(value: object | None, *, suffix: bool = True) -> str:
    if value is None:
        return "-"
    rendered = f"{int(str(value)):,}".replace(",", " ")
    return f"{rendered} F CFA" if suffix else rendered


def _progress(value: object) -> str:
    try:
        exact = Decimal(str(value))
    except InvalidOperation:
        return str(value)
    rounded = int(exact.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if exact < 100 and rounded >= 100:
        rounded = 99
    return str(rounded)


def _day(value: object | None) -> str:
    if not value:
        return "-"
    try:
        parsed = (
            value
            if isinstance(value, datetime)
            else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        )
    except ValueError:
        return _safe(value)
    months = (
        "jan.",
        "fév.",
        "mars",
        "avr.",
        "mai",
        "juin",
        "juil.",
        "août",
        "sept.",
        "oct.",
        "nov.",
        "déc.",
    )
    return f"{parsed.day:02d} {months[parsed.month - 1]} {parsed.year}"


def _short_day(value: object | None) -> str:
    rendered = _day(value)
    parts = rendered.split()
    return " ".join(parts[:2]) if len(parts) >= 2 else rendered


def _chunks(value: object | None, size: int = 160) -> list[str]:
    # Paragraph/Table splitting measures rendered lines, including explicit breaks.
    return [str(value or "")]


class _NumberedCanvas(canvas.Canvas):  # type: ignore[misc]
    def __init__(self, *args: Any, fiche: dict[str, Any], **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._fiche = fiche
        self._states: list[dict[str, Any]] = []

    def showPage(self) -> None:  # noqa: N802 - ReportLab API
        self._states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        total = len(self._states)
        for state in self._states:
            self.__dict__.update(state)
            self._footer(total)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def _footer(self, total: int) -> None:
        self.saveState()
        self.setStrokeColor(RULE)
        self.setLineWidth(0.5)
        self.line(LEFT, 48, PAGE_WIDTH - RIGHT, 48)
        self.setFont("DejaVuSans", 6.5)
        self.setFillColor(NAVY)
        self.drawString(
            LEFT, 35, f"{APP_NAME} / Fiche de suivi administratif et financier"
        )
        generated = self._fiche["generated_at"]
        if isinstance(generated, str):
            generated = datetime.fromisoformat(generated.replace("Z", "+00:00"))
        stamp = generated.astimezone(ZoneInfo("Africa/Porto-Novo")).strftime(
            "Édité le %d/%m/%Y à %H:%M"
        )
        self.drawRightString(
            PAGE_WIDTH - RIGHT, 35, f"{stamp}  |  {self._pageNumber}/{total}"
        )
        self.restoreState()


class _BottomSpacer(Flowable):  # type: ignore[misc]
    def __init__(self, block_height: float) -> None:
        super().__init__()
        self.block_height = block_height

    def wrap(self, avail_width: float, avail_height: float) -> tuple[float, float]:
        return 0, max(0, avail_height - self.block_height)

    def draw(self) -> None:
        return None


def render_activity_fiche(fiche: dict[str, Any]) -> bytes:
    """Render the shared internal/Partner template from an audience-safe projection."""
    _register_fonts()
    buffer = BytesIO()
    body = ParagraphStyle(
        "body", fontName="DejaVuSans", fontSize=8, leading=11, textColor=BODY
    )
    small = ParagraphStyle(
        "small", parent=body, fontSize=8, leading=10, textColor=MUTED
    )
    label = ParagraphStyle(
        "label",
        parent=body,
        fontName="DejaVuSans-Bold",
        fontSize=7,
        leading=9,
        textColor=MUTED,
        splitLongWords=0,
    )
    label_right = ParagraphStyle("label-right", parent=label, alignment=TA_RIGHT)
    value = ParagraphStyle(
        "value",
        parent=body,
        fontName="DejaVuSans-Bold",
        fontSize=10.5,
        leading=13,
        textColor=NAVY,
    )
    activity_name = ParagraphStyle(
        "activity-name",
        parent=value,
        fontSize=12,
        leading=14,
    )
    financial_label = ParagraphStyle(
        "financial-label",
        parent=body,
        fontName="DejaVuSans",
        fontSize=8,
        leading=10,
        textColor=MUTED,
    )
    title = ParagraphStyle(
        "title",
        parent=body,
        fontName="DejaVuSans-Bold",
        fontSize=16,
        leading=19,
        spaceAfter=14,
        textColor=NAVY,
    )
    chronology_title = ParagraphStyle(
        "chronology-title", parent=title, fontSize=17, leading=21
    )
    event_title = ParagraphStyle(
        "event-title",
        parent=body,
        fontName="DejaVuSans-Bold",
        fontSize=9,
        leading=11,
        textColor=NAVY,
    )
    section_title = ParagraphStyle(
        "section-title",
        parent=event_title,
        fontSize=11,
        leading=13,
    )
    request_title = ParagraphStyle(
        "request-title",
        parent=event_title,
        fontSize=8.1,
        leading=10,
    )
    event_detail = ParagraphStyle(
        "event-detail",
        parent=small,
        leftIndent=CONTENT_WIDTH * 0.28,
        spaceBefore=3,
    )
    right = ParagraphStyle("right", parent=body, alignment=TA_RIGHT, textColor=NAVY)
    green_value = ParagraphStyle("green-value", parent=value, textColor=GREEN)
    green_right = ParagraphStyle(
        "green-right",
        parent=right,
        fontName="DejaVuSans-Bold",
        fontSize=8.1,
        textColor=GREEN,
    )
    version_style = ParagraphStyle(
        "version", parent=right, fontName="DejaVuSans-Bold", fontSize=8
    )

    def header(canv: Any, doc: Any) -> None:
        canv.saveState()
        canv.setFillColor(NAVY)
        canv.rect(0, PAGE_HEIGHT - 65, PAGE_WIDTH, 65, stroke=0, fill=1)
        canv.setFillColor(WHITE)
        canv.setFont("DejaVuSans-Bold", 19)
        canv.drawString(LEFT, PAGE_HEIGHT - 40, APP_NAME)
        if doc.page == 1:
            canv.setFont("DejaVuSans-Bold", 8)
            canv.drawRightString(
                PAGE_WIDTH - RIGHT, PAGE_HEIGHT - 39, "SUIVI DES ACTIVITÉS"
            )
        else:
            canv.setFont("DejaVuSans-Bold", 8)
            canv.drawRightString(
                PAGE_WIDTH - RIGHT,
                PAGE_HEIGHT - 39,
                f"{fiche['reference']} / {fiche['version'].upper()}",
            )
        canv.restoreState()

    frame = Frame(
        LEFT,
        CONTENT_BOTTOM,
        CONTENT_WIDTH,
        PAGE_HEIGHT - 126 - (CONTENT_BOTTOM - 50),
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )
    document = BaseDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=LEFT,
        rightMargin=RIGHT,
        topMargin=76,
        bottomMargin=50,
        title=f"Fiche de suivi {fiche['reference']}",
        author=APP_NAME,
        subject="Fiche de suivi administratif et financier de l’activité",
    )
    document.addPageTemplates(PageTemplate(id="fiche", frames=[frame], onPage=header))
    story: list[Any] = []

    story.extend(
        [
            Paragraph(
                "FICHE DE SUIVI ADMINISTRATIF<br/>ET FINANCIER DE L’ACTIVITÉ", title
            ),
            Table(
                [
                    [
                        Paragraph(_safe(fiche["reference"]), value),
                        Paragraph(f"VERSION {fiche['version'].upper()}", version_style),
                    ]
                ],
                colWidths=[CONTENT_WIDTH * 0.36, CONTENT_WIDTH * 0.64],
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (0, 0), PALE),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ]
                ),
            ),
            Spacer(1, 22),
            Paragraph(_safe(fiche["name"]), activity_name),
            Spacer(1, 9),
            Paragraph(_safe(fiche["subtitle"]), body),
            Spacer(1, 15.9),
        ]
    )

    def section(number: str, name: str, gap: float = 7) -> None:
        heading = Table(
            [
                [
                    Paragraph(f"<b>{number}</b>", section_title),
                    Paragraph(f"<b>{escape(name)}</b>", section_title),
                ]
            ],
            colWidths=[29, CONTENT_WIDTH - 29],
            style=TableStyle(
                [
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                ]
            ),
        )
        heading.keepWithNext = True
        story.append(heading)
        story.append(Spacer(1, gap))

    section("01", "Situation de l’activité", 5.9)
    situation = [
        [
            Paragraph("PROGRAMMATION", label),
            Paragraph("RÉALISATION", label),
            Paragraph("PÉRIODE", label),
        ],
        [
            Paragraph(_safe(fiche["programming"]), green_value),
            Paragraph(_safe(fiche["realization"]), green_value),
            Paragraph(
                f"{_short_day(fiche['period_start'])} - "
                f"{_short_day(fiche['period_end'])}",
                value,
            ),
        ],
    ]
    story.append(
        Table(
            situation,
            colWidths=[
                167,
                162,
                CONTENT_WIDTH - 329,
            ],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), PALE),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, 0), 12),
                    ("BOTTOMPADDING", (0, 1), (-1, 1), 14),
                    ("LEFTPADDING", (0, 0), (-1, -1), 13),
                ]
            ),
        )
    )
    story.append(Spacer(1, 14.1))

    section("02", "Synthèse financière", 6)
    financial = [
        [
            Paragraph("Budget prévisionnel", financial_label),
            Paragraph("Montant autorisé", financial_label),
            Paragraph("Montant dépensé", financial_label),
        ],
        [
            Paragraph(_xof(fiche["budget"]), value),
            Paragraph(_xof(fiche["authorized"]), value),
            Paragraph(_xof(fiche["spent"]), value),
        ],
    ]
    story.append(
        Table(
            financial,
            colWidths=[177, 177, CONTENT_WIDTH - 354],
            style=TableStyle(
                [
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 1), (-1, 1), 28),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ]
            ),
        )
    )
    story.append(
        Table(
            [
                [
                    Paragraph("Solde non dépensé", body),
                    Paragraph(_xof(fiche["balance"]), right),
                ],
                [
                    Paragraph("Montant reversé (enregistré)", body),
                    Paragraph(_xof(fiche["returned"]), green_right),
                ],
            ],
            colWidths=[CONTENT_WIDTH * 0.65, CONTENT_WIDTH * 0.35],
            style=TableStyle(
                [
                    ("FONTNAME", (1, 0), (1, -1), "DejaVuSans-Bold"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            ),
        )
    )
    story.append(Spacer(1, 12))

    section("03", "Tâches et dépenses", 2.3)
    operation_rows: list[list[Any]] = [
        [
            Paragraph("TÂCHE", label),
            Paragraph("AUTORISÉ", label_right),
            Paragraph("DÉPENSÉ", label_right),
        ]
    ]
    for row in fiche["operations"]:
        task_chunks = _chunks(row["name"])
        operation_rows.append(
            [
                Paragraph(_safe(task_chunks[0]), body),
                Paragraph(
                    _xof(row["authorized"], suffix=False).replace(" ", "&nbsp;"),
                    right,
                ),
                Paragraph(
                    _xof(row["spent"], suffix=False).replace(" ", "&nbsp;"), right
                ),
            ]
        )
        operation_rows.extend(
            [
                [
                    Paragraph(_safe(chunk), small),
                    Paragraph("", right),
                    Paragraph("", right),
                ]
            ]
            for chunk in task_chunks[1:]
        )
        for child in row.get("subtasks") or []:
            child_chunks = _chunks(child.get("name"))
            operation_rows.append(
                [
                    Paragraph("↳ " + _safe(child_chunks[0]), small),
                    Paragraph(_xof(child.get("allocation"), suffix=False), right),
                    Paragraph(_xof(child.get("final_spending"), suffix=False), right),
                ]
            )
            operation_rows.extend(
                [
                    [
                        Paragraph(_safe(chunk), small),
                        Paragraph("", right),
                        Paragraph("", right),
                    ]
                ]
                for chunk in child_chunks[1:]
            )
    operation_rows.append(
        [
            Paragraph("<b>Total</b>", body),
            Paragraph(
                "<b>"
                + _xof(fiche["authorized"], suffix=False).replace(" ", "&nbsp;")
                + "</b>",
                right,
            ),
            Paragraph(
                "<b>"
                + _xof(fiche["spent"], suffix=False).replace(" ", "&nbsp;")
                + "</b>",
                right,
            ),
        ]
    )
    operation_style = [
        ("BACKGROUND", (0, 0), (-1, 0), PALE),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, RULE),
        ("LINEABOVE", (0, -1), (-1, -1), 0.6, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (1, 1), (1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 5.75),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 5.75),
    ]
    operation_count = len(operation_rows) - 2
    for row_index in range(1, operation_count + 1):
        top_padding = 18.04 if row_index == 1 else 13.4
        bottom_padding = 14.6 if row_index < operation_count else 13.4
        operation_style.extend(
            [
                (
                    "TOPPADDING",
                    (0, row_index),
                    (-1, row_index),
                    top_padding,
                ),
                (
                    "BOTTOMPADDING",
                    (0, row_index),
                    (-1, row_index),
                    bottom_padding,
                ),
            ]
        )
    total_index = operation_count + 1
    operation_style.extend(
        [
            ("TOPPADDING", (0, total_index), (-1, total_index), 13.37),
            ("BOTTOMPADDING", (0, total_index), (-1, total_index), 13.38),
        ]
    )
    story.append(
        Table(
            operation_rows,
            colWidths=[
                294.355,
                55.645,
                CONTENT_WIDTH - 350,
            ],
            repeatRows=1,
            splitByRow=1,
            splitInRow=1,
            style=TableStyle(operation_style),
        )
    )
    story.append(Spacer(1, 0))

    section("04", "Demandes de financement", 1.2)
    request_rows = fiche["requests"] or [
        {"date": None, "label": "Aucune demande enregistrée.", "state": ""}
    ]
    request_rows = [
        {**row, "label_chunk": chunk, "continuation": index > 0}
        for row in request_rows
        for index, chunk in enumerate(_chunks(row["label"]))
    ]
    story.append(
        Table(
            [
                [
                    Paragraph("" if row["continuation"] else _day(row["date"]), small),
                    Paragraph(_safe(row["label_chunk"]), request_title),
                    Paragraph(
                        "" if row["continuation"] else _safe(row["state"]),
                        green_right,
                    ),
                ]
                for row in request_rows
            ],
            colWidths=[
                106,
                CONTENT_WIDTH - 106 - CONTENT_WIDTH * 0.22,
                CONTENT_WIDTH * 0.22,
            ],
            splitByRow=1,
            splitInRow=1,
            style=TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 9.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 9.5),
                ]
            ),
        )
    )

    chronology_start = len(story)
    story.extend(
        [
            Paragraph("Chronologie de l’activité", chronology_title),
            Paragraph(f"{_safe(fiche['reference'])} / {_safe(fiche['name'])}", body),
            Spacer(1, 18),
        ]
    )
    section("05", "Événements significatifs")
    # Keep the introduction with the first event, not the entire chronology.
    for item in story[chronology_start:]:
        item.keepWithNext = True
    events = fiche["events"] or [
        {"date": None, "title": "Aucun événement enregistré.", "detail": ""}
    ]
    for row in events:
        title_chunks = _chunks(row["title"])
        for index, chunk in enumerate(title_chunks):
            story.append(
                Table(
                    [
                        [
                            Paragraph("" if index else _day(row["date"]), small),
                            Paragraph(_safe(chunk), event_title),
                        ]
                    ],
                    colWidths=[CONTENT_WIDTH * 0.28, CONTENT_WIDTH * 0.72],
                    splitInRow=1,
                    style=TableStyle(
                        [
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 0),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                            ("TOPPADDING", (0, 0), (-1, -1), 3),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                        ]
                    ),
                )
            )
        for detail_chunk in _chunks(row.get("detail")):
            story.append(Paragraph(_safe(detail_chunk), event_detail))
        story.append(Spacer(1, 10))

    documents = fiche["documents"]
    if documents:
        section("06", "Pièces justificatives")
        document_rows: list[list[Any]] = []
        for row in documents:
            name_chunks = _chunks(row["name"])
            detail_chunks = _chunks(row.get("detail"))
            for index in range(max(len(name_chunks), len(detail_chunks))):
                document_rows.append(
                    [
                        Paragraph(
                            _safe(name_chunks[index])
                            if index < len(name_chunks)
                            else "",
                            body,
                        ),
                        Paragraph(
                            _safe(detail_chunks[index])
                            if index < len(detail_chunks)
                            else "",
                            right,
                        ),
                    ]
                )
        story.append(
            Table(
                document_rows,
                colWidths=[CONTENT_WIDTH * 0.64, CONTENT_WIDTH * 0.36],
                repeatRows=0,
                splitByRow=1,
                splitInRow=1,
                style=TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                        ("TOPPADDING", (0, 0), (-1, -1), 9),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                    ]
                ),
            )
        )

    if fiche.get("version") == "interne":
        signatures = fiche.get("signatories", {})
        roles = ("Agent de saisie", "Superviseur", "Validateur")
        name_paragraphs = [
            Paragraph(_safe(signatures.get(role)), body) for role in roles
        ]
        name_height = max(
            28,
            max(
                paragraph.wrap(CONTENT_WIDTH / 3 - 16, 1000)[1] + 12
                for paragraph in name_paragraphs
            ),
        )
        block_start = len(story)
        section("07" if documents else "06", "Signatures", 12)
        signature_cells = [
            [Paragraph(role, label) for role in roles],
            [Spacer(1, 102) for _ in roles],
            name_paragraphs,
        ]
        story.append(
            Table(
                signature_cells,
                colWidths=[CONTENT_WIDTH / 3] * 3,
                rowHeights=[22, 102, name_height],
                style=TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 8),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 6),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ]
                ),
            )
        )

        block = story[block_start:]
        del story[block_start:]
        # Measure the actual section heading, gap and signature table together.
        block_height = sum(item.wrap(CONTENT_WIDTH, 1000)[1] for item in block) + 2
        story.extend(
            [
                CondPageBreak(block_height),
                _BottomSpacer(block_height),
                KeepTogether(block),
            ]
        )

    document.build(
        story,
        canvasmaker=lambda *args, **kwargs: _NumberedCanvas(
            *args, fiche=fiche, **kwargs
        ),
    )
    return buffer.getvalue()
