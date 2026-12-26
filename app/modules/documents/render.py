"""Generate printable Persian A4/A5 documents with embedded Arabic shaping font."""

from __future__ import annotations

from datetime import date
from io import BytesIO
from pathlib import Path
from textwrap import wrap

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, A5
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from app.core.calendars import jalali_date

_FONT = Path(__file__).parent / "fonts" / "IBMPlexSansArabic-Regular.ttf"
_FONT_NAME = "IBMPlexSansArabic"
_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def _shaped(value: object) -> str:
    result = get_display(arabic_reshaper.reshape(str(value)))
    return result if isinstance(result, str) else result.decode("utf-8")


def _fa(value: object) -> str:
    return str(value).translate(_DIGITS)


def _draw_wrapped(
    canvas: Canvas, value: str, x: float, y: float, width: int, size: int = 10
) -> float:
    canvas.setFont(_FONT_NAME, size)
    for line in wrap(value, width=width) or [""]:
        canvas.drawRightString(x, y, _shaped(line))
        y -= size + 5
    return y


def _start_document(
    paper_size: str, title: str, clinic_name: str, phone: str | None, address: str | None
):
    if not _FONT.exists():
        raise RuntimeError("The bundled Persian PDF font is missing.")
    if _FONT_NAME not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(_FONT_NAME, str(_FONT)))
    output = BytesIO()
    page_size = A5 if paper_size == "A5" else A4
    canvas = Canvas(output, pagesize=page_size, pageCompression=1)
    width, height = page_size
    margin = 38 if paper_size == "A5" else 48
    canvas.setTitle(_shaped(title))
    canvas.setFillColor(colors.HexColor("#344735"))
    canvas.setFont(_FONT_NAME, 18)
    canvas.drawRightString(width - margin, height - margin, _shaped(clinic_name))
    canvas.setFillColor(colors.HexColor("#856f3f"))
    canvas.setFont(_FONT_NAME, 13)
    canvas.drawRightString(width - margin, height - margin - 24, _shaped(title))
    canvas.setStrokeColor(colors.HexColor("#c9b986"))
    canvas.line(margin, height - margin - 35, width - margin, height - margin - 35)
    cursor_y = height - margin - 58
    if phone:
        cursor_y = _draw_wrapped(canvas, f"تلفن مطب: {phone}", width - margin, cursor_y, 66, 9)
    if address:
        cursor_y = _draw_wrapped(canvas, f"نشانی: {address}", width - margin, cursor_y, 75, 9)
    return canvas, output, page_size, margin, cursor_y - 10


