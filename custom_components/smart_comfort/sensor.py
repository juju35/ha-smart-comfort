"""Sensors: active alerts, comfort of each room, last notification."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Final

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import SmartComfortConfigEntry
from .airing import ADVICES
from .briefing import DAY_TYPES
from .config import Room
from .const import KINDS, SEVERITY_CRITICAL, SEVERITY_INFO, SEVERITY_WARNING
from .engine import _severity_rank
from .entity import SmartComfortEntity
from .status import comfort_gap, episode_info, room_info

STATE_OK = "ok"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SmartComfortConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    m = entry.runtime_data
    entities: list[SensorEntity] = [
        ActiveAlertsSensor(m, entry.entry_id, "alerts"),
        LastNotificationSensor(m, entry.entry_id, "last_notification"),
        DaySensor(m, entry.entry_id, "day"),
    ]
    rooms = [RoomSensor(m, entry.entry_id, room) for room in m.settings.rooms]
    scores = [ComfortScoreSensor(m, entry.entry_id, room) for room in m.settings.rooms]
    # How long a room has had an alert, an opening open: one per room (with openings).
    since: list[SensorEntity] = [AlertSinceSensor(m, entry.entry_id, room) for room in m.settings.rooms]
    since += [OpenSinceSensor(m, entry.entry_id, room) for room in m.settings.rooms if room.openings]
    # What to do with the windows now: one per room with openings.
    since += [AiringSensor(m, entry.entry_id, room) for room in m.settings.rooms if room.openings]
    # Sensors of removed rooms are removed from the registry instead of staying orphaned.
    current = {sensor.unique_id for sensor in [*rooms, *scores, *since]}
    prefixes = tuple(f"{entry.entry_id}_{p}_" for p in ("room", "comfort", "alert_since", "open_since", "airing"))
    registry = er.async_get(hass)
    for reg in er.async_entries_for_config_entry(registry, entry.entry_id):
        if reg.domain == "sensor" and reg.unique_id.startswith(prefixes) and reg.unique_id not in current:
            registry.async_remove(reg.entity_id)
    async_add_entities([*entities, *rooms, *scores, *since])


class DaySensor(SmartComfortEntity, SensorEntity):
    """Today's type from the forecast (cold, cool, mild, hot, very hot), its high, low and gestures."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options: ClassVar[list[str]] = list(DAY_TYPES)
    _attr_icon = "mdi:weather-partly-cloudy"
    _unrecorded_attributes = frozenset({"actions"})

    @property
    def native_value(self) -> str | None:
        day = self.manager.day
        return day.kind if day is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        day = self.manager.day
        attributes = day.as_dict() if day is not None else {}
        attributes.pop("type", None)
        return {**attributes, "expensive": self.manager.expensive()}


class ActiveAlertsSensor(SmartComfortEntity, SensorEntity):
    """Number of active problems (notified or not), listed in the attributes."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset(
        {"alerts", "snoozes", "holds", "outdoor_temperature", "outdoor_noise", "outdoor_air_quality", "suggestions"}
    )

    @property
    def native_value(self) -> int:
        return len(self.manager.engine.active())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        now = dt_util.utcnow()
        engine = self.manager.engine
        active = list(engine.active())
        return {
            "alerts": [episode_info(self.manager, ep, now) for ep in active],
            "severity": self._worst_severity(active),
            "snoozes": {k: v.isoformat() for k, v in engine.snoozes.items() if v > now},
            # Devices paused or boosted by an action, until when.
            "holds": self.manager.holds(now),
            "outdoor_temperature": self.manager.outdoor(),
            "outdoor_noise": self.manager.outdoor_noise(),
            "outdoor_air_quality": self.manager.outdoor_air(),
            # The learned suggestions (the mini card shows the first, accepted or dismissed by an admin).
            "suggestions": self.manager.suggestions(now),
        }

    def _worst_severity(self, active: list[Any]) -> str | None:
        """The most serious severity among the active alerts (critical over warning over info), None when none."""
        worst: str | None = None
        for ep in active:
            room = self.manager.settings.room(ep.room)
            settings = room.alerts.get(ep.kind) if room else None
            if settings is None:
                continue
            if worst is None or _severity_rank(settings.severity) > _severity_rank(worst):
                worst = settings.severity
        return worst


class RoomSensor(SmartComfortEntity, SensorEntity):
    """Worst active problem of a room, or ok."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options: ClassVar[list[str]] = [STATE_OK, *KINDS]
    _unrecorded_attributes = frozenset(
        {
            "temperature",
            "co2",
            "tvoc",
            "hcho",
            "humidity",
            "noise",
            "pm25",
            "pm10",
            "air_quality",
            "open",
            "ignored_openings",
            "alerts",
            "handled",
            "devices",
            "stale_sensors",
            "families",
            "lights",
            "lighting_phase",
            "score_penalty",
            "dew_point",
            "limits",
            "heat_rate",
            "shower",
        }
    )

    def __init__(self, manager: Any, entry_id: str, room: Room) -> None:
        super().__init__(manager, entry_id, "room", f"room_{room.id}")
        self.room = room
        self._attr_translation_placeholders = {"room": room.name}

    def _episodes(self) -> list[Any]:
        return [e for e in self.manager.engine.active() if e.room == self.room.id]

    @property
    def native_value(self) -> str:
        episodes = self._episodes()
        return episodes[0].kind if episodes else STATE_OK

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        # The room's name as set in Smart Comfort, for the mini card (the entity name is translated around it).
        return {"room_name": self.room.name, **room_info(self.manager, self.room, dt_util.utcnow())}


