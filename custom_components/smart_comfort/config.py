"""Typed settings built from the options dict (the YAML or the config entry options), defaults merged.

Pure Python: no Home Assistant import, so the engine and its tests stay independent of it.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time
from functools import cached_property
from typing import Any

from homeassistant.util import dt as dt_util

from .const import (
    AC_LEVEL_ECO,
    AC_LEVEL_OFF,
    AC_MODE_COOL,
    CONF_AIR_QUALITY,
    CONF_AIRING_WAIT,
    CONF_ALERTS,
    CONF_ANNEX_ALERTS,
    CONF_AQI_HYSTERESIS,
    CONF_AQI_THRESHOLD,
    CONF_AREA,
    CONF_AWAY,
    CONF_AWAY_AFTER,
    CONF_AWAY_PRESET,
    CONF_AZIMUTH,
    CONF_BACKUP,
    CONF_BACKUP_MARGIN,
    CONF_BOOST_MODE,
    CONF_BRIEFING_DETAIL,
    CONF_BRIEFING_TIME,
    CONF_CENTRAL_HEATING,
    CONF_CLEAR_WHEN_RESOLVED,
    CONF_CLIMATE,
    CONF_CLOSE_ABOVE,
    CONF_CLOSE_AT_NIGHT,
    CONF_CLOSED_FOR,
    CONF_CLOSED_MODE,
    CONF_CLOSED_PRESET,
    CONF_CO2,
    CONF_COMFORT,
    CONF_COMFORT_PRESET,
    CONF_CONFIRM_TRIES,
    CONF_CONTROL,
    CONF_COOL_ABOVE,
    CONF_COVERS,
    CONF_CRITICAL_REMINDERS,
    CONF_CRITICAL_VOLUME,
    CONF_DAY,
    CONF_DAY_CUTOFFS,
    CONF_DAY_KELVIN,
    CONF_DAYS,
    CONF_DEHUMIDIFIERS,
    CONF_DELAY,
    CONF_DIGEST_WINDOW,
    CONF_DIRECTION,
    CONF_DISPLAY,
    CONF_DISPLAY_OFF,
    CONF_DISPLAY_ON,
    CONF_ECO,
    CONF_ECO_PRESET,
    CONF_ECO_SETPOINT,
    CONF_ENABLED,
    CONF_END,
    CONF_ENTITY_ID,
    CONF_ESCALATION,
    CONF_EVENING,
    CONF_EVENING_KELVIN,
    CONF_FACING,
    CONF_FAN_MODE,
    CONF_FANS,
    CONF_FAULT_AFTER,
    CONF_FLOOD_COUNT,
    CONF_FLOOD_MINUTES,
    CONF_FORECAST,
    CONF_FROST,
    CONF_FROST_BELOW,
    CONF_FROST_PRESET,
    CONF_GLARE,
    CONF_GUEST_MARGIN,
    CONF_GUESTS,
    CONF_HCHO,
    CONF_HEAT_COMFORT,
    CONF_HEAT_ECO,
    CONF_HEATING,
    CONF_HEATING_FROM,
    CONF_HEATING_TO,
    CONF_HOUSEHOLD_ROOMS,
    CONF_HUMIDITY,
    CONF_HYSTERESIS,
    CONF_ILLUMINANCE,
    CONF_KEEP_ON,
    CONF_LIGHTING,
    CONF_LIGHTS,
    CONF_LOCK,
    CONF_LOCK_POSITION,
    CONF_MANUAL_OVERRIDE,
    CONF_MAX_AIR,
    CONF_MAX_ELEVATION,
    CONF_MAX_NOISE,
    CONF_MAX_OUTDOOR,
    CONF_MAX_POSITION,
    CONF_MAX_RUNTIME,
    CONF_MAX_WIND,
    CONF_MIN_ELEVATION,
    CONF_MIN_FORECAST,
    CONF_MIN_ILLUMINANCE,
    CONF_MIN_INDOOR,
    CONF_MIN_OUTDOOR,
    CONF_MIN_POSITION,
    CONF_MIN_SOLAR,
    CONF_MIN_SURPLUS,
    CONF_MODE,
    CONF_MODE_SELECT,
    CONF_MORNING,
    CONF_MORNING_END,
    CONF_MORNING_KELVIN,
    CONF_NAME,
    CONF_NAP,
    CONF_NAP_KELVIN,
    CONF_NAPS,
    CONF_NIGHT,
    CONF_NIGHT_END,
    CONF_NIGHT_FAN_MODE,
    CONF_NIGHT_KELVIN,
    CONF_NIGHT_MODE,
    CONF_NIGHT_OFF,
    CONF_NIGHT_ONLY,
    CONF_NIGHT_PERCENTAGE,
    CONF_NIGHT_PRESET,
    CONF_NIGHT_START,
    CONF_NOISE,
    CONF_NOT_AFTER,
    CONF_NOT_BEFORE,
    CONF_NOTIFY,
    CONF_OFF_BELOW,
    CONF_OFF_DELAY,
    CONF_OFF_ON_OPEN,
    CONF_OFF_PRESET,
    CONF_OFFPEAK,
    CONF_OFFPEAK_END,
    CONF_OFFPEAK_START,
    CONF_ON_ABOVE,
    CONF_OPEN_BELOW,
    CONF_OPEN_MODE,
    CONF_OPEN_PERCENTAGE,
    CONF_OPEN_POSITION,
    CONF_OPEN_PRESET,
    CONF_OPENINGS,
    CONF_OUTDOOR,
    CONF_OUTDOOR_AGGREGATE,
    CONF_OUTDOOR_AIR,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_NOISE,
    CONF_OUTDOORS,
    CONF_PELLETS,
    CONF_PERCENTAGE,
    CONF_PERSONS,
    CONF_PM10,
    CONF_PM10_HYSTERESIS,
    CONF_PM10_THRESHOLD,
    CONF_PM25,
    CONF_POSITION,
    CONF_POWER,
    CONF_PRECOOL_MARGIN,
    CONF_PREFER_AIRING,
    CONF_PREHEAT,
    CONF_PREHEAT_MAX,
    CONF_PRESENCE,
    CONF_PRESENCE_LIGHTS,
    CONF_PRESET,
    CONF_PREVENTIVE,
    CONF_PURIFIERS,
    CONF_QUIET_END,
    CONF_QUIET_MORNING,
    CONF_QUIET_START,
    CONF_REMINDER,
    CONF_RESET_AT,
    CONF_REST_TIME,
    CONF_ROOM_ABOVE,
    CONF_ROOMS,
    CONF_SCHEDULE,
    CONF_SCHEDULE_OFF,
    CONF_SEASONAL,
    CONF_SERVES,
    CONF_SETPOINT,
    CONF_SEVERITY,
    CONF_SHOWER_BOOST,
    CONF_SHOWER_PERCENTAGE,
    CONF_SHOWER_PRESET,
    CONF_SHOWER_RISE,
    CONF_SIMULATION_MINUTES,
    CONF_SNOOZE_DURATION,
    CONF_SOLAR,
    CONF_STALE_AFTER,
    CONF_START,
    CONF_STARTUP_GRACE,
    CONF_STOVE,
    CONF_SUPPRESS_HANDLED,
    CONF_SURFACE_TEMPERATURE,
    CONF_SURPLUS,
    CONF_SURPLUS_FOR,
    CONF_TAG,
    CONF_TANK,
    CONF_TARGET_HUMIDITY,
    CONF_TARGETS,
    CONF_TARIFF,
    CONF_TARIFF_COOL,
    CONF_TARIFF_EXPENSIVE,
    CONF_TARIFF_REDUCE,
    CONF_TARIFF_TOMORROW,
    CONF_TEMPERATURE,
    CONF_TEMPO,
    CONF_TEMPO_PREHEAT,
    CONF_TEMPO_RED,
    CONF_TEMPO_TOMORROW,
    CONF_TEMPO_WHITE,
    CONF_THRESHOLD,
    CONF_TRANSITION,
    CONF_TVOC,
    CONF_TYPE,
    CONF_URL,
    CONF_VACANT_AFTER,
    CONF_VACATION,
    CONF_WAIT_COVERS,
    CONF_WARMTH,
    CONF_WATER_HEATER,
    CONF_WIND,
    CONF_WINTER,
    DEFAULT_ALERTS,
    DEFAULT_ANNEX_ALERTS,
    DEFAULT_BRIEFING_DETAIL,
    DEFAULT_CONTROL,
    DEFAULT_CRITICAL_REMINDERS,
    DEFAULT_CRITICAL_VOLUME,
    DEFAULT_DAY_CUTOFFS,
    DEFAULT_DIGEST_WINDOW,
    DEFAULT_FLOOD_COUNT,
    DEFAULT_FLOOD_MINUTES,
    DEFAULT_GUEST_MARGIN,
    DEFAULT_HOUSEHOLD_ROOMS,
    DEFAULT_LIGHTING,
    DEFAULT_PRECOOL_MARGIN,
    DEFAULT_REMINDER,
    DEFAULT_SEASONAL,
    DEFAULT_SNOOZE,
    DEFAULT_STALE_AFTER,
    DEFAULT_STARTUP_GRACE,
    DEFAULT_TAG,
    DEFAULT_TARIFF_COOL,
    DEFAULT_TARIFF_EXPENSIVE,
    DEFAULT_TARIFF_REDUCE,
    DIRECTION_BOTH,
    FACING_HALF_WIDTH,
    FACINGS,
    GAS_PPB,
    KIND_TOO_COLD,
    KIND_TOO_HOT,
    KINDS,
    ROOM_TYPE_ANNEX,
    ROOM_TYPE_BATHROOM,
    ROOM_TYPE_BEDROOM,
    ROOM_TYPE_LIVING,
    ROOM_TYPES,
    SEASON_HEATING,
    SEASON_MID,
    SEASON_SUMMER,
    SEVERITY_INFO,
    WEEKDAYS,
    WINTER_OFF,
)


def slugify(text: str) -> str:
    """ASCII, lowercase, underscores: "Chambre Léa" -> "chambre_lea"."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", ascii_text.lower()).strip("_") or "room"


