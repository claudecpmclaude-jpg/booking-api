from datetime import date, datetime, time, timedelta

from app.availability import free_slots, overlaps
from app.models import Business

BUSINESS = Business(opens_at=time(8), closes_at=time(10), open_weekdays="12345")
MONDAY = date(2030, 1, 7)


def test_overlaps_is_half_open():
    a, b, c = datetime(2030, 1, 1, 8), datetime(2030, 1, 1, 9), datetime(2030, 1, 1, 10)
    assert overlaps(a, c, b, c)
    assert not overlaps(a, b, b, c)  # 8-9 and 9-10 touch but don't overlap


def test_free_slots_skips_busy_time():
    busy = [(datetime(2030, 1, 7, 8, 30), datetime(2030, 1, 7, 9, 0))]
    slots = free_slots(BUSINESS, MONDAY, timedelta(minutes=30), busy)
    assert [s.strftime("%H:%M") for s in slots] == ["08:00", "09:00", "09:30"]


def test_closed_day_has_no_slots():
    assert free_slots(BUSINESS, date(2030, 1, 6), timedelta(minutes=30), []) == []  # Sunday
