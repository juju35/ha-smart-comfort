"""The Schedule's look back and ahead: today's expensive hours from the tariff entity's history (and yesterday's as
the likely rest of today), the vacation days of a calendar. Pure Python; the manager reads the recorder and the
calendar and passes what they return."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.util import dt as dt_util


def _hhmm(when: datetime, start: datetime) -> str:
    """A time of the day starting at `start`, local "HH:MM"; its end reads 24:00."""
    if when - start >= timedelta(days=1):
        return "24:00"
    return dt_util.as_local(when).strftime("%H:%M")


def spans(changes: Iterable[tuple[datetime, bool]], start: datetime, end: datetime) -> list[list[str | None]]:
    """The expensive spans between `start` and `end` (a day, or the part of it gone by), from the tariff's changes
    in time order (the first one at or before `start`: its state then). A span still expensive at `end` ends None."""
    out: list[list[str | None]] = []
    on_since: datetime | None = None
    for when, expensive in changes:
        when = max(when, start)
        if when > end:
            break
        if expensive and on_since is None:
            on_since = when
        elif not expensive and on_since is not None:
            if when > on_since:
                out.append([_hhmm(on_since, start), _hhmm(when, start)])
            on_since = None
    if on_since is not None:
        out.append([_hhmm(on_since, start), None])
    return out


def ahead(yesterday: list[list[str | None]], now_hhmm: str) -> list[list[str]]:
    """Yesterday's spans, as the likely rest of today: the parts after now (an open one ran to midnight)."""
    out = []
    for begin, finish in yesterday:
        finish = finish or "24:00"
        if finish <= now_hhmm or begin is None:
            continue
        out.append([max(begin, now_hhmm), finish])
    return out


def vacation_days(events: Iterable[Mapping[str, Any]], days: Iterable[date]) -> set[str]:
    """The days (ISO dates) a calendar event covers, in part. An all-day event's end date is the day after it."""
    ranges = []
    for event in events:
        begin, finish = _when(event.get("start")), _when(event.get("end"))
        if begin is not None and finish is not None:
            ranges.append((begin, finish))
    out = set()
    for day in days:
        day_start = dt_util.start_of_local_day(day)
        day_end = day_start + timedelta(days=1)
        if any(b < day_end and f > day_start for b, f in ranges):
            out.add(day.isoformat())
    return out


def _when(value: Any) -> datetime | None:
    """A calendar event's start or end: a date-time, or a date (local midnight)."""
    if not isinstance(value, str):
        return None
    if len(value) == 10:
        parsed_day = dt_util.parse_date(value)
        return dt_util.start_of_local_day(parsed_day) if parsed_day else None
    parsed = dt_util.parse_datetime(value)
    return dt_util.as_utc(parsed) if parsed else None
