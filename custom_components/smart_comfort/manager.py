"""Home Assistant side: reads states, runs the engine and the controller, sends notifications and commands."""

from __future__ import annotations

import asyncio
import copy
import logging
from collections import deque
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    EVENT_CALL_SERVICE,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfTemperature,
)
from homeassistant.core import CALLBACK_TYPE, Context, CoreState, Event, HomeAssistant, State, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.json import json_bytes
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util
from homeassistant.util.async_ import create_eager_task
from homeassistant.util.unit_conversion import TemperatureConverter

from .activity import CLEARED, FAILED, MANUAL, NOTIFIED, RESET, Activity
from .airing import Advice, advise, efficiency
from .briefing import HOT_DAYS, Day, plan, render_briefing
from .config import Device, HeatingDevice, Room, Settings, concentration, in_window, season_of, slugify
from .const import (
    AC_MODE_COOL,
    AC_MODE_HEAT,
    ACTION_ACK,
    ACTION_SNOOZE,
    BOOST_FAMILIES,
    DEBOUNCE,
    DOMAIN,
    EVALUATE_INTERVAL,
    EVENT_CONTROL,
    EVENT_NOTIFIED,
    FAILURE_PAUSE,
    FAMILIES,
    HOUSEHOLD_MODES,
    ISSUE_MISSING_ENTITIES,
    ISSUE_STALE_SENSORS,
    ISSUE_UNRESPONSIVE,
    KIND_AIR_TO_DRY,
    KIND_CAN_CLOSE,
    KIND_CLOSE_WINDOWS,
    KIND_CONDENSATION,
    KIND_HUMIDITY,
    KIND_POLLUTED,
    KIND_VENTILATE,
    MODE_AUTO,
    MODE_AWAY_HOUSEHOLD,
    MODE_GUESTS,
    MODE_HOME,
    MODE_VACATION,
    NOTIFY_TIMEOUT,
    OPENING_UNAVAILABLE,
    SEASON_HEATING,
    SERVICE_TIMEOUT,
    SEVERITY_CRITICAL,
    SEVERITY_INFO,
    SEVERITY_WARNING,
    SIGNAL_ACTIVITY,
    SIGNAL_UPDATE,
    STORAGE_KEY,
    STORAGE_VERSION,
    SWITCH_HEATER_POWER,
    WINTER_BELOW,
)
from .control import HOLD_BOOST, Command, Controller, DeviceState, RoomContext
from .displays import DisplayController, DisplayState
from .engine import Clear, Digest, Engine, Gates, RoomReading, Summary
from .health import referenced
from .history import ahead, predict, spans, tomorrow_expensive, vacation_days
from .lighting import LightController, LightState
from .message import format_text, render, render_summary
from .moisture import absolute_humidity, dew_point, surface_temperature
from .schema import OPTIONS
from .suggestions import DISMISS_DAYS, apply, suggest
from .suggestions import WINDOW_DAYS as SUGGEST_DAYS
from .thermal import Thermal, ThermalReading
from .units import UNIT_KEY
from .websocket import check_rooms

_LOGGER = logging.getLogger(__name__)

BAD_STATES = (STATE_UNAVAILABLE, STATE_UNKNOWN, None, "")
# Attributes of a device a change of which by someone else is a manual change; with hvac_action (a stove heating or
# not), those a change of which is worth evaluating again.
MANUAL_KEYS = (
    "preset_mode",
    "percentage",
    "hvac_mode",
    "temperature",
    "fan_mode",
    "mode",
    "humidity",
    "current_position",
)
DEVICE_KEYS = (*MANUAL_KEYS, "hvac_action")
# A device change right after a command of ours is its answer, not a manual change (polled integrations).
COMMAND_GRACE = timedelta(seconds=90)
# A cover takes a while to get there (a curtain, a long shutter run): its moves this long after a command are ours.
COVER_GRACE = timedelta(minutes=3)
# Cover feature: takes a position (CoverEntityFeature.SET_POSITION).
COVER_SET_POSITION = 4
# The weather entity's conditions with the sun out, and those without (thermal.py's solar gain).
SUNNY = frozenset({"sunny", "partlycloudy", "windy"})
DULL = frozenset(
    {
        "cloudy",
        "fog",
        "hail",
        "lightning",
        "lightning-rainy",
        "pouring",
        "rainy",
        "snowy",
        "snowy-rainy",
        "windy-variant",
    }
)
# The forecast is read again this often; recent days' highs kept; the briefing not sent later than this after its time.
FORECAST_EVERY = timedelta(minutes=30)
DAILY_HIGHS = 3
BRIEFING_LATE = timedelta(hours=2)

INTERRUPTION = {SEVERITY_INFO: "passive", SEVERITY_WARNING: "time-sensitive", SEVERITY_CRITICAL: "critical"}


def _watts(state: State | None) -> float | None:
    """A power sensor's reading, in W (None: unknown, or not a number)."""
    if state is None or state.state in BAD_STATES or (value := _number(state.state)) is None:
        return None
    return value * (1000 if str(state.attributes.get("unit_of_measurement", "")).lower() == "kw" else 1)


def _float(state: State | None) -> float | None:
    if state is None or state.state in BAD_STATES:
        return None
    try:
        return float(state.state)
    except ValueError:
        return None


def _gas(state: State | None, key: str) -> float | None:
    """A VOC or formaldehyde sensor in µg/m³ (its unit converted, an unknown one left as is)."""
    if state is None:
        return None
    value = _float(state)
    if value is None:
        return None
    return concentration(key, value, state.attributes.get(ATTR_UNIT_OF_MEASUREMENT))


def _temperature(state: State | None) -> float | None:
    """Temperature in °C of a sensor or a weather entity (its temperature attribute), converted from its unit."""
    if state is None or state.state in BAD_STATES:
        return None
    if state.domain == "weather":
        raw, unit = state.attributes.get("temperature"), state.attributes.get("temperature_unit")
    else:
        raw, unit = state.state, state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    if unit in TemperatureConverter.VALID_UNITS and unit != UnitOfTemperature.CELSIUS:
        value = round(TemperatureConverter.convert(value, unit, UnitOfTemperature.CELSIUS), 2)
    return value


# Air quality states and their level, 1 (good) to 6 (extremely poor), in slug form (several languages).
AIR_LEVELS = {
    "excellent": 1,
    "very_good": 1,
    "good": 1,
    "bon": 1,
    "tres_bon": 1,
    "fair": 2,
    "moderate": 2,
    "medium": 2,
    "moyen": 2,
    "degraded": 3,
    "degrade": 3,
    "unhealthy_for_sensitive_groups": 3,
    "poor": 4,
    "bad": 4,
    "unhealthy": 4,
    "mauvais": 4,
    "very_poor": 5,
    "very_bad": 5,
    "very_unhealthy": 5,
    "tres_mauvais": 5,
    "extremely_poor": 6,
    "hazardous": 6,
    "extremement_mauvais": 6,
}
# US AQI upper bounds of the levels 1 to 5 (above: 6).
AQI_LEVELS = (50, 100, 150, 200, 300)


def air_level(state: State | None) -> float | None:
    """Air quality level from 1 (good) to 6 (extremely poor).

    A European index (Atmo, EAQI: 1 to 6) as is, a US AQI (device class aqi, or above 6) by its bands,
    or a text state (good, poor, mauvais…). 0 or below: no data (Atmo).
    """
    if state is None or state.state in BAD_STATES:
        return None
    try:
        value = float(state.state)
    except ValueError:
        level = AIR_LEVELS.get(slugify(state.state))
        return None if level is None else float(level)
    if value <= 0:
        return None
    if state.attributes.get("device_class") == "aqi" or value > 6:
        return float(next((i + 1 for i, top in enumerate(AQI_LEVELS) if value <= top), 6))
    return value


# Integrations whose air quality index is HomeKit's: 1 excellent, 2 good, 3 fair, 4 inferior, 5 poor.
HOMEKIT_PLATFORMS = ("homekit_controller",)


def indoor_air_level(state: State | None, homekit: bool = False) -> float | None:
    """Air quality level of a room's index sensor, 1 (good) to 6 (extremely poor), like `air_level`.

    A HomeKit index (1 excellent … 5 poor, 0 unknown) is taken as is, although its device class is aqi.
    """
    if homekit and state is not None and state.state not in BAD_STATES:
        try:
            value = float(state.state)
        except ValueError:
            return air_level(state)
        return value if 1 <= value <= 5 else None
    return air_level(state)


def _worst(values: list[float | None]) -> float | None:
    known = [v for v in values if v is not None]
    return max(known) if known else None


