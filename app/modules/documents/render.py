"""Generate printable Persian A4/A5 documents with embedded Arabic shaping font."""

from __future__ import annotations

from datetime import date
from io import BytesIO
from pathlib import Path
from re import findall
from typing import Literal
from xml.sax.saxutils import escape

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4, A5
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    CondPageBreak,
    Flowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    XPreformatted,
)

from app.core.calendars import jalali_date

_FONT = Path(__file__).parent / "fonts" / "IBMPlexSansArabic-Regular.ttf"
_FONT_NAME = "IBMPlexSansArabic"
_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_ADVICE_RESHAPER = arabic_reshaper.ArabicReshaper(
    configuration={"delete_harakat": False, "shift_harakat_position": True}
)


def _shaped(value: object, *, preserve_marks: bool = False) -> str:
    reshape = _ADVICE_RESHAPER.reshape if preserve_marks else arabic_reshaper.reshape
    result = get_display(reshape(str(value)))
    return result if isinstance(result, str) else result.decode("utf-8")


def _fa(value: object) -> str:
    return str(value).translate(_DIGITS)


def _register_font() -> None:
    if not _FONT.exists():
        raise RuntimeError("The bundled Persian PDF font is missing.")
    if _FONT_NAME not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(_FONT_NAME, str(_FONT)))


def _rtl_paragraph(value: object, width: float, style: ParagraphStyle) -> Paragraph:
    # Measure and order each line separately so wrapped Persian stays in reading order.
    lines = []
    for paragraph in str(value).splitlines() or [""]:
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if (
                line
                and pdfmetrics.stringWidth(_shaped(candidate), _FONT_NAME, style.fontSize) > width
            ):
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    return Paragraph("<br/>".join(escape(_shaped(line)) or "&#160;" for line in lines), style)


def _recommendation_text(value: str, width: float, style: ParagraphStyle) -> XPreformatted:
    def fits(text: str) -> bool:
        return (
            pdfmetrics.stringWidth(_shaped(text, preserve_marks=True), _FONT_NAME, style.fontSize)
            <= width
        )

    lines: list[str] = []
    for original in value.replace("\r\n", "\n").replace("\r", "\n").expandtabs().split("\n"):
        line = ""
        for token in findall(r"\s+|\S+", original):
            if line and not fits(line + token):
                lines.append(line)
                line = ""
            if fits(token):
                line += token
            else:
                # A long token still has to fit on the physical page.
                for char in token:
                    if line and not fits(line + char):
                        lines.append(line)
                        line = ""
                    line += char
        lines.append(line)
    text = "\n".join(escape(_shaped(line, preserve_marks=True)) or "&#160;" for line in lines)
    return XPreformatted(text, style)


_GREEN = colors.HexColor("#294939")
_INK = colors.HexColor("#21302A")
_TINT = colors.HexColor("#F0F5F1")
_BORDER = colors.HexColor("#D4E1D9")

_BODY = ParagraphStyle(
    "DocumentBody",
    fontName=_FONT_NAME,
    fontSize=10.5,
    leading=16,
    alignment=TA_RIGHT,
    textColor=_INK,
)
_TITLE = ParagraphStyle(
    "DocumentTitle",
    parent=_BODY,
    fontSize=21,
    leading=29,
    textColor=_GREEN,
)
_HEADING = ParagraphStyle(
    "DocumentHeading",
    parent=_BODY,
    fontSize=13,
    leading=19,
    textColor=_GREEN,
    spaceBefore=9,
    spaceAfter=4,
)
_CENTERED = ParagraphStyle("DocumentCentered", parent=_BODY, alignment=TA_CENTER)
_TABLE_HEADING = ParagraphStyle("DocumentTableHeading", parent=_BODY, textColor=colors.white)
_TABLE_HEADING_CENTER = ParagraphStyle(
    "DocumentTableHeadingCenter",
    parent=_TABLE_HEADING,
    alignment=TA_CENTER,
)
_DETAIL = ParagraphStyle("DocumentDetail", parent=_BODY, fontSize=9.5, leading=14)


