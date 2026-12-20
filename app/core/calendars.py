"""Jalali/Gregorian parsing at the API boundary and Tehran-local calendar helpers."""

from datetime import date, datetime, tzinfo

from persiantools.jdatetime import JalaliDate

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def normalize_digits(value: str) -> str:
    """Convert Persian and Arabic digits to ASCII before numeric parsing."""
    return value.translate(_DIGITS)


def parse_calendar_date(value: str, *, calendar: str = "gregorian") -> date:
    """Parse a calendar date string and return an internal Gregorian date."""
    normalized = normalize_digits(value)
    if calendar == "jalali":
        return JalaliDate.fromisoformat(normalized).to_gregorian()
    if calendar != "gregorian":
        raise ValueError("calendar must be 'gregorian' or 'jalali'")
    return date.fromisoformat(normalized)


def parse_api_date(value: str | date, *, calendar: str | None = None) -> date:
    """Accept ISO Gregorian dates and recognize Jalali years at public API fields."""
    if isinstance(value, date):
        return value
    normalized = normalize_digits(value)
    if calendar is not None:
        return parse_calendar_date(normalized, calendar=calendar)
    try:
        year = int(normalized.split("-", 1)[0])
    except ValueError:
        year = 0
    return parse_calendar_date(
        normalized, calendar="jalali" if 1200 <= year <= 1600 else "gregorian"
    )


def jalali_date(value: date) -> str:
    """Return the Persian calendar representation of a Gregorian date."""
    return JalaliDate.to_jalali(value).isoformat()


def date_representations(value: date) -> tuple[str, str]:
    return value.isoformat(), jalali_date(value)


def localize(value: datetime, timezone: tzinfo) -> datetime:
    """Attach the clinic zone to naïve stored times and convert aware values."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone)
    return value.astimezone(timezone)
