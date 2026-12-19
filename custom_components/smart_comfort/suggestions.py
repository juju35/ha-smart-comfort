"""Learned suggestions: habits spotted over the last two weeks, each with the setting change that would fit them.

Pure Python. An alert notified again and again without ever being acknowledged: its threshold eased by a step (an
advice alert — open or close the windows… — turned off in that room); a device changed by hand again and again: it
starts a degree later. Each suggestion has a stable id; a dismissed (or accepted) one stays away for DISMISS_DAYS.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta
from typing import Any

from .config import Settings
from .const import (
    KIND_AIR_TO_DRY,
    KIND_BAD_AIR_OUTSIDE,
    KIND_CAN_CLOSE,
    KIND_CLOSE_WINDOWS,
    KIND_CONDENSATION,
    KIND_NOISY_OUTSIDE,
    KIND_PELLETS_LOW,
    KIND_TOO_COLD,
    KIND_VENTILATE,
    KIND_WINDOW_OPEN_COLD,
)

WINDOW_DAYS = 14
MIN_COUNT = 5
DISMISS_DAYS = 30
# Advice alerts: turned off rather than eased.
ADVICE_KINDS = frozenset(
    {
        KIND_VENTILATE,
        KIND_CLOSE_WINDOWS,
        KIND_AIR_TO_DRY,
        KIND_WINDOW_OPEN_COLD,
        KIND_CAN_CLOSE,
        KIND_NOISY_OUTSIDE,
        KIND_BAD_AIR_OUTSIDE,
    }
)
# Alerts whose threshold is eased downwards.
LOWER_KINDS = frozenset({KIND_TOO_COLD, KIND_CONDENSATION, KIND_PELLETS_LOW})

TYPE_ALERT_OFF = "alert_off"
TYPE_THRESHOLD = "alert_threshold"
TYPE_START_LATER = "start_later"


def _recent(times: Iterable[str], since: datetime) -> int:
    count = 0
    for at in times:
        try:
            if datetime.fromisoformat(at) >= since:
                count += 1
        except (TypeError, ValueError):
            continue
    return count


def suggest(
    settings: Settings,
    history: Iterable[Mapping[str, Any]],
    manual: Mapping[str, Iterable[str]],
    dismissed: Mapping[str, datetime],
    now: datetime,
) -> list[dict[str, Any]]:
    """The suggestions now, most frequent habit first. `history`: the alerts over (Episode.finished); `manual`: the
    times each device was changed by hand (ISO)."""
    since = now - timedelta(days=WINDOW_DAYS)
    out: list[dict[str, Any]] = []
    ignored: Counter[tuple[str, str]] = Counter()
    for entry in history:
        try:
            ended = datetime.fromisoformat(str(entry.get("end")))
        except (TypeError, ValueError):
            continue
        # Notified and never acknowledged (from 4.0: before, whether they were is not known).
        if ended >= since and entry.get("notified") and entry.get("acknowledged") is False:
            ignored[(str(entry.get("room")), str(entry.get("kind")))] += 1
    for (room_id, kind), count in ignored.items():
        room = settings.room(room_id)
        alert = room.alerts.get(kind) if room else None
        if room is None or alert is None or count < MIN_COUNT or not alert.enabled:
            continue
        base = {"room": room.id, "room_name": room.name, "kind": kind, "count": count}
        if kind in ADVICE_KINDS:
            out.append({"id": f"{TYPE_ALERT_OFF}:{room.id}:{kind}", "type": TYPE_ALERT_OFF, **base})
        elif alert.threshold is not None:
            step = alert.escalation if alert.escalation > 0 else max(alert.hysteresis * 2, 1.0)
            value = alert.threshold - step if kind in LOWER_KINDS else alert.threshold + step
            out.append(
                {"id": f"{TYPE_THRESHOLD}:{room.id}:{kind}", "type": TYPE_THRESHOLD, "value": round(value, 1), **base}
            )
    for room in settings.rooms:
        devices = [(room.climate, "cool_above")] if room.climate else []
        devices += [(fan, "on_above") for fan in room.fans if fan.on_above is not None]
        for dev, key in devices:
            count = _recent(manual.get(dev.entity_id, ()), since)
            if count < MIN_COUNT:
                continue
            value = round(float(getattr(dev, key)) + 1.0, 1)
            out.append(
                {
                    "id": f"{TYPE_START_LATER}:{room.id}:{dev.entity_id}",
                    "type": TYPE_START_LATER,
                    "room": room.id,
                    "room_name": room.name,
                    "entity_id": dev.entity_id,
                    "key": key,
                    "value": value,
                    "count": count,
                }
            )
    out = [s for s in out if (until := dismissed.get(s["id"])) is None or until <= now]
    return sorted(out, key=lambda s: -s["count"])


def apply(options: dict[str, Any], settings: Settings, suggestion: Mapping[str, Any]) -> dict[str, Any]:
    """The options with the suggestion applied (a copy is expected: they are changed in place and returned)."""
    index = next(i for i, room in enumerate(settings.rooms) if room.id == suggestion["room"])
    raw = options["rooms"][index]
    kind = suggestion.get("kind")
    if suggestion["type"] == TYPE_ALERT_OFF:
        raw.setdefault("alerts", {}).setdefault(kind, {})["enabled"] = False
    elif suggestion["type"] == TYPE_THRESHOLD:
        raw.setdefault("alerts", {}).setdefault(kind, {})["threshold"] = suggestion["value"]
    else:
        entity_id, key = suggestion["entity_id"], suggestion["key"]
        family = "climate" if entity_id.startswith("climate.") else "fans"
        items = raw.get(family)
        single = not isinstance(items, list)
        items = [items] if single else list(items)
        for i, item in enumerate(items):
            item_id = item if isinstance(item, str) else item.get("entity_id")
            if item_id == entity_id:
                items[i] = {**({"entity_id": item} if isinstance(item, str) else item), key: suggestion["value"]}
        raw[family] = items[0] if single else items
    return options
