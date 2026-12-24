"""Notification texts of a digest, from the translations `common.*` strings. Pure Python."""

from __future__ import annotations

import logging
from datetime import datetime

from .const import (
    KIND_AIR_TO_DRY,
    KIND_BAD_AIR_OUTSIDE,
    KIND_CAN_CLOSE,
    KIND_CLOSE_WINDOWS,
    KIND_CO2,
    KIND_CONDENSATION,
    KIND_HCHO,
    KIND_HEATING_FAULT,
    KIND_HUMIDITY,
    KIND_NOISE,
    KIND_NOISY_OUTSIDE,
    KIND_PELLETS_LOW,
    KIND_POLLUTED,
    KIND_TANK_FULL,
    KIND_TOO_COLD,
    KIND_TOO_HOT,
    KIND_TVOC,
    KIND_VENTILATE,
    KIND_WINDOW_OPEN_COLD,
)
from .engine import REASON_NEW, REASON_WORSE, Digest, Summary, _severity_rank
from .units import fill

_LOGGER = logging.getLogger(__name__)

ICONS = {
    KIND_TOO_HOT: "🌡️",
    KIND_CLOSE_WINDOWS: "🔥",
    KIND_VENTILATE: "🪟",
    KIND_TOO_COLD: "❄️",
    KIND_WINDOW_OPEN_COLD: "🥶",
    KIND_CAN_CLOSE: "✅",
    KIND_CO2: "🌬️",
    KIND_TVOC: "🧪",
    KIND_HCHO: "⚗️",
    KIND_POLLUTED: "🌫️",
    KIND_HUMIDITY: "💧",
    KIND_CONDENSATION: "🍄",
    KIND_AIR_TO_DRY: "🪟",
    KIND_TANK_FULL: "🪣",
    KIND_HEATING_FAULT: "🔧",
    KIND_PELLETS_LOW: "🪵",
    KIND_NOISE: "🔊",
    KIND_NOISY_OUTSIDE: "🔇",
    KIND_BAD_AIR_OUTSIDE: "😷",
}

# Names of the fine particles in the polluted air lines (the index has a line of its own).
POLLUTANTS = {"pm25": "PM2.5", "pm10": "PM10"}

# English fallbacks, used when a translation is missing or broken.
FALLBACK = {
    "title_one": "{room}",
    "title_many": "{count} comfort alerts",
    "room_line": "{room}: {problem}",
    "decimal": ".",
    "duration_minutes": "{minutes} min",
    "duration_hours": "{hours} h {minutes:02d}",
    "since": "for {duration}",
    "worse": "getting worse",
    "line_too_hot": "{value} °C, above {threshold} °C",
    "line_too_cold": "{value} °C, below {threshold} °C",
    "line_ventilate": "{temperature} °C inside, {outdoor} °C outside — open the windows",
    "line_close_windows": "{outdoor} °C outside, {temperature} °C inside — close {openings}",
    "line_window_open_cold": "{openings} open, {outdoor} °C outside",
    "line_can_close": "CO₂ back to {value} ppm, {outdoor} °C outside — you can close {openings}",
    "line_can_close_rate": (
        "CO₂ back to {value} ppm ({ach} air changes an hour), {outdoor} °C outside — you can close {openings}"
    ),
    "line_co2_high": "CO₂ {value} ppm — air the room",
    "line_tvoc_high": "volatile organic compounds {value} µg/m³, above {threshold} µg/m³ — air the room",
    "line_hcho_high": "formaldehyde {value} µg/m³, above {threshold} µg/m³ — air the room",
    "line_polluted_air": "{pollutant} {value} µg/m³, above {threshold} µg/m³",
    "line_polluted_air_index": "air quality {value}/6, above {threshold}/6",
    "line_humidity_high": "humidity {value} % — air the room",
    "line_condensation_risk": "condensation risk: walls {value} °C above the dew point — air or dry the room",
    "line_condensation": "condensation: walls at the dew point — air or dry the room",
    "line_air_to_dry": "{value} g/m³ drier outside — open the windows to dry the room",
    "line_tank_full": "dehumidifier tank full — empty it",
    "line_heating_fault": "heating on but the room isn't warming ({value} °C, setpoint {threshold} °C)",
    "line_pellets_low": "pellets {value} %, below {threshold} %",
    "line_noise_high": "noise {value} dB, above {threshold} dB",
    "line_noisy_outside": "{value} dB outside — close {openings}",
    "line_bad_air_outside": "outdoor air quality {value}/6 — close {openings}",
    "action_snooze": "Snooze {hours} h",
    "action_snooze_minutes": "Snooze {minutes} min",
    "action_ack": "Got it",
    "household_too_hot": "Heat wave at home",
    "household_too_cold": "Cold spell at home",
    "household_room": "{room} {value} °C",
    "title_summary": "{room}: {count} alerts in {duration}",
    "line_summary": "{icons} — grouped to spare you the notifications, the room is quiet again",
}