def parse_time(value: Any) -> time | None:
    """ "22:00", "22:00:00" or a time; None or "" for unset."""
    if value in (None, ""):
        return None
    if isinstance(value, time):
        return value
    parts = [int(p) for p in str(value).split(":")]
    if not 2 <= len(parts) <= 3:
        raise ValueError(f"Invalid time: {value}")
    return time(*parts)


def in_window(now: time, start: time | None, end: time | None) -> bool:
    """Whether now is in [start, end), the window may cross midnight. Unset or equal bounds: always."""
    if start is None or end is None or start == end:
        return True
    if start < end:
        return start <= now < end
    return now >= start or now < end


def _merge(base: dict[str, Any], *overrides: dict[str, Any] | None) -> dict[str, Any]:
    merged = dict(base)
    for override in overrides:
        if override:
            merged.update({k: v for k, v in override.items() if k in base})
    return merged


def _float(value: Any) -> float | None:
    return None if value is None else float(value)


def concentration(key: str, value: float | None, unit: str | None) -> float | None:
    """A VOC or formaldehyde reading in µg/m³: the unit of its sensor converted to that of the thresholds.

    Sensors report µg/m³, ppb, ppm or mg/m³; a unit not recognised here leaves the value as is.
    """
    if value is None:
        return None
    text = (unit or "").strip().lower().replace("μ", "µ")
    if text.startswith("ppb"):
        return value * GAS_PPB[key]
    if text.startswith("ppm"):
        return value * GAS_PPB[key] * 1000
    if text in ("mg/m3", "mg/m³"):
        return value * 1000
    return value


@dataclass(frozen=True)
class AlertSettings:
    """One alert kind for one room."""

    enabled: bool
    severity: str = SEVERITY_INFO
    threshold: float | None = None
    hysteresis: float = 0.0
    delay: int = 0
    escalation: float = 0.0
    min_outdoor: float | None = None
    max_outdoor: float | None = None
    min_indoor: float | None = None
    max_noise: float | None = None
    max_air: float | None = None
    # Polluted air: PM10 and air quality index thresholds (`threshold` and `hysteresis` are the PM2.5 ones).
    pm10_threshold: float | None = None
    pm10_hysteresis: float = 0.0
    aqi_threshold: float | None = None
    aqi_hysteresis: float = 0.0

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AlertSettings:
        return cls(
            enabled=bool(data.get(CONF_ENABLED, True)),
            severity=str(data.get(CONF_SEVERITY, SEVERITY_INFO)),
            threshold=_float(data.get(CONF_THRESHOLD)),
            hysteresis=float(data.get(CONF_HYSTERESIS) or 0),
            delay=int(data.get(CONF_DELAY) or 0),
            escalation=float(data.get(CONF_ESCALATION) or 0),
            min_outdoor=_float(data.get(CONF_MIN_OUTDOOR)),
            max_outdoor=_float(data.get(CONF_MAX_OUTDOOR)),
            min_indoor=_float(data.get(CONF_MIN_INDOOR)),
            max_noise=_float(data.get(CONF_MAX_NOISE)),
            max_air=_float(data.get(CONF_MAX_AIR)),
            pm10_threshold=_float(data.get(CONF_PM10_THRESHOLD)),
            pm10_hysteresis=float(data.get(CONF_PM10_HYSTERESIS) or 0),
            aqi_threshold=_float(data.get(CONF_AQI_THRESHOLD)),
            aqi_hysteresis=float(data.get(CONF_AQI_HYSTERESIS) or 0),
        )


@dataclass(frozen=True)
class ClimateDevice:
    entity_id: str
    cool_above: float
    off_below: float
    setpoint: float
    fan_mode: str | None
    closed_for: int
    off_on_open: int
    night_fan_mode: str | None = None
    display: str | None = None
    reset_at: time | None = None
    min_outdoor: float | None = None
    # Minutes it waits, before cooling, for the room's covers closing for the sun.
    wait_covers: int = 15
    # Other rooms it serves (ids), and its safety limit: off for rest_time minutes after max_runtime on (0: none).
    serves: tuple[str, ...] = ()
    max_runtime: int = 0
    rest_time: int = 15
    # Its program (#190): cool, heat or both; comfort in the schedule's slots (no schedule: all the time), schedule_off
    # (eco or off) outside them, away (None: as usual, eco or off) while nobody is home, eco once `presence` has seen
    # nobody for vacant_after minutes. Eco cooling: setpoint and thresholds raised to eco_setpoint.
    mode: str = AC_MODE_COOL
    schedule: str | None = None
    schedule_off: str = AC_LEVEL_ECO
    eco_setpoint: float = 27.0
    heat_comfort: float = 21.0
    heat_eco: float = 18.0
    away: str | None = None
    presence: str | None = None
    vacant_after: int = 30
    # No heating while it is at least this warm outdoors (None: never).
    max_outdoor: float | None = 16.0
    # Cools on the solar surplus only (#234): from min_surplus (W; or an entity on) for surplus_for minutes, until
    # nothing has been left for as long. Starts only on days whose forecast high reaches min_forecast.
    surplus: str | None = None
    min_surplus: float = 1500.0
    surplus_for: int = 10
    min_forecast: float | None = None

    @property
    def entities(self) -> tuple[str, ...]:
        """The entities its program reads (schedule, presence sensor, solar surplus)."""
        return tuple(e for e in (self.schedule, self.presence, self.surplus) if e)

    def heat_setpoint(self, level: str) -> float:
        return self.heat_eco if level == AC_LEVEL_ECO else self.heat_comfort

    def cool_setpoint(self, level: str) -> float:
        return self.eco_setpoint if level == AC_LEVEL_ECO else self.setpoint


@dataclass(frozen=True)
class FanDevice:
    entity_id: str
    on_above: float | None
    off_below: float | None
    percentage: int | None
    preset: str | None
    open_percentage: int | None
    open_preset: str | None
    off_preset: str | None
    night_percentage: int | None = None
    night_preset: str | None = None
    display: str | None = None
    reset_at: time | None = None
    # Speed or preset of a shower boost (a bathroom's extractor); neither: no shower boost.
    shower_percentage: int | None = None
    shower_preset: str | None = None
    # Minutes it waits, before blowing for the heat, for the room's covers closing for the sun.
    wait_covers: int = 15
    serves: tuple[str, ...] = ()
    max_runtime: int = 0
    rest_time: int = 15

    @property
    def quiet(self) -> bool:
        """Has night settings: quieter at night."""
        return self.night_percentage is not None or bool(self.night_preset)

    @property
    def shower(self) -> bool:
        return self.shower_percentage is not None or bool(self.shower_preset)