# Share of a room's comfort score a problem under way keeps, by its severity. Applied one after the other, so a room
# only reaches 0 when nothing goes (two warnings: 31, not 0).
SCORE_FACTOR: Final = {SEVERITY_INFO: 0.81, SEVERITY_WARNING: 0.56, SEVERITY_CRITICAL: 0.25}


def comfort_score(manager: Any, room: Room) -> int:
    """100 when nothing is wrong in the room: less what is short of an alert (comfort_gap), then each problem under way
    keeps a share of it by its severity (SCORE_FACTOR), never below 0."""
    score = float(100 - comfort_gap(manager, room))
    for episode in manager.engine.active():
        if episode.room != room.id:
            continue
        settings = room.alerts.get(episode.kind)
        score *= SCORE_FACTOR.get(settings.severity if settings else SEVERITY_INFO, SCORE_FACTOR[SEVERITY_INFO])
    return max(0, round(score))


class ComfortScoreSensor(SmartComfortEntity, SensorEntity):
    """How comfortable a room is right now, 0 to 100: its long-term statistics give the day's or the week's."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(self, manager: Any, entry_id: str, room: Room) -> None:
        super().__init__(manager, entry_id, "comfort", f"comfort_{room.id}")
        self.room = room
        self._attr_translation_placeholders = {"room": room.name}

    @property
    def native_value(self) -> int:
        return comfort_score(self.manager, self.room)


class AlertSinceSensor(SmartComfortEntity, SensorEntity):
    """Since when the room has an alert (its oldest one under way), kept across restarts; none without one."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, manager: Any, entry_id: str, room: Room) -> None:
        super().__init__(manager, entry_id, "alert_since", f"alert_since_{room.id}")
        self.room = room
        self._attr_translation_placeholders = {"room": room.name}

    @property
    def native_value(self) -> datetime | None:
        return min((ep.since for ep in self.manager.engine.active() if ep.room == self.room.id), default=None)


class OpenSinceSensor(SmartComfortEntity, SensorEntity):
    """Since when an opening of the room is open, kept across restarts; none while all are closed."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, manager: Any, entry_id: str, room: Room) -> None:
        super().__init__(manager, entry_id, "open_since", f"open_since_{room.id}")
        self.room = room
        self._attr_translation_placeholders = {"room": room.name}

    @property
    def native_value(self) -> datetime | None:
        return self.manager.open_since.get(self.room.id)


class AiringSensor(SmartComfortEntity, SensorEntity):
    """What to do with the room's windows now: open, keep open, close or keep closed; why, and how well an open window
    airs the room (CO₂ drop, air changes an hour, minutes left to the target)."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options: ClassVar[list[str]] = list(ADVICES)

    def __init__(self, manager: Any, entry_id: str, room: Room) -> None:
        super().__init__(manager, entry_id, "airing", f"airing_{room.id}")
        self.room = room
        self._attr_translation_placeholders = {"room": room.name}

    @property
    def native_value(self) -> str | None:
        advice = self.manager.advice.get(self.room.id)
        return advice.advice if advice is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        advice = self.manager.advice.get(self.room.id)
        reading = self.manager.readings.get(self.room.id)
        return {
            "reason": advice.reason if advice is not None else None,
            **((reading.airing or {}) if reading is not None else {}),
        }


class LastNotificationSensor(SmartComfortEntity, SensorEntity):
    """Time of the last notification, with its text."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self) -> datetime | None:
        last = self.manager.last_notification
        return dt_util.parse_datetime(last["at"]) if last else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        last = self.manager.last_notification or {}
        return {k: last.get(k) for k in ("title", "message", "severity", "alerts")}