DIGITS = {
    KIND_CO2: 0,
    KIND_CAN_CLOSE: 0,
    KIND_TVOC: 0,
    KIND_HCHO: 0,
    KIND_POLLUTED: 0,
    KIND_HUMIDITY: 0,
    KIND_PELLETS_LOW: 0,
    KIND_NOISE: 0,
    KIND_NOISY_OUTSIDE: 0,
    KIND_BAD_AIR_OUTSIDE: 0,
}


def format_text(texts: dict[str, str], key: str, **values: object) -> str:
    template = texts.get(key) or FALLBACK[key]
    try:
        return fill(texts, key, template, values)
    except (KeyError, IndexError, ValueError):
        _LOGGER.warning("Broken translation for %s: %s", key, template)
        return fill(texts, key, FALLBACK[key], values)


def number(texts: dict[str, str], value: object, digits: int = 1) -> str:
    if not isinstance(value, (int, float)):
        return "?"
    text = f"{value:.{digits}f}"
    return text.replace(".", texts.get("decimal") or ".")


def duration(texts: dict[str, str], minutes: float) -> str:
    total = max(0, int(minutes))
    if total < 60:
        return format_text(texts, "duration_minutes", minutes=total)
    return format_text(texts, "duration_hours", hours=total // 60, minutes=total % 60)


def problem_text(
    texts: dict[str, str],
    kind: str,
    value: float | None,
    details: dict[str, object],
    names: dict[str, str] | None = None,
) -> str:
    """The problem of an episode in words ("27.4 °C, above 26 °C"): notification lines and calendar events."""
    names = names or {}
    digits = DIGITS.get(kind, 1)
    openings = ", ".join(names.get(o, o) for o in details.get("openings", []) or [])  # type: ignore[union-attr]
    key = f"line_{kind}"
    if kind == KIND_POLLUTED and details.get("metric") == "aqi":
        key = "line_polluted_air_index"
    elif kind == KIND_CONDENSATION and isinstance(value, (int, float)) and value <= 0:
        key = "line_condensation"  # At or below the dew point: condensing already.
    elif kind == KIND_CAN_CLOSE and isinstance(details.get("ach"), (int, float)):
        key = "line_can_close_rate"  # How well the window aired the room.
    return format_text(
        texts,
        key,
        value=number(texts, value, digits),
        threshold=number(texts, details.get("threshold"), digits),
        outdoor=number(texts, details.get("outdoor")),
        temperature=number(texts, details.get("temperature")),
        openings=openings,
        pollutant=POLLUTANTS.get(str(details.get("metric")), "PM2.5"),
        ach=number(texts, details.get("ach")),
    )


def render(
    digest: Digest, texts: dict[str, str], now: datetime, names: dict[str, str] | None = None
) -> tuple[str, str, str]:
    """(title, message, icon) of a digest. `names`: friendly names of the openings."""
    names = names or {}
    lines: list[str] = []
    problems: list[str] = []
    for item in digest.items:
        ep = item.episode
        if item.household:
            problem = ", ".join(
                format_text(texts, "household_room", room=room, value=number(texts, e.value))
                for room, e in zip(item.rooms, item.all_episodes, strict=False)
            )
            room_label = format_text(texts, f"household_{ep.kind}")
        else:
            problem = problem_text(texts, ep.kind, ep.value, ep.details, names)
            room_label = item.room_name
        if item.reason == REASON_WORSE:
            problem += f" ({format_text(texts, 'worse')})"
        elif item.reason != REASON_NEW:
            problem += (
                f" ({format_text(texts, 'since', duration=duration(texts, (now - ep.since).total_seconds() / 60))})"
            )
        problems.append(problem)
        line = format_text(texts, "room_line", room=room_label, problem=problem)
        lines.append(f"{ICONS.get(ep.kind, '')} {line}".strip())
    top = max(digest.items, key=lambda i: (i.reason != "ongoing", _severity_rank(i.severity)))
    icon = ICONS.get(top.episode.kind, "")
    if len(digest.items) == 1:
        title = format_text(
            texts,
            "title_one",
            room=format_text(texts, f"household_{top.episode.kind}") if top.household else top.room_name,
        )
        message = problems[0]
    else:
        title = format_text(texts, "title_many", count=len(digest.items))
        message = "\n".join(lines)
    return f"{icon} {title}".strip(), message, icon


def render_summary(summary: Summary, texts: dict[str, str]) -> tuple[str, str]:
    """(title, message) of a flood guard summary."""
    minutes = (summary.end - summary.start).total_seconds() / 60
    title = format_text(
        texts, "title_summary", room=summary.room_name, count=summary.count, duration=duration(texts, minutes)
    )
    icons = " ".join(ICONS.get(kind, "") for kind in summary.kinds).strip()
    return title, format_text(texts, "line_summary", icons=icons)
