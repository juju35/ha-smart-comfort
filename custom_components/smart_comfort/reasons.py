"""Why a device is in its state, in plain words: from its target and what holds it (a change by hand, a pause, a
boost, a rest, no response). Pure Python; the texts are the translations' `common.reason_*`."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from .units import fill

_LOGGER = logging.getLogger(__name__)

# Targets (control.py) by the reason they stand for; a heater's "heat:<mode>:<setpoint>" goes by its mode.
_BY_TARGET = {
    "cool": "cooling",
    "cool_night": "cooling",
    "off_open": "off_open",
    "on": "blowing",
    "on_night": "night",
    "night": "night",
    "off_night": "night",
    "boost": "boost",
    "purify": "purify",
    "shower": "shower",
    "dry": "drying",
    "dry_night": "drying",
    "shade": "shade",
    "shade_open": "shade",
    "glare": "glare",
    "winter_open": "winter_open",
    "winter_close": "winter_close",
    "night_close": "night_close",
    "night_open": "night_open",
    "lock": "lock",
    "wind": "wind",
    "rest": "rest",
    "central_on": "central_on",
}
_HEAT_MODES = {"comfort", "eco", "frost", "frost_open", "away", "off"}
# An air conditioner's program (#190): "cool:<level>[_night]:<setpoint>".
_COOL_LEVELS = {"comfort", "eco"}

FALLBACK = {
    "reason_cooling": "Cooling: the room is too warm",
    "reason_off_open": "Off: a window stays open",
    "reason_blowing": "Blowing: the room is warm",
    "reason_night": "Quieter for the night",
    "reason_boost": "Full speed: a window is open",
    "reason_purify": "Purifying: the air is polluted",
    "reason_shower": "Boosted after a shower",
    "reason_drying": "Drying: the room is damp",
    "reason_cool_comfort": "Cooling: comfort, {setpoint} °C",
    "reason_cool_eco": "Cooling: eco, {setpoint} °C",
    "reason_heat_comfort": "Comfort, {setpoint} °C",
    "reason_heat_eco": "Eco, {setpoint} °C",
    "reason_heat_frost": "Frost protection",
    "reason_heat_frost_open": "Frost protection: a window stays open",
    "reason_heat_away": "Away, {setpoint} °C",
    "reason_heat_off": "Off: no heating needed",
    "reason_shade": "Closed for the sun",
    "reason_glare": "Lowered for the glare",
    "reason_winter_open": "Open for the winter sun",
    "reason_winter_close": "Closed for the night or the cold",
    "reason_night_close": "Closed for the night",
    "reason_night_open": "Open for the day",
    "reason_lock": "Held for a weather warning",
    "reason_wind": "Retracted for the wind",
    "reason_central_on": "On: a room calls for heat",
    "reason_idle": "Nothing to do",
    "reason_manual": "Changed by hand: left alone until {time}",
    "reason_paused": "Paused until {time}",
    "reason_boosted": "Boosted until {time}",
    "reason_rest": "Resting after its longest run, until {time}",
    "reason_unresponsive": "Not responding to its commands",
}


def reason(
    target: str | None,
    *,
    manual: datetime | None = None,
    paused: datetime | None = None,
    boosted: datetime | None = None,
    resting: datetime | None = None,
    unresponsive: bool = False,
) -> tuple[str, dict[str, Any]] | None:
    """(reason code, its values) of a device; None when Smart Comfort never drove it."""
    for code, until in (("paused", paused), ("boosted", boosted), ("manual", manual), ("rest", resting)):
        if until is not None:
            return code, {"until": until}
    if unresponsive:
        return "unresponsive", {}
    if target is None:
        return None
    if target.startswith("heat:"):
        parts = target.split(":")
        mode = parts[1] if len(parts) > 1 and parts[1] in _HEAT_MODES else "off"
        setpoint = parts[2] if len(parts) > 2 else None
        return f"heat_{mode}", {"setpoint": setpoint}
    if target.startswith("cool:"):
        parts = target.split(":")
        level = parts[1].removesuffix("_night") if len(parts) > 1 else ""
        if level in _COOL_LEVELS:
            return f"cool_{level}", {"setpoint": parts[2] if len(parts) > 2 else None}
        return "cooling", {}
    return _BY_TARGET.get(target, "idle"), {}


def render_reason(texts: dict[str, str], code: str, values: dict[str, Any], local: Any = None) -> str:
    """The reason in words. `local`: turns a time into the local one (dt_util.as_local)."""
    key = f"reason_{code}"
    until = values.get("until")
    if isinstance(until, datetime):
        until = (local(until) if local else until).strftime("%H:%M")
    fields = {"time": until or "", "setpoint": values.get("setpoint") or "?"}
    template = texts.get(key) or FALLBACK[key]
    try:
        return fill(texts, key, template, fields)
    except (KeyError, IndexError, ValueError):
        _LOGGER.warning("Broken translation for %s: %s", key, template)
        return fill(texts, key, FALLBACK[key], fields)