@dataclass(frozen=True)
class PurifierDevice:
    entity_id: str
    open_percentage: int | None
    open_preset: str | None
    closed_preset: str | None
    mode_select: str | None
    open_mode: str | None
    closed_mode: str | None
    keep_on: bool
    night_percentage: int | None = None
    night_preset: str | None = None
    night_mode: str | None = None
    display: str | None = None
    reset_at: time | None = None
    serves: tuple[str, ...] = ()

    @property
    def quiet(self) -> bool:
        """Has night settings: quieter at night."""
        return (
            self.night_percentage is not None or bool(self.night_preset) or bool(self.mode_select and self.night_mode)
        )


@dataclass(frozen=True)
class DehumidifierDevice:
    """A dehumidifier (humidifier entity of the dehumidifier class, or a switch): dries from on_above to off_below."""

    entity_id: str
    on_above: float
    off_below: float
    mode: str | None = None
    target_humidity: int | None = None
    boost_mode: str | None = None
    night_mode: str | None = None
    night_off: bool = False
    tank: str | None = None
    off_on_open: int = 5
    prefer_airing: bool = True
    airing_wait: int = 30
    display: str | None = None
    reset_at: time | None = None
    serves: tuple[str, ...] = ()
    max_runtime: int = 0
    rest_time: int = 15

    @property
    def quiet(self) -> bool:
        return self.night_off or bool(self.night_mode)


@dataclass(frozen=True)
class Glare:
    """Where the sun dazzles (a TV, a desk): its azimuth range and highest elevation; the cover then goes no higher than
    `position`."""

    azimuth: tuple[float, float]
    max_elevation: float = 30.0
    position: int = 20

    def reaches(self, azimuth: float, elevation: float) -> bool:
        start, end = self.azimuth[0] % 360, self.azimuth[1] % 360
        azimuth %= 360
        inside = start <= azimuth <= end if start <= end else azimuth >= start or azimuth <= end
        return inside and 0 <= elevation <= self.max_elevation


@dataclass(frozen=True)
class CoverDevice:
    """A roller shutter, blind, curtain or awning (cover entity): closed (an awning deployed) for solar protection
    while the sun is on its facade and it is warm, then back to the position it had before."""

    entity_id: str
    # Solar protection position (%, 0 closed); None: by its class, closed, or deployed (100) for an awning.
    position: int | None = None
    # With an opening open behind it: no lower than this (None: it doesn't move then).
    open_position: int | None = 50
    # Sun azimuth range (degrees, from → to clockwise, may cross north) it shades in; None: wherever the sun is.
    azimuth: tuple[float, float] | None = None
    # Openings behind it (the room's when none).
    openings: tuple[str, ...] = ()
    close_above: float | None = 24.0
    open_below: float = 23.0
    room_above: float | None = None
    delay: int = 10
    min_elevation: float = 10.0
    illuminance: str | None = None
    min_illuminance: float = 20000.0
    wind: str | None = None
    max_wind: float = 40.0
    presence: str | None = None
    display: str | None = None
    reset_at: time | None = None
    # Positions it is kept within (None: no limit), its glare zones, the winter mode and its hard cold.
    min_position: int | None = None
    max_position: int | None = None
    glare: tuple[Glare, ...] = ()
    winter: str = WINTER_OFF
    frost_below: float = 0.0
    # Closed this many minutes before the sun reaches its facade on a hot day (0: off).
    preventive: int = 0
    # It moves in these hours only (None: any time), but for the wind and a weather lock.
    not_before: time | None = None
    not_after: time | None = None
    # Closed from sunset to the morning, all year. The way it may be moved: both, close or open only (not an awning).
    close_at_night: bool = False
    direction: str = DIRECTION_BOTH
    # Sunshine from a solar production sensor (W): below min_solar it isn't sunny.
    solar: str | None = None
    min_solar: float = 1000.0
    # Weather warnings that move it to lock_position (None: an awning retracted, another left where it is) and hold it.
    lock: tuple[str, ...] = ()
    lock_position: int | None = None

    def clamp(self, position: int) -> int:
        """A position within its limits."""
        if self.min_position is not None:
            position = max(position, self.min_position)
        if self.max_position is not None:
            position = min(position, self.max_position)
        return position

    def asleep(self, now: time, dark: bool) -> bool:
        """Outside the hours it may move in. With an end only, the night goes on until sunrise."""
        start, end = self.not_before, self.not_after
        if start is not None and end is not None and end <= start:
            return end <= now < start  # Its hours go past midnight.
        if start is None:
            return end is not None and (now >= end or (dark and now < time(12)))
        return now < start or (end is not None and now >= end)

    @property
    def gap(self) -> float:
        """Hysteresis of its temperature thresholds (°C)."""
        if self.close_above is None:
            return 1.0
        return max(self.close_above - self.open_below, 0.5)

    def faces(self, azimuth: float) -> bool:
        """The sun at this azimuth is on its facade."""
        if self.azimuth is None:
            return True
        start, end = self.azimuth[0] % 360, self.azimuth[1] % 360
        azimuth %= 360
        return start <= azimuth <= end if start <= end else azimuth >= start or azimuth <= end

    @property
    def entities(self) -> tuple[str, ...]:
        """The entities it reads (illuminance, wind, presence, solar production, weather lock)."""
        return (*(e for e in (self.illuminance, self.wind, self.presence, self.solar) if e), *self.lock)


def cover_azimuth(facing: Any, azimuth: Any) -> tuple[float, float] | None:
    """The azimuth range of a cover: its own, else its facade's, else None (anywhere)."""
    if isinstance(azimuth, (list, tuple)) and len(azimuth) == 2:
        return float(azimuth[0]), float(azimuth[1])
    if facing in FACINGS:
        centre = FACINGS[facing]
        return (centre - FACING_HALF_WIDTH) % 360, (centre + FACING_HALF_WIDTH) % 360
    return None


# A mode without its own preset, on a radiator driven by presets: the presets tried instead, in order.
# Eco falls back on comfort (warmer), never on frost protection: a radiator without an eco preset is not left at 7 °C
# for every eco slot of its schedule.
PRESET_FALLBACK: dict[str, tuple[str, ...]] = {"away": ("eco", "frost"), "frost": ("eco",), "eco": ("comfort",)}


@dataclass(frozen=True)
class CentralHeating:
    """The home's central heating (a valve, a boiler relay or a circulator, as a switch): on while a heater of a room
    heats, off once none has for `off_delay` minutes. A heater that doesn't report hvac_action heats while its room is
    below its setpoint minus `hysteresis`, until it reaches the setpoint."""

    entity_id: str
    off_delay: int = 5
    hysteresis: float = 0.5


@dataclass(frozen=True)
class HeatingDevice:
    """A heater (climate entity): thermostat, pilot wire radiator or pellet stove, by mode; or a plain heater on a
    smart plug (switch entity), turned off at the mode's setpoint and back on below it minus `hysteresis`."""

    entity_id: str
    comfort: float = 20.0
    eco: float = 17.0
    frost: float = 7.0
    away: float = 16.0
    comfort_preset: str | None = None
    eco_preset: str | None = None
    frost_preset: str | None = None
    away_preset: str | None = None
    schedule: str | None = None
    schedule_off: str = "eco"
    off_on_open: int = 5
    max_outdoor: float | None = 16.0
    preheat: bool = True
    preheat_max: int = 120
    tempo: str | None = None
    tempo_tomorrow: str | None = None
    tempo_red: float = 2.0
    tempo_white: float = 0.0
    tempo_preheat: float = 1.0
    offpeak: str | None = None
    offpeak_start: time | None = None
    offpeak_end: time | None = None
    stove: bool = False
    pellets: str | None = None
    backup: bool = False
    backup_margin: float = 1.0
    fault_after: int = 180
    # The away setpoint this many minutes after the last departure (0: at once).
    away_after: int = 0
    hysteresis: float = 0.5
    power: str | None = None
    display: str | None = None
    reset_at: time | None = None

    @property
    def switch(self) -> bool:
        """A heater on a smart plug: on/off only, no setpoint of its own."""
        return self.entity_id.startswith("switch.")

    def setpoint(self, mode: str) -> float:
        return float(getattr(self, mode))

    @property
    def by_preset(self) -> bool:
        """Driven by its presets (pilot wire): it may have no setpoint at all."""
        return any((self.comfort_preset, self.eco_preset, self.frost_preset, self.away_preset))

    def preset(self, mode: str) -> str | None:
        """The preset of a mode; for a radiator driven by presets, the nearest lower one when that mode has none
        (away, frost protection: eco), so that it never gets a setpoint it may not take."""
        own = getattr(self, f"{mode}_preset", None)
        if own or not self.by_preset:
            return own
        for fallback in PRESET_FALLBACK.get(mode, ()):
            if found := getattr(self, f"{fallback}_preset", None):
                return found
        return None

    @property
    def entities(self) -> tuple[str, ...]:
        """The entities its modes are read from (schedule, Tempo colours, off-peak hours)."""
        return tuple(e for e in (self.schedule, self.tempo, self.tempo_tomorrow, self.offpeak) if e)