def _document(
    *,
    paper_size: str,
    caption: str,
    clinic_name: str,
    clinic_phone: str | None,
    clinic_address: str | None,
    patient_name: str,
    record_number: str,
    issued_on: date,
) -> tuple[SimpleDocTemplate, BytesIO, float, list[Flowable]]:
    _register_font()
    output = BytesIO()
    page = SimpleDocTemplate(
        output,
        pagesize=A5 if paper_size == "A5" else A4,
        leftMargin=16,
        rightMargin=16,
        topMargin=16,
        bottomMargin=16,
        title=caption,
    )
    width = page.width - 12  # SimpleDocTemplate's frame has 6 pt padding per side.
    story: list[Flowable] = [
        _rtl_paragraph(caption, width, _TITLE),
        _rtl_paragraph(clinic_name, width, _BODY),
    ]
    if clinic_phone:
        story.append(_rtl_paragraph(f"تلفن: \u202a{clinic_phone}\u202c", width, _DETAIL))
    if clinic_address:
        story.append(_rtl_paragraph(clinic_address, width, _DETAIL))
    story.append(Spacer(1, 9))

    meta_widths = [width * fraction for fraction in (0.24, 0.31, 0.45)]
    meta = [
        ("تاریخ", _fa(jalali_date(issued_on))),
        ("شماره پرونده", record_number),
        ("بیمار", patient_name),
    ]
    story.append(
        Table(
            [
                [
                    [
                        _rtl_paragraph(label, cell_width - 16, _DETAIL),
                        _rtl_paragraph(value, cell_width - 16, _BODY),
                    ]
                    for (label, value), cell_width in zip(meta, meta_widths, strict=True)
                ]
            ],
            colWidths=meta_widths,
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), _TINT),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            ),
        )
    )

    return page, output, width, story


def _item_table(rows: list[list[Paragraph | list[Paragraph]]], widths: list[float]) -> Table:
    return Table(
        rows,
        colWidths=widths,
        repeatRows=1,
        splitInRow=1,
        style=TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _GREEN),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _TINT]),
                ("LINEBELOW", (0, 1), (-1, -1), 0.5, _BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        ),
    )


def _signature(caption: str, *, align: Literal["LEFT", "RIGHT"] = "LEFT") -> Table:
    return Table(
        [[_rtl_paragraph(caption, 104, _CENTERED)]],
        colWidths=[116],
        hAlign=align,
        spaceBefore=20,
        style=TableStyle([("LINEABOVE", (0, 0), (-1, 0), 0.5, _BORDER)]),
    )


def prescription_pdf(
    *,
    clinic_name: str,
    clinic_phone: str | None,
    clinic_address: str | None,
    paper_size: str,
    patient_name: str,
    record_number: str,
    issued_on: date,
    notes: str | None,
    items: list[dict[str, object]],
    recommendations: list[dict[str, str]],
) -> bytes:
    page, output, width, story = _document(
        paper_size=paper_size,
        caption="نسخه پزشکی",
        clinic_name=clinic_name,
        clinic_phone=clinic_phone,
        clinic_address=clinic_address,
        patient_name=patient_name,
        record_number=record_number,
        issued_on=issued_on,
    )
    advice_heading = ParagraphStyle("PrescriptionAdviceHeading", parent=_BODY, textColor=_GREEN)
    story.extend([CondPageBreak(98), _rtl_paragraph("داروهای تجویزشده", width, _HEADING)])
    column_widths = [width * fraction for fraction in (0.38, 0.23, 0.09, 0.30)]
    headers = ["زمان، مدت و توضیحات", "مقدار و دفعات مصرف", "تعداد", "نام دارو"]
    rows: list[list[Paragraph | list[Paragraph]]] = [
        [
            _rtl_paragraph(
                label,
                cell_width - 12,
                _TABLE_HEADING_CENTER if label == "تعداد" else _TABLE_HEADING,
            )
            for label, cell_width in zip(headers, column_widths, strict=True)
        ]
    ]
    for item in items:
        details = "\n".join(
            str(value)
            for value in (
                item.get("timing"),
                f"{_fa(item['duration_days'])} روز" if item.get("duration_days") else None,
                item.get("administration_method"),
                item.get("instructions"),
            )
            if value
        )
        dosage = "\n".join(str(item[field]) for field in ("dosage", "frequency") if item[field])
        values = [details, dosage, _fa(item["quantity"]), item["medication_name"]]
        rows.append(
            [
                _rtl_paragraph(value, cell_width - 12, _CENTERED if index == 2 else _BODY)
                for index, (value, cell_width) in enumerate(zip(values, column_widths, strict=True))
            ]
        )
    story.append(_item_table(rows, column_widths))

    if notes:
        story.extend(
            [
                CondPageBreak(49),
                _rtl_paragraph("توضیحات پزشک", width, _HEADING),
                _rtl_paragraph(notes, width, _BODY),
            ]
        )
    if recommendations:
        story.extend([CondPageBreak(75), _rtl_paragraph("پرهیزات و تدابیر", width, _HEADING)])
        for index, item in enumerate(recommendations, start=1):
            story.append(
                Table(
                    [
                        [_rtl_paragraph(f"توصیهٔ {_fa(index)}", width - 12, advice_heading)],
                        [_recommendation_text(item["text"], width - 12, _BODY)],
                    ],
                    colWidths=[width],
                    repeatRows=1,
                    splitInRow=1,
                    spaceAfter=7,
                    style=TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (0, 0), _TINT),
                            ("BOX", (0, 0), (-1, -1), 0.5, _BORDER),
                            ("TOPPADDING", (0, 1), (0, 1), 5),
                            ("BOTTOMPADDING", (0, 1), (0, 1), 5),
                        ]
                    ),
                )
            )

    story.append(_signature("امضا و مهر پزشک"))
    page.build(story)
    return output.getvalue()


