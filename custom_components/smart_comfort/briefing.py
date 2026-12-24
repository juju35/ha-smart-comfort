"""Morning briefing: the day's type from the forecast and the gestures of the day. Pure Python."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time
from typing import Any

from .message import number
from .units import fill

DAY_COLD = "cold"
DAY_COOL = "cool"
DAY_MILD = "mild"
DAY_HOT = "hot"
DAY_VERY_HOT = "very_hot"
DAY_TYPES = (DAY_COLD, DAY_COOL, DAY_MILD, DAY_HOT, DAY_VERY_HOT)
HOT_DAYS = frozenset({DAY_HOT, DAY_VERY_HOT})

DETAIL_SUMMARY = "summary"
DETAIL_NORMAL = "normal"
DETAIL_DETAILED = "detailed"

# Gestures: the person's (to do) or Smart Comfort's (auto).
ACTION_AIR_MORNING = "air_morning"
ACTION_SHADE = "shade"
ACTION_PRECOOL = "precool"
ACTION_NIGHT_COOLING = "night_cooling"
ACTION_TARIFF = "tariff"

# Night cooling: worth opening once it is this much cooler outdoors than indoors.
NIGHT_COOLING_GAP = 2.0
# Without an hourly forecast: air before 10:00, open again from 22:00.
AIR_UNTIL = time(10, 0)
NIGHT_FROM = time(22, 0)


def day_type(high: float | None, cutoffs: tuple[float, ...]) -> str | None:
    """The day's type from its forecast high: below each cutoff in turn cold, cool, mild, hot; very hot above."""
    if high is None:
        return None
    for kind, cutoff in zip(DAY_TYPES, cutoffs, strict=False):
        if high < cutoff:
            return kind
    return DAY_TYPES[min(len(cutoffs), len(DAY_TYPES) - 1)]


@dataclass
class Action:
    key: str
    at: str | None = None  # "HH:MM", local
    auto: bool = False
    values: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {"key": self.key, "at": self.at, "auto": self.auto, **self.values}


@dataclass
class Day:
    """What the briefing says about today."""

    kind: str | None
    high: float | None
    low: float | None
    change: float | None  # Today's forecast high less yesterday's measured high.
    tomorrow_high: float | None
    actions: list[Action]

    def as_dict(self) -> dict[str, Any]:
        return {
            "type": self.kind,
            "high": self.high,
            "low": self.low,
            "change": self.change,
            "tomorrow_high": self.tomorrow_high,
            "actions": [a.as_dict() for a in self.actions],
        }


def _hhmm(value: datetime | time) -> str:
    return value.strftime("%H:%M")


def _first(hourly: list[tuple[datetime, float]], after: datetime, test) -> datetime | None:
    return next((t for t, temp in hourly if t >= after and test(temp)), None)


def plan(
    now: datetime,
    high: float | None,
    low: float | None,
    tomorrow_high: float | None,
    yesterday_high: float | None,
    hourly: list[tuple[datetime, float]],
    indoor: float | None,
    cutoffs: tuple[float, ...],
    *,
    covers: bool = False,
    cooled: list[str] | None = None,
    precool_margin: float = 0.0,
    expensive: bool = False,
    tariff_reduce: float = 0.0,
) -> Day:
    """Today's type and gestures. `now` and the hourly forecast are local; `indoor` is the mean of the living spaces;
    `cooled` the rooms with an air conditioner."""
    kind = day_type(high, cutoffs)
    change = round(high - yesterday_high, 1) if high is not None and yesterday_high is not None else None
    actions: list[Action] = []
    if kind in HOT_DAYS:
        if indoor is not None and hourly:
            warmer = _first(hourly, now, lambda temp: temp >= indoor)
            if warmer is not None and warmer > now:
                actions.append(Action(ACTION_AIR_MORNING, _hhmm(warmer)))
        elif now.time() < AIR_UNTIL:
            actions.append(Action(ACTION_AIR_MORNING, _hhmm(AIR_UNTIL)))
        if covers:
            actions.append(Action(ACTION_SHADE, auto=True))
        if cooled and precool_margin > 0:
            actions.append(Action(ACTION_PRECOOL, auto=True, values={"rooms": cooled, "margin": precool_margin}))
        night = None
        if indoor is not None and hourly:
            evening = now.replace(hour=17, minute=0, second=0, microsecond=0)
            night = _first(hourly, max(now, evening), lambda temp: temp <= indoor - NIGHT_COOLING_GAP)
            if night is not None:
                actions.append(Action(ACTION_NIGHT_COOLING, _hhmm(night)))
        elif low is not None and indoor is not None and low <= indoor - NIGHT_COOLING_GAP:
            actions.append(Action(ACTION_NIGHT_COOLING, _hhmm(NIGHT_FROM)))
    if expensive and tariff_reduce > 0:
        actions.append(Action(ACTION_TARIFF, auto=True, values={"reduce": tariff_reduce}))
    return Day(kind, high, low, change, tomorrow_high, actions)


