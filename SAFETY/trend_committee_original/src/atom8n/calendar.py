"""Exchange calendar in America/Chicago time.

A trade date runs from 17:00 the previous evening to 16:00. Bars sit on a fixed grid of
1,380 minutes. Zone conversion happens at ingestion, so daylight saving needs no later handling.
"""

from __future__ import annotations

import datetime as dt
from functools import lru_cache

MINUTES = 1380  # 17:00 -> 16:00


def slot(hour: int, minute: int = 0) -> int:
    """Grid index of a Chicago wall-clock time."""
    m = (hour - 17) * 60 + minute
    return m if m >= 0 else m + 1440


def slot_from_str(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return slot(int(h), int(m))


def slot_to_str(i: int) -> str:
    m = (17 * 60 + i) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


RTH_OPEN = slot(8, 30)
RTH_CLOSE = slot(15, 0)  # exclusive: the last cash-session bar starts at 14:59


def _nth(year: int, month: int, weekday: int, n: int) -> dt.date:
    d = dt.date(year, month, 1)
    d += dt.timedelta((weekday - d.weekday()) % 7)
    return d + dt.timedelta(7 * (n - 1))


def _last_monday_may(year: int) -> dt.date:
    d = dt.date(year, 5, 31)
    return d - dt.timedelta(d.weekday())


def _observed(d: dt.date) -> dt.date:
    if d.weekday() == 5:
        return d - dt.timedelta(1)
    return d + dt.timedelta(1) if d.weekday() == 6 else d


def easter(year: int) -> dt.date:
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return dt.date(year, month, day + 1)


@lru_cache(maxsize=64)
def non_standard_days(year: int) -> frozenset[dt.date]:
    """Scheduled closures and early closes. Published in advance, so skipping them is not look-ahead."""
    thanks = _nth(year, 11, 3, 4)
    days = {
        _observed(dt.date(year, 1, 1)),
        _nth(year, 1, 0, 3),
        _nth(year, 2, 0, 3),
        easter(year) - dt.timedelta(2),
        _last_monday_may(year),
        _observed(dt.date(year, 7, 4)),
        dt.date(year, 7, 3),
        _nth(year, 9, 0, 1),
        thanks,
        thanks + dt.timedelta(1),
        dt.date(year, 12, 24),
        _observed(dt.date(year, 12, 25)),
    }
    if year >= 2022:
        days.add(_observed(dt.date(year, 6, 19)))
    return frozenset(days)


def is_standard_day(d: dt.date) -> bool:
    return d.weekday() < 5 and d not in non_standard_days(d.year)
