"""The Schedule's look back and ahead: today's expensive hours from the tariff entity's history (and yesterday's as
the likely rest of today), the vacation days of a calendar. Pure Python; the manager reads the recorder and the
calendar and passes what they return."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from datetime import date, datetime, timedelta
from itertools import pairwise
from typing import Any

from homeassistant.util import dt as dt_util

from .config import slugify

# A tariff state's period (peak / off-peak) and day colour (Tempo), read from the words of its slug, in French or
# English: "HP Rouge" is hp_rouge, "Heures creuses" heures_creuses, "off-peak" off_peak.
COLOURS = (("bleu", "blue"), ("blanc", "white"), ("rouge", "red"))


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
    for changed, expensive in changes:
        when = max(changed, start)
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
    for begin, end in yesterday:
        finish = end or "24:00"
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


def period(value: str | None) -> str | None:
    """hp (peak), hc (off-peak) or None from a tariff state."""
    words = slugify(value or "").split("_")
    if (
        "hc" in words
        or "creuses" in words
        or "creuse" in words
        or "offpeak" in words
        or ("off" in words and "peak" in words)
    ):
        return "hc"
    if "hp" in words or "pleines" in words or "pleine" in words or "peak" in words:
        return "hp"
    return None


def colour(value: str | None) -> int | None:
    """The Tempo colour of a tariff state: 0 blue, 1 white, 2 red, None."""
    words = slugify(value or "").split("_")
    for i, names in enumerate(COLOURS):
        if any(n in words for n in names):
            return i
    return None


def restate(value: str, target_period: str | None, target_colour: int | None) -> str:
    """A tariff state written as `value` is, with another period and colour: "hp_rouge" at off-peak on a blue day
    is "hc_bleu". The words keep their language (bleu or blue)."""
    words = slugify(value).split("_")
    if target_period is not None and period(value) not in (None, target_period):
        swap = {
            "hp": "hc",
            "hc": "hp",
            "pleines": "creuses",
            "creuses": "pleines",
            "pleine": "creuse",
            "creuse": "pleine",
        }
        if "peak" in words and target_period == "hc" and "off" not in words:
            words.insert(words.index("peak"), "off")
        elif "off" in words and target_period == "hp":
            words.remove("off")
        words = [swap.get(w, w) for w in words]
    if target_colour is not None and (current := colour(value)) is not None:
        french = COLOURS[current][0] in words
        new = COLOURS[target_colour][0 if french else 1]
        words = [new if w in COLOURS[current] else w for w in words]
    return "_".join(words)


def predict(
    yesterday: list[tuple[datetime, str]],
    start: datetime,
    now: datetime,
    current: str | None,
    tomorrow: str | None,
    expensive: Callable[[str], bool],
) -> list[tuple[datetime, bool]]:
    """Today's tariff changes as yesterday's a day later (`start`: yesterday midnight), told expensive or not with
    today's colour: yesterday's peak hours on a blue day are expensive today if today is red. Where yesterday's colour
    changed (a Tempo day starts at 06:00) and today's change is still to come, the colour after it is tomorrow's,
    when known. A state with no period (or a current state with none) is taken as yesterday's."""
    change_at = None
    for (_, before), (when, after) in pairwise(yesterday):
        if colour(before) is not None and colour(after) is not None and colour(before) != colour(after):
            change_at = when + timedelta(days=1)
            break
    now_colour, next_colour = colour(current), colour(tomorrow)
    out = []
    for when, raw in yesterday:
        moved = max(when, start) + timedelta(days=1)
        later = change_at is not None and now < change_at <= moved
        target = next_colour if later else now_colour
        if current is not None and period(current) and period(raw) and target is not None:
            out.append((moved, expensive(restate(current, period(raw), target))))
        else:
            out.append((moved, expensive(raw)))
    return out


def tomorrow_expensive(current: str | None, tomorrow: str | None, expensive: Callable[[str], bool]) -> bool | None:
    """Whether tomorrow has expensive hours: its peak hours, written as the current state is, with its colour; the
    tomorrow state itself when the current one has no period. None when tomorrow is unknown."""
    if not tomorrow or tomorrow in ("unknown", "unavailable"):
        return None
    if current and period(current) and colour(tomorrow) is not None and colour(current) is not None:
        return expensive(restate(current, "hp", colour(tomorrow)))
    return expensive(tomorrow) or expensive(f"hp_{slugify(tomorrow)}") or expensive(f"{slugify(tomorrow)}_hp")