@dataclass(frozen=True)
class LightDevice:
    """A dimmable light: its brightness (%) and warmth (K) by time of day."""

    entity_id: str
    day: int = 100
    evening: int = 60
    night: int = 15
    warmth: bool = True
    day_kelvin: int = 4000
    evening_kelvin: int = 2700
    night_kelvin: int = 2200
    # A night light: set only in the night hours (and the naps).
    night_only: bool = False
    morning: int = 40
    morning_kelvin: int = 3000
    # Dimmer in the morning, until morning_end (bedrooms).
    quiet_morning: bool = False
    nap: int = 15
    nap_kelvin: int = 2200


@dataclass(frozen=True)
class TimeSlot:
    """From start to end (may cross midnight), on its days (every day when none)."""

    start: time
    end: time
    days: tuple[int, ...] = ()  # 0 = Monday.

    def active(self, local: datetime) -> bool:
        if self.days and local.weekday() not in self.days:
            return False
        return self.start != self.end and in_window(local.time(), self.start, self.end)


@dataclass(frozen=True)
class Nap(TimeSlot):
    """A nap slot of a room: its lights dimmed."""


def _slot_days(raw: dict[str, Any]) -> tuple[int, ...]:
    return tuple(WEEKDAYS.index(d) for d in raw.get(CONF_DAYS) or [])


def _device_items(raw: Any) -> list[tuple[str, dict[str, Any]]]:
    """A device list item is an entity id or a dict with entity_id and per-device overrides."""
    if raw is None:
        return []
    if isinstance(raw, (str, dict)):
        raw = [raw]
    items = []
    for item in raw:
        if isinstance(item, str):
            items.append((item, {}))
        else:
            items.append((str(item[CONF_ENTITY_ID]), dict(item)))
    return items


def _int(value: Any) -> int | None:
    return None if value is None else int(value)


Device = ClimateDevice | FanDevice | PurifierDevice | DehumidifierDevice | HeatingDevice | CoverDevice


@dataclass(frozen=True)
class Room:
    id: str
    name: str
    # Living space (its own alert defaults) or annex (cellar, garage…): the type picks which defaults apply.
    type: str = ROOM_TYPE_LIVING
    # Temperature and humidity: one sensor, or several averaged (a large room, #193).
    temperature: tuple[str, ...] = ()
    co2: str | None = None
    # Volatile organic compounds and formaldehyde (µg/m³): a sensor each, normalised before the thresholds.
    tvoc: str | None = None
    hcho: str | None = None
    humidity: tuple[str, ...] = ()
    noise: str | None = None
    # Indoor air: fine particles (µg/m³) and air quality index sensors, the worst one counts.
    pm25: tuple[str, ...] = ()
    pm10: tuple[str, ...] = ()
    air_quality: tuple[str, ...] = ()
    openings: tuple[str, ...] = ()
    climate: tuple[ClimateDevice, ...] = ()
    fans: tuple[FanDevice, ...] = ()
    purifiers: tuple[PurifierDevice, ...] = ()
    dehumidifiers: tuple[DehumidifierDevice, ...] = ()
    heating: tuple[HeatingDevice, ...] = ()
    covers: tuple[CoverDevice, ...] = ()
    surface_temperature: str | None = None
    # Azimuth range of the facade its windows are on (`facing`); None: its covers' (see `sunlit`).
    azimuth: tuple[float, float] | None = None
    alerts: dict[str, AlertSettings] = field(default_factory=dict)
    lights: tuple[LightDevice, ...] = ()
    naps: tuple[Nap, ...] = ()
    # Nap entities (a `schedule` helper shared with House Rules, an input_boolean…): a nap while one is on. Those on
    # now are refreshed by the manager before each evaluation (`naps_on`).
    nap_entities: tuple[str, ...] = ()
    naps_on: set[str] = field(default_factory=set, compare=False, repr=False)
    # Who the room belongs to (persons, trackers, groups, booleans): away while none of them is home (#194).
    persons: tuple[str, ...] = ()
    # Its lights on presence (`presence:`), no longer applied: moved to House Rules.
    presence_moved: bool = False

    @property
    def is_annex(self) -> bool:
        """An annex (cellar, garage, workshop…): kept out of the home's comfort score."""
        return self.type == ROOM_TYPE_ANNEX

    @property
    def facades(self) -> tuple[tuple[float, float], ...]:
        """The azimuth ranges the sun shines in from: its own facade, else those of its covers."""
        if self.azimuth is not None:
            return (self.azimuth,)
        return tuple(dict.fromkeys(c.azimuth for c in self.covers if c.azimuth is not None))

    def sunlit(self, elevation: float | None, azimuth: float | None) -> bool:
        """The sun is up and on one of its facades."""
        if elevation is None or azimuth is None or elevation <= 0:
            return False
        azimuth %= 360
        return any(a <= azimuth <= b if a <= b else azimuth >= a or azimuth <= b for a, b in self.facades)

    def napping(self, local: datetime) -> bool:
        return bool(self.naps_on) or any(nap.active(local) for nap in self.naps)

    def controlled(self, families: Mapping[str, bool] | None = None) -> list[Device]:
        """The equipment of the families controlled (every family when not given)."""
        on = families or {}
        return (
            (list(self.climate) if on.get("climate", True) else [])
            + (list(self.fans) if on.get("fans", True) else [])
            + (list(self.purifiers) if on.get("purifiers", True) else [])
            + (list(self.dehumidifiers) if on.get("dehumidifiers", True) else [])
            + (list(self.heating) if on.get("heating", True) else [])
            + (list(self.covers) if on.get("covers", True) else [])
        )

    @property
    def displays(self) -> dict[str, str]:
        """Indicator light or display of each device that has one: {display: device}."""
        return self.displays_of()

    def displays_of(self, families: Mapping[str, bool] | None = None) -> dict[str, str]:
        """Indicator light or display of each device of the families controlled: {display: device}."""
        return {d.display: d.entity_id for d in self.controlled(families) if d.display}

    @cached_property
    def devices(self) -> list[str]:
        return (
            [c.entity_id for c in self.climate]
            + [f.entity_id for f in self.fans]
            + [p.entity_id for p in self.purifiers]
            + [d.entity_id for d in self.dehumidifiers]
            + [h.entity_id for h in self.heating]
            + [c.entity_id for c in self.covers]
        )

    @property
    def tanks(self) -> tuple[str, ...]:
        """Water tank sensors of the dehumidifiers."""
        return tuple(d.tank for d in self.dehumidifiers if d.tank)

    @property
    def pellets(self) -> tuple[str, ...]:
        """Pellet level sensors of the stoves."""
        return tuple(h.pellets for h in self.heating if h.pellets)

    @property
    def indoor_air(self) -> tuple[str, ...]:
        """Every indoor air sensor of the room (PM2.5, PM10, air quality index)."""
        return self.pm25 + self.pm10 + self.air_quality

    @property
    def sensors(self) -> list[str]:
        sensors = [
            e
            for e in (
                *self.temperature,
                self.co2,
                self.tvoc,
                self.hcho,
                *self.humidity,
                self.noise,
                self.surface_temperature,
            )
            if e
        ]
        heating = [e for h in self.heating for e in h.entities]
        heating += [e for c in self.climate for e in c.entities]
        covers = [e for c in self.covers for e in (*c.entities, *c.openings)]
        return (
            sensors
            + list(self.indoor_air)
            + list(self.openings)
            + list(self.tanks)
            + list(self.pellets)
            + list(dict.fromkeys(heating))
            + list(dict.fromkeys(covers))
        )


