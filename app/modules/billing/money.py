"""Exact integer-Toman calculations shared by invoice workflows."""

from decimal import Decimal

from app.core.exceptions import BusinessRuleError


def invoice_total(
    consultation_fee: Decimal, medication_subtotal: Decimal, discount: Decimal
) -> Decimal:
    """Calculate a non-negative invoice total without binary floating point."""
    values = (consultation_fee, medication_subtotal, discount)
    if any(value != value.to_integral_value() or value < 0 for value in values):
        raise BusinessRuleError("Amounts must be non-negative whole Toman values.")
    subtotal = consultation_fee + medication_subtotal
    if discount > subtotal:
        raise BusinessRuleError("Discount cannot exceed the invoice subtotal.")
    return subtotal - discount


def payment_status(total: Decimal, paid: Decimal, *, refunded: bool = False) -> str:
    if refunded:
        return "REFUNDED"
    if paid <= 0:
        return "UNPAID"
    if paid < total:
        return "PARTIALLY_PAID"
    return "PAID"
