"""Pure appointment slot generation, independent of persistence and HTTP."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class TimeRange:
    start: datetime
    end: datetime

    def overlaps(self, start: datetime, end: datetime) -> bool:
        return self.start < end and start < self.end


def iranian_weekday(value: date) -> int:
    """Return 0 for Saturday through 6 for Friday."""
    return (value.weekday() + 2) % 7


def generate_slots(
    day: date,
    starts_at: time,
    ends_at: time,
    duration_minutes: int,
    breaks: list[TimeRange],
    occupied: list[TimeRange],
    *,
    timezone: ZoneInfo,
    now: datetime,
) -> list[TimeRange]:
    """Create valid local slots, excluding breaks, blocks, bookings, and past starts."""
    if duration_minutes <= 0 or ends_at <= starts_at:
        return []
    local_now = now.astimezone(timezone) if now.tzinfo else now.replace(tzinfo=timezone)
    cursor = datetime.combine(day, starts_at, timezone)
    window_end = datetime.combine(day, ends_at, timezone)
    slots: list[TimeRange] = []
    delta = timedelta(minutes=duration_minutes)
    while cursor + delta <= window_end:
        end = cursor + delta
        if cursor > local_now and not any(
            block.overlaps(cursor, end) for block in breaks + occupied
        ):
            slots.append(TimeRange(cursor, end))
        cursor = end
    return slots