def invoice_pdf(
    *,
    clinic_name: str,
    clinic_phone: str | None,
    clinic_address: str | None,
    paper_size: str,
    patient_name: str,
    record_number: str,
    issued_on: date,
    items: list[dict[str, object]],
    consultation_fee: int,
    medication_subtotal: int,
    discount: int,
    total: int,
    paid: int,
    status: str,
) -> bytes:
    page, output, width, story = _document(
        paper_size=paper_size,
        caption="صورتحساب داروخانه",
        clinic_name=clinic_name,
        clinic_phone=clinic_phone,
        clinic_address=clinic_address,
        patient_name=patient_name,
        record_number=record_number,
        issued_on=issued_on,
    )
    story.extend(
        [
            CondPageBreak(98),
            _rtl_paragraph("اقلام صورتحساب", width, _HEADING),
            _rtl_paragraph("همهٔ مبالغ به تومان است.", width, _DETAIL),
            Spacer(1, 4),
        ]
    )
    widths = [width * fraction for fraction in (0.25, 0.25, 0.10, 0.40)]
    headers = ["مبلغ کل", "قیمت واحد", "تعداد", "نام دارو"]
    rows: list[list[Paragraph | list[Paragraph]]] = [
        [
            _rtl_paragraph(
                label,
                cell_width - 12,
                _TABLE_HEADING_CENTER if label == "تعداد" else _TABLE_HEADING,
            )
            for label, cell_width in zip(headers, widths, strict=True)
        ]
    ]
    for item in items:
        name_width = widths[3] - 12
        medication = [_rtl_paragraph(item["medication_name"], name_width, _BODY)]
        if instructions := item.get("instructions"):
            medication.append(_rtl_paragraph(instructions, name_width, _DETAIL))
        rows.append(
            [
                _invoice_value(_toman_amount(int(str(item["line_total"]))), widths[0] - 12, _BODY),
                _invoice_value(_toman_amount(int(str(item["unit_price"]))), widths[1] - 12, _BODY),
                _rtl_paragraph(_fa(item["quantity"]), widths[2] - 12, _CENTERED),
                medication,
            ]
        )
    if items:
        story.append(_item_table(rows, widths))
    else:
        story.append(_rtl_paragraph("دارویی در این صورتحساب ثبت نشده است.", width, _BODY))

    status_label = {
        "UNPAID": "پرداخت‌نشده",
        "PARTIALLY_PAID": "پرداخت ناقص",
        "PAID": "پرداخت‌شده",
        "REFUNDED": "بازپرداخت‌شده",
        "CANCELLED": "لغوشده",
    }.get(status, status)
    totals = [
        ("جمع داروها", _toman_amount(medication_subtotal)),
        ("هزینهٔ مشاوره", _toman_amount(consultation_fee)),
        ("تخفیف", _toman_amount(discount)),
        ("مبلغ نهایی", _toman_amount(total)),
        ("پرداخت‌شده", _toman_amount(paid)),
        ("ماندهٔ پرداخت", _toman_amount(max(total - paid, 0))),
        ("وضعیت پرداخت", status_label),
    ]
    total_widths = [width * 0.30, width * 0.27]
    summary = Table(
        [
            [_rtl_paragraph("خلاصهٔ پرداخت", sum(total_widths) - 16, _HEADING), ""],
            *[
                [
                    _invoice_value(
                        value, total_widths[0] - 16, _TABLE_HEADING if index == 3 else _BODY
                    ),
                    _rtl_paragraph(
                        label, total_widths[1] - 16, _TABLE_HEADING if index == 3 else _BODY
                    ),
                ]
                for index, (label, value) in enumerate(totals)
            ],
        ],
        colWidths=total_widths,
        hAlign="LEFT",
        spaceBefore=12,
        style=TableStyle(
            [
                ("SPAN", (0, 0), (-1, 0)),
                ("BACKGROUND", (0, 1), (-1, -1), _TINT),
                ("BACKGROUND", (0, 4), (-1, 4), _GREEN),
                ("LINEABOVE", (0, 6), (-1, 6), 0.5, _BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        ),
    )
    story.append(KeepTogether([summary, _signature("امضا و مهر", align="RIGHT")]))
    page.build(story)
    return output.getvalue()


def _toman_amount(amount: int) -> str:
    return f"{amount:,}".replace(",", "\u00a0")


def _invoice_value(value: str, width: float, style: ParagraphStyle) -> Paragraph:
    measured = pdfmetrics.stringWidth(_shaped(value), _FONT_NAME, style.fontSize)
    if measured > width:
        style = ParagraphStyle(
            "FittedInvoiceValue", parent=style, fontSize=style.fontSize * (width - 0.5) / measured
        )
    return _rtl_paragraph(value, width, style)