@dataclass(frozen=True)
class Outdoor:
    """An outdoor place (garden, terrace…) and its sensors."""

    name: str
    area: str | None = None
    temperature: tuple[str, ...] = ()
    air_quality: tuple[str, ...] = ()
    noise: tuple[str, ...] = ()
    humidity: tuple[str, ...] = ()


@dataclass(frozen=True)
class Settings:
    notify: tuple[str, ...] = ()
    # Every outdoor sensor: the top-level ones and those of the outdoor places.
    outdoor: tuple[str, ...] = ()
    aggregate: str = "min"
    outdoor_noise: tuple[str, ...] = ()
    outdoor_air: tuple[str, ...] = ()
    outdoor_humidity: tuple[str, ...] = ()
    outdoors: tuple[Outdoor, ...] = ()
    digest_window: int = DEFAULT_DIGEST_WINDOW
    startup_grace: int = DEFAULT_STARTUP_GRACE
    stale_after: int = DEFAULT_STALE_AFTER
    reminder: int = DEFAULT_REMINDER
    # The critical alerts' reminders until acknowledged (minutes; the last one repeats). Empty: `reminder` only.
    critical_reminders: tuple[int, ...] = DEFAULT_CRITICAL_REMINDERS
    # Flood guard: more than `flood_count` alerts within `flood_minutes` for one room (0: off).
    flood_count: int = DEFAULT_FLOOD_COUNT
    flood_minutes: int = DEFAULT_FLOOD_MINUTES
    # Living spaces too hot (or too cold) at once from which one household alert replaces theirs (0: off).
    household_rooms: int = DEFAULT_HOUSEHOLD_ROOMS
    # Vacation: an entity on (boolean, calendar…) means vacation; guests tighten the comfort thresholds by the margin.
    vacation: str | None = None
    # Guests: an entity on (boolean, calendar…) means guests, whoever else is away (#195).
    guests: str | None = None
    guest_margin: float = DEFAULT_GUEST_MARGIN
    # The water heater shown in the Climate tab (or its tank's temperature sensor): never driven.
    water_heater: str | None = None
    # Morning briefing (time None: off), its weather entity and the day types' cutoffs.
    briefing_time: time | None = None
    briefing_detail: str = DEFAULT_BRIEFING_DETAIL
    forecast: str | None = None
    day_cutoffs: tuple[float, ...] = DEFAULT_DAY_CUTOFFS
    # Electricity tariff: its entity, the states that are expensive, what they change; pre-cooling on hot days.
    tariff: str | None = None
    tariff_expensive: tuple[str, ...] = DEFAULT_TARIFF_EXPENSIVE
    tariff_tomorrow: str | None = None
    tariff_reduce: float = DEFAULT_TARIFF_REDUCE
    tariff_cool_offset: float = DEFAULT_TARIFF_COOL
    precool_margin: float = DEFAULT_PRECOOL_MARGIN
    snooze: int = DEFAULT_SNOOZE
    quiet_start: time | None = None
    quiet_end: time | None = None
    # Who is home: zones, persons, trackers, groups, booleans; a calendar with an event on means away.
    presence: tuple[str, ...] = ()
    # Seasonal targets on: the season the thresholds were built for (SEASON_HEATING or SEASON_MID), and the heating
    # season's bounds (month-day), so that the entry reloads when the season changes. None when off.
    season: str | None = None
    heating_season: tuple[str, str] | None = None
    # The heating season's dates (month-day), seasonal targets on or not: air conditioners in both heat then (#190).
    heating_dates: tuple[str, str] = ("10-15", "04-15")
    clear_when_resolved: bool = True
    critical_volume: float = DEFAULT_CRITICAL_VOLUME
    url: str | None = None
    tag: str = DEFAULT_TAG
    control_enabled: bool = True
    control_start: time | None = None
    control_end: time | None = None
    manual_override: int = 60
    suppress_handled: bool = True
    night_start: time | None = None
    night_end: time | None = None
    rooms: tuple[Room, ...] = ()
    lighting_enabled: bool = True
    # End of the quiet morning of the rooms that have it.
    morning_end: time | None = None
    # Seconds of the gradual brightness changes.
    transition: int = 120
    # Indicator lights and displays off from display_off to display_on (the quiet night when unset).
    display_off: time | None = None
    display_on: time | None = None
    # Shower detection: humidity rise (points within SHOWER_WINDOW minutes; None: off) and the boost minutes.
    shower_rise: float | None = 10.0
    shower_boost: int = 30
    # A command sent again while the device doesn't show it, this many times at most (0: never).
    confirm_tries: int = 3
    # Simulation: off by itself after this many minutes (0: until turned off).
    simulation_minutes: int = 240
    # The central heating switch driven from the heaters' demand (None: none).
    central: CentralHeating | None = None

    def night(self, local: time) -> bool:
        """Quiet night hours (none when either bound is unset)."""
        if self.night_start is None or self.night_end is None or self.night_start == self.night_end:
            return False
        return in_window(local, self.night_start, self.night_end)

    def displays_off(self, local: time) -> bool:
        """Hours of the indicator lights and displays off: their own, else the quiet night."""
        if self.display_off is not None and self.display_on is not None:
            return self.display_off != self.display_on and in_window(local, self.display_off, self.display_on)
        return self.night(local)

    def morning(self, local: time) -> bool:
        """Quiet morning hours: from the end of the night (midnight without one) until morning_end."""
        if self.morning_end is None:
            return False
        start = self.night_end or time(0)
        return start != self.morning_end and in_window(local, start, self.morning_end)

    def room(self, room_id: str) -> Room | None:
        return next((r for r in self.rooms if r.id == room_id), None)


def _lights(raw: dict[str, Any], lighting: dict[str, Any]) -> tuple[LightDevice, ...]:
    """The lights of a room, each with the lighting settings merged (global < room < light)."""
    lights = []
    for entity_id, own in _device_items(raw.get(CONF_LIGHTS)):
        merged = _merge(lighting, raw.get(CONF_LIGHTING), own)
        lights.append(
            LightDevice(
                entity_id=entity_id,
                day=int(merged[CONF_DAY]),
                evening=int(merged[CONF_EVENING]),
                night=int(merged[CONF_NIGHT]),
                warmth=bool(merged[CONF_WARMTH]),
                day_kelvin=int(merged[CONF_DAY_KELVIN]),
                evening_kelvin=int(merged[CONF_EVENING_KELVIN]),
                night_kelvin=int(merged[CONF_NIGHT_KELVIN]),
                night_only=bool(own.get(CONF_NIGHT_ONLY, False)),
                morning=int(merged[CONF_MORNING]),
                morning_kelvin=int(merged[CONF_MORNING_KELVIN]),
                quiet_morning=bool(merged[CONF_QUIET_MORNING]),
                nap=int(merged[CONF_NAP]),
                nap_kelvin=int(merged[CONF_NAP_KELVIN]),
            )
        )
    return tuple(lights)


