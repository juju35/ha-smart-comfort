"""How a room holds its warmth and what the sun brings it, learnt from its temperature. Pure Python.

Heat loss: with the heating and the air conditioning off, the openings closed and the sun down, a room cools towards the
outdoor temperature, dT/dt = -k (indoor - outdoor). `k` (per hour) tells how well it is insulated whatever the weather;
times the difference now, it is what the room loses an hour. The sun: with the same conditions while the sun is on its
facade, how much warmer the room got, less what it would have lost meanwhile.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

# A measure starts this long after the heating stopped (the radiators are still warm), with at least this difference
# between indoors and outdoors (°C).
SETTLE_MINUTES = 60
MIN_DIFFERENCE = 5.0
# It ends once the room lost LOSS_DROP °C (at least LOSS_MIN_HOURS later), or after LOSS_MAX_HOURS.
LOSS_DROP = 0.3
LOSS_MIN_HOURS = 1.0
LOSS_MAX_HOURS = 6.0
# Weight of a new measure in what was learnt, and the largest value kept (an opening left out of the room's list).
LOSS_WEIGHT = 0.3
LOSS_MAX = 0.3
# Insulation by the loss (per hour): good up to the first, average up to the second, else poor. A room at 20 °C with
# 5 °C outdoors loses 0.3 and 0.6 °C an hour at these.
LOSS_GOOD = 0.02
LOSS_AVERAGE = 0.04
INSULATION_GOOD, INSULATION_AVERAGE, INSULATION_POOR = "good", "average", "poor"
# A hole longer than this between two readings (minutes) breaks a measure: Home Assistant was off, or a sensor was.
MAX_GAP = 20


@dataclass
class ThermalReading:
    """A room at one instant. `active`: something heats or cools it (None: not known)."""

    temperature: float | None
    outdoor: float | None
    active: bool | None
    closed: bool
    sun_up: bool | None
    sunlit: bool


@dataclass
class SunDay:
    """What the sun brought a room on a day: °C (net of the room's losses), None while nothing could be measured, and
    the minutes it was on its facade."""

    day: str
    gain: float | None = None
    minutes: float = 0.0


@dataclass
class _Mark:
    start: datetime
    temperature: float
    outdoor: float
    last: datetime
    samples: int = 1


def insulation(loss: float | None) -> str | None:
    if loss is None:
        return None
    return INSULATION_GOOD if loss <= LOSS_GOOD else INSULATION_AVERAGE if loss <= LOSS_AVERAGE else INSULATION_POOR


class Thermal:
    """The learnt heat loss of each room, and its solar gain today."""

    def __init__(self) -> None:
        self.losses: dict[str, float] = {}
        self.suns: dict[str, SunDay] = {}
        self._quiet_since: dict[str, datetime] = {}
        self._marks: dict[str, _Mark] = {}
        self._sunlit: dict[str, tuple[datetime, float]] = {}

    def track(self, room: str, reading: ThermalReading, now: datetime, today: date) -> None:
        """One evaluation of a room: its measures go on, end or are dropped."""
        self._track_sun(room, reading, now, today)
        self._track_loss(room, reading, now)

    def _track_loss(self, room: str, r: ThermalReading, now: datetime) -> None:
        if r.active is not False or not r.closed or r.temperature is None or r.outdoor is None or r.sun_up is not False:
            self._quiet_since.pop(room, None)
            self._marks.pop(room, None)
            return
        since = self._quiet_since.setdefault(room, now)
        if (now - since).total_seconds() < SETTLE_MINUTES * 60:
            return
        mark = self._marks.get(room)
        if mark is None or (now - mark.last).total_seconds() > MAX_GAP * 60:
            self._marks.pop(room, None)
            if r.temperature - r.outdoor >= MIN_DIFFERENCE:
                self._marks[room] = _Mark(now, r.temperature, r.outdoor, now)
            return
        mark.last = now
        mark.samples += 1
        mark.outdoor += (r.outdoor - mark.outdoor) / mark.samples  # The mean outdoor temperature so far.
        hours = (now - mark.start).total_seconds() / 3600
        drop = mark.temperature - r.temperature
        if hours < LOSS_MIN_HOURS or (drop < LOSS_DROP and hours < LOSS_MAX_HOURS):
            return
        del self._marks[room]
        before, after = mark.temperature - mark.outdoor, r.temperature - mark.outdoor
        if before < MIN_DIFFERENCE or after <= 0:
            return
        measured = min(LOSS_MAX, max(0.0, math.log(before / after) / hours))
        learnt = self.losses.get(room)
        self.losses[room] = round(measured if learnt is None else learnt + LOSS_WEIGHT * (measured - learnt), 4)

    def _track_sun(self, room: str, r: ThermalReading, now: datetime, today: date) -> None:
        day = self.suns.get(room)
        if day is not None and day.day != today.isoformat():
            del self.suns[room]
            self._sunlit.pop(room, None)
        last = self._sunlit.pop(room, None)
        if not r.sunlit or r.temperature is None:
            return
        self._sunlit[room] = (now, r.temperature)
        if last is None:
            return
        minutes = (now - last[0]).total_seconds() / 60
        if minutes <= 0 or minutes > MAX_GAP:
            return
        sun = self.suns.setdefault(room, SunDay(today.isoformat()))
        sun.minutes = round(sun.minutes + minutes, 2)
        if r.active is not False or not r.closed:
            return  # Something else warms, cools or airs it: the sun's part is not known.
        lost = 0.0
        if (loss := self.losses.get(room)) is not None and r.outdoor is not None:
            lost = loss * (r.temperature - r.outdoor) * minutes / 60
        sun.gain = round((sun.gain or 0.0) + r.temperature - last[1] + lost, 4)

    def info(self, room: str, temperature: float | None, outdoor: float | None, today: date) -> dict[str, Any]:
        """The room's heat loss (what it loses an hour now, °C), its insulation, and what the sun brought it today."""
        loss = self.losses.get(room)
        now = None
        if loss is not None and temperature is not None and outdoor is not None:
            now = round(max(0.0, loss * (temperature - outdoor)), 2)
        sun = self.suns.get(room)
        if sun is not None and sun.day != today.isoformat():
            sun = None
        return {
            "loss": loss,
            "loss_now": now,
            "insulation": insulation(loss),
            "sun_gain": round(max(0.0, sun.gain), 1) if sun is not None and sun.gain is not None else None,
            "sun_minutes": round(sun.minutes) if sun is not None else None,
        }

    def keep(self, rooms: Iterable[str]) -> None:
        """Forgets the rooms no longer set up."""
        known = set(rooms)
        for per_room in (self.losses, self.suns, self._quiet_since, self._marks, self._sunlit):
            for key in [key for key in per_room if key not in known]:
                del per_room[key]

    def as_dict(self) -> dict[str, Any]:
        # The sun's part rounded (0.1 °C, a quarter of an hour): the state is written when it changes, not every minute.
        suns = {
            k: [s.day, None if s.gain is None else round(s.gain, 1), round(s.minutes / 15) * 15]
            for k, s in self.suns.items()
        }
        return {"losses": self.losses, "suns": suns}

    def restore(self, data: Mapping[str, Any]) -> None:
        for key, value in (data.get("losses") or {}).items():
            if isinstance(value, (int, float)):
                self.losses[str(key)] = min(LOSS_MAX, max(0.0, float(value)))
        for key, value in (data.get("suns") or {}).items():
            try:
                day, gain, minutes = value
                self.suns[str(key)] = SunDay(str(day), None if gain is None else float(gain), float(minutes))
            except (TypeError, ValueError):
                continue
