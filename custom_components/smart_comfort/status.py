"""Status of the alerts and rooms, shared by the sensors and the configuration panel."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Final

from homeassistant.util import dt as dt_util

from .briefing import DETAIL_SUMMARY, action_text, day_type, render_briefing
from .config import Room
from .const import (
    BOOST_FAMILIES,
    FLOOD_SUMMARY_AFTER,
    KIND_CO2,
    KIND_CONDENSATION,
    KIND_HUMIDITY,
    KIND_NOISE,
    KIND_POLLUTED,
    KIND_TOO_COLD,
    KIND_TOO_HOT,
    KIND_TVOC,
    LOCK_STATES,
    SEVERITY_INFO,
)
from .control import HOLD_BOOST, HOLD_PAUSE, DeviceState
from .engine import Episode, RoomReading, is_handled
from .lighting import phase
from .moisture import dew_point
from .reasons import reason, render_reason

if TYPE_CHECKING:
    from .manager import SmartComfort


def episode_info(manager: SmartComfort, ep: Episode, now: datetime) -> dict[str, Any]:
    room = manager.settings.room(ep.room)
    settings = room.alerts.get(ep.kind) if room else None
    return {
        "room": ep.room,
        "room_name": room.name if room else ep.room,
        "kind": ep.kind,
        "severity": settings.severity if settings else SEVERITY_INFO,
        "value": ep.value,
        "since": ep.since.isoformat(),
        "notified_at": ep.notified_at.isoformat() if ep.notified_at else None,
        "snoozed": manager.engine.snoozed(ep, now),
        "acknowledged": ep.acknowledged,
        "reminders": ep.reminders,
        "flooded": manager.engine.flooding(ep.room) and ep.notified_at is None,
        # Suppressed because a running device takes care of it (too hot: AC or fan; polluted air: a purifier).
        "handled": is_handled(ep, manager.handled),
        **{k: v for k, v in ep.details.items() if k != "openings"},
        "openings": ep.details.get("openings", []),
    }


# Comfortable relative humidity of a living space (%): HUMIDITY_PENALTY points off per % outside it, at most
# HUMIDITY_PENALTY_MAX.
HUMIDITY_RANGE: Final = (40.0, 60.0)
HUMIDITY_PENALTY: Final = 2
HUMIDITY_PENALTY_MAX: Final = 20
# Points off per °C a heated room is below its setpoint beyond SETPOINT_SLACK, at most SETPOINT_PENALTY_MAX.
SETPOINT_SLACK: Final = 0.5
SETPOINT_PENALTY: Final = 10
SETPOINT_PENALTY_MAX: Final = 30


def comfort_gap(
    manager: Any, room: Room, reading: RoomReading | None = None, states: dict[str, DeviceState] | None = None
) -> int:
    """Points off a room's comfort score short of an alert: below its heating setpoint, humidity out of the range.

    Not counted twice: no setpoint gap while the room has a too cold alert, no humidity one while it has a high
    humidity alert (those take their own points off). `reading` and `states`: the room's, the last evaluation's
    when not given.
    """
    if reading is None or states is None:
        reading, states = manager.current(room)
    alerting = {ep.kind for ep in manager.engine.episodes.values() if ep.active and ep.room == room.id}
    penalty = 0
    setpoints = manager.controller.heater_setpoints(room, states) if room.heating or room.climate else []
    if setpoints and reading.temperature is not None and KIND_TOO_COLD not in alerting:
        gap = max(setpoints) - reading.temperature - SETPOINT_SLACK
        if gap > 0:
            penalty += min(SETPOINT_PENALTY_MAX, round(gap * SETPOINT_PENALTY))
    if not room.is_annex and reading.humidity is not None and KIND_HUMIDITY not in alerting:
        low, high = HUMIDITY_RANGE
        off = max(low - reading.humidity, reading.humidity - high, 0)
        penalty += min(HUMIDITY_PENALTY_MAX, round(off * HUMIDITY_PENALTY))
    return penalty


# What each limit of a room is read from: its measure, its alert, the field of the alert.
_LIMITS: Final = (
    ("co2", KIND_CO2, "threshold"),
    ("tvoc", KIND_TVOC, "threshold"),
    ("pm25", KIND_POLLUTED, "threshold"),
    ("pm10", KIND_POLLUTED, "pm10_threshold"),
    ("humidity", KIND_HUMIDITY, "threshold"),
    ("noise", KIND_NOISE, "threshold"),
)


def room_limits(room: Room) -> dict[str, list[float | None]]:
    """The limits its alerts watch, for the cards that show the room: `[warning, serious]`, the second one step worse
    (`escalation`), and `[too cold, too hot]` for the temperature (°C). None: that alert is off."""

    def limit(kind: str, name: str = "threshold") -> float | None:
        settings = room.alerts.get(kind)
        return getattr(settings, name) if settings is not None and settings.enabled else None

    found: dict[str, list[float | None]] = {"temperature": [limit(KIND_TOO_COLD), limit(KIND_TOO_HOT)]}
    for measure, kind, name in _LIMITS:
        low = limit(kind, name)
        step = room.alerts[kind].escalation if low is not None else 0
        found[measure] = [low, low + step if low is not None and step else None]
    return found


def room_info(manager: SmartComfort, room: Room, now: datetime) -> dict[str, Any]:
    reading, states = manager.current(room)
    controller = manager.controller
    held = {d: hold for d, hold in controller.holds.items() if hold[0] > now}
    ac = controller.ac_heating(room, reading.temperature, states)
    return {
        "room_id": room.id,
        "is_annex": room.is_annex,
        # Living space, bedroom, bathroom or annex: the overview groups the rooms by it.
        "type": room.type,
        "temperature": reading.temperature,
        "co2": reading.co2,
        "tvoc": reading.tvoc,
        "hcho": reading.hcho,
        "humidity": reading.humidity,
        "noise": reading.noise,
        "pm25": reading.pm25,
        "pm10": reading.pm10,
        "air_quality": reading.aqi,
        "open": reading.open,
        "ignored_openings": manager.ignored_openings(room, now),
        "alerts": [e.kind for e in manager.engine.active() if e.room == room.id],
        # Points off its comfort score short of an alert (below the heating setpoint, humidity out of range).
        "score_penalty": comfort_gap(manager, room, reading, states),
        "dew_point": reading.dew_point,
        # How far its coldest surface is above the dew point (condensation below 0); that surface measured by a sensor
        # or estimated.
        "dew_margin": reading.dew_margin,
        "surface": reading.surface,
        "surface_measured": reading.surface_measured,
        # The margin its condensation alert watches.
        "dew_risk": room.alerts[KIND_CONDENSATION].threshold,
        "limits": room_limits(room),
        # The Climate tab: its heaters' setpoint and whether one heats now (a reversible air conditioner too), its
        # insulation (learnt with a device that tells when it rests) and the sun's part (`sun_sure`: by the weather).
        "heated": bool(room.heating) or ac["heats"],
        "heating_now": room.name in manager.heat_demand or ac["now"],
        "learns": bool(room.heating or room.climate),
        "setpoint": max(
            [
                *(
                    s.setpoint
                    for h in room.heating
                    if (s := states.get(h.entity_id)) and s.on and s.setpoint is not None
                ),
                *ac["setpoints"],
            ],
            default=None,
        ),
        **manager.thermal.info(room.id, reading.temperature, manager.outdoor(), dt_util.as_local(now).date()),
        "sun_known": bool(room.facades),
        "sunlit": manager.sunlit(room),
        "sun_sure": manager.sunny() is True,
        "heat_rate": controller.heat_rates.get(room.id),
        "cool_rate": controller.cool_rates.get(room.id),
        # How long until the room reaches its setpoint (heating or cooling), from its learnt rate.
        "eta": controller.eta(room, reading.temperature, states),
        "shower": room.id in controller.shower_until,
        # What to do with its windows now (open, keep open, close, keep closed) and why; how well they air it.
        "airing": advice.as_dict() if (advice := manager.advice.get(room.id)) is not None else None,
        "airing_rate": reading.airing,
        "handled": room.id in manager.handled or any(k.startswith(f"{room.id}|") for k in manager.handled),
        "devices": {
            d: {
                "target": controller.targets.get(d),
                "override_until": controller.overrides[d].isoformat()
                if d in controller.overrides and controller.overrides[d] > now
                else None,
                # Paused or boosted by an action: until when.
                "paused_until": hold[0].isoformat() if (hold := held.get(d)) and hold[1] == HOLD_PAUSE else None,
                "boost_until": hold[0].isoformat() if hold and hold[1] == HOLD_BOOST else None,
                # Device safety: resting after its longest run (until when), never showing a command sent again.
                "rest_until": until.isoformat() if (until := controller.resting.get(d)) and until > now else None,
                "unresponsive": d in controller.unresponsive,
                # Why it is in its state, in words (and its code): its target, or what holds it.
                **device_reason(manager, d, now, held.get(d)),
            }
            for d in room.devices
        },
        # Its device families a boost can run (air conditioners, fans, purifiers, dehumidifiers, heating).
        "families": [f for f in BOOST_FAMILIES if getattr(room, f)],
        # Its sensors gone quiet at the last evaluation (their last value no longer trusted).
        "stale_sensors": [e for e in room.sensors if e in (manager.stale_sensors or ())],
        "lighting_phase": phase(manager.settings, dt_util.as_local(now), manager.sun_elevation(), room),
        "lights": {
            light.entity_id: {
                "target": target.label() if (target := manager.lights.targets.get(light.entity_id)) else None,
                "override_until": until.isoformat()
                if (until := manager.lights.overrides.get(light.entity_id)) and until > now
                else None,
            }
            for light in room.lights
        },
    }


def device_reason(manager: SmartComfort, entity_id: str, now: datetime, hold: Any) -> dict[str, Any]:
    """`reason` (in Home Assistant's language) and `reason_code` of a device; nothing when it was never driven."""
    controller = manager.controller
    override = controller.overrides.get(entity_id)
    resting = controller.resting.get(entity_id)
    found = reason(
        controller.targets.get(entity_id),
        manual=override if override is not None and override > now else None,
        paused=hold[0] if hold and hold[1] == HOLD_PAUSE else None,
        boosted=hold[0] if hold and hold[1] == HOLD_BOOST else None,
        resting=resting if resting is not None and resting > now else None,
        unresponsive=entity_id in controller.unresponsive,
    )
    if found is None:
        return {}
    code, values = found
    return {"reason": render_reason(manager.texts, code, values, dt_util.as_local), "reason_code": code}


def central_info(manager: SmartComfort, now: datetime) -> dict[str, Any] | None:
    """The central heating switch: on or off (None: unavailable), paused by a change by hand; None without one."""
    central = manager.settings.central
    if central is None:
        return None
    state = manager.central_state()
    until = manager.controller.overrides.get(central.entity_id)
    return {
        "entity_id": central.entity_id,
        "on": state.on if state is not None and state.available else None,
        "manual": until is not None and until > now,
    }


def status(manager: SmartComfort, now: datetime) -> dict[str, Any]:
    """Everything the panel shows about the current state."""
    engine = manager.engine
    return {
        "alerts": [episode_info(manager, ep, now) for ep in engine.active()],
        "snoozes": {k: v.isoformat() for k, v in engine.snoozes.items() if v > now},
        "outdoor_temperature": manager.outdoor(),
        "outdoor_noise": manager.outdoor_noise(),
        "outdoor_air": manager.outdoor_air(),
        "night": manager.settings.night(dt_util.as_local(now).time()),
        "rooms": [{"name": r.name, **room_info(manager, r, now)} for r in manager.settings.rooms],
        "outdoors": [
            {
                "name": o.name,
                "temperature": manager.outdoor(o.temperature),
                "air_quality": manager.outdoor_air(o.air_quality),
                "noise": manager.outdoor_noise(o.noise),
                "sensors": [*o.temperature, *o.air_quality, *o.noise],
            }
            for o in manager.settings.outdoors
        ],
        "notifications_enabled": manager.notifications_enabled,
        "control_enabled": manager.control_enabled,
        # Each device family set up in a room (air conditioners, fans, purifiers, dehumidifiers, heating): controlled
        # or left alone.
        "control_families": {
            family: on
            for family, on in manager.families.items()
            if any(getattr(r, family) for r in manager.settings.rooms)
        },
        "heat_demand": list(manager.heat_demand),
        # The pauses and boosts under way (smart_comfort.pause_control, boost).
        "holds": manager.holds(now),
        "central_heating": central_info(manager, now),
        "water_heater": manager.water_heater(),
        "lighting_enabled": manager.lighting_enabled,
        "lighting_phase": phase(manager.settings, dt_util.as_local(now), manager.sun_elevation()),
        "last_notification": manager.last_notification,
        # Today: its type, forecast high and low, change since yesterday, gestures; the expensive hours now.
        "day": day_info(manager),
        "expensive": manager.expensive(),
        # Household mode: the one chosen (auto, home, away, vacation, guests) and the one in force.
        "household_mode": manager.household_mode,
        "mode": manager.mode(),
        # Household alerts (too hot / too cold in enough living spaces): the kind and its rooms, worst first.
        "household_alerts": household_info(manager, now),
        # Rooms whose alerts the flood guard keeps quiet: since when and how many alerts meanwhile.
        # Each with its kinds, its worst severity and the latest time its summary goes out.
        "floods": {
            room: {
                "since": f["since"].isoformat(),
                "count": f["count"],
                "kinds": sorted(f["kinds"]),
                "severity": f["severity"],
                "until": (f["since"] + timedelta(minutes=FLOOD_SUMMARY_AFTER)).isoformat(),
            }
            for room, f in engine.floods.items()
        },
        # Today's expensive hours so far (the Schedule's energy row).
        "expensive_spans": manager.expensive_spans,
        # The likely rest of today's expensive hours: yesterday's, after now (from the tariff's history).
        "expensive_ahead": manager.expensive_ahead,
        # Tomorrow's tariff (tariff_tomorrow): its state and whether it has expensive hours.
        "tariff_tomorrow": manager.tomorrow_info(),
        # The covers' light, wind and solar production sensors now, with the threshold each is compared with.
        "outdoor_sensors": outdoor_sensors(manager),
        # Outdoors: humidity and dew point, the next days' forecast and type, the covers' weather warnings.
        "outdoor_humidity": (humidity := manager.outdoor_humidity()),
        "outdoor_dew_point": dew_point(manager.outdoor(), humidity),
        "forecast": forecast_info(manager),
        "weather_warnings": [
            {"entity_id": e, "on": (st := manager.hass.states.get(e)) is not None and st.state.lower() in LOCK_STATES}
            for e in dict.fromkeys(e for room in manager.settings.rooms for cover in room.covers for e in cover.lock)
        ],
        # Simulation: on (nothing is sent), until when (None: until turned off).
        "simulation": manager.simulation,
        "simulation_until": manager.simulation_until.isoformat() if manager.simulation_until else None,
        # Learned suggestions: the habits spotted and the setting change each would make.
        "suggestions": manager.suggestions(now),
    }


def outdoor_sensors(manager: SmartComfort) -> dict[str, list[dict[str, Any]]]:
    """The covers' sunshine (illuminance, solar production) and wind sensors, once each: value now and threshold."""
    out: dict[str, dict[str, dict[str, Any]]] = {"illuminance": {}, "solar": {}, "wind": {}}
    for room in manager.settings.rooms:
        for cover in room.covers:
            for key, entity, threshold in (
                ("illuminance", cover.illuminance, cover.min_illuminance),
                ("solar", cover.solar, cover.min_solar),
                ("wind", cover.wind, cover.max_wind),
            ):
                if entity and entity not in out[key]:
                    state = manager.hass.states.get(entity)
                    try:
                        value: float | None = float(state.state) if state is not None else None
                    except ValueError:
                        value = None
                    out[key][entity] = {"entity_id": entity, "value": value, "threshold": threshold}
    return {key: list(found.values()) for key, found in out.items()}


def day_info(manager: SmartComfort) -> dict[str, Any] | None:
    """Today's plan, with its texts in Home Assistant's language (the panel shows them as they are)."""
    day = manager.day
    if day is None:
        return None
    title, _message = render_briefing(day, manager.texts, DETAIL_SUMMARY)
    info = day.as_dict()
    info["title"] = title
    for action, raw in zip(info["actions"], day.actions, strict=True):
        action["text"] = action_text(manager.texts, raw)
    return info


def forecast_info(manager: SmartComfort, days: int = 5) -> list[dict[str, Any]]:
    """The next days of the weather entity's daily forecast: their date, high, low, day type (briefing.day_type) and
    household mode (manager.day_mode: None where presence will decide)."""
    out = []
    today = dt_util.now().date()
    for item in (manager.forecast.get("daily") or [])[:days]:
        high = item.get("temperature")
        if not isinstance(high, (int, float)):
            continue
        low = item.get("templow")
        when = dt_util.parse_datetime(str(item.get("datetime") or ""))
        day = dt_util.as_local(when).date() if when else None
        out.append(
            {
                "date": item.get("datetime"),
                "high": high,
                "low": low if isinstance(low, (int, float)) else None,
                "type": day_type(float(high), manager.settings.day_cutoffs),
                "mode": manager.day_mode(day.isoformat(), day <= today) if day else None,
            }
        )
    return out


def household_info(manager: SmartComfort, now: datetime) -> list[dict[str, Any]]:
    groups = manager.engine.household(manager.engine.visible(now, manager.handled))
    return [{"kind": kind, "rooms": [ep.room for ep, _ in hit]} for kind, hit in groups.items()]