def prescription_pdf(
    *,
    clinic_name: str,
    clinic_phone: str | None,
    clinic_address: str | None,
    paper_size: str,
    patient_name: str,
    record_number: str,
    doctor_name: str,
    issued_on: date,
    prescription_number: str,
    notes: str | None,
    items: list[dict[str, object]],
    recommendations: list[dict[str, str]],
) -> bytes:
    canvas, output, page_size, margin, y = _start_document(
        paper_size, "نسخه پزشکی", clinic_name, clinic_phone, clinic_address
    )
    width, height = page_size
    meta = (
        f"بیمار: {patient_name}",
        f"شماره پرونده: {record_number}",
        f"پزشک: {doctor_name}",
        f"تاریخ: {_fa(jalali_date(issued_on))}",
        f"شماره نسخه: {prescription_number}",
    )
    for line in meta:
        y = _draw_wrapped(canvas, line, width - margin, y, 80, 10)
    y -= 4
    canvas.setFillColor(colors.HexColor("#344735"))
    y = _draw_wrapped(canvas, "داروهای تجویزشده", width - margin, y, 70, 13) - 4
    for index, item in enumerate(items, start=1):
        line = (
            f"{_fa(index)}. {item['medication_name']} — تعداد {_fa(item['quantity'])}، "
            f"مقدار مصرف: {item['dosage']}، دفعات: {item['frequency']}"
        )
        y = _draw_wrapped(canvas, line, width - margin, y, 72 if paper_size == "A5" else 105, 10)
        details = "؛ ".join(
            str(value)
            for value in (
                item.get("timing"),
                f"مدت {_fa(item['duration_days'])} روز" if item.get("duration_days") else None,
                item.get("administration_method"),
                item.get("instructions"),
            )
            if value
        )
        if details:
            y = _draw_wrapped(
                canvas, details, width - margin - 12, y, 74 if paper_size == "A5" else 105, 9
            )
        y -= 5
        if y < margin + 105:
            canvas.showPage()
            y = height - margin
    if notes:
        y = _draw_wrapped(canvas, f"توضیحات پزشک: {notes}", width - margin, y, 75, 10)
    if recommendations:
        y -= 6
        if y < margin + 105:
            canvas.showPage()
            y = height - margin
        y = _draw_wrapped(canvas, "پرهیزات و تدابیر", width - margin, y, 70, 12)
        for item in recommendations:
            if y < margin + 105:
                canvas.showPage()
                y = height - margin
            y = _draw_wrapped(canvas, f"• {item['text']}", width - margin, y, 75, 9)
    canvas.setStrokeColor(colors.HexColor("#a6a18f"))
    canvas.line(margin + 15, margin + 52, margin + 135, margin + 52)
    canvas.setFont(_FONT_NAME, 9)
    canvas.drawCentredString(margin + 75, margin + 35, _shaped("امضا و مهر پزشک"))
    canvas.save()
    return output.getvalue()


def invoice_pdf(
    *,
    clinic_name: str,
    clinic_phone: str | None,
    clinic_address: str | None,
    paper_size: str,
    patient_name: str,
    record_number: str,
    invoice_number: str,
    issued_on: date,
    items: list[dict[str, object]],
    consultation_fee: int,
    medication_subtotal: int,
    discount: int,
    total: int,
    paid: int,
    status: str,
) -> bytes:
    canvas, output, page_size, margin, y = _start_document(
        paper_size, "صورتحساب داروخانه", clinic_name, clinic_phone, clinic_address
    )
    width = page_size[0]
    for line in (
        f"بیمار: {patient_name}",
        f"شماره پرونده: {record_number}",
        f"شماره صورتحساب: {invoice_number}",
        f"تاریخ: {_fa(jalali_date(issued_on))}",
    ):
        y = _draw_wrapped(canvas, line, width - margin, y, 75, 10)
    y -= 5
    for index, item in enumerate(items, start=1):
        line = (
            f"{_fa(index)}. {item['medication_name']} — تعداد {_fa(item['quantity'])}، "
            f"مبلغ واحد {_fa(item['unit_price'])} تومان، جمع {_fa(item['line_total'])} تومان"
        )
        y = _draw_wrapped(canvas, line, width - margin, y, 72 if paper_size == "A5" else 100, 10)
        if item.get("instructions"):
            y = _draw_wrapped(
                canvas, f"روش مصرف: {item['instructions']}", width - margin - 12, y, 72, 9
            )
    y -= 8
    for label, amount in (
        ("هزینه ویزیت", consultation_fee),
        ("جمع دارو", medication_subtotal),
        ("تخفیف", discount),
        ("مبلغ نهایی", total),
        ("پرداخت‌شده", paid),
        ("مانده", max(total - paid, 0)),
        ("وضعیت پرداخت", status),
    ):
        y = _draw_wrapped(
            canvas,
            f"{label}: {_fa(amount)} تومان" if isinstance(amount, int) else f"{label}: {amount}",
            width - margin,
            y,
            75,
            10,
        )
    canvas.setStrokeColor(colors.HexColor("#a6a18f"))
    canvas.line(margin + 15, margin + 52, margin + 135, margin + 52)
    canvas.setFont(_FONT_NAME, 9)
    canvas.drawCentredString(margin + 75, margin + 35, _shaped("امضا و مهر مطب"))
    canvas.save()
    return output.getvalue()