def _number(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _mean(values: list[float | None]) -> float | None:
    """The mean of the sensors that report, None without one: a single one's value as it is."""
    known = [v for v in values if v is not None]
    if len(known) < 2:
        return known[0] if known else None
    return round(sum(known) / len(known), 2)


def present(state: State | None) -> bool:
    """Someone is home according to a zone, person, tracker, group or boolean entity. Unknown: yes."""
    if state is None or state.state in BAD_STATES:
        return True
    if state.domain == "zone":
        try:
            return int(state.state) > 0
        except ValueError:
            return True
    return state.state in ("home", "on", "true")


class SmartComfort:
    """One instance per config entry (there is only one)."""

    def __init__(self, hass: HomeAssistant, settings: Settings) -> None:
        self.hass = hass
        self.settings = settings
        self.engine = Engine(settings)
        self.controller = Controller(settings)
        self.lights = LightController(settings)
        self.displays = DisplayController(settings)
        self.activity = Activity(settings)
        self.store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.notifications_enabled = True
        self.control_enabled = True
        # Each device family (air conditioners, fans, purifiers), controlled or left alone, under control_enabled.
        self.families: dict[str, bool] = dict.fromkeys(FAMILIES, True)
        self.lighting_enabled = True
        # Household mode (select entity): auto follows the presence and vacation entities.
        self.household_mode = MODE_AUTO
        # Morning briefing: the forecast read last (daily and hourly, when), the outdoor high of each recent day
        # (local date -> °C), the day's plan and the date the briefing went out last.
        self.forecast: dict[str, Any] = {}
        self.daily_highs: dict[str, float] = {}
        # Today's expensive hours seen so far (local "HH:MM" start, end; end None while still expensive).
        self.expensive_spans: list[list[str | None]] = []
        self._expensive_day: str | None = None
        # The likely rest of today's expensive hours (yesterday's after now), and the days a vacation calendar
        # covers (ISO dates), both read again with the forecast.
        self.expensive_ahead: list[list[str]] = []
        self.vacation_days: set[str] = set()
        self._looked_ahead: datetime | None = None
        self.day: Day | None = None
        self.briefing_sent: str | None = None
        # The end of the quiet hours the briefing waits for (its time fell in them), None otherwise.
        self._briefing_after: datetime | None = None
        self.started_at: datetime | None = None
        self.last_notification: dict[str, Any] | None = None
        self.handled: set[str] = set()
        self._texts: dict[str, str] = {}
        self._listeners: list[Callable[[], None]] = []
        self._unsubs: list[CALLBACK_TYPE] = []
        self._debounce: CALLBACK_TYPE | None = None
        self._lock = asyncio.Lock()
        # Notifications go out after the evaluation lock, one at a time; while one is on its way,
        # the evaluations don't look for another one (it would be the same until marked sent).
        self._notify_lock = asyncio.Lock()
        self._deliveries = 0
        self._contexts: deque[str] = deque(maxlen=200)
        # Contexts of the actions called by others (HomeKit, an app, an automation…) during the startup grace.
        self._called: deque[str] = deque(maxlen=200)
        self._commanded: dict[str, datetime] = {}
        # Device (or entity) whose command failed -> end of its pause: no command to it until then.
        self._paused: dict[str, datetime] = {}
        self._stopped = False
        # Hash of the state last handed to the Store: an evaluation that changed nothing writes nothing.
        self._saved: int | None = None
        # The readings and device states of each room at the last evaluation, for the sensors and the panel (read
        # once per evaluation, not again by each of them); the outdoor readings of the last instant read.
        self.readings: dict[str, RoomReading] = {}
        self.states: dict[str, dict[str, DeviceState]] = {}
        # The rooms calling for heat at the last evaluation (their names), for the heat demand sensor and the panel.
        self.heat_demand: list[str] = []
        # How each room holds its warmth and what the sun brings it (the Climate tab).
        self.thermal = Thermal()
        self._outdoor_cache: tuple[datetime, Any] | None = None
        # The options the settings were built from: the entities they name, checked for the repairs.
        self.options: dict[str, Any] = {}
        # Entities of the configuration gone (no state once settled), sensors gone quiet (no report for stale_after
        # minutes, their last value no longer trusted): at the last evaluation, each a repair.
        # None until the first check (a repair left by the previous instance is then updated or removed).
        self.missing_entities: list[str] | None = None
        self.stale_sensors: list[str] | None = None
        self._stale_now: set[str] = set()
        # Devices boosted while simulating: nothing was sent, their boost ends with the simulation.
        self._simulated_boosts: set[str] = set()
        # The repairs already logged as a warning: their later changes are logged at debug level.
        self._warned: set[str] = set()
        # Since when each room has an opening open, kept across restarts (an entity's last_changed is not).
        self.open_since: dict[str, datetime] = {}
        # Since when nobody has been home, by room (its own persons, else the household's).
        self.away_since: dict[str, datetime] = {}
        # Airing: when each room's openings were opened and its CO₂ then (kept across restarts), the advice of each room
        # with openings, and the unresponsive devices already logged.
        self.aired: dict[str, tuple[datetime, float | None]] = {}
        self.advice: dict[str, Advice] = {}
        self._unresponsive: set[str] = set()
        # Learned suggestions: the times each device was changed by hand (two weeks), those dismissed or accepted (until
        # when they stay away). Simulation: on, until when (None: until turned off).
        self.manual_log: dict[str, list[str]] = {}
        self.dismissed: dict[str, datetime] = {}
        self.simulation = False
        self.simulation_until: datetime | None = None

    # Lifecycle.

    async def async_start(self, starting: bool) -> None:
        # After a reload, the state left by the previous instance (its delayed save may not be written yet).
        data = self.hass.data.get(DOMAIN, {}).pop("state", None) or await self.store.async_load() or {}
        self.engine.restore(data.get("engine") or {})
        self.controller.restore(data.get("control") or {})
        self.thermal.restore(data.get("thermal") or {})
        self.thermal.keep(room.id for room in self.settings.rooms)
        self.lights.restore(data.get("lighting") or {})
        self.displays.restore(data.get("displays") or {})
        self.activity.restore(data.get("activity"))
        if (last := data.get("last_notification")) is not None:
            self.last_notification = last
        # Switches: known before the first evaluation, not only once the switch entities are restored.
        self.notifications_enabled = bool(data.get("notifications_enabled", True))
        self.control_enabled = bool(data.get("control_enabled", True))
        families = data.get("families") or {}
        self.families = {family: bool(families.get(family, True)) for family in FAMILIES}
        self.lighting_enabled = bool(data.get("lighting_enabled", True))
        if (mode := data.get("household_mode")) in HOUSEHOLD_MODES:
            self.household_mode = mode
        self.daily_highs = {
            str(k): float(v) for k, v in (data.get("daily_highs") or {}).items() if isinstance(v, (int, float))
        }
        self.briefing_sent = data.get("briefing_sent")
        for key, times in (("open_since", self.open_since), ("away_since", self.away_since)):
            for room_id, since in (data.get(key) or {}).items():
                try:
                    times[str(room_id)] = datetime.fromisoformat(since)
                except (TypeError, ValueError):
                    continue
        self.manual_log = {
            str(k): [str(t) for t in v] for k, v in (data.get("manual_log") or {}).items() if isinstance(v, list)
        }
        for key, until in (data.get("dismissed") or {}).items():
            try:
                self.dismissed[str(key)] = datetime.fromisoformat(until)
            except (TypeError, ValueError):
                continue
        self.simulation = bool(data.get("simulation"))
        try:
            self.simulation_until = datetime.fromisoformat(data["simulation_until"])
        except (KeyError, TypeError, ValueError):
            self.simulation_until = None
        for room_id, (since, co2) in (data.get("aired") or {}).items():
            try:
                self.aired[str(room_id)] = (datetime.fromisoformat(since), _number(co2))
            except (TypeError, ValueError):
                continue
        self._saved = self._hash()
        await self._load_texts()
        # The startup grace period counts from now when Home Assistant is starting, not on a reload.
        self.started_at = dt_util.utcnow() if starting else None
        self._track()
        self._unsubs.append(async_track_time_interval(self.hass, self._interval, timedelta(seconds=EVALUATE_INTERVAL)))
        self._unsubs.append(self.hass.bus.async_listen("mobile_app_notification_action", self._action))
        self._unsubs.append(self.hass.bus.async_listen(EVENT_CALL_SERVICE, self._service_called))

    async def async_stop(self) -> None:
        """Stop, once the evaluation in progress (if any) is over, and hand the state to the next instance."""
        if self._stopped:
            return
        self._stopped = True
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._debounce:
            self._debounce()
            self._debounce = None
        async with self._lock, self._notify_lock:
            data = self._data()
            self.hass.data.setdefault(DOMAIN, {})["state"] = data
            await self.store.async_save(data)

    def _track(self) -> None:
        s = self.settings
        sensors = (
            {e for r in s.rooms for e in r.sensors}
            | set(s.outdoor)
            | set(s.outdoor_noise)
            | set(s.outdoor_air)
            | set(s.outdoor_humidity)
        )
        sensors.update(s.presence, *(r.persons for r in s.rooms), filter(None, (s.vacation, s.guests, s.water_heater)))
        # A surplus in watts changes every few seconds: read at each evaluation, it starts none.
        sensors -= {dev.surplus for r in s.rooms for dev in r.climate if (dev.surplus or "").startswith("sensor.")}
        devices = {e for r in s.rooms for e in r.devices} | {light.entity_id for r in s.rooms for light in r.lights}
        if s.central is not None:
            devices.add(s.central.entity_id)
        selects = {p.mode_select for r in s.rooms for p in r.purifiers if p.mode_select}
        naps = {e for r in s.rooms for e in r.nap_entities}
        if entities := sorted(sensors | devices | selects | naps):
            self._unsubs.append(async_track_state_change_event(self.hass, entities, self._state_changed))

    @property
    def texts(self) -> dict[str, str]:
        """The notification texts (translations common.*), also used by the calendar."""
        return self._texts

    async def _load_texts(self) -> None:
        prefix = f"component.{DOMAIN}.common."
        try:
            raw = await async_get_translations(self.hass, self.hass.config.language, "common", [DOMAIN])
        except Exception:  # noqa: BLE001 - texts fall back to English
            _LOGGER.warning("Could not load the notification texts")
            raw = {}
        self._texts = {k.removeprefix(prefix): v for k, v in raw.items() if k.startswith(prefix)}
        self._texts[UNIT_KEY] = self.hass.config.units.temperature_unit

    # Listeners (entities).

    @callback
    def async_add_listener(self, update: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(update)

        def remove() -> None:
            self._listeners.remove(update)

        return remove

    @callback
    def _update_listeners(self) -> None:
        for update in list(self._listeners):
            update()
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    @callback
    def save(self) -> None:
        """Write the state (delayed), only when it changed since the last write."""
        if self._stopped:
            return
        if (saved := self._hash()) == self._saved:
            return
        self._saved = saved
        self.store.async_delay_save(self._data, 5)

    def _hash(self) -> int:
        return hash(json_bytes(self._data()))

    def _data(self) -> dict[str, Any]:
        return {
            "engine": self.engine.as_dict(),
            "control": self.controller.as_dict(),
            "thermal": self.thermal.as_dict(),
            "lighting": self.lights.as_dict(),
            "displays": self.displays.as_dict(),
            "activity": self.activity.as_dict(),
            "last_notification": self.last_notification,
            "notifications_enabled": self.notifications_enabled,
            "control_enabled": self.control_enabled,
            "families": self.families,
            "lighting_enabled": self.lighting_enabled,
            "household_mode": self.household_mode,
            "daily_highs": self.daily_highs,
            "briefing_sent": self.briefing_sent,
            "open_since": {k: v.isoformat() for k, v in self.open_since.items()},
            "away_since": {k: v.isoformat() for k, v in self.away_since.items()},
            "aired": {k: [since.isoformat(), co2] for k, (since, co2) in self.aired.items()},
            "manual_log": self.manual_log,
            "dismissed": {k: v.isoformat() for k, v in self.dismissed.items()},
            "simulation": self.simulation,
            "simulation_until": _iso(self.simulation_until),
        }

    # Triggers.

    @callback
    def _state_changed(self, event: Event) -> None:
        entity_id: str = event.data["entity_id"]
        for room in self.settings.rooms:
            for dev in room.dehumidifiers:
                if dev.tank == entity_id and dev.entity_id in self.controller.overrides:
                    # Its tank filled (the device stopped, maybe reported just before) or was emptied: no manual
                    # pause holds it back, it dries again as soon as it can.
                    del self.controller.overrides[dev.entity_id]
        central = self.settings.central
        if any(entity_id in r.devices for r in self.settings.rooms) or (central and entity_id == central.entity_id):
            old, new = event.data.get("old_state"), event.data.get("new_state")
            self._device_changed(entity_id, old, new)
            if (
                old is not None
                and new is not None
                and old.state == new.state
                and all(old.attributes.get(key) == new.attributes.get(key) for key in DEVICE_KEYS)
            ):
                # Only what the device measures changed (a thermostat's current temperature, a dehumidifier's
                # humidity): nothing to evaluate again.
                return
        if entity_id.startswith("light.") and self._light_changed(
            entity_id, event.data.get("old_state"), event.data.get("new_state")
        ):
            # Just turned on: its brightness at once, not after the debounce.
            self.hass.async_create_task(self.async_evaluate())
            return
        if self._debounce is None and not self._stopped:
            self._debounce = async_call_later(self.hass, DEBOUNCE, self._debounced)

    @callback
    def _service_called(self, event: Event) -> None:
        """Remembers the actions called by others while starting: the changes they cause are made by someone."""
        if event.context.id not in self._contexts and not self._settled(dt_util.utcnow()):
            self._called.append(event.context.id)

    async def _debounced(self, _now: datetime) -> None:
        self._debounce = None
        await self.async_evaluate()

    async def _interval(self, _now: datetime) -> None:
        await self._refresh_forecast(dt_util.utcnow())
        await self._look_ahead(dt_util.utcnow())
        await self.async_evaluate()
        await self._briefing_due(dt_util.utcnow())

    # Morning briefing, tariff and pre-cooling.

    async def _refresh_forecast(self, now: datetime, force: bool = False) -> None:
        """The weather entity's daily and hourly forecasts, read again every FORECAST_EVERY minutes."""
        entity = self.settings.forecast
        if not entity or (not force and (at := self.forecast.get("at")) and now - at < FORECAST_EVERY):
            return
        out: dict[str, Any] = {"at": now}
        for kind in ("daily", "hourly"):
            try:
                response = await self.hass.services.async_call(
                    "weather",
                    "get_forecasts",
                    {"entity_id": entity, "type": kind},
                    blocking=True,
                    return_response=True,
                )
            except Exception as err:  # noqa: BLE001 - a weather entity without this forecast type, or a passing error
                _LOGGER.debug("No %s forecast from %s: %s", kind, entity, err)
                if kind in self.forecast:
                    out[kind] = self.forecast[kind]  # Had before: a passing error, kept until the next one.
                continue
            out[kind] = list(((response or {}).get(entity) or {}).get("forecast") or [])
        self.forecast = out

    def expensive(self) -> bool:
        """The tariff entity says the electricity is expensive now (one of tariff_expensive, or a binary on)."""
        entity = self.settings.tariff
        if not entity or (state := self.hass.states.get(entity)) is None:
            return False
        return self._expensive_state(state.state)

    def _tariff_state(self) -> str | None:
        state = self.hass.states.get(self.settings.tariff) if self.settings.tariff else None
        return state.state if state is not None and state.state not in ("unknown", "unavailable") else None

    def tariff_tomorrow(self) -> str | None:
        """Tomorrow's tariff state (tariff_tomorrow: a Tempo colour…), None unknown."""
        entity = self.settings.tariff_tomorrow
        state = self.hass.states.get(entity) if entity else None
        return state.state if state is not None and state.state not in ("unknown", "unavailable") else None

    def tomorrow_info(self) -> dict[str, Any] | None:
        """Tomorrow's tariff for the Schedule's week: its state and whether it has expensive hours."""
        value = self.tariff_tomorrow()
        if value is None:
            return None
        return {
            "entity_id": self.settings.tariff_tomorrow,
            "state": value,
            "expensive": tomorrow_expensive(self._tariff_state(), value, self._expensive_state),
        }

    def _expensive_state(self, value: str) -> bool:
        entity = self.settings.tariff or ""
        if entity.split(".")[0] in ("binary_sensor", "input_boolean"):
            return value == "on"
        return slugify(value) in self.settings.tariff_expensive

    async def _look_ahead(self, now: datetime, force: bool = False) -> None:
        """Every FORECAST_EVERY: today's expensive hours from the tariff's history (so a restart loses none) and
        yesterday's as the likely rest of today; the vacation calendar's days over the forecast's."""
        if not force and self._looked_ahead is not None and now - self._looked_ahead < FORECAST_EVERY:
            return
        self._looked_ahead = now
        await self._tariff_history(now)
        await self._vacation_calendar(now)

    async def _tariff_history(self, now: datetime) -> None:
        entity = self.settings.tariff
        if not entity or "recorder" not in self.hass.config.components:
            self.expensive_ahead = []
            return
        from homeassistant.components.recorder import get_instance, history  # noqa: PLC0415 - only with a recorder

        today = dt_util.start_of_local_day(dt_util.as_local(now))
        yesterday = dt_util.start_of_local_day(today - timedelta(hours=12))
        try:
            found = await get_instance(self.hass).async_add_executor_job(
                lambda: history.state_changes_during_period(
                    self.hass, yesterday, now, entity, no_attributes=True, include_start_time_state=True
                )
            )
        except Exception as err:  # noqa: BLE001 - the recorder busy or the entity excluded: keep what was tracked
            _LOGGER.debug("No history for %s: %s", entity, err)
            return
        raw = [
            (st.last_changed, st.state) for st in found.get(entity, []) if st.state not in ("unknown", "unavailable")
        ]
        changes = [(when, self._expensive_state(value)) for when, value in raw]
        self.expensive_spans = spans(changes, today, now)
        self._expensive_day = dt_util.as_local(now).date().isoformat()
        # The rest of today: yesterday's changes a day later, with today's colour (and tomorrow's after the change).
        before = [(when, value) for when, value in raw if when < today]
        moved = predict(before, yesterday, now, self._tariff_state(), self.tariff_tomorrow(), self._expensive_state)
        self.expensive_ahead = ahead(
            spans(moved, today, today + timedelta(days=1)), dt_util.as_local(now).strftime("%H:%M")
        )

    async def _vacation_calendar(self, now: datetime) -> None:
        entity = self.settings.vacation
        if not entity or not entity.startswith("calendar."):
            self.vacation_days = set()
            return
        local = dt_util.as_local(now)
        days = [local.date() + timedelta(days=i) for i in range(7)]
        try:
            response = await self.hass.services.async_call(
                "calendar",
                "get_events",
                {
                    "entity_id": entity,
                    "start_date_time": dt_util.start_of_local_day(days[0]).isoformat(),
                    "end_date_time": (dt_util.start_of_local_day(days[-1]) + timedelta(days=1)).isoformat(),
                },
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # noqa: BLE001 - a calendar that can't be read: no day known ahead
            _LOGGER.debug("No events from %s: %s", entity, err)
            return
        events = ((response or {}).get(entity) or {}).get("events") or []
        self.vacation_days = vacation_days(events, days)

    def day_mode(self, day: str, today: bool) -> str | None:
        """A forecast day's household mode: today the one in force; ahead the one chosen when not auto (it stays
        until changed), else vacation when the calendar covers the day, else unknown (None: presence decides)."""
        if today:
            return self.mode()
        if self.household_mode != MODE_AUTO:
            return self.household_mode
        return MODE_VACATION if day in self.vacation_days else None

    def _track_expensive(self, now: datetime) -> None:
        """Today's expensive hours (the Schedule's energy row): a span opens when the tariff turns expensive, closes
        when it is cheap again. A new day starts afresh, still expensive from midnight."""
        local = dt_util.as_local(now)
        today, hhmm = local.date().isoformat(), local.strftime("%H:%M")
        expensive = self.expensive()
        if today != self._expensive_day:
            self._expensive_day = today
            self.expensive_spans = [["00:00", None]] if expensive and self.expensive_spans else []
        open_span = self.expensive_spans[-1] if self.expensive_spans and self.expensive_spans[-1][1] is None else None
        if expensive and open_span is None:
            self.expensive_spans.append([hhmm, None])
        elif not expensive and open_span is not None:
            open_span[1] = hhmm

    def _track_high(self, now: datetime) -> None:
        """Today's highest outdoor temperature so far; the last DAILY_HIGHS days are kept."""
        outdoor = self.outdoor()
        if outdoor is None:
            return
        today = dt_util.as_local(now).date().isoformat()
        if outdoor > self.daily_highs.get(today, float("-inf")):
            self.daily_highs[today] = round(outdoor, 1)
            self.daily_highs = dict(sorted(self.daily_highs.items())[-DAILY_HIGHS:])

    def plan_day(self, now: datetime) -> Day:
        """Today's type and gestures from the forecast (None type without a forecast)."""
        local = dt_util.as_local(now)
        today, tomorrow = local.date(), local.date() + timedelta(days=1)

        def at(item: dict[str, Any]) -> datetime | None:
            try:
                return dt_util.as_local(dt_util.parse_datetime(str(item.get("datetime"))))
            except (TypeError, ValueError):
                return None

        def number(item: dict[str, Any] | None, key: str) -> float | None:
            value = (item or {}).get(key)
            return self._to_celsius(float(value)) if isinstance(value, (int, float)) else None

        daily = [(when, item) for item in self.forecast.get("daily") or [] if (when := at(item)) is not None]
        day = next((item for when, item in daily if when.date() == today), daily[0][1] if daily else None)
        nxt = next((item for when, item in daily if when.date() == tomorrow), None)
        hourly = [
            (when, temp)
            for item in self.forecast.get("hourly") or []
            if (when := at(item)) is not None and (temp := number(item, "temperature")) is not None
        ]
        living = [
            r.temperature
            for room in self.settings.rooms
            if not room.is_annex and (r := self.readings.get(room.id)) is not None and r.temperature is not None
        ]
        yesterday = (today - timedelta(days=1)).isoformat()
        return plan(
            local,
            number(day, "temperature"),
            number(day, "templow"),
            number(nxt, "temperature"),
            self.daily_highs.get(yesterday),
            hourly,
            round(sum(living) / len(living), 1) if living else None,
            self.settings.day_cutoffs,
            covers=any(room.covers for room in self.settings.rooms),
            cooled=[room.name for room in self.settings.rooms if room.climate],
            precool_margin=self.settings.precool_margin,
            expensive=self.expensive(),
            tariff_reduce=self.settings.tariff_reduce,
        )

    def offsets(self) -> tuple[float, float]:
        """(cooling threshold, heating setpoint) offsets: expensive hours cool later and heat less; a hot day cools
        sooner by the pre-cooling margin."""
        s = self.settings
        if self.expensive():
            return s.tariff_cool_offset, -s.tariff_reduce
        hot = self.day is not None and self.day.kind in HOT_DAYS
        return (-s.precool_margin if hot else 0.0), 0.0

    async def _briefing_due(self, now: datetime) -> None:
        """Send the morning briefing once a day, from briefing_time (not later than BRIEFING_LATE after it). None while
        away or on vacation; during the quiet hours it waits for their end (within BRIEFING_LATE)."""
        start = self.settings.briefing_time
        if start is None or not self.notifications_enabled or self._stopped or self.away():
            return
        local = dt_util.as_local(now)
        today = local.date().isoformat()
        due = local.replace(hour=start.hour, minute=start.minute, second=0, microsecond=0)
        s = self.settings
        if (
            s.quiet_start is not None
            and s.quiet_end is not None
            and in_window(local.time(), s.quiet_start, s.quiet_end)
        ):
            if self.briefing_sent != today and local >= due:
                # Waits for the end of the quiet hours: from then on, its BRIEFING_LATE window.
                end = local.replace(hour=s.quiet_end.hour, minute=s.quiet_end.minute, second=0, microsecond=0)
                self._briefing_after = end if end > local else end + timedelta(days=1)
            return
        if self._briefing_after is not None and self._briefing_after.date() == local.date():
            due = max(due, self._briefing_after)
        if self.briefing_sent == today or not due <= local < due + BRIEFING_LATE:
            return
        self._briefing_after = None
        self.briefing_sent = today  # Not tried again today if it fails: a briefing is worth nothing at noon.
        await self.async_send_briefing(now)

    async def async_send_briefing(self, now: datetime | None = None) -> bool:
        """Send the briefing now (smart_comfort.send_briefing, and each morning)."""
        now = now or dt_util.utcnow()
        await self._refresh_forecast(now, force=True)
        await self._look_ahead(now)
        self.day = self.plan_day(now)
        rooms = [
            (room.name, r.temperature)
            for room in self.settings.rooms
            if (r := self.readings.get(room.id)) is not None and r.temperature is not None
        ]
        title, message = render_briefing(self.day, self._texts, self.settings.briefing_detail, rooms)
        payload = {"push": {"interruption-level": "passive"}, "tag": f"{self.settings.tag}_briefing"}
        sent = await self._notify({"title": title, "message": message, "data": payload})
        if sent:
            self._log(now, NOTIFIED, title=title, message=message, severity=SEVERITY_INFO, briefing=True)
        self.save()
        return sent

    @callback
    def _device_changed(self, entity_id: str, old: State | None, new: State | None) -> None:
        """A change that Smart Comfort didn't make pauses the control of the device."""
        if old is None or new is None or old.state in BAD_STATES or new.state in BAD_STATES:
            return
        if new.context.id in self._contexts:
            return
        now = dt_util.utcnow()
        # While Home Assistant starts, entities settle on their first state: not a manual change. A change made by
        # someone (a user, HomeKit, Siri, an automation…: an action called by another than Smart Comfort) is one all
        # the same, startup grace or not.
        if not self._settled(now) and new.context.user_id is None and new.context.id not in self._called:
            return
        grace = COVER_GRACE if entity_id.startswith("cover.") else COMMAND_GRACE
        if (sent := self._commanded.get(entity_id)) is not None and now - sent < grace:
            return
        if new.state in ("opening", "closing"):
            return  # Still moving: judged once it stops.
        if self._tank_full_now(entity_id):
            return  # A dehumidifier stopping as its tank fills: not a change by hand (it resumes once emptied).
        changed = old.state != new.state or any(old.attributes.get(k) != new.attributes.get(k) for k in MANUAL_KEYS)
        if changed and entity_id in self.controller.targets:
            _LOGGER.debug("Manual change of %s, control paused", entity_id)
            before = self.controller.overrides.get(entity_id)
            self.controller.manual_change(entity_id, now)
            if not self._log_manual(now, entity_id, self.controller.overrides.get(entity_id), before):
                return
            # For the learned suggestions: the last two weeks.
            since = (now - timedelta(days=SUGGEST_DAYS)).isoformat()
            self.manual_log[entity_id] = [t for t in self.manual_log.get(entity_id, []) if t >= since] + [
                now.isoformat()
            ]

    @callback
    def _light_changed(self, entity_id: str, old: State | None, new: State | None) -> bool:
        """A light turned off ends its pause; one changed by hand is paused. True when it was just turned on."""
        if new is None or new.state in BAD_STATES:
            return False
        if new.state == "off":
            self.lights.turned_off(entity_id)
            return False
        if old is None or old.state != "on":
            return new.context.id not in self._contexts
        if new.context.id in self._contexts or entity_id not in self.lights.targets:
            return False
        now = dt_util.utcnow()
        # Our transition answers for a while (polled lights report the steps in contexts of their own).
        grace = max(COMMAND_GRACE, timedelta(seconds=self.settings.transition + 30))
        if (sent := self._commanded.get(entity_id)) is not None and now - sent < grace:
            return False
        keys = ("brightness", "color_temp_kelvin")
        if any(old.attributes.get(k) != new.attributes.get(k) for k in keys):
            _LOGGER.debug("Manual change of %s, lighting paused", entity_id)
            before = self.lights.overrides.get(entity_id)
            self.lights.manual_change(entity_id, now)
            self._log_manual(now, entity_id, self.lights.overrides.get(entity_id), before)
        return False

    def _live(self, entity_id: str | None, now: datetime | None = None) -> State | None:
        """A sensor's state, None when it has gone quiet: no report for stale_after minutes (its last value is no
        longer trusted, as if unavailable). Not judged before Home Assistant has settled, nor for a weather entity."""
        if not entity_id:
            return None
        state = self.hass.states.get(entity_id)
        minutes = self.settings.stale_after
        if state is None or minutes <= 0 or state.domain == "weather" or state.state in BAD_STATES:
            return state
        now = now or dt_util.utcnow()
        reported = getattr(state, "last_reported", None) or state.last_updated
        if now - reported < timedelta(minutes=minutes) or not self._settled(now):
            return state
        self._stale_now.add(entity_id)
        return None

    def light_states(self, room: Room) -> dict[str, LightState]:
        out: dict[str, LightState] = {}
        for entity_id in dict.fromkeys(light.entity_id for light in room.lights):
            state = self.hass.states.get(entity_id)
            if state is None or state.state in BAD_STATES:
                continue
            modes = set(state.attributes.get("supported_color_modes") or [])
            raw = state.attributes.get("brightness")
            warm = "color_temp" in modes
            out[entity_id] = LightState(
                on=state.state == "on",
                brightness=round(raw * 100 / 255) if isinstance(raw, (int, float)) else None,
                kelvin=state.attributes.get("color_temp_kelvin"),
                dimmable=bool(modes - {"onoff"}) if modes else raw is not None,
                min_kelvin=state.attributes.get("min_color_temp_kelvin") if warm else None,
                max_kelvin=state.attributes.get("max_color_temp_kelvin") if warm else None,
            )
        return out

    def sun_elevation(self) -> float | None:
        return self._sun("elevation")

    def sun_azimuth(self) -> float | None:
        return self._sun("azimuth")

    def _sun(self, key: str) -> float | None:
        state = self.hass.states.get("sun.sun")
        value = state.attributes.get(key) if state else None
        return float(value) if isinstance(value, (int, float)) else None

    # Readings.

    def outdoor(self, entities: tuple[str, ...] | None = None) -> float | None:
        """Outdoor temperature: the sensors combined as set (min by default), None without one available."""
        sensors = self.settings.outdoor if entities is None else entities
        values = [v for e in sensors if (v := _temperature(self._live(e))) is not None]
        if not values:
            return None
        if self.settings.aggregate == "max":
            return max(values)
        if self.settings.aggregate == "mean":
            return round(sum(values) / len(values), 2)
        return min(values)

    def outdoor_noise(self, entities: tuple[str, ...] | None = None) -> float | None:
        """Mean of the outdoor noise sensors (dB), None without one available."""
        sensors = self.settings.outdoor_noise if entities is None else entities
        values = [v for e in sensors if (v := _float(self._live(e))) is not None]
        return round(sum(values) / len(values), 1) if values else None

    def outdoor_air(self, entities: tuple[str, ...] | None = None) -> float | None:
        """Worst level of the outdoor air quality sensors, None without one available."""
        sensors = self.settings.outdoor_air if entities is None else entities
        values = [v for e in sensors if (v := air_level(self._live(e))) is not None]
        return max(values) if values else None

    def outdoor_humidity(self, entities: tuple[str, ...] | None = None) -> float | None:
        """Mean of the outdoor relative humidity sensors (%), None without one available."""
        sensors = self.settings.outdoor_humidity if entities is None else entities
        values = [v for e in sensors if (v := _float(self._live(e))) is not None]
        return round(sum(values) / len(values), 1) if values else None

    def _tank_full(self, room: Room) -> bool | None:
        """A dehumidifier's tank is full (None when every tank sensor is unknown, False without one)."""
        states = [self.hass.states.get(e) for e in room.tanks]
        known = [st.state == "on" for st in states if st is not None and st.state in ("on", "off")]
        if not room.tanks:
            return False
        return any(known) if known else None

    def _tank_full_now(self, entity_id: str) -> bool:
        """The device is a dehumidifier whose water tank sensor is on."""
        for room in self.settings.rooms:
            for dev in room.dehumidifiers:
                if dev.entity_id == entity_id and dev.tank:
                    state = self.hass.states.get(dev.tank)
                    return state is not None and state.state == "on"
        return False

    def _full_tanks(self, room: Room) -> frozenset[str]:
        return frozenset(e for e in room.tanks if (st := self.hass.states.get(e)) is not None and st.state == "on")

    def stove_heating(self) -> bool:
        """A pellet stove of the home is heating."""
        for room in self.settings.rooms:
            for heater in room.heating:
                if not heater.stove:
                    continue
                state = self.hass.states.get(heater.entity_id)
                if state is None or state.state in BAD_STATES or state.state == "off":
                    continue
                if state.attributes.get("hvac_action") in (None, "heating"):
                    return True
        return False

    def heating_states(self, room: Room) -> tuple[dict[str, str | None], dict[str, datetime]]:
        """States of the heaters' schedule, Tempo and off-peak entities, and of the air conditioners' schedules,
        presence sensors and solar surplus (in W); when each schedule turns on next."""
        states: dict[str, str | None] = {}
        next_on: dict[str, datetime] = {}
        programs = [(heater.entities, heater.schedule) for heater in room.heating]
        programs += [(dev.entities, dev.schedule) for dev in room.climate]
        for entities, schedule in programs:
            for entity_id in entities:
                state = self.hass.states.get(entity_id)
                states[entity_id] = None if state is None or state.state in BAD_STATES else state.state
            if schedule and states.get(schedule) == "off":
                raw = self.hass.states.get(schedule).attributes.get("next_event")  # type: ignore[union-attr]
                when = raw if isinstance(raw, datetime) else dt_util.parse_datetime(str(raw)) if raw else None
                if when is not None:
                    next_on[schedule] = dt_util.as_utc(when)
        for dev in room.climate:
            if dev.surplus and (watts := _watts(self.hass.states.get(dev.surplus))) is not None:
                states[dev.surplus] = str(watts)
        return states, next_on

    def slot_data(self, room: Room) -> dict[str, dict[str, Any]]:
        """The additional data of the slot now on of each air conditioner's schedule, by schedule (Home Assistant's
        schedule helper: each block may carry data, here a `temperature` and a `mode`, cool or heat): none outside its
        slots."""
        slots: dict[str, dict[str, Any]] = {}
        for schedule in {dev.schedule for dev in room.climate if dev.schedule}:
            if (state := self.hass.states.get(schedule)) is None or state.state != "on":
                continue
            out = slots.setdefault(schedule, {})
            if (temperature := _number(state.attributes.get("temperature"))) is not None:
                out["temperature"] = float(temperature)
            if (mode := str(state.attributes.get("mode") or "").strip().lower()) in (AC_MODE_COOL, AC_MODE_HEAT):
                out["mode"] = mode
        return slots

    def _outdoor_gone(self, settled: bool) -> bool:
        """Every outdoor temperature entity no longer exists (not just unavailable)."""
        outdoor = self.settings.outdoor
        return settled and bool(outdoor) and all(self.hass.states.get(e) is None for e in outdoor)

    def _settled(self, now: datetime) -> bool:
        """Home Assistant runs and the startup grace is over: an entity still missing is gone."""
        if self.hass.state is not CoreState.running:
            return False
        return self.started_at is None or now - self.started_at >= timedelta(minutes=self.settings.startup_grace)

    def ignored_openings(self, room: Room, now: datetime) -> list[str]:
        """Openings unavailable for a while (dead battery…) or gone: left out instead of blocking the room."""
        out = []
        grace = timedelta(minutes=OPENING_UNAVAILABLE)
        for entity_id in room.openings:
            state = self.hass.states.get(entity_id)
            if state is None:
                if self._settled(now):
                    out.append(entity_id)
            elif state.state not in ("on", "off") and now - state.last_changed >= grace:
                out.append(entity_id)
        return out

    def _openings(self, room: Room, now: datetime) -> tuple[list[str] | None, datetime | None, datetime | None]:
        """(open entity ids or None if one is unknown, open since, all closed since)."""
        ignored = set(self.ignored_openings(room, now))
        states = [self.hass.states.get(e) for e in room.openings if e not in ignored]
        if any(s is None or s.state not in ("on", "off") for s in states):
            return None, None, None
        opened = [s for s in states if s.state == "on"]
        if opened:
            return [s.entity_id for s in opened], min(s.last_changed for s in opened), None
        changed = [s.last_changed for s in states] + [
            s.last_changed for e in ignored if (s := self.hass.states.get(e)) is not None
        ]
        return [], None, max(changed, default=None)

    def _outdoors(self, now: datetime) -> tuple[float | None, float | None, float | None, float | None, frozenset[str]]:
        """Outdoor temperature, noise, air, humidity and the gone outdoor readings: the same for every room, read
        once per instant (an evaluation, a status) instead of once per room."""
        if self._outdoor_cache is not None and self._outdoor_cache[0] == now:
            return self._outdoor_cache[1]
        settled = self._settled(now)
        # Read first: the sensors gone quiet are known once read (_live).
        readings = (self.outdoor(), self.outdoor_noise(), self.outdoor_air(), self.outdoor_humidity())
        gone = {"outdoor"} if self._outdoor_gone(settled) else set()
        for name, outdoor_sensors in (
            ("outdoor", self.settings.outdoor),
            ("outdoor_noise", self.settings.outdoor_noise),
            ("outdoor_air", self.settings.outdoor_air),
            ("outdoor_humidity", self.settings.outdoor_humidity),
        ):
            # Every sensor of the kind gone or gone quiet: its alerts end instead of holding on a value no longer known.
            if (
                settled
                and outdoor_sensors
                and all(self.hass.states.get(e) is None or e in self._stale_now for e in outdoor_sensors)
            ):
                gone.add(name)
        values = (*readings, frozenset(gone))
        self._outdoor_cache = (now, values)
        return values

    def current(self, room: Room) -> tuple[RoomReading, dict[str, DeviceState]]:
        """The room's reading and device states of the last evaluation (read now before the first one)."""
        if room.id in self.readings and room.id in self.states:
            return self.readings[room.id], self.states[room.id]
        return self.reading(room)[0], self.device_states(room)

    def reading(self, room: Room, now: datetime | None = None) -> tuple[RoomReading, RoomContext]:
        now = now or dt_util.utcnow()
        outdoor, outdoor_noise, outdoor_air, outdoor_humidity, gone = self._outdoors(now)
        opened, open_since, closed_since = self._openings(room, now)
        temperature = _mean([_temperature(self._live(e, now)) for e in room.temperature])
        settled = self._settled(now)
        sources = (
            ("temperature", room.temperature),
            ("co2", (room.co2,)),
            ("tvoc", (room.tvoc,)),
            ("hcho", (room.hcho,)),
            ("humidity", room.humidity),
            ("noise", (room.noise,)),
        )
        reading = RoomReading(
            temperature=temperature,
            co2=_float(self._live(room.co2, now)) if room.co2 else None,
            tvoc=_gas(self._live(room.tvoc, now), "tvoc") if room.tvoc else None,
            hcho=_gas(self._live(room.hcho, now), "hcho") if room.hcho else None,
            humidity=_mean([_float(self._live(e, now)) for e in room.humidity]),
            noise=_float(self._live(room.noise, now)) if room.noise else None,
            pm25=_worst([_float(self._air_state(e, now)) for e in room.pm25]),
            pm10=_worst([_float(self._air_state(e, now)) for e in room.pm10]),
            aqi=_worst([indoor_air_level(self._air_state(e, now), self._homekit(e)) for e in room.air_quality]),
            outdoor_noise=outdoor_noise,
            outdoor_air=outdoor_air,
            tank_full=self._tank_full(room),
            heating_fault=self.controller.faults.get(room.id),
            pellets=min((v for e in room.pellets if (v := _float(self.hass.states.get(e))) is not None), default=None),
            open=opened,
            has_openings=bool(room.openings),
        )
        # Gone, or gone quiet (every sensor of the kind): an alert of theirs ends instead of holding on a value no
        # longer known. Told once they are read: the ones gone quiet are known then (_live).
        missing = {
            n
            for n, entities in sources
            if settled
            and any(entities)
            and all(self.hass.states.get(e) is None or e in self._stale_now for e in entities if e)
        }
        if settled and room.indoor_air and all(self.hass.states.get(e) is None for e in room.indoor_air):
            missing.add("indoor_air")
        missing |= gone
        reading.missing = frozenset(missing)
        surface_sensor = _temperature(self._live(room.surface_temperature, now)) if room.surface_temperature else None
        reading.surface = surface_temperature(temperature, outdoor, surface_sensor)
        reading.surface_measured = surface_sensor is not None
        reading.dew_point = dew_point(temperature, reading.humidity)
        if reading.surface is not None and reading.dew_point is not None:
            reading.dew_margin = round(reading.surface - reading.dew_point, 1)
        inside = absolute_humidity(temperature, reading.humidity)
        outside = absolute_humidity(outdoor, outdoor_humidity)
        if inside is not None and outside is not None:
            reading.drier = round(inside - outside, 1)
        ctx = RoomContext(
            temperature=temperature,
            any_open=None if opened is None else bool(opened),
            closed_since=closed_since,
            open_since=open_since,
            has_openings=bool(room.openings),
            outdoor=outdoor,
            humidity=reading.humidity,
            full_tanks=self._full_tanks(room),
        )
        if room.heating or room.climate:
            ctx.states, ctx.next_on = self.heating_states(room)
        if room.climate:
            ctx.slots = self.slot_data(room)
        if room.covers:
            ctx.sun_elevation, ctx.sun_azimuth = self.sun_elevation(), self.sun_azimuth()
            behind = {e for c in room.covers for e in c.openings}
            ctx.open_entities = frozenset(opened or ()) | {
                e for e in behind if (st := self.hass.states.get(e)) is not None and st.state == "on"
            }
            ctx.values = {
                e: (st.state if (st := self.hass.states.get(e)) is not None else None)
                for c in room.covers
                for e in c.entities
            }
        return reading, ctx

    def _air_state(self, entity_id: str, now: datetime) -> State | None:
        """HomeKit air readings can report only changes. Rely on accessory availability."""
        if self._homekit(entity_id):
            state = self.hass.states.get(entity_id)
            return state if state is not None and state.state not in BAD_STATES else None
        return self._live(entity_id, now)

    def _homekit(self, entity_id: str) -> bool:
        """A HomeKit air quality index (1 to 5), told by its integration."""
        entry = er.async_get(self.hass).async_get(entity_id)
        return entry is not None and entry.platform in HOMEKIT_PLATFORMS

    def device_states(self, room: Room) -> dict[str, DeviceState]:
        out: dict[str, DeviceState] = {}
        selects = {p.entity_id: p.mode_select for p in room.purifiers}
        plugs = {h.entity_id: h for h in room.heating if h.switch}
        for entity_id in room.devices:
            state = self.hass.states.get(entity_id)
            if state is None or state.state in BAD_STATES:
                out[entity_id] = DeviceState(available=False)
                continue
            is_climate = state.domain == "climate"
            is_humidifier = state.domain == "humidifier"
            if state.domain == "cover":
                position = _number(state.attributes.get("current_position"))
                features = state.attributes.get("supported_features") or 0
                out[entity_id] = DeviceState(
                    on=state.state != "closed",
                    position=None if position is None else round(position),
                    cover_state=state.state,
                    device_class=state.attributes.get("device_class"),
                    supports_position=bool(int(features) & COVER_SET_POSITION),
                )
                continue
            on = state.state != "off" if is_climate else state.state == "on"
            if (plug := plugs.get(entity_id)) is not None:
                out[entity_id] = self._plug_heater_state(plug, on, state.last_changed)
                continue
            option = None
            if (select := selects.get(entity_id)) and (sel := self.hass.states.get(select)) is not None:
                option = sel.state
            out[entity_id] = DeviceState(
                on=on,
                hvac_mode=state.state if is_climate else None,
                preset=state.attributes.get("preset_mode"),
                percentage=state.attributes.get("percentage"),
                option=option,
                fan_mode=state.attributes.get("fan_mode") if is_climate else None,
                off_since=state.last_changed if not on else None,
                mode=state.attributes.get("mode") if is_humidifier else None,
                target_humidity=_number(state.attributes.get("humidity")) if is_humidifier else None,
                setpoint=self._to_celsius(_number(state.attributes.get("temperature"))) if is_climate else None,
                hvac_modes=tuple(state.attributes.get("hvac_modes") or ()) if is_climate else (),
                hvac_action=state.attributes.get("hvac_action") if is_climate else None,
            )
        return out

    def central_state(self) -> DeviceState | None:
        """The central heating switch: on or off (None without one, unavailable when it is)."""
        central = self.settings.central
        if central is None:
            return None
        state = self.hass.states.get(central.entity_id)
        if state is None or state.state in BAD_STATES:
            return DeviceState(available=False)
        return DeviceState(on=state.state == "on")

    def _plug_heater_state(self, heater: HeatingDevice, on: bool, changed: datetime) -> DeviceState:
        """A heater on a smart plug, read as a thermostat: in heat mode while switched on, heating while its power
        sensor reads above SWITCH_HEATER_POWER watts, in W or kW (switched on, without a power sensor or with an unknown
        one)."""
        action = None
        if on:
            power = self.hass.states.get(heater.power) if heater.power else None
            watts = _watts(power)
            action = "heating" if watts is None or watts > SWITCH_HEATER_POWER else "idle"
        return DeviceState(
            on=on,
            hvac_mode="heat" if on else "off",
            hvac_modes=("heat",),
            hvac_action=action,
            off_since=None if on else changed,
        )

    def display_states(self, room: Room) -> dict[str, DisplayState]:
        out: dict[str, DisplayState] = {}
        for entity_id in room.displays:
            state = self.hass.states.get(entity_id)
            if state is None or state.state in BAD_STATES:
                continue
            out[entity_id] = DisplayState(
                domain=state.domain,
                value=state.state,
                options=tuple(state.attributes.get("options") or ()),
                minimum=_number(state.attributes.get("min")),
                maximum=_number(state.attributes.get("max")),
            )
        return out

    # Evaluation.

    def refresh_naps(self) -> None:
        """The nap entities on now, for `Room.napping`."""
        for room in self.settings.rooms:
            room.naps_on.clear()
            room.naps_on.update(
                e for e in room.nap_entities if (s := self.hass.states.get(e)) is not None and s.state == "on"
            )

    def nobody_home(self) -> bool:
        """Away: a calendar of the presence option has an event on (holidays, a trip), or its other entities all say
        that nobody is home."""
        calendars, others = [], []
        for entity_id in self.settings.presence:
            (calendars if entity_id.startswith("calendar.") else others).append(self.hass.states.get(entity_id))
        if any(state is not None and state.state == "on" for state in calendars):
            return True
        return bool(others) and not any(present(state) for state in others)

    def mode(self) -> str:
        """The household mode in force: the one chosen, or in auto, guests (its entity on, even with the household
        away: they are home), vacation (its entity on), away (nobody home) or home."""
        if self.household_mode != MODE_AUTO:
            return self.household_mode
        for entity_id, mode in ((self.settings.guests, MODE_GUESTS), (self.settings.vacation, MODE_VACATION)):
            if entity_id and (state := self.hass.states.get(entity_id)) is not None and state.state == "on":
                return mode
        return MODE_AWAY_HOUSEHOLD if self.nobody_home() else MODE_HOME

    def away(self) -> bool:
        """Away or on vacation: only the critical alerts go out, the heaters go to their away setpoint."""
        return self.mode() in (MODE_AWAY_HOUSEHOLD, MODE_VACATION)

    def room_away(self, room: Room) -> bool:
        """The room's heating goes away: the household is, or in auto none of the room's own persons is home (an unknown
        one counts as home). A mode chosen (home, guests) and the guests entity leave every room as usual."""
        if self.away():
            return True
        if not room.persons or self.household_mode != MODE_AUTO or self.mode() == MODE_GUESTS:
            return False
        return not any(present(self.hass.states.get(e)) for e in room.persons)

    @callback
    def set_household_mode(self, mode: str) -> None:
        if mode not in HOUSEHOLD_MODES or mode == self.household_mode:
            return
        self.household_mode = mode
        self.save()
        self._update_listeners()
        self.hass.async_create_task(self.async_evaluate())

    def gates(self, now: datetime) -> Gates:
        s = self.settings
        starting = self.started_at is not None and now - self.started_at < timedelta(minutes=s.startup_grace)
        local = dt_util.as_local(now).time()
        quiet = s.quiet_start is not None and s.quiet_end is not None and in_window(local, s.quiet_start, s.quiet_end)
        return Gates(enabled=self.notifications_enabled, starting=starting, hold=quiet or self.away())

    async def async_evaluate(self) -> None:
        if self._stopped:
            return
        async with self._lock:
            if self._stopped:
                return
            now = dt_util.utcnow()
            local = dt_util.as_local(now).time()
            self._stale_now = set()
            self._outdoor_cache = None
            self.refresh_naps()
            self.controller.expire_holds(now)
            if self.simulation and self.simulation_until is not None and now >= self.simulation_until:
                self._end_simulation()
            readings: dict[str, RoomReading] = {}
            commands: list[Command] = []
            handled: set[str] = set()
            lighting = self.lighting_enabled and self.settings.lighting_enabled
            elevation = self.sun_elevation()
            if reset := self.controller.reset_due(dt_util.as_local(now), self.families):
                _LOGGER.debug("Back to the normal state: %s", ", ".join(reset))
                for entity_id in reset:
                    self._log(now, RESET, entity_id)
            # The alerts first: the purifiers of a room whose air is polluted are boosted in the same evaluation.
            contexts: dict[str, RoomContext] = {}
            states_by_room: dict[str, dict[str, DeviceState]] = {}
            for room in self.settings.rooms:
                readings[room.id], contexts[room.id] = self.reading(room, now)
                states_by_room[room.id] = self.device_states(room)
                if (room.heating or room.climate) and self.control_enabled and self.families.get("heating", True):
                    setpoints = self.controller.heater_setpoints(room, states_by_room[room.id])
                    readings[room.id].heat_setpoint = max(setpoints, default=None)
            self.engine.guests = self.mode() == MODE_GUESTS
            self._track_high(now)
            self._track_expensive(now)
            self.day = self.plan_day(now)
            cool_offset, heat_offset = self.offsets()
            self._track_airing(now, readings)
            self.engine.evaluate(now, readings, self.outdoor())
            self._track_open(readings, contexts)
            self._advise(readings)
            stove = self.stove_heating()
            winter, hot_day = self.winter(), self.day is not None and self.day.kind in HOT_DAYS
            heating_season = season_of(dt_util.as_local(now).date(), *self.settings.heating_dates) == SEASON_HEATING
            if not (self.control_enabled and self.families.get("heating", True)):
                self.controller.faults.clear()  # Its heaters left alone: no longer Smart Comfort's to judge.
            # Every room's context first: a device serving several rooms is driven by the one that needs it most.
            for room in self.settings.rooms:
                ctx = contexts[room.id]
                ctx.polluted = self.engine.alerting(room.id, KIND_POLLUTED)
                ctx.damp = self.engine.alerting(room.id, KIND_CONDENSATION)
                # Airing would dry the room: the wait counts from when the room became damp, so closing the windows
                # after airing (which starts the suggestion again) doesn't start the wait again.
                if f"{room.id}|{KIND_AIR_TO_DRY}" in self.engine.episodes:
                    damp = [
                        ep.since
                        for kind in (KIND_HUMIDITY, KIND_CONDENSATION)
                        if (ep := self.engine.episodes.get(f"{room.id}|{kind}")) is not None
                    ]
                    ctx.airing_since = min(damp, default=None)
                ctx.away, ctx.stove_heating, ctx.local = self.room_away(room), stove, dt_util.as_local(now)
                ctx.away_since = self._track_away(room, ctx.away, now)
                ctx.forecast_high = self.day.high if self.day is not None else None
                ctx.cool_offset, ctx.heat_offset = cool_offset, heat_offset
                ctx.winter, ctx.hot_day = winter, hot_day
                ctx.heating_season = heating_season
            for room in self.settings.rooms:
                if lighting and room.lights:
                    commands += self.lights.evaluate(
                        now, dt_util.as_local(now), elevation, room, self.light_states(room)
                    )
                ctx = contexts[room.id]
                states = states_by_room[room.id]
                if not (self.control_enabled and self.settings.control_enabled):
                    # The control off: a boost over still goes back to rest (nothing else would turn it off).
                    commands += self.controller.finish_boosts(now, room, states)
                if self.control_enabled:
                    commands += self.controller.evaluate(now, local, room, ctx, states, self.families, contexts)
                    if room.displays:
                        commands += self.displays.evaluate(
                            dt_util.as_local(now), room, self.display_states(room), self.families
                        )
                if self.controller.handled(room, states, readings[room.id].temperature):
                    handled.add(room.id)
                if ctx.polluted and self.controller.purifying(room, states):
                    handled.add(f"{room.id}|{KIND_POLLUTED}")
                handled |= self.controller.handled_keys(room, states)
                handled |= self.controller.served(room, states)
                self.states[room.id] = states
            for room in self.settings.rooms:
                readings[room.id].handled = room.id in handled
            self.handled = handled
            self.readings = readings
            # The rooms calling for heat (whoever set their heaters), and the central heating switch they drive.
            self.heat_demand = [
                room.name
                for room in self.settings.rooms
                if room.heating and self.controller.heat_demand(room, contexts[room.id], states_by_room[room.id])
            ]
            self._track_thermal(now, contexts, states_by_room)
            if self.control_enabled and self.families.get("heating", True):
                commands += self.controller.central(now, bool(self.heat_demand), self.central_state(), self.heat_demand)
            self._check_health(now)
            self._check_unresponsive(now)
            sent = await self._run(commands, now)
            # A device fails when one of its commands failed or was not sent (unavailable, paused).
            ok = {id(c) for c, done in sent if done}
            failed = {c.device for c in commands if id(c) not in ok}
            if sent:
                async_dispatcher_send(self.hass, SIGNAL_ACTIVITY, self.activity.commands(now, sent, self.simulation))
            for device in {c.device for c in commands if c.device} - failed:
                self.controller.command_succeeded(device)
                if self.simulation:
                    self.controller.pending.pop(device, None)  # Never sent: nothing to wait for.
            result = None if self._deliveries else self.engine.step(now, self.gates(now), handled)
            if result is not None:
                self._deliveries += 1
            self.save()
        if result is not None:
            await self._deliver(result, now)
        if not self._stopped:
            self._update_listeners()

    def sunny(self) -> bool | None:
        """The weather entity says the sun shines, or that it doesn't; None without one, or when it doesn't tell."""
        state = self.hass.states.get(self.settings.forecast) if self.settings.forecast else None
        if state is None:
            return None
        return True if state.state in SUNNY else False if state.state in DULL else None

    def sunlit(self, room: Room) -> bool:
        """The sun is on a facade of the room, and not behind the clouds as far as the weather entity knows."""
        return self.sunny() is not False and room.sunlit(self.sun_elevation(), self.sun_azimuth())

    def _track_thermal(
        self,
        now: datetime,
        contexts: dict[str, RoomContext],
        states_by_room: dict[str, dict[str, DeviceState]],
    ) -> None:
        """One more reading of each room for its heat loss and its solar gain (thermal.py)."""
        elevation = self.sun_elevation()
        today = dt_util.as_local(now).date()
        for room in self.settings.rooms:
            ctx, states = contexts[room.id], states_by_room[room.id]
            reading = ThermalReading(
                temperature=ctx.temperature,
                outdoor=ctx.outdoor,
                active=self._conditioned(room, states, ctx.heating_season),
                closed=not ctx.has_openings or ctx.any_open is False,
                sun_up=None if elevation is None else elevation > 0,
                sunlit=self.sunlit(room),
            )
            self.thermal.track(room.id, reading, now, today)

    def _conditioned(self, room: Room, states: dict[str, DeviceState], heating_season: bool) -> bool | None:
        """A heater or an air conditioner of the room is at work; None without one in the heating season (a radiator
        Smart Comfort does not know may heat) or while one is unavailable."""
        units = [states.get(d.entity_id) for d in (*room.heating, *room.climate)]
        if not units:
            return None if heating_season else False
        if any(unit is None or not unit.available for unit in units):
            return None
        if room.name in self.heat_demand:
            return True
        return any(
            (state := states[ac.entity_id]).on
            and (state.hvac_action not in ("idle", "off") if state.hvac_action is not None else True)
            for ac in room.climate
        )

    def water_heater(self) -> dict[str, Any] | None:
        """The water heater shown in the Climate tab: its temperature and target (°C), off or away; None without one."""
        if (entity_id := self.settings.water_heater) is None:
            return None
        out: dict[str, Any] = {"entity_id": entity_id, "temperature": None, "target": None, "state": "unavailable"}
        state = self.hass.states.get(entity_id)
        if state is None or state.state in BAD_STATES:
            return out
        if state.domain == "sensor":
            return {**out, "temperature": _temperature(state), "state": "on"}
        away = str(state.attributes.get("away_mode") or "").lower() == "on"
        return {
            **out,
            "temperature": self._to_celsius(_number(state.attributes.get("current_temperature"))),
            "target": self._to_celsius(_number(state.attributes.get("temperature"))),
            "state": "off" if state.state == "off" else "away" if away else "on",
        }

    def _track_away(self, room: Room, away: bool, now: datetime) -> datetime | None:
        """Since when the room's heating could go away, across restarts too. None when somebody is home, or for a mode
        chosen or the vacation entity: these don't wait."""
        if away and self.household_mode == MODE_AUTO and self.mode() != MODE_VACATION:
            return self.away_since.setdefault(room.id, now)
        people = [self.hass.states.get(e) for e in (*self.settings.presence, *room.persons)]
        if away or any(state is not None and state.state not in BAD_STATES for state in people) or not people:
            self.away_since.pop(room.id, None)  # Not while everyone's location is unknown (starting).
        return None

    def _track_open(self, readings: dict[str, RoomReading], contexts: dict[str, RoomContext]) -> None:
        """Since when each room has an opening open: kept while it stays open, across restarts too."""
        for room in self.settings.rooms:
            opened = readings[room.id].open
            if opened:
                if room.id not in self.open_since and (since := contexts[room.id].open_since) is not None:
                    self.open_since[room.id] = since
            elif opened is not None:
                self.open_since.pop(room.id, None)  # Closed (unknown: left as it is).
        rooms = {room.id for room in self.settings.rooms}
        self.open_since = {k: v for k, v in self.open_since.items() if k in rooms}

    def winter(self) -> bool:
        """Winter for the covers in auto: the heating season of the seasonal targets, else a day below WINTER_BELOW (its
        forecast high, else the outdoor temperature)."""
        if self.settings.season is not None:
            return self.settings.season == SEASON_HEATING
        high = self.day.high if self.day is not None and self.day.high is not None else self.outdoor()
        return high is not None and high < WINTER_BELOW

    def _track_airing(self, now: datetime, readings: dict[str, RoomReading]) -> None:
        """When each room's openings were opened and its CO₂ then; how well they air it since (airing.efficiency)."""
        for room in self.settings.rooms:
            reading = readings[room.id]
            if reading.open is None:
                continue  # Unknown: left as it is.
            if not reading.open:
                self.aired.pop(room.id, None)
                continue
            since, co2 = self.aired.setdefault(room.id, (self.open_since.get(room.id) or now, reading.co2))
            reading.aired_co2 = co2
            target = room.alerts[KIND_CAN_CLOSE].threshold
            reading.airing = efficiency(since, co2, now, reading.co2, target)
        rooms = {room.id for room in self.settings.rooms}
        self.aired = {k: v for k, v in self.aired.items() if k in rooms}

    def _advise(self, readings: dict[str, RoomReading]) -> None:
        """What to do with each room's windows now: open, keep open, close or keep closed (airing.advise), from the
        thresholds of its airing alerts."""
        outdoor = self.outdoor()
        self.advice = {}
        for room in self.settings.rooms:
            reading = readings[room.id]
            if not room.openings or reading.open is None:
                continue
            ventilate, close = room.alerts[KIND_VENTILATE], room.alerts[KIND_CLOSE_WINDOWS]
            self.advice[room.id] = advise(
                open_now=bool(reading.open),
                temperature=reading.temperature,
                outdoor=outdoor,
                co2=reading.co2,
                co2_target=room.alerts[KIND_CAN_CLOSE].threshold,
                drier=reading.drier,
                damp=self.engine.alerting(room.id, KIND_HUMIDITY) or self.engine.alerting(room.id, KIND_CONDENSATION),
                dry_margin=room.alerts[KIND_AIR_TO_DRY].threshold or 1.0,
                warm_from=ventilate.min_indoor,
                cool_margin=ventilate.threshold if ventilate.threshold is not None else 2.0,
                hot_margin=close.threshold if close.threshold is not None else 0.5,
                cold_below=room.alerts[KIND_CAN_CLOSE].max_outdoor,
            )

    def _check_unresponsive(self, now: datetime) -> None:
        """Devices that never showed a command sent again confirm_tries times: logged once, listed in a repair."""
        unresponsive = set(self.controller.unresponsive)
        for entity_id in sorted(unresponsive - self._unresponsive):
            self._log(now, FAILED, entity_id, target=self.controller.targets.get(entity_id), unconfirmed=True)
        if unresponsive != self._unresponsive:
            self._unresponsive = unresponsive
            self._issue(ISSUE_UNRESPONSIVE, sorted(unresponsive), tries=str(self.settings.confirm_tries))

    def _check_health(self, now: datetime) -> None:
        """The repairs: entities of the configuration gone, sensors gone quiet (each listed, gone once fine again)."""
        if not self._settled(now):
            return
        missing = sorted(e for e in referenced(self.options) if self.hass.states.get(e) is None)
        stale = sorted(self._stale_now)
        if missing != self.missing_entities:
            self.missing_entities = missing
            self._issue(ISSUE_MISSING_ENTITIES, missing, fixable=True)
        if stale != self.stale_sensors:
            self.stale_sensors = stale
            self._issue(ISSUE_STALE_SENSORS, stale, hours=f"{self.settings.stale_after / 60:g}")

    def _issue(self, issue: str, entities: list[str], fixable: bool = False, **placeholders: str) -> None:
        if not entities:
            self._warned.discard(issue)
            ir.async_delete_issue(self.hass, DOMAIN, issue)
            return
        # Once as a warning: a sensor going quiet and back again doesn't fill the log.
        (_LOGGER.debug if issue in self._warned else _LOGGER.warning)(
            "%s: %s", issue.replace("_", " ").capitalize(), ", ".join(entities)
        )
        self._warned.add(issue)
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue,
            is_fixable=fixable,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=issue,
            translation_placeholders={"entities": "\n".join(f"- `{e}`" for e in entities), **placeholders},
            data={"entities": entities} if fixable else None,
        )

    async def _run(self, commands: list[Command], now: datetime) -> list[tuple[Command, bool]]:
        """Run the commands, in their order: the lights first, then the other devices.

        The commands of different devices run at the same time, so a slow device doesn't hold the
        others; those of one device stay in order (turn on, then set its speed). The commands of an
        unavailable device, or of one paused after a failure, are not sent (nor returned).
        """
        self._paused = {k: until for k, until in self._paused.items() if until > now}
        if self.simulation:
            # Decided as usual, sent to nothing: logged as simulated.
            return [(cmd, True) for cmd in commands]
        groups: dict[str, list[Command]] = {}
        for cmd in commands:
            if (reason := self._held(cmd)) is not None:
                _LOGGER.debug("%s.%s on %s not sent: %s", cmd.domain, cmd.service, cmd.entity_id, reason)
                self._forget(cmd)
                continue
            groups.setdefault(cmd.device or cmd.entity_id, []).append(cmd)
        done: dict[int, bool] = {}

        async def run(group: list[Command]) -> None:
            for i, cmd in enumerate(group):
                done[id(cmd)] = await self._command(cmd, now)
                if not done[id(cmd)]:
                    # The device is paused: the rest of its commands are not sent either.
                    for rest in group[i + 1 :]:
                        self._forget(rest)
                    return

        lights: list[list[Command]] = []
        others: list[list[Command]] = []
        for group in groups.values():
            (lights if any(c.domain == "light" for c in group) else others).append(group)
        for batch in (lights, others):
            # Eager: a command answered at once doesn't wait for the event loop.
            await asyncio.gather(*(create_eager_task(run(g)) for g in batch))
        return [(cmd, done[id(cmd)]) for cmd in commands if id(cmd) in done]

    def _held(self, cmd: Command) -> str | None:
        """Why the command can't be sent now (None: it can)."""
        for entity_id in dict.fromkeys((cmd.device, cmd.entity_id)):
            if entity_id is None:
                continue
            if entity_id in self._paused:
                return "paused after a failure"
            if (state := self.hass.states.get(entity_id)) is not None and state.state == STATE_UNAVAILABLE:
                return f"{entity_id} unavailable"
        return None

    def _forget(self, cmd: Command, failed_at: datetime | None = None) -> None:
        """A command not applied (`failed_at`: failed, else not sent): what was wanted is sent again later."""
        if failed_at is None:
            self.controller.command_skipped(cmd)
        else:
            self.controller.command_failed(cmd, failed_at)
        if cmd.domain == "light":
            self.lights.targets.pop(cmd.entity_id, None)
        self.displays.wanted.pop(cmd.entity_id, None)

    def _to_celsius(self, value: float | None) -> float | None:
        """A climate temperature attribute, in Home Assistant's unit, in °C (the controller works in °C)."""
        unit = self.hass.config.units.temperature_unit
        if value is None or unit == UnitOfTemperature.CELSIUS:
            return value
        return round(TemperatureConverter.convert(value, unit, UnitOfTemperature.CELSIUS), 1)

    def _from_celsius(self, value: float) -> float:
        """A setpoint in °C, in Home Assistant's unit (what climate.set_temperature takes): whole °F."""
        unit = self.hass.config.units.temperature_unit
        if unit == UnitOfTemperature.CELSIUS:
            return value
        return round(TemperatureConverter.convert(value, UnitOfTemperature.CELSIUS, unit))

    async def _command(self, cmd: Command, now: datetime) -> bool:
        context = Context()
        self._contexts.append(context.id)
        self._commanded[cmd.entity_id] = now
        if cmd.device:
            # A purifier answers its mode select on its fan entity, in a context of its own.
            self._commanded[cmd.device] = now
        data = {"entity_id": cmd.entity_id, **cmd.data}
        if cmd.domain == "climate" and cmd.service == "set_temperature" and "temperature" in data:
            data["temperature"] = self._from_celsius(data["temperature"])
        try:
            async with asyncio.timeout(SERVICE_TIMEOUT):
                await self.hass.services.async_call(cmd.domain, cmd.service, data, blocking=True, context=context)
        except TimeoutError:
            # Slow cloud devices often answer late (and apply the command anyway): not worth a warning.
            _LOGGER.debug("%s.%s on %s: no answer within %s s", cmd.domain, cmd.service, cmd.entity_id, SERVICE_TIMEOUT)
            self._failed(cmd, now)
            return False
        except Exception as err:  # noqa: BLE001 - one failing device doesn't stop the others
            _LOGGER.warning(
                "%s.%s on %s failed, no command to it for %s min: %s: %s",
                cmd.domain,
                cmd.service,
                cmd.entity_id,
                FAILURE_PAUSE,
                type(err).__name__,
                err,
            )
            self._failed(cmd, now)
            return False
        self.hass.bus.async_fire(
            EVENT_CONTROL,
            {
                "entity_id": cmd.entity_id,
                "action": f"{cmd.domain}.{cmd.service}",
                "data": cmd.data,
                "target": cmd.target,
            },
            context=context,
        )
        return True

    def _failed(self, cmd: Command, now: datetime) -> None:
        """A failed command: the device is paused (its next commands are not sent), then tried again."""
        until = now + timedelta(minutes=FAILURE_PAUSE)
        self._paused[cmd.device or cmd.entity_id] = until
        self._forget(cmd, now)

    @callback
    def _log(self, now: datetime, kind: str, entity_id: str | None = None, **extra: Any) -> None:
        """One activity entry, sent to the panel and the activity cards."""
        async_dispatcher_send(self.hass, SIGNAL_ACTIVITY, [self.activity.add(now, kind, entity_id, **extra)])

    @callback
    def _log_manual(self, now: datetime, entity_id: str, until: datetime | None, before: datetime | None) -> bool:
        """A change by hand: one line per pause. True when it starts one; changed again during it (`before`: its end so
        far; a light that follows a screen moves without end), the line only gets the new end of the pause."""
        if before is not None and before > now and self.activity.extend(MANUAL, entity_id, _iso(until)):
            return False
        self._log(now, MANUAL, entity_id, until=_iso(until))
        return True

    # Notifications.

    def _payload(self, digest: Digest) -> dict[str, Any]:
        s = self.settings
        push: dict[str, Any] = {"interruption-level": INTERRUPTION.get(digest.severity, "active")}
        if digest.severity == SEVERITY_CRITICAL:
            push["sound"] = {"name": "default", "critical": 1, "volume": s.critical_volume}
        elif digest.severity == SEVERITY_WARNING:
            push["sound"] = "default"
        snooze = s.snooze
        snooze_title = (
            self._text("action_snooze", hours=snooze // 60)
            if snooze % 60 == 0
            else self._text("action_snooze_minutes", minutes=snooze)
        )
        data: dict[str, Any] = {
            "tag": s.tag,
            "group": s.tag,
            "push": push,
            "actions": [
                {"action": ACTION_SNOOZE, "title": snooze_title},
                {"action": ACTION_ACK, "title": self._text("action_ack")},
            ],
        }
        if digest.severity == SEVERITY_CRITICAL:
            data.update({"priority": "high", "ttl": 0})
        if s.url:
            data["url"] = s.url
            data["clickAction"] = s.url
        return data

    def _text(self, key: str, **values: Any) -> str:
        return format_text(self._texts, key, **values)

    async def _notify(self, payload: dict[str, Any], services: list[str] | None = None, quiet: bool = False) -> bool:
        """Send with every notifier; False when all of them failed (True without any notifier).

        `quiet`: failures logged at debug level (a retry, already reported once).
        """
        services = list(self.settings.notify) if services is None else services
        sent = not services
        for service in services:
            domain, name = service.split(".", 1)
            try:
                async with asyncio.timeout(NOTIFY_TIMEOUT):
                    await self.hass.services.async_call(domain, name, payload, blocking=True)
            except Exception as err:  # noqa: BLE001 - one failing notifier doesn't stop the others
                (_LOGGER.debug if quiet else _LOGGER.warning)("Notification with %s failed: %s", service, err)
            else:
                sent = True
        return sent

    async def _deliver(self, result: Digest | Clear | Summary, now: datetime) -> bool:
        """Send a digest or clear the notification, out of the evaluation lock (counted in `_deliveries`)."""
        try:
            async with self._notify_lock:
                if isinstance(result, Clear):
                    if self._stopped:
                        self.engine.shown = True  # Still on the phones: the next instance clears it.
                        return False
                    if await self._clear(quiet=self.engine.clear_failures > 0):
                        self.engine.cleared()
                        return True
                    if not self.engine.clear_failed(now):
                        _LOGGER.warning("Could not clear the notification, giving up")
                    self.save()
                    return False
                if self._stopped:
                    return False  # Not marked sent: the next instance sends it.
                if isinstance(result, Summary):
                    sent = await self._send_summary(result, now)
                    self.save()
                    return sent
                sent = await self._send(result, now)
                self.save()
                return sent
        finally:
            self._deliveries -= 1

    async def _send(self, digest: Digest, now: datetime) -> bool:
        """Send the digest; its problems are marked notified only when at least one notifier got it."""
        names = {}
        for item in digest.items:
            for o in item.episode.details.get("openings", []):
                state = self.hass.states.get(o)
                names[o] = state.name if state else o
        title, message, _icon = render(digest, self._texts, now, names)
        if not await self._notify({"title": title, "message": message, "data": self._payload(digest)}):
            _LOGGER.warning("No notifier could send the alerts, trying again at the next evaluation")
            return False
        self.engine.sent(digest, now)
        self.last_notification = {
            "at": now.isoformat(),
            "title": title,
            "message": message,
            "severity": digest.severity,
            "alerts": digest.keys,
        }
        self.hass.bus.async_fire(EVENT_NOTIFIED, {**self.last_notification})
        self._log(now, NOTIFIED, title=title, message=message, severity=digest.severity)
        return True

    async def _send_summary(self, summary: Summary, now: datetime) -> bool:
        """The flood guard's summary of a room gone quiet (taken out of the engine: not sent again if it fails)."""
        title, message = render_summary(summary, self._texts)
        payload = {"push": {"interruption-level": "passive"}, "tag": f"{self.settings.tag}_summary_{summary.room}"}
        if not await self._notify({"title": title, "message": message, "data": payload}):
            _LOGGER.warning("No notifier could send the summary of %s", summary.room_name)
            return False
        self.hass.bus.async_fire(EVENT_NOTIFIED, {"at": now.isoformat(), "title": title, "message": message})
        self._log(now, NOTIFIED, title=title, message=message, severity=summary.severity, summary=True)
        return True

    async def _clear(self, quiet: bool = False) -> bool:
        """Clear the notification; False when no Companion app notifier could do it (`quiet`: a retry)."""
        # Only the Companion app understands it: other notifiers would show the text "clear_notification".
        mobile = [s for s in self.settings.notify if self._companion(s)]
        payload = {"message": "clear_notification", "data": {"tag": self.settings.tag}}
        if mobile and not await self._notify(payload, mobile, quiet):
            if not quiet:
                _LOGGER.warning("Could not clear the notification, trying again later")
            return False
        self._log(dt_util.utcnow(), CLEARED)
        return True

    def _companion(self, service: str) -> bool:
        """A Companion app notifier, or a notify group (usually of phones, which forwards to them)."""
        name = service.removeprefix("notify.")
        if name.startswith("mobile_app_"):
            return True
        groups = self.hass.data.get("notify_services", {}).get("group", [])  # Legacy notify groups.
        return any(getattr(group, "_service_name", None) == name for group in groups)

    # User actions.

    async def _action(self, event: Event) -> None:
        action = event.data.get("action")
        if action not in (ACTION_SNOOZE, ACTION_ACK):
            return
        if self._stopped:
            return
        keys = self.engine.last_keys
        if action == ACTION_SNOOZE:
            self.engine.snooze(dt_util.utcnow(), self.settings.snooze, keys=keys)
        else:
            self.engine.acknowledge(keys=keys)
        self.save()
        self._update_listeners()

    async def async_snooze(self, minutes: int | None, rooms: list[str] | None, kinds: list[str] | None) -> None:
        self.engine.snooze(dt_util.utcnow(), minutes or self.settings.snooze, rooms=rooms, kinds=kinds)
        self.save()
        self._update_listeners()

    async def async_unsnooze(self, rooms: list[str] | None) -> None:
        self.engine.unsnooze(dt_util.utcnow(), rooms)
        self.save()
        await self.async_evaluate()

    async def async_acknowledge(self, rooms: list[str] | None, kinds: list[str] | None) -> None:
        self.engine.acknowledge(rooms=rooms, kinds=kinds)
        self.save()
        self._update_listeners()

    async def async_notify_now(self) -> bool:
        async with self._lock:
            now = dt_util.utcnow()
            digest = self.engine.summary(now, self.handled)
            if digest is None:
                return False
            self._deliveries += 1
        sent = await self._deliver(digest, now)
        self._update_listeners()
        return sent

    @callback
    def set_simulation(self, enabled: bool) -> None:
        """Simulation on: decided as usual, nothing sent (the Activity tab shows what would be), off by itself after
        simulation_minutes. Off: every target forgotten, so that the real state is applied from scratch."""
        if enabled == self.simulation:
            return
        if enabled:
            self.simulation = True
            minutes = self.settings.simulation_minutes
            self.simulation_until = dt_util.utcnow() + timedelta(minutes=minutes) if minutes else None
        else:
            self._end_simulation()
        self.save()
        self._update_listeners()
        self.hass.async_create_task(self.async_evaluate())

    def _end_simulation(self) -> None:
        self.simulation, self.simulation_until = False, None
        for entity_id in self._simulated_boosts:
            self.controller.holds.pop(entity_id, None)
        self._simulated_boosts.clear()
        devices = [d for room in self.settings.rooms for d in room.devices]
        if self.settings.central is not None:
            devices.append(self.settings.central.entity_id)
        self.controller.forget(devices)
        self.lights.targets.clear()
        self.displays.wanted.clear()

    def suggestions(self, now: datetime | None = None) -> list[dict[str, Any]]:
        """The learned suggestions now (suggestions.suggest)."""
        return suggest(self.settings, self.engine.history, self.manual_log, self.dismissed, now or dt_util.utcnow())

    async def async_suggestion(self, suggestion_id: str, accept: bool) -> bool:
        """Accept (the setting changed, the entry reloads) or dismiss a suggestion: it stays away for DISMISS_DAYS.
        False when no such suggestion is due."""
        now = dt_util.utcnow()
        found = next((s for s in self.suggestions(now) if s["id"] == suggestion_id), None)
        if found is None:
            return False
        entry = self.hass.config_entries.async_entries(DOMAIN)
        options = None
        if accept and entry:
            options = OPTIONS(apply(copy.deepcopy(dict(entry[0].options)), self.settings, found))
            if (problem := check_rooms(options)) is not None:
                _LOGGER.warning("Suggestion %s not applied: %s", suggestion_id, problem)
                return False
        self.dismissed = {k: v for k, v in self.dismissed.items() if v > now}
        self.dismissed[suggestion_id] = now + timedelta(days=DISMISS_DAYS)
        self.save()
        self._update_listeners()
        if options is not None:
            self.hass.config_entries.async_update_entry(entry[0], options=options)
        return True

    @callback
    def set_notifications(self, enabled: bool) -> None:
        self.notifications_enabled = enabled
        self.save()
        self._update_listeners()

    @callback
    def set_control(self, enabled: bool) -> None:
        self.control_enabled = enabled
        if not enabled and self.settings.central is not None:
            # Left alone meanwhile: its target applied again from scratch once the control is back.
            self.controller.forget([self.settings.central.entity_id])
        self.save()
        self._update_listeners()

    @callback
    def set_family(self, family: str, enabled: bool) -> None:
        """Control a device family (climate, fans, purifiers) or leave it alone."""
        if self.families.get(family) == enabled:
            return
        self.families[family] = enabled
        self.save()
        self._update_listeners()
        if not self._stopped:
            self.hass.async_create_task(self._family_changed(family, enabled))

    async def _family_changed(self, family: str, enabled: bool) -> None:
        """A family turned off is forgotten, then the rooms evaluated again at once (not at the next interval).

        Forgotten under the evaluation lock: an evaluation running when the switch is turned off may still
        send its commands, and the targets they set are dropped after it, not before.
        """
        if not enabled:
            async with self._lock:
                if not self.families.get(family) and not self._stopped:  # Not turned back on in the meantime.
                    now = dt_util.utcnow()
                    # The devices Smart Comfort was driving back to rest (the AC it started cooling turned off…),
                    # the ones changed by hand left as they are: nothing it started keeps running unattended.
                    commands: list[Command] = []
                    if self.control_enabled:
                        for room in self.settings.rooms:
                            commands += self.controller.rest(now, room, family, self.device_states(room))
                    if sent := await self._run(commands, now):
                        async_dispatcher_send(
                            self.hass, SIGNAL_ACTIVITY, self.activity.commands(now, sent, self.simulation)
                        )
                    # Its targets dropped: no longer counted as handling an alert, applied again once back.
                    on = dict.fromkeys(FAMILIES, False) | {family: True}
                    for room in self.settings.rooms:
                        self.controller.forget(d.entity_id for d in room.controlled(on))
                        for display in room.displays_of(on):
                            self.displays.wanted.pop(display, None)
                    if family == "heating" and self.settings.central is not None:
                        # The central heating switch is left as it is, and applied again once back.
                        self.controller.forget([self.settings.central.entity_id])
                    self.save()
        await self.async_evaluate()  # The alerts no longer handled come back, the family turned on is applied.

    @callback
    def set_lighting(self, enabled: bool) -> None:
        self.lighting_enabled = enabled
        if not enabled:
            self.lights.targets.clear()  # Applied again from scratch when turned back on.
        self.save()
        self._update_listeners()

    # Pause and boost of the device control (actions).

    def family_of(self, entity_id: str) -> tuple[Room, str] | None:
        """The room and the family of a controlled device."""
        for room in self.settings.rooms:
            for family in FAMILIES:
                on = dict.fromkeys(FAMILIES, False) | {family: True}
                if any(d.entity_id == entity_id for d in room.controlled(on)):
                    return room, family
        return None

    def holds(self, now: datetime) -> list[dict[str, Any]]:
        """The pauses and boosts under way, for the sensors and the cards: device, room, family, kind, until."""
        out = []
        for entity_id, (until, kind, _target) in sorted(self.controller.holds.items(), key=lambda h: h[1][0]):
            if until <= now or (found := self.family_of(entity_id)) is None:
                continue
            room, family = found
            state = self.hass.states.get(entity_id)
            out.append(
                {
                    "entity_id": entity_id,
                    "name": state.name if state is not None else entity_id,
                    "room": room.id,
                    "room_name": room.name,
                    "family": family,
                    "kind": kind,
                    "until": until.isoformat(),
                }
            )
        return out

    def selected(
        self,
        rooms: list[str] | None,
        devices: list[str] | None,
        families: list[str] | None,
        allowed: tuple[str, ...] = FAMILIES,
    ) -> list[tuple[Room, Device]]:
        """The controlled devices of the rooms (all by default), of the families (all allowed by default), or the
        devices named; a device named that Smart Comfort doesn't control is refused."""
        for entity_id in devices or ():
            if self.controller.device(entity_id) is None:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="unknown_device",
                    translation_placeholders={"entity": entity_id},
                )
        out: list[tuple[Room, Device]] = []
        for room in self.settings.rooms:
            if rooms is not None and room.id not in rooms:
                continue
            for family in allowed:
                if families and family not in families:
                    continue
                on = dict.fromkeys(FAMILIES, False) | {family: True}
                out.extend((room, dev) for dev in room.controlled(on) if not devices or dev.entity_id in devices)
        return out

    async def async_pause_control(
        self, minutes: int, rooms: list[str] | None, devices: list[str] | None, families: list[str] | None
    ) -> list[str]:
        """Leave the devices alone for a while (no command, whatever the rooms need). Returns their entity ids."""
        async with self._lock:
            paused = [dev.entity_id for _room, dev in self.selected(rooms, devices, families)]
            self.controller.pause(dt_util.utcnow(), paused, minutes)
            self.save()
        self._update_listeners()
        return paused

    async def async_resume_control(self, rooms: list[str] | None, devices: list[str] | None) -> list[str]:
        """End the pauses and boosts now: the devices back to what the rooms need."""
        async with self._lock:
            holds = self.controller.holds
            held = [dev.entity_id for _room, dev in self.selected(rooms, devices, None) if dev.entity_id in holds]
            self.controller.resume(held)
            self.save()
        await self.async_evaluate()
        return held

    async def async_boost(
        self, minutes: int, rooms: list[str] | None, devices: list[str] | None, families: list[str] | None
    ) -> list[str]:
        """Turn the devices on at full effect for a while, then back to what the rooms need. The families left alone
        (their switch off) are not boosted; nothing to boost is refused. Returns the boosted entity ids."""
        async with self._lock:
            now = dt_util.utcnow()
            # The control off (its switch, or control.enabled: false): nothing would end the boost.
            control = self.control_enabled and self.settings.control_enabled
            allowed = tuple(f for f in BOOST_FAMILIES if control and self.families.get(f, True))
            commands: list[Command] = []
            boosted: list[str] = []
            states: dict[str, dict[str, DeviceState]] = {}
            for room, dev in self.selected(rooms, devices, families, allowed):
                room_states = states.setdefault(room.id, self.device_states(room))
                before = self.controller.holds.get(dev.entity_id)
                commands += self.controller.boost(now, dev, room_states, minutes)
                # Boosted now (a new hold): not one left from before for a device unavailable now.
                if (hold := self.controller.holds.get(dev.entity_id)) is not before and hold and hold[1] == HOLD_BOOST:
                    boosted.append(dev.entity_id)
            if sent := await self._run(commands, now):
                async_dispatcher_send(self.hass, SIGNAL_ACTIVITY, self.activity.commands(now, sent, self.simulation))
            # A device whose boost failed or wasn't sent isn't boosted: no hold blocking it, not counted.
            done = {id(cmd) for cmd, ok in sent if ok}
            failed = {cmd.device or cmd.entity_id for cmd in commands if id(cmd) not in done}
            for entity_id in failed & set(boosted):
                self.controller.holds.pop(entity_id, None)
            boosted = [entity_id for entity_id in boosted if entity_id not in failed]
            if self.simulation:
                self._simulated_boosts.update(boosted)
            for device in {cmd.device for cmd in commands if cmd.device} - failed:
                self.controller.command_succeeded(device)
            if not boosted:
                self.save()
                raise ServiceValidationError(translation_domain=DOMAIN, translation_key="nothing_to_boost")
            self.save()
        self._update_listeners()
        return boosted
