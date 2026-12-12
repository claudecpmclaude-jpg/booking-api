"""Pure functions for slot calculation, kept free of HTTP and DB code so they are easy to test."""

from datetime import date, datetime, timedelta

from .models import Business


def is_open_on(business: Business, day: date) -> bool:
    return str(day.isoweekday()) in business.open_weekdays


def overlaps(start_a: datetime, end_a: datetime, start_b: datetime, end_b: datetime) -> bool:
    """Two half-open intervals [a, b) overlap when each starts before the other ends."""
    return start_a < end_b and start_b < end_a


def fits_opening_hours(business: Business, start: datetime, end: datetime) -> bool:
    return (
        is_open_on(business, start.date())
        and start.date() == end.date()
        and start.time() >= business.opens_at
        and end.time() <= business.closes_at
    )


def free_slots(
    business: Business,
    day: date,
    duration: timedelta,
    busy: list[tuple[datetime, datetime]],
    step: timedelta = timedelta(minutes=30),
    now: datetime | None = None,
) -> list[datetime]:
    if not is_open_on(business, day):
        return []
    slots = []
    cursor = datetime.combine(day, business.opens_at)
    closing = datetime.combine(day, business.closes_at)
    while cursor + duration <= closing:
        end = cursor + duration
        in_future = now is None or cursor > now
        if in_future and not any(overlaps(cursor, end, b_start, b_end) for b_start, b_end in busy):
            slots.append(cursor)
        cursor += step
    return slots