def _room(
    raw: dict[str, Any],
    alerts_by_type: dict[str, dict[str, dict]],
    control: dict[str, Any],
    used: set[str],
    lighting: dict[str, Any],
) -> Room:
    name = str(raw[CONF_NAME])
    room_id = base = str(raw.get("id") or slugify(name))
    n = 2
    while room_id in used:
        room_id, n = f"{base}_{n}", n + 1
    used.add(room_id)
    room_type = str(raw.get(CONF_TYPE) or ROOM_TYPE_LIVING)
    if room_type not in ROOM_TYPES:
        room_type = ROOM_TYPE_LIVING
    alerts = alerts_by_type[room_type]
    room_alerts = raw.get(CONF_ALERTS) or {}
    room_control = raw.get(CONF_CONTROL) or {}

    climates = []
    for entity_id, own in _device_items(raw.get(CONF_CLIMATE)):
        c = _merge(control[CONF_CLIMATE], room_control.get(CONF_CLIMATE), own)
        climates.append(
            ClimateDevice(
                entity_id=entity_id,
                cool_above=float(c[CONF_COOL_ABOVE]),
                off_below=float(c[CONF_OFF_BELOW]),
                setpoint=float(c[CONF_SETPOINT]),
                fan_mode=c[CONF_FAN_MODE],
                closed_for=int(c[CONF_CLOSED_FOR]),
                off_on_open=int(c[CONF_OFF_ON_OPEN]),
                night_fan_mode=c[CONF_NIGHT_FAN_MODE] or None,
                display=c[CONF_DISPLAY] or None,
                reset_at=parse_time(c[CONF_RESET_AT]),
                min_outdoor=_float(c.get(CONF_MIN_OUTDOOR)),
                wait_covers=_wait(c[CONF_WAIT_COVERS]),
                mode=c.get(CONF_MODE) or AC_MODE_COOL,
                schedule=c.get(CONF_SCHEDULE) or None,
                schedule_off=AC_LEVEL_OFF if c.get(CONF_SCHEDULE_OFF) in (AC_LEVEL_OFF, False) else AC_LEVEL_ECO,
                eco_setpoint=float(c[CONF_ECO_SETPOINT]),
                heat_comfort=float(c[CONF_HEAT_COMFORT]),
                heat_eco=float(c[CONF_HEAT_ECO]),
                away=AC_LEVEL_OFF if c.get(CONF_AWAY) is False else c.get(CONF_AWAY) or None,
                presence=c.get(CONF_PRESENCE) or None,
                vacant_after=int(c[CONF_VACANT_AFTER] or 0),
                max_outdoor=_float(c.get(CONF_MAX_OUTDOOR)),
                surplus=c[CONF_SURPLUS] or None,
                min_surplus=float(c[CONF_MIN_SURPLUS] or 0),
                surplus_for=int(c[CONF_SURPLUS_FOR] or 0),
                min_forecast=_float(c[CONF_MIN_FORECAST]),
                **_shared(c, own, safety=True),
            )
        )
    fans = []
    for entity_id, own in _device_items(raw.get(CONF_FANS)):
        f = _merge(control[CONF_FANS], room_control.get(CONF_FANS), own)
        fans.append(
            FanDevice(
                entity_id=entity_id,
                on_above=_float(f[CONF_ON_ABOVE]),
                off_below=_float(f[CONF_OFF_BELOW]),
                percentage=_int(f[CONF_PERCENTAGE]),
                preset=f[CONF_PRESET],
                open_percentage=_int(f[CONF_OPEN_PERCENTAGE]),
                open_preset=f[CONF_OPEN_PRESET],
                off_preset=f[CONF_OFF_PRESET],
                night_percentage=_int(f[CONF_NIGHT_PERCENTAGE]),
                night_preset=f[CONF_NIGHT_PRESET] or None,
                display=f[CONF_DISPLAY] or None,
                reset_at=parse_time(f[CONF_RESET_AT]),
                shower_percentage=_int(f[CONF_SHOWER_PERCENTAGE]),
                shower_preset=f[CONF_SHOWER_PRESET] or None,
                wait_covers=_wait(f[CONF_WAIT_COVERS]),
                **_shared(f, own, safety=True),
            )
        )
    purifiers = []
    for entity_id, own in _device_items(raw.get(CONF_PURIFIERS)):
        p = _merge(control[CONF_PURIFIERS], room_control.get(CONF_PURIFIERS), own)
        purifiers.append(
            PurifierDevice(
                entity_id=entity_id,
                open_percentage=_int(p[CONF_OPEN_PERCENTAGE]),
                open_preset=p[CONF_OPEN_PRESET],
                closed_preset=p[CONF_CLOSED_PRESET],
                mode_select=p[CONF_MODE_SELECT],
                open_mode=p[CONF_OPEN_MODE],
                closed_mode=p[CONF_CLOSED_MODE],
                keep_on=bool(p[CONF_KEEP_ON]),
                night_percentage=_int(p[CONF_NIGHT_PERCENTAGE]),
                night_preset=p[CONF_NIGHT_PRESET] or None,
                night_mode=p[CONF_NIGHT_MODE] or None,
                display=p[CONF_DISPLAY] or None,
                reset_at=parse_time(p[CONF_RESET_AT]),
                **_shared(p, own, safety=False),
            )
        )
    dehumidifiers = []
    for entity_id, own in _device_items(raw.get(CONF_DEHUMIDIFIERS)):
        d = _merge(control[CONF_DEHUMIDIFIERS], room_control.get(CONF_DEHUMIDIFIERS), own)
        dehumidifiers.append(
            DehumidifierDevice(
                entity_id=entity_id,
                on_above=float(d[CONF_ON_ABOVE]),
                off_below=float(d[CONF_OFF_BELOW]),
                mode=d[CONF_MODE] or None,
                target_humidity=_int(d[CONF_TARGET_HUMIDITY]),
                boost_mode=d[CONF_BOOST_MODE] or None,
                night_mode=d[CONF_NIGHT_MODE] or None,
                night_off=bool(d[CONF_NIGHT_OFF]),
                tank=d[CONF_TANK] or None,
                off_on_open=int(d[CONF_OFF_ON_OPEN]),
                prefer_airing=bool(d[CONF_PREFER_AIRING]),
                airing_wait=int(d[CONF_AIRING_WAIT]),
                display=d[CONF_DISPLAY] or None,
                reset_at=parse_time(d[CONF_RESET_AT]),
                **_shared(d, own, safety=True),
            )
        )
    heating = []
    for entity_id, own in _device_items(raw.get(CONF_HEATING)):
        if any(entity_id == c.entity_id for c in climates):
            continue  # Already an air conditioner of the room: one device, one controller.
        h = _merge(control[CONF_HEATING], room_control.get(CONF_HEATING), own)
        if entity_id.startswith("switch."):
            # A plain heater on a smart plug: no presets, no stove; its power sensor is its own, never a default.
            h |= dict.fromkeys(
                (CONF_COMFORT_PRESET, CONF_ECO_PRESET, CONF_FROST_PRESET, CONF_AWAY_PRESET, CONF_PELLETS)
            )
            h |= {CONF_STOVE: False, CONF_POWER: own.get(CONF_POWER)}
        else:
            h[CONF_POWER] = None
        heating.append(
            HeatingDevice(
                entity_id=entity_id,
                comfort=float(h[CONF_COMFORT]),
                eco=float(h[CONF_ECO]),
                frost=float(h[CONF_FROST]),
                away=float(h[CONF_AWAY]),
                comfort_preset=h[CONF_COMFORT_PRESET] or None,
                eco_preset=h[CONF_ECO_PRESET] or None,
                frost_preset=h[CONF_FROST_PRESET] or None,
                away_preset=h[CONF_AWAY_PRESET] or None,
                schedule=h[CONF_SCHEDULE] or None,
                schedule_off=h[CONF_SCHEDULE_OFF] or "eco",
                off_on_open=int(h[CONF_OFF_ON_OPEN]),
                max_outdoor=_float(h[CONF_MAX_OUTDOOR]),
                preheat=bool(h[CONF_PREHEAT]),
                preheat_max=int(h[CONF_PREHEAT_MAX]),
                tempo=h[CONF_TEMPO] or None,
                tempo_tomorrow=h[CONF_TEMPO_TOMORROW] or None,
                tempo_red=float(h[CONF_TEMPO_RED] or 0),
                tempo_white=float(h[CONF_TEMPO_WHITE] or 0),
                tempo_preheat=float(h[CONF_TEMPO_PREHEAT] or 0),
                offpeak=h[CONF_OFFPEAK] or None,
                offpeak_start=parse_time(h[CONF_OFFPEAK_START]),
                offpeak_end=parse_time(h[CONF_OFFPEAK_END]),
                stove=bool(h[CONF_STOVE]),
                pellets=h[CONF_PELLETS] or None,
                backup=bool(h[CONF_BACKUP]),
                backup_margin=float(h[CONF_BACKUP_MARGIN] or 0),
                fault_after=int(h[CONF_FAULT_AFTER]),
                away_after=int(h[CONF_AWAY_AFTER] or 0),
                hysteresis=float(h[CONF_HYSTERESIS] or 0),
                power=h[CONF_POWER] or None,
                display=h[CONF_DISPLAY] or None,
                reset_at=parse_time(h[CONF_RESET_AT]),
            )
        )
    covers = []
    for entity_id, own in _device_items(raw.get(CONF_COVERS)):
        v = _merge(control[CONF_COVERS], room_control.get(CONF_COVERS), own)
        covers.append(
            CoverDevice(
                entity_id=entity_id,
                position=_int(v[CONF_POSITION]),
                open_position=_int(v[CONF_OPEN_POSITION]),
                azimuth=cover_azimuth(v[CONF_FACING], v[CONF_AZIMUTH]),
                openings=_ids(v[CONF_OPENINGS]),
                close_above=_float(v[CONF_CLOSE_ABOVE]),
                open_below=float(v[CONF_OPEN_BELOW] if v[CONF_OPEN_BELOW] is not None else 23.0),
                room_above=_float(v[CONF_ROOM_ABOVE]),
                delay=int(v[CONF_DELAY] or 0),
                min_elevation=float(v[CONF_MIN_ELEVATION] or 0),
                illuminance=v[CONF_ILLUMINANCE] or None,
                min_illuminance=float(v[CONF_MIN_ILLUMINANCE] or 0),
                wind=v[CONF_WIND] or None,
                max_wind=float(v[CONF_MAX_WIND] or 0),
                presence=v[CONF_PRESENCE] or None,
                min_position=_int(v[CONF_MIN_POSITION]),
                max_position=_int(v[CONF_MAX_POSITION]),
                glare=tuple(
                    Glare(
                        azimuth=(float(g[CONF_AZIMUTH][0]), float(g[CONF_AZIMUTH][1])),
                        max_elevation=float(g.get(CONF_MAX_ELEVATION, 30.0)),
                        position=int(g.get(CONF_POSITION, 20)),
                    )
                    for g in own.get(CONF_GLARE) or []
                ),
                winter=str(v[CONF_WINTER] or WINTER_OFF),
                frost_below=float(v[CONF_FROST_BELOW] if v[CONF_FROST_BELOW] is not None else 0.0),
                preventive=int(v[CONF_PREVENTIVE] or 0),
                not_before=parse_time(v[CONF_NOT_BEFORE]),
                not_after=parse_time(v[CONF_NOT_AFTER]),
                close_at_night=bool(v[CONF_CLOSE_AT_NIGHT]),
                direction=str(v[CONF_DIRECTION] or DIRECTION_BOTH),
                solar=v[CONF_SOLAR] or None,
                min_solar=float(v[CONF_MIN_SOLAR] or 0),
                lock=_ids(v[CONF_LOCK]),
                lock_position=_int(v[CONF_LOCK_POSITION]),
            )
        )
    openings = raw.get(CONF_OPENINGS) or []
    return Room(
        id=room_id,
        name=name,
        type=room_type,
        temperature=_ids(raw.get(CONF_TEMPERATURE)),
        co2=raw.get(CONF_CO2) or None,
        tvoc=raw.get(CONF_TVOC) or None,
        hcho=raw.get(CONF_HCHO) or None,
        humidity=_ids(raw.get(CONF_HUMIDITY)),
        noise=raw.get(CONF_NOISE) or None,
        pm25=_ids(raw.get(CONF_PM25)),
        pm10=_ids(raw.get(CONF_PM10)),
        air_quality=_ids(raw.get(CONF_AIR_QUALITY)),
        openings=tuple([openings] if isinstance(openings, str) else openings),
        climate=tuple(climates),
        fans=tuple(fans),
        purifiers=tuple(purifiers),
        dehumidifiers=tuple(dehumidifiers),
        heating=tuple(heating),
        covers=tuple(covers),
        surface_temperature=raw.get(CONF_SURFACE_TEMPERATURE) or None,
        azimuth=cover_azimuth(raw.get(CONF_FACING), None),
        lights=_lights(raw, lighting),
        naps=tuple(
            Nap(
                start=parse_time(n["start"]) or time(0),
                end=parse_time(n["end"]) or time(0),
                days=_slot_days(n),
            )
            for n in raw.get(CONF_NAPS) or []
            if isinstance(n, dict)
        ),
        nap_entities=tuple(n for n in raw.get(CONF_NAPS) or [] if isinstance(n, str)),
        persons=_ids(raw.get(CONF_PERSONS)),
        presence_moved=bool(raw.get(CONF_PRESENCE_LIGHTS)),
        alerts={kind: AlertSettings.from_dict(_merge(alerts[kind], room_alerts.get(kind))) for kind in KINDS},
    )