FALLBACK = {
    "brief_title": "{day} · {high} °C",
    "brief_title_unknown": "Comfort for today",
    "brief_change_up": "{change} °C warmer than yesterday",
    "brief_change_down": "{change} °C cooler than yesterday",
    "brief_low": "low {low} °C",
    "brief_tomorrow": "tomorrow {high} °C",
    "brief_air_morning": "Air the rooms now, close them before {at}",
    "brief_shade": "The shutters follow the sun",
    "brief_precool": "Pre-cooling: {rooms} from {margin} °C below the cooling threshold",
    "brief_night_cooling": "Open the windows from {at} to cool the home for the night",
    "brief_tariff": "Expensive hours: heating {reduce} °C lower",
    "brief_room": "{room} {value} °C",
    "day_cold": "Cold day",
    "day_cool": "Cool day",
    "day_mild": "Mild day",
    "day_hot": "Hot day",
    "day_very_hot": "Very hot day",
}


def _text(texts: dict[str, str], key: str, **values: object) -> str:
    """A briefing text from the translations (common.*), the English one when missing or broken."""
    template = texts.get(key) or FALLBACK[key]
    try:
        return fill(texts, key, template, values)
    except (KeyError, IndexError, ValueError):
        return fill(texts, key, FALLBACK[key], values)


def action_text(texts: dict[str, str], action: Action) -> str:
    values = dict(action.values)
    if "rooms" in values:
        values["rooms"] = ", ".join(values["rooms"])
    for key in ("margin", "reduce"):
        if key in values:
            values[key] = number(texts, values[key])
    line = _text(texts, f"brief_{action.key}", at=action.at or "", **values)
    return f"{action.at} {line}" if action.at else line


def render_briefing(
    day: Day, texts: dict[str, str], detail: str = DETAIL_NORMAL, rooms: list[tuple[str, float]] | None = None
) -> tuple[str, str]:
    """(title, message) of the briefing."""
    if day.kind is None:
        title = _text(texts, "brief_title_unknown")
    else:
        title = _text(texts, "brief_title", day=_text(texts, f"day_{day.kind}"), high=number(texts, day.high))
    facts = []
    if day.change is not None and abs(day.change) >= 0.5:
        key = "brief_change_up" if day.change > 0 else "brief_change_down"
        facts.append(_text(texts, key, change=number(texts, abs(day.change))))
    if day.low is not None:
        facts.append(_text(texts, "brief_low", low=number(texts, day.low)))
    if day.tomorrow_high is not None:
        facts.append(_text(texts, "brief_tomorrow", high=number(texts, day.tomorrow_high)))
    lines = [" · ".join(facts)] if facts else []
    if detail != DETAIL_SUMMARY:
        lines += [f"• {action_text(texts, a)}" for a in day.actions]
    if detail == DETAIL_DETAILED and rooms:
        lines.append(" · ".join(_text(texts, "brief_room", room=r, value=number(texts, v)) for r, v in rooms))
    return title, "\n".join(lines)
