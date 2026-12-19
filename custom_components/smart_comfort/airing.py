"""Airing: whether a room's windows should be opened or closed now, and how fast an open window clears its CO₂.

Pure Python. The advice weighs what airing would do for the room (CO₂ above its target, damp air the outdoor air would
dry, warmth the cooler outdoor air would take away, a summer night included) against what it would cost (hotter or
much more humid air coming in, cold outdoors once nothing calls for airing). A need wins over a cost: a short airing
clears the CO₂ even on a cold winter day, then the window can be closed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any

ADVICE_OPEN = "open"
ADVICE_KEEP_OPEN = "keep_open"
ADVICE_CLOSE = "close"
ADVICE_KEEP_CLOSED = "keep_closed"
ADVICES = (ADVICE_OPEN, ADVICE_KEEP_OPEN, ADVICE_CLOSE, ADVICE_KEEP_CLOSED)

REASON_CO2 = "co2"
REASON_DRY = "dry"
REASON_COOL = "cool"
REASON_HEAT = "heat"
REASON_HUMID = "humid"
REASON_COLD = "cold"

# Outdoor CO₂ (ppm): what airing brings the room down towards.
OUTDOOR_CO2 = 420.0
# g/m³ the outdoor air must hold more than the room's for airing to make it more humid.
HUMID_MARGIN = 2.0
# Minutes of airing before its efficiency is told.
EFFICIENCY_AFTER = 2


@dataclass(frozen=True)
class Advice:
    advice: str
    reason: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"advice": self.advice, "reason": self.reason}


def advise(
    *,
    open_now: bool,
    temperature: float | None,
    outdoor: float | None,
    co2: float | None,
    co2_target: float | None,
    drier: float | None,
    damp: bool,
    dry_margin: float,
    warm_from: float | None,
    cool_margin: float,
    hot_margin: float,
    cold_below: float | None,
) -> Advice:
    """What to do with the room's windows now. `drier`: how much less water (g/m³) the outdoor air holds than the
    room's; `damp`: the room is too humid (or at risk of condensation)."""
    needs = []
    if co2 is not None and co2_target is not None and co2 > co2_target:
        needs.append(REASON_CO2)
    if damp and drier is not None and drier >= dry_margin:
        needs.append(REASON_DRY)
    cooling = (
        temperature is not None
        and outdoor is not None
        and (warm_from is None or temperature >= warm_from)
        and (cold_below is None or outdoor > cold_below)
        and temperature - outdoor >= cool_margin
    )
    if cooling:
        needs.append(REASON_COOL)
    if needs:
        return Advice(ADVICE_KEEP_OPEN if open_now else ADVICE_OPEN, needs[0])
    costs = []
    if temperature is not None and outdoor is not None and outdoor - temperature >= hot_margin:
        costs.append(REASON_HEAT)
    if drier is not None and drier <= -HUMID_MARGIN:
        costs.append(REASON_HUMID)
    if outdoor is not None and cold_below is not None and outdoor <= cold_below:
        costs.append(REASON_COLD)
    if costs:
        return Advice(ADVICE_CLOSE if open_now else ADVICE_KEEP_CLOSED, costs[0])
    return Advice(ADVICE_KEEP_OPEN if open_now else ADVICE_KEEP_CLOSED)


def efficiency(
    start: datetime, start_co2: float | None, now: datetime, co2: float | None, target: float | None
) -> dict[str, Any] | None:
    """How well an open window airs the room: CO₂ drop (ppm a minute), air changes an hour (from the decay towards the
    outdoor CO₂) and minutes left to the target. None before EFFICIENCY_AFTER minutes or without CO₂ readings."""
    minutes = (now - start).total_seconds() / 60
    if minutes < EFFICIENCY_AFTER or start_co2 is None or co2 is None:
        return None
    out: dict[str, Any] = {"minutes": round(minutes), "drop": round((start_co2 - co2) / minutes, 1)}
    before, left = start_co2 - OUTDOOR_CO2, co2 - OUTDOOR_CO2
    if before > 0 and 0 < left < before:
        ach = 60 * math.log(before / left) / minutes
        out["ach"] = round(ach, 1)
        if target is not None and OUTDOOR_CO2 < target < co2:
            out["eta"] = math.ceil(60 * math.log(left / (target - OUTDOOR_CO2)) / ach)
    return out