def _shared(raw: Mapping[str, Any], own: Mapping[str, Any], safety: bool) -> dict[str, Any]:
    """The rooms a device also serves (its own setting: ids, or names turned into ids) and, for those that run on
    (`safety`), its longest run in a row and the rest after it (`raw`: its settings merged with the defaults)."""
    out: dict[str, Any] = {"serves": tuple(dict.fromkeys(slugify(r) for r in _ids(own.get(CONF_SERVES))))}
    if safety:
        out["max_runtime"] = int(raw.get(CONF_MAX_RUNTIME) or 0)
        rest = raw.get(CONF_REST_TIME)
        out["rest_time"] = int(rest) if rest is not None else 15
    return out


def _wait(value: Any) -> int:
    """Minutes a device waits for the covers: empty is the default (15), 0 doesn't wait."""
    return DEFAULT_CONTROL[CONF_CLIMATE][CONF_WAIT_COVERS] if value is None else int(value)


def _minutes_list(value: Any) -> tuple[int, ...]:
    """Minutes from a list or a text such as "15, 30, 60" (the panel's field); bad items are skipped."""
    out = []
    for item in _texts(value):
        try:
            minutes = int(item)
        except ValueError:
            continue
        if minutes > 0:
            out.append(minutes)
    return tuple(out)


def _texts(value: Any) -> tuple[str, ...]:
    """Words from a list or a text such as "hp, rouge" (the panel's field)."""
    if value is None:
        return ()
    if isinstance(value, str):
        value = value.replace(";", ",").split(",")
    elif not isinstance(value, (list, tuple)):
        value = [value]
    return tuple(t for v in value if (t := str(v).strip()))


def _numbers(value: Any) -> tuple[float, ...]:
    """Numbers from a list or a text such as "7, 15, 24, 30"; bad items are skipped."""
    out = []
    for item in _texts(value):
        try:
            out.append(float(item.replace(",", ".")))
        except ValueError:
            continue
    return tuple(out)


def _ids(value: Any) -> tuple[str, ...]:
    """Entity ids of an option: one, a list, or none."""
    if not value:
        return ()
    return (value,) if isinstance(value, str) else tuple(value)


def seasonal_settings(raw: Mapping[str, Any] | None) -> dict[str, Any]:
    """The seasonal targets' options, every missing value taken from DEFAULT_SEASONAL."""
    raw = raw or {}
    out = _merge(DEFAULT_SEASONAL, raw)
    own = raw.get(CONF_TARGETS) or {}
    out[CONF_TARGETS] = {t: _merge(v, own.get(t)) for t, v in DEFAULT_SEASONAL[CONF_TARGETS].items()}
    return out


def season_of(day: date, heating_from: str, heating_to: str) -> str:
    """SEASON_HEATING from heating_from to heating_to (month-day, both included, across new year), else SEASON_MID."""
    md = f"{day.month:02d}-{day.day:02d}"
    inside = heating_from <= md <= heating_to if heating_from <= heating_to else md >= heating_from or md <= heating_to
    return SEASON_HEATING if inside else SEASON_MID


def _seasonal_alerts(alerts: dict[str, dict], targets: Mapping[str, Any], season: str) -> dict[str, dict]:
    """A room type's alert defaults with the season's targets: too cold below the heating (or mid-season) value, too
    hot above the summer one. A target left empty keeps the alert's own threshold."""
    out = dict(alerts)
    for kind, value in ((KIND_TOO_COLD, targets.get(season)), (KIND_TOO_HOT, targets.get(SEASON_SUMMER))):
        if value is not None:
            out[kind] = {**alerts[kind], CONF_THRESHOLD: float(value)}
    return out


def build_settings(options: dict[str, Any], today: date | None = None) -> Settings:
    """Settings from the options, every missing value taken from the defaults. `today` picks the season of the
    seasonal targets (today's local date by default)."""
    own_alerts = options.get(CONF_ALERTS) or {}
    own_annex = options.get(CONF_ANNEX_ALERTS) or {}
    living = {kind: _merge(DEFAULT_ALERTS[kind], own_alerts.get(kind)) for kind in KINDS}
    # Bedrooms and bathrooms are living spaces: the same alert defaults (their own seasonal targets below).
    alerts_by_type = {
        ROOM_TYPE_LIVING: living,
        ROOM_TYPE_BEDROOM: living,
        ROOM_TYPE_BATHROOM: living,
        ROOM_TYPE_ANNEX: {kind: _merge(DEFAULT_ANNEX_ALERTS[kind], own_annex.get(kind)) for kind in KINDS},
    }
    seasonal = seasonal_settings(options.get(CONF_SEASONAL))
    season = heating_season = None
    if seasonal[CONF_ENABLED]:
        heating_season = (str(seasonal[CONF_HEATING_FROM]), str(seasonal[CONF_HEATING_TO]))
        season = season_of(today or dt_util.now().date(), *heating_season)
        # A threshold set on a room still wins: it is merged over these (see _room).
        alerts_by_type = {t: _seasonal_alerts(a, seasonal[CONF_TARGETS][t], season) for t, a in alerts_by_type.items()}
    raw_control = options.get(CONF_CONTROL) or {}
    control = _merge(DEFAULT_CONTROL, raw_control)
    for section in (
        CONF_CLIMATE,
        CONF_FANS,
        CONF_PURIFIERS,
        CONF_DEHUMIDIFIERS,
        CONF_HEATING,
        CONF_COVERS,
        CONF_CENTRAL_HEATING,
    ):
        control[section] = _merge(DEFAULT_CONTROL[section], raw_control.get(section))
    used: set[str] = set()
    lighting = _merge(DEFAULT_LIGHTING, options.get(CONF_LIGHTING))
    rooms = tuple(_room(r, alerts_by_type, control, used, lighting) for r in options.get(CONF_ROOMS) or [])
    notify = options.get(CONF_NOTIFY) or []
    outdoors = tuple(
        Outdoor(
            name=str(o[CONF_NAME]),
            area=o.get(CONF_AREA) or None,
            temperature=_ids(o.get(CONF_TEMPERATURE)),
            air_quality=_ids(o.get(CONF_AIR_QUALITY)),
            noise=_ids(o.get(CONF_NOISE)),
            humidity=_ids(o.get(CONF_HUMIDITY)),
        )
        for o in options.get(CONF_OUTDOORS) or []
    )

    def every(key: str, sensors: Callable[[Outdoor], tuple[str, ...]]) -> tuple[str, ...]:
        found = list(_ids(options.get(key))) + [e for o in outdoors for e in sensors(o)]
        return tuple(dict.fromkeys(found))

    return Settings(
        notify=tuple(f"notify.{n.removeprefix('notify.')}" for n in ([notify] if isinstance(notify, str) else notify)),
        outdoor=every(CONF_OUTDOOR, lambda o: o.temperature),
        aggregate=str(options.get(CONF_OUTDOOR_AGGREGATE) or "min"),
        outdoor_noise=every(CONF_OUTDOOR_NOISE, lambda o: o.noise),
        outdoor_air=every(CONF_OUTDOOR_AIR, lambda o: o.air_quality),
        outdoor_humidity=every(CONF_OUTDOOR_HUMIDITY, lambda o: o.humidity),
        outdoors=outdoors,
        digest_window=int(options.get(CONF_DIGEST_WINDOW, DEFAULT_DIGEST_WINDOW)),
        startup_grace=int(options.get(CONF_STARTUP_GRACE, DEFAULT_STARTUP_GRACE)),
        stale_after=int(options.get(CONF_STALE_AFTER, DEFAULT_STALE_AFTER)),
        reminder=int(options.get(CONF_REMINDER, DEFAULT_REMINDER)),
        critical_reminders=_minutes_list(options.get(CONF_CRITICAL_REMINDERS, DEFAULT_CRITICAL_REMINDERS)),
        flood_count=int(options.get(CONF_FLOOD_COUNT, DEFAULT_FLOOD_COUNT)),
        flood_minutes=max(1, int(options.get(CONF_FLOOD_MINUTES, DEFAULT_FLOOD_MINUTES))),
        household_rooms=int(options.get(CONF_HOUSEHOLD_ROOMS, DEFAULT_HOUSEHOLD_ROOMS)),
        vacation=options.get(CONF_VACATION) or None,
        guests=options.get(CONF_GUESTS) or None,
        water_heater=options.get(CONF_WATER_HEATER) or None,
        guest_margin=float(options.get(CONF_GUEST_MARGIN, DEFAULT_GUEST_MARGIN)),
        briefing_time=parse_time(options.get(CONF_BRIEFING_TIME)),
        briefing_detail=str(options.get(CONF_BRIEFING_DETAIL) or DEFAULT_BRIEFING_DETAIL),
        forecast=options.get(CONF_FORECAST)
        or next((e for e in _ids(options.get(CONF_OUTDOOR)) if e.startswith("weather.")), None),
        day_cutoffs=tuple(sorted(_numbers(options.get(CONF_DAY_CUTOFFS)) or DEFAULT_DAY_CUTOFFS)),
        tariff=options.get(CONF_TARIFF) or None,
        tariff_tomorrow=options.get(CONF_TARIFF_TOMORROW) or None,
        tariff_expensive=tuple(
            slugify(v) for v in _texts(options.get(CONF_TARIFF_EXPENSIVE, DEFAULT_TARIFF_EXPENSIVE))
        ),
        tariff_reduce=float(options.get(CONF_TARIFF_REDUCE, DEFAULT_TARIFF_REDUCE)),
        tariff_cool_offset=float(options.get(CONF_TARIFF_COOL, DEFAULT_TARIFF_COOL)),
        precool_margin=float(options.get(CONF_PRECOOL_MARGIN, DEFAULT_PRECOOL_MARGIN)),
        snooze=int(options.get(CONF_SNOOZE_DURATION, DEFAULT_SNOOZE)),
        quiet_start=parse_time(options.get(CONF_QUIET_START)),
        quiet_end=parse_time(options.get(CONF_QUIET_END)),
        presence=_ids(options.get(CONF_PRESENCE)),
        season=season,
        heating_season=heating_season,
        heating_dates=(str(seasonal[CONF_HEATING_FROM]), str(seasonal[CONF_HEATING_TO])),
        clear_when_resolved=bool(options.get(CONF_CLEAR_WHEN_RESOLVED, True)),
        critical_volume=float(options.get(CONF_CRITICAL_VOLUME, DEFAULT_CRITICAL_VOLUME)),
        url=options.get(CONF_URL) or None,
        tag=str(options.get(CONF_TAG) or DEFAULT_TAG),
        control_enabled=bool(control[CONF_ENABLED]),
        control_start=parse_time(control[CONF_START]),
        control_end=parse_time(control[CONF_END]),
        manual_override=int(control[CONF_MANUAL_OVERRIDE]),
        suppress_handled=bool(control[CONF_SUPPRESS_HANDLED]),
        night_start=parse_time(control[CONF_NIGHT_START]),
        night_end=parse_time(control[CONF_NIGHT_END]),
        display_off=parse_time(control[CONF_DISPLAY_OFF]),
        display_on=parse_time(control[CONF_DISPLAY_ON]),
        rooms=rooms,
        lighting_enabled=bool(lighting[CONF_ENABLED]),
        morning_end=parse_time(lighting[CONF_MORNING_END]),
        transition=int(lighting[CONF_TRANSITION]),
        shower_rise=_float(control[CONF_SHOWER_RISE]) or None,
        shower_boost=int(control[CONF_SHOWER_BOOST]),
        confirm_tries=int(control.get(CONF_CONFIRM_TRIES) or 0),
        simulation_minutes=int(control.get(CONF_SIMULATION_MINUTES) or 0),
        central=_central(control[CONF_CENTRAL_HEATING], rooms),
    )


def _central(raw: Mapping[str, Any], rooms: tuple[Room, ...] = ()) -> CentralHeating | None:
    """The central heating switch, None without one, or when it is a device of a room already (a heater on a smart
    plug, say): one entity, one controller, the room's wins."""
    entity_id = raw.get(CONF_ENTITY_ID)
    if not entity_id:
        return None
    if room := next((r for r in rooms if entity_id in r.devices), None):
        logging.getLogger(__name__).warning(
            "Central heating %s is a device of %s already: left to the room, not driven as the central heating",
            entity_id,
            room.name,
        )
        return None
    return CentralHeating(
        entity_id=str(entity_id),
        off_delay=int(raw.get(CONF_OFF_DELAY) or 0),
        hysteresis=float(raw.get(CONF_HYSTERESIS) or 0),
    )
