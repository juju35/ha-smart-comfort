"""Device control: air conditioners, fans, air purifiers, dehumidifiers, heaters and covers of each room.

Pure Python. Each device has a target (cool/off, on/boost/off, boost/normal) derived from the room
reading, with a hysteresis band in which the previous target holds. Commands are sent only when
the target changes and the device isn't already in that state, so a user who changes a device by
hand is not fought: a manual change pauses the device for `manual_override` minutes, after which the
target is applied again.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from .config import (
    ClimateDevice,
    CoverDevice,
    DehumidifierDevice,
    Device,
    FanDevice,
    HeatingDevice,
    PurifierDevice,
    Room,
    Settings,
    in_window,
    season_of,
    slugify,
)
from .const import (
    AC_LEVEL_COMFORT,
    AC_LEVEL_ECO,
    AC_LEVEL_OFF,
    AC_MODE_BOTH,
    AC_MODE_COOL,
    AC_MODE_HEAT,
    COMMAND_RETRY,
    COMMAND_RETRY_MAX,
    CONF_FAULT_AFTER,
    CONF_HEATING,
    CONFIRM_AFTER,
    DEFAULT_CONTROL,
    DIRECTION_CLOSE,
    DIRECTION_OPEN,
    FAMILIES,
    HEAT_RATE_DEFAULT,
    HEAT_RATE_MAX,
    HEAT_RATE_MIN,
    KEEP_ON_DELAY,
    KIND_AIR_TO_DRY,
    KIND_CONDENSATION,
    KIND_HUMIDITY,
    KIND_POLLUTED,
    KIND_TOO_COLD,
    KIND_TOO_HOT,
    LOCK_STATES,
    SEASON_HEATING,
    SHOWER_WINDOW,
    WIND_HOLD,
    WINTER_AUTO,
    WINTER_ON,
)

TARGET_COOL = "cool"
TARGET_OFF = "off"
# Air conditioner turned off because an opening stays open: applies whatever its mode (heating too).
TARGET_OFF_OPEN = "off_open"
TARGET_ON = "on"
TARGET_BOOST = "boost"
TARGET_NORMAL = "normal"
# Purifier boosted while the room's air is polluted (its window boost settings).
TARGET_PURIFY = "purify"
# Quiet night variants: the device's night settings.
TARGET_COOL_NIGHT = "cool_night"
TARGET_ON_NIGHT = "on_night"
TARGET_NIGHT = "night"
# Fan boosted after a shower (its shower speed or preset); dehumidifiers drying (night: their night mode, or off).
TARGET_SHOWER = "shower"
TARGET_DRY = "dry"
TARGET_DRY_NIGHT = "dry_night"
TARGET_OFF_NIGHT = "off_night"
COOLING = frozenset({TARGET_COOL, TARGET_COOL_NIGHT})
BLOWING = frozenset({TARGET_ON, TARGET_ON_NIGHT, TARGET_BOOST})
BOOSTING = frozenset({TARGET_BOOST, TARGET_PURIFY})
DRYING = frozenset({TARGET_DRY, TARGET_DRY_NIGHT, TARGET_SHOWER})
# Off for a rest after running max_runtime minutes in a row (device safety).
TARGET_REST = "rest"
# Targets of a device running on Smart Comfort's command, for its longest run in a row.
RUNNING = COOLING | BLOWING | DRYING | {TARGET_SHOWER}
# Covers: closed (deployed) for solar protection, partly with an opening open behind, back to their position before,
# retracted for the wind (an awning).
TARGET_SHADE = "shade"
TARGET_SHADE_OPEN = "shade_open"
TARGET_RESTORE = "restore"
TARGET_WIND = "wind"
SHADING = frozenset({TARGET_SHADE, TARGET_SHADE_OPEN})
# Lowered for the glare of a low sun (put back afterwards, as the solar protection); opened for the winter sun, closed
# for the night or the hard cold (left so once the winter is over); held for a weather warning.
TARGET_GLARE = "glare"
TARGET_WINTER_OPEN = "winter_open"
TARGET_WINTER_CLOSE = "winter_close"
TARGET_LOCK = "lock"
# Closed from sunset to the morning (close_at_night), then opened.
TARGET_NIGHT_CLOSE = "night_close"
TARGET_NIGHT_OPEN = "night_open"
# What opens a shutter again: not sent to one that may only be closed.
REOPENING = frozenset({TARGET_RESTORE, TARGET_WINTER_OPEN, TARGET_NIGHT_OPEN})
RESTORED = SHADING | {TARGET_GLARE}
# The sun's mean course (degrees of azimuth an hour), for the preventive closing before it reaches a facade.
SUN_DEGREES_PER_HOUR = 15.0
# What a climate entity does while it really heats: heating, or preheating (thermostats that anticipate).
HEATING_ACTIONS = frozenset({"heating", "preheating"})
# The central heating switch: on while a heater heats, off once none has for its off_delay.
TARGET_CENTRAL_ON = "central_on"
TARGET_CENTRAL_OFF = "central_off"
# Sun elevation (degrees) under min_elevation, and illuminance ratio of min_illuminance, at which a cover shading
# reopens: not to toggle around the thresholds.
ELEVATION_HYSTERESIS = 2.0
ILLUMINANCE_RATIO = 0.5
# A cover reports a position this close to the one sent: it is there.
POSITION_TOLERANCE = 3
PRESENT_STATES = frozenset({"on", "home", "true", "detected", "occupied"})
# Mark of a cover's position before the protection whose restore is still to be done (its command failed or not sent).
RESTORE_PENDING = "restore_pending"
# Heaters: "heat:<mode>:<setpoint>", or "heat:off". Modes: comfort, eco, away, frost, and frost_open (an opening open).
HEAT_PREFIX = "heat:"
HEAT_OFF = "heat:off"
# A heater on a smart plug at its mode's setpoint: "heat:<mode>:<setpoint>:idle", its switch off until the room cools
# below the setpoint minus its hysteresis.
HEAT_IDLE = ":idle"
MODE_COMFORT = "comfort"
MODE_ECO = "eco"
MODE_AWAY = "away"
MODE_FROST = "frost"
MODE_FROST_OPEN = "frost_open"
# A setpoint read back this close to the one sent is the same (a °F system rounds to whole degrees: 0.28 °C apart).
SETPOINT_TOLERANCE = 0.3
# How far below max_outdoor it must get outdoors for the heating to resume.
SEASON_HYSTERESIS = 1.0
# The room counts as warm this close to its setpoint (the warm-up rate is measured below it).
WARM_MARGIN = 0.3
# A fault is looked for only while the room is at least this far below its setpoint: a thermostat regulating around
# it (half a degree under, for hours) is no fault.
FAULT_GAP = 1.0
# Minutes over which a warm-up rate is measured; weight of a new measure in the learnt rate.
RATE_SPAN = 20
RATE_WEIGHT = 0.3
# Holds set by an action: Smart Comfort leaves the device alone (pause), or keeps it on (boost), until a time.
HOLD_PAUSE = "pause"
HOLD_BOOST = "boost"


def heat_target(mode: str, setpoint: float | None = None, idle: bool = False) -> str:
    if setpoint is None:
        return HEAT_OFF
    return f"{HEAT_PREFIX}{mode}:{setpoint:g}{HEAT_IDLE if idle else ''}"


def heat_mode(target: str | None) -> tuple[str | None, float | None]:
    """(mode, setpoint) of a heater target, (None, None) for another one; ("off", None) when off."""
    if not target or not target.startswith(HEAT_PREFIX):
        return None, None
    if target == HEAT_OFF:
        return "off", None
    _prefix, mode, value = target.removesuffix(HEAT_IDLE).split(":", 2)
    try:
        return mode, float(value)
    except ValueError:
        return mode, None


def heating(target: str | None) -> bool:
    """A heater target that heats (any mode but off and the frost protection of an open window)."""
    mode, _setpoint = heat_mode(target)
    return mode is not None and mode not in ("off", MODE_FROST_OPEN)


# An air conditioner on a program (#190) cooling at another setpoint than its own, or at eco:
# "cool:<level>[_night]:<setpoint>" (plain comfort at its setpoint stays "cool" / "cool_night"); heating (a reversible
# one): the heaters' "heat:<level>:<setpoint>".
COOL_PREFIX = "cool:"
# A reversible air conditioner in a room with heaters only heats as a backup: from this far below its setpoint, until
# it reaches it.
AC_BACKUP_MARGIN = 1.0
# The anticipation of an air conditioner heating for the next slot of its schedule: at most this long ahead (min).
AC_PREHEAT_MAX = 120


def cooling(target: str | None) -> bool:
    """An air conditioner target that cools: cool, cool_night, or a program's cool:<level>:<setpoint>."""
    return target in COOLING or str(target or "").startswith(COOL_PREFIX)


# The room's openings for a heating device: unknown or just opened (wait for off_on_open), or open that long.
WINDOW_WAIT = "wait"
WINDOW_OPEN = "open"


def _window(ctx: RoomContext, now: datetime, off_on_open: int) -> str | None:
    """WINDOW_WAIT while the openings are unknown or one was opened less than off_on_open minutes ago, WINDOW_OPEN
    once it stays open that long, None when they're closed."""
    if ctx.has_openings and ctx.any_open is None:
        return WINDOW_WAIT
    if not ctx.any_open:
        return None
    open_for = now - ctx.open_since if ctx.open_since else None
    return WINDOW_OPEN if open_for is not None and open_for >= timedelta(minutes=off_on_open) else WINDOW_WAIT


def _running(target: str | None) -> bool:
    """A target that keeps a device running (its longest run counts): cooling, blowing, drying."""
    return target in RUNNING or cooling(target)


def cool_target(level: str, setpoint: float, night: bool, own: float) -> str:
    """The cooling target of an air conditioner: plain cool / cool_night at comfort and its own setpoint."""
    if level == AC_LEVEL_COMFORT and setpoint == own:
        return TARGET_COOL_NIGHT if night else TARGET_COOL
    return f"{COOL_PREFIX}{level}{'_night' if night else ''}:{setpoint:g}"


def target_setpoint(target: str | None) -> float | None:
    """The setpoint a cooling or heating target carries (None: the device's own, or none)."""
    parts = str(target or "").removesuffix(HEAT_IDLE).split(":")
    if len(parts) != 3 or parts[0] not in ("cool", "heat"):
        return None
    try:
        return float(parts[2])
    except ValueError:
        return None


def switched_on(target: str | None) -> bool:
    """A heater on a smart plug whose target turns its switch on: a mode with a setpoint, not idle at it."""
    mode, setpoint = heat_mode(target)
    return mode not in (None, "off") and setpoint is not None and not str(target).endswith(HEAT_IDLE)


def heat_mode_of(state: DeviceState) -> str:
    """The hvac mode that turns a heater on: heat, else auto (valves, thermostats on their own schedule), else the
    first one that isn't off; heat when the device doesn't tell."""
    modes = [m for m in state.hvac_modes if m != "off"]
    if not modes or "heat" in modes:
        return "heat"
    return "auto" if "auto" in modes else modes[0]


def tempo_colour(state: str | None) -> str | None:
    """EDF Tempo colour of a sensor's state: blue, white or red (several spellings, 1-3), None when unknown."""
    if not state:
        return None
    slug = slugify(state)
    for colour, words in (
        ("red", ("rouge", "red", "3")),
        ("white", ("blanc", "white", "2")),
        ("blue", ("bleu", "blue", "1")),
    ):
        if any(slug == w or w in slug.split("_") for w in words):
            return colour
    return None


OFFPEAK_STATES = frozenset({"on", "true", "hc", "heures_creuses", "off_peak", "offpeak", "creuse", "creuses"})


@dataclass(frozen=True)
class Warming:
    """The room's heating: `active` while a heater heats (Smart Comfort's heating target, or hvac_action heating),
    `setpoint` the highest setpoint of its heaters in heat mode (None: none). No cooling device runs against it."""

    active: bool = False
    setpoint: float | None = None

    def against(self, off_below: float | None) -> bool:
        """Cooling would fight the heating: a heater heats, or one aims at least at the device's off threshold (a
        thermostat idle between two heating cycles). A heater kept in heat mode at a low setpoint (summer) doesn't."""
        return self.active or (self.setpoint is not None and off_below is not None and self.setpoint >= off_below)


NO_WARMING = Warming()


@dataclass
class DeviceState:
    """State of a device entity, None fields when unknown."""

    available: bool = True
    on: bool | None = None
    hvac_mode: str | None = None
    preset: str | None = None
    percentage: int | None = None
    option: str | None = None  # Current option of the purifier's mode select.
    fan_mode: str | None = None  # Air conditioner.
    off_since: datetime | None = None
    mode: str | None = None  # Dehumidifier mode.
    target_humidity: float | None = None  # Dehumidifier target.
    setpoint: float | None = None  # Heater setpoint (temperature attribute).
    hvac_modes: tuple[str, ...] = ()  # Modes a climate entity offers.
    hvac_action: str | None = None  # What a climate entity does now (heating, idle…), when it reports it.
    # Cover: its position (%, 0 closed), state (open, closed, opening, closing), class and whether it takes a position.
    position: int | None = None
    cover_state: str | None = None
    device_class: str | None = None
    supports_position: bool = True

    @property
    def awning(self) -> bool:
        return self.device_class == "awning"


# How far below min_outdoor it must get outdoors for Smart Comfort's cooling to stop.
OUTDOOR_HYSTERESIS = 1.0


@dataclass
class RoomContext:
    temperature: float | None
    any_open: bool | None
    # Since when every opening is closed / at least one is open (None when unknown or not the case).
    closed_since: datetime | None
    open_since: datetime | None
    has_openings: bool
    # The room's polluted air alert is on: its purifiers are boosted.
    polluted: bool = False
    # Outdoor temperature (None when unknown).
    outdoor: float | None = None
    # Room humidity (%), and a condensation risk under way: the dehumidifiers dry.
    humidity: float | None = None
    damp: bool = False
    # Since when airing would dry the room (air_to_dry): dehumidifiers that prefer airing wait for it a while.
    airing_since: datetime | None = None
    # Tank sensors that are on (full).
    full_tanks: frozenset[str] = frozenset()
    # Nobody home (the presence option), or none of the room's own persons; a stove of the home heating.
    away: bool = False
    # Since when nobody has been home, for the heaters that wait (away_after); None: a mode chosen, away at once.
    away_since: datetime | None = None
    stove_heating: bool = False
    # States of the heaters' schedules, Tempo and off-peak entities; when each schedule turns on next.
    states: Mapping[str, str | None] = field(default_factory=dict)
    next_on: Mapping[str, datetime] = field(default_factory=dict)
    # The room's air conditioner is cooling (by Smart Comfort): its heaters stay off; its heaters heat: no cooling.
    cooling: bool = False
    heating: bool = False
    # Local date and time (off-peak hours).
    local: datetime | None = None
    # Sun position (sun.sun), openings open now, states of the covers' entities (illuminance, wind, presence).
    sun_elevation: float | None = None
    sun_azimuth: float | None = None
    open_entities: frozenset[str] = frozenset()
    values: Mapping[str, str | None] = field(default_factory=dict)
    # When the room's covers closed (or will close) for the sun: its air conditioner and fans wait for them a while.
    covers_shading_at: datetime | None = None
    # Added to the air conditioners' cooling threshold (expensive hours: later; pre-cooling on a hot day: sooner) and
    # to the heaters' comfort and eco setpoints (expensive hours: lower).
    cool_offset: float = 0.0
    heat_offset: float = 0.0
    # Winter for the covers in auto (the heating season, or a cold day), and a hot day forecast (preventive closing).
    winter: bool = False
    hot_day: bool = False
    # Today's forecast high (None when unknown).
    forecast_high: float | None = None
    # The additional data of the air conditioners' schedule slots now on (temperature, mode), by schedule; the season of
    # the calendar (heating_from to heating_to), for an air conditioner in both.
    slots: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    heating_season: bool = False
    # A device serving several rooms: the coldest of their temperatures (it heats for that one).
    coldest: float | None = None


@dataclass
class Command:
    """One action call: domain.service with data, on entity_id."""

    entity_id: str
    domain: str
    service: str
    data: dict[str, Any] = field(default_factory=dict)
    target: str | None = None
    # Controlled device the command is for (entity_id is the mode select for a purifier's option).
    device: str | None = None
    # State before the boost that this command restores: kept for a retry when the command fails.
    restores: dict[str, Any] | None = None
    # Why, for the activity log (not sent): the outdoor temperature a cover closed at.
    info: dict[str, Any] | None = None


def _calm() -> RoomContext:
    """A room with nothing to do about: what the rest state and the boost of a device are judged from."""
    return RoomContext(temperature=None, any_open=False, closed_since=None, open_since=None, has_openings=False)


def _fan_commands(entity_id: str, percentage: int | None, preset: str | None) -> list[Command]:
    cmds = [Command(entity_id, "fan", "turn_on")]
    if preset:
        cmds.append(Command(entity_id, "fan", "set_preset_mode", {"preset_mode": preset}))
    if percentage is not None:
        cmds.append(Command(entity_id, "fan", "set_percentage", {"percentage": percentage}))
    return cmds


def neediest(ctx: RoomContext, others: Iterable[RoomContext]) -> RoomContext:
    """A device serving several rooms is driven by the one that needs it most: the warmest temperature, the highest
    humidity, polluted or damp air in any of them; away only when all of them are. The openings, the heating and the
    rest stay those of its own room."""
    every = [ctx, *others]
    temperatures = [c.temperature for c in every if c.temperature is not None]
    humidities = [c.humidity for c in every if c.humidity is not None]
    return replace(
        ctx,
        temperature=max(temperatures, default=None),
        coldest=min(temperatures, default=None),
        humidity=max(humidities, default=None),
        polluted=any(c.polluted for c in every),
        damp=any(c.damp for c in every),
        away=all(c.away for c in every),
    )


def _number(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _cover_commands(
    entity_id: str, position: int, state: DeviceState, restores: dict[str, Any] | None = None
) -> list[Command]:
    """To a position: set it when the cover takes one, else open (from 50 %) or close it."""
    if state.supports_position:
        cmd = Command(entity_id, "cover", "set_cover_position", {"position": position})
    else:
        cmd = Command(entity_id, "cover", "open_cover" if position >= 50 else "close_cover")
    cmd.restores = restores
    return [cmd]


def _no_higher(position: int, saved: Mapping[str, Any], awning: bool) -> int:
    """The protection never opens a cover more than it was before it (an awning: never retracts it): a shutter closed by
    hand stays closed, one that takes no position is not opened for a window open behind it."""
    before = saved.get("position")
    if not isinstance(before, (int, float)):
        if saved.get("state") != "closed":
            return position
        before = 0
    return max(position, int(before)) if awning else min(position, int(before))


def _shading_now(state: DeviceState, awning: bool) -> bool:
    """The cover is down (an awning out), at least partly: it keeps the sun out."""
    if state.cover_state in ("opening", "closing"):
        return True
    if state.position is not None:
        return state.position > 0 if awning else state.position < 100
    return state.cover_state == ("open" if awning else "closed")


def _cover_at(position: int, state: DeviceState) -> bool:
    """The cover is at that position (its state when it reports none, or doesn't take one)."""
    if state.cover_state in ("opening", "closing"):
        return False
    if state.supports_position and state.position is not None:
        return abs(state.position - position) <= POSITION_TOLERANCE
    return (state.cover_state == "closed") == (position < 50)


class Controller:
    """Targets and manual overrides of every controlled device."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.targets: dict[str, str] = {}
        self.overrides: dict[str, datetime] = {}
        self.keep_on_sent: dict[str, datetime] = {}
        # State of a purifier before its window boost, restored when the boost ends.
        self.before_boost: dict[str, dict[str, Any]] = {}
        # Failed commands: (target, not retried before) and number of failures in a row, by device.
        self.retry: dict[str, tuple[str, datetime]] = {}
        self.failures: dict[str, int] = {}
        # Local date and time of the last check of the reset times.
        self.last_local: datetime | None = None
        # Humidity samples of each room (shower detection) and the end of its shower boost.
        self.humidity_log: dict[str, deque[tuple[datetime, float]]] = {}
        self.shower_until: dict[str, datetime] = {}
        # Learnt warm-up rate of each room (°C/h); its measure under way; since when it heats without warming.
        self.heat_rates: dict[str, float] = {}
        self.rate_mark: dict[str, tuple[datetime, float]] = {}
        # The cooling rate (°C per hour) learnt while an air conditioner cools, as the heating's.
        self.cool_rates: dict[str, float] = {}
        self.cool_mark: dict[str, tuple[datetime, float]] = {}
        self.heat_start: dict[str, tuple[datetime, float]] = {}
        # Rooms whose heating doesn't warm them: {room id: setpoint}.
        self.faults: dict[str, float] = {}
        # Covers: (shade wanted or not, since when), the end of an awning's wind retraction.
        self.cover_want: dict[str, tuple[bool, datetime]] = {}
        # Whether each air conditioner has the solar surplus it asks for, and since when.
        self.surplus_mark: dict[str, tuple[bool, datetime]] = {}
        self.wind_until: dict[str, datetime] = {}
        # Heat demand: the rooms whose heaters heat (by the hysteresis of those without hvac_action), and since when
        # none does (the central heating switch goes off after its off_delay).
        self.demanding: set[str] = set()
        self.no_demand_since: datetime | None = None
        # Paused or boosted by an action: (until, HOLD_PAUSE or HOLD_BOOST, the boost's target), kept across restarts.
        self.holds: dict[str, tuple[datetime, str, str | None]] = {}
        # Boosts just over, with their target: back to what the room needs, or to rest when it needs nothing.
        self.ending: dict[str, str] = {}
        # Device safety: since when each device runs on Smart Comfort's command, until when it rests after its
        # max_runtime; commands sent and not shown by the device yet (when, times sent again since), and the devices
        # that never showed one after confirm_tries tries.
        self.on_since: dict[str, datetime] = {}
        self.resting: dict[str, datetime] = {}
        # Since when each air conditioner's presence sensor sees nobody (its program's vacant_after).
        self.vacant_since: dict[str, datetime] = {}
        self.pending: dict[str, tuple[datetime, int]] = {}
        self.unresponsive: set[str] = set()
        self._index: dict[str, Device] = {d.entity_id: d for r in settings.rooms for d in r.controlled()}

    def update_settings(self, settings: Settings) -> None:
        self.settings = settings
        devices = {d for r in settings.rooms for d in r.devices}
        if settings.central is not None:
            devices.add(settings.central.entity_id)
        self.demanding &= {r.id for r in settings.rooms}
        self.targets = {k: v for k, v in self.targets.items() if k in devices}
        self.overrides = {k: v for k, v in self.overrides.items() if k in devices}
        self.keep_on_sent = {k: v for k, v in self.keep_on_sent.items() if k in devices}
        self.before_boost = {k: v for k, v in self.before_boost.items() if k in devices}
        self.retry = {k: v for k, v in self.retry.items() if k in devices}
        self.failures = {k: v for k, v in self.failures.items() if k in devices}
        self.cover_want = {k: v for k, v in self.cover_want.items() if k in devices}
        self.wind_until = {k: v for k, v in self.wind_until.items() if k in devices}
        self.holds = {k: v for k, v in self.holds.items() if k in devices}
        self.ending = {k: v for k, v in self.ending.items() if k in devices}
        self.on_since = {k: v for k, v in self.on_since.items() if k in devices}
        self.resting = {k: v for k, v in self.resting.items() if k in devices}
        self.pending = {k: v for k, v in self.pending.items() if k in devices}
        self.unresponsive &= devices
        self._index = {d.entity_id: d for r in settings.rooms for d in r.controlled()}
        rooms = {r.id for r in settings.rooms}
        for per_room in (
            self.humidity_log,
            self.shower_until,
            self.heat_rates,
            self.rate_mark,
            self.cool_rates,
            self.cool_mark,
            self.heat_start,
            self.faults,
        ):
            for key in [k for k in per_room if k not in rooms]:
                del per_room[key]

    def as_dict(self) -> dict[str, Any]:
        return {
            "targets": self.targets,
            "overrides": {k: v.isoformat() for k, v in self.overrides.items()},
            "before_boost": self.before_boost,
            "heat_rates": self.heat_rates,
            "cool_rates": self.cool_rates,
            "holds": {k: [until.isoformat(), kind, target] for k, (until, kind, target) in self.holds.items()},
            "on_since": {k: v.isoformat() for k, v in self.on_since.items()},
            "resting": {k: v.isoformat() for k, v in self.resting.items()},
        }

    def restore(self, data: dict[str, Any]) -> None:
        self.targets = {str(k): str(v) for k, v in (data.get("targets") or {}).items()}
        for k, v in (data.get("overrides") or {}).items():
            try:
                self.overrides[str(k)] = datetime.fromisoformat(v)
            except (TypeError, ValueError):
                continue
        saved = data.get("before_boost") or {}
        self.before_boost = {str(k): dict(v) for k, v in saved.items() if isinstance(v, dict)}
        for k, v in (data.get("holds") or {}).items():
            try:
                until, kind, target = v
                self.holds[str(k)] = (datetime.fromisoformat(until), str(kind), None if target is None else str(target))
            except (TypeError, ValueError):
                continue
        for key, times in (("on_since", self.on_since), ("resting", self.resting)):
            for k, v in (data.get(key) or {}).items():
                try:
                    times[str(k)] = datetime.fromisoformat(v)
                except (TypeError, ValueError):
                    continue
        for key, rates in (("heat_rates", self.heat_rates), ("cool_rates", self.cool_rates)):
            for k, v in (data.get(key) or {}).items():
                if isinstance(v, (int, float)):
                    rates[str(k)] = min(HEAT_RATE_MAX, max(HEAT_RATE_MIN, float(v)))
        self.update_settings(self.settings)

    def _dropped(self, cmd: Command) -> str | None:
        """The device of a command that failed or was not sent (None for keep_on and untargeted ones): no longer
        waiting for it to show the command."""
        if cmd.target == "keep_on" or cmd.target is None:
            return None
        device = cmd.device or cmd.entity_id
        self.pending.pop(device, None)
        return device

    def command_failed(self, cmd: Command, now: datetime) -> None:
        """A command could not be sent: forget the target so that it is tried again, after a delay.

        The delay doubles at each failure in a row, so that a lasting error (unsupported preset…) is
        not sent and logged again at every evaluation.
        """
        if (device := self._dropped(cmd)) is None:
            return
        if self.targets.get(device) == cmd.target:
            # First failed command of the device in this evaluation (it may have sent several).
            self.targets.pop(device, None)
            failures = self.failures[device] = self.failures.get(device, 0) + 1
            delay = min(COMMAND_RETRY * 2 ** (failures - 1), COMMAND_RETRY_MAX)
            self.retry[device] = (cmd.target, now + timedelta(minutes=delay))
        if cmd.restores is not None:
            self.before_boost.setdefault(device, cmd.restores)

    def command_skipped(self, cmd: Command) -> None:
        """A command not sent (device unavailable or paused): the target is forgotten, applied again later.

        No retry delay: once the device is back, the next evaluation sends it.
        """
        if (device := self._dropped(cmd)) is None:
            return
        if self.targets.get(device) == cmd.target:
            self.targets.pop(device, None)
        if cmd.restores is not None:
            self.before_boost.setdefault(device, cmd.restores)

    def command_succeeded(self, device: str) -> None:
        """Every command of the device was sent: failures in a row start over."""
        self.failures.pop(device, None)
        self.retry.pop(device, None)

    def reset_due(self, local: datetime, families: Mapping[str, bool] | None = None) -> list[str]:
        """Devices whose reset time has come since the last check: pause and target forgotten.

        The target is then applied again at once (the purifier back to its closed preset or mode…), even
        after a change by hand. `local`: the local date and time. The device families left alone
        (`families`) are skipped: nothing would be applied to them.
        """
        last, self.last_local = self.last_local, local
        if last is None or local <= last:
            return []
        reset = []
        for room in self.settings.rooms:
            for device in room.controlled(families):
                if device.reset_at is None:
                    continue
                at = local.replace(
                    hour=device.reset_at.hour,
                    minute=device.reset_at.minute,
                    second=device.reset_at.second,
                    microsecond=0,
                )
                if at > local:
                    at -= timedelta(days=1)
                if last < at <= local:
                    self.overrides.pop(device.entity_id, None)
                    self.targets.pop(device.entity_id, None)
                    self.retry.pop(device.entity_id, None)
                    reset.append(device.entity_id)
        return reset

    def rest(self, now: datetime, room: Room, family: str, states: dict[str, DeviceState]) -> list[Command]:
        """A family about to be left alone: its devices driven by Smart Comfort back to their rest state.

        The air conditioner cooling turned off, the fan on or boosted turned off (its off_preset first), the
        purifier boosted, purifying or quiet back to normal (closed preset or mode, or its state before) — what
        the end of the alert would do. Only the devices with a target of Smart Comfort's other than rest; those
        changed by hand (paused) and those already at rest are left as they are.
        """
        cmds: list[Command] = []
        on = dict.fromkeys(FAMILIES, False) | {family: True}
        for dev in room.controlled(on):
            current = self.targets.get(dev.entity_id)
            retry = self.retry.get(dev.entity_id)
            driven = current or (retry[0] if retry else None)
            # Left alone from now on: a pause or a boost of an action is over too.
            self.holds.pop(dev.entity_id, None)
            self.ending.pop(dev.entity_id, None)
            if (decision := self._rest_decision(now, dev, states, driven)) is not None:
                cmds += self._device(now, dev.entity_id, states, decision)
        return cmds

    def _rest_decision(self, now: datetime, dev: Device, states: dict[str, DeviceState], driven: str | None) -> Any:
        """The rest state of a device Smart Comfort drove to `driven` (None: none to go back to, see `rest`)."""
        calm = _calm()
        if isinstance(dev, CoverDevice):
            # Closed for the sun: back to its position before. Retracted for the wind: left so.
            if driven not in RESTORED or (state := states.get(dev.entity_id)) is None or self._close_only(dev, state):
                return None
            return self._cover_restore(dev, state)
        if isinstance(dev, DehumidifierDevice):
            return self._dehumidifier_decision(dev, TARGET_OFF) if driven in DRYING else None
        if isinstance(dev, HeatingDevice):
            # Back to comfort, its plain setpoint: never left at eco, frost or off by a family turned off.
            mode, setpoint = heat_mode(driven)
            if dev.switch:
                # A plain heater on a smart plug has no thermostat: never left on with nobody to turn it off.
                return self._heater_decision(dev, "off", None) if switched_on(driven) else None
            if mode in (None, "off") or (mode == MODE_COMFORT and setpoint == dev.comfort):
                return None  # Off (warm outdoors, the AC cooling) stays off: never turned on by a family turned off.
            return self._heater_decision(dev, MODE_COMFORT, dev.comfort)
        if isinstance(dev, ClimateDevice):
            if not (cooling(driven) or heating(driven)):
                return None
            # Cooling or heating on Smart Comfort's command: turned off.
            return self._climate_off(dev, heating(driven))
        if isinstance(dev, FanDevice):
            if driven not in (TARGET_ON, TARGET_ON_NIGHT, TARGET_BOOST, TARGET_SHOWER):
                return None
            # Off: below off_below with a temperature control, else as the end of its boost (on only
            # with a temperature control, so a fan without one was boosted, read so by _fan).
            temperature = dev.off_below if dev.on_above is not None and dev.off_below is not None else None
            # Read as driven by Smart Comfort (a boost over has no target left): turned off, not left as it is.
            self.targets.setdefault(dev.entity_id, driven)
            return self._fan(dev, replace(calm, temperature=temperature), False)
        if driven is None or driven == TARGET_NORMAL:
            return None
        return self._purifier(dev, calm, False)

    # Pause and boost (actions).

    def device(self, entity_id: str) -> Device | None:
        """The controlled device of that entity, in any room."""
        for room in self.settings.rooms:
            for dev in room.controlled():
                if dev.entity_id == entity_id:
                    return dev
        return None

    def pause(self, now: datetime, entity_ids: Iterable[str], minutes: int) -> None:
        """Leave the devices alone for a while, whatever the rooms need; then their targets are applied again."""
        until = now + timedelta(minutes=minutes)
        for entity_id in entity_ids:
            self.ending.pop(entity_id, None)
            # Its target kept: a device still cooling or heating on Smart Comfort's command still handles its alert (no
            # notification for a pause); dropped at the end of the pause, so what the room needs is applied again.
            self.holds[entity_id] = (until, HOLD_PAUSE, None)

    def boost(self, now: datetime, dev: Device, states: dict[str, DeviceState], minutes: int) -> list[Command]:
        """Turn the device on at full effect for a while (an air conditioner cooling, or heating by its mode and
        season, a fan or a purifier at its
        window boost, a dehumidifier drying, a heater at comfort); then back to what the room needs. No boost for a
        cover, nor for a device unavailable."""
        decision = self._boost_decision(now, dev)
        state = states.get(dev.entity_id)
        if decision is None or state is None or not state.available:
            return []
        self.holds.pop(dev.entity_id, None)
        self.ending.pop(dev.entity_id, None)
        self.overrides.pop(dev.entity_id, None)  # The action wins over a change by hand.
        self.resting.pop(dev.entity_id, None)  # And over a rest after the longest run.
        self.on_since.pop(dev.entity_id, None)
        self.retry.pop(dev.entity_id, None)
        self.targets.pop(dev.entity_id, None)
        cmds = self._device(now, dev.entity_id, states, decision)
        self.holds[dev.entity_id] = (now + timedelta(minutes=minutes), HOLD_BOOST, decision[0])
        return cmds

    def _boost_decision(self, now: datetime, dev: Device) -> Any:
        calm = _calm()
        if isinstance(dev, ClimateDevice):
            # One that both cools and heats: heating in the heating season, as its program would.
            season = season_of(dt_util.as_local(now).date(), *self.settings.heating_dates) == SEASON_HEATING
            warm = max(dev.cool_above, dev.off_below + 0.1)
            # Asked for: whatever the solar surplus and the forecast.
            dev = replace(dev, surplus=None, min_forecast=None)
            return self._climate(dev, replace(calm, temperature=warm, heating_season=season), now)
        if isinstance(dev, FanDevice):

            def fan_commands(_state: DeviceState) -> list[Command]:
                return _fan_commands(dev.entity_id, *wanted)

            wanted = (
                dev.open_percentage if dev.open_percentage is not None else dev.percentage,
                dev.open_preset or dev.preset,
            )
            return (
                TARGET_BOOST,
                fan_commands,
                lambda state: (
                    bool(state.on)
                    and (wanted[0] is None or state.percentage == wanted[0])
                    and (not wanted[1] or state.preset == wanted[1])
                ),
            )
        if isinstance(dev, PurifierDevice):
            return self._purifier(dev, replace(calm, any_open=True, has_openings=True), True)
        if isinstance(dev, DehumidifierDevice):
            return self._dehumidifier_decision(dev, TARGET_DRY)
        if isinstance(dev, HeatingDevice):
            return self._heater_decision(dev, MODE_COMFORT, dev.comfort)
        return None

    def resume(self, entity_ids: Iterable[str]) -> None:
        """End the pauses and boosts of the devices now: what the rooms need is applied again."""
        for entity_id in entity_ids:
            if (hold := self.holds.pop(entity_id, None)) is None:
                continue
            self.targets.pop(entity_id, None)
            if hold[1] == HOLD_BOOST and hold[2] is not None:
                self.ending[entity_id] = hold[2]

    def expire_holds(self, now: datetime) -> list[str]:
        """The pauses and boosts over: their devices back to what the rooms need. Returns their entity ids."""
        over = [entity_id for entity_id, (until, _kind, _target) in self.holds.items() if until <= now]
        self.resume(over)
        return over

    def finish_boosts(self, now: datetime, room: Room, states: dict[str, DeviceState]) -> list[Command]:
        """The boosts of the room over while the control is off: their devices back to rest, not left on."""
        cmds: list[Command] = []
        for dev in room.controlled():
            if (boosted := self.ending.pop(dev.entity_id, None)) is None:
                continue
            if (decision := self._rest_decision(now, dev, states, boosted)) is not None:
                cmds += self._device(now, dev.entity_id, states, decision)
        return cmds

    def held(self, entity_id: str, now: datetime) -> bool:
        """Paused or boosted by an action until later."""
        hold = self.holds.get(entity_id)
        return hold is not None and hold[0] > now

    def forget(self, entity_ids: Iterable[str]) -> None:
        """Devices left alone from now on: their targets are dropped, applied again from scratch once controlled."""
        for entity_id in entity_ids:
            self.targets.pop(entity_id, None)
            self.retry.pop(entity_id, None)
            self.pending.pop(entity_id, None)

    def manual_change(self, entity_id: str, now: datetime) -> None:
        """A device was changed by someone else than Smart Comfort: a command not shown yet is not sent again."""
        self.pending.pop(entity_id, None)
        if (self.before_boost.get(entity_id) or {}).get(RESTORE_PENDING):
            del self.before_boost[entity_id]  # A cover set by hand instead: no restore of its position before.
        if self.settings.manual_override > 0:
            self.overrides[entity_id] = now + timedelta(minutes=self.settings.manual_override)

    def overridden(self, entity_id: str, now: datetime) -> bool:
        until = self.overrides.get(entity_id)
        if until is None:
            return False
        if until > now:
            return True
        # Override over: forget the target so that it is applied again.
        del self.overrides[entity_id]
        self.targets.pop(entity_id, None)
        return False

    def handled(self, room: Room, states: dict[str, DeviceState], temperature: float | None = None) -> bool:
        """An air conditioner cools, a fan blows or a cover is closed for the sun in the room, on Smart Comfort's
        command. The covers alone only up to the too hot threshold plus its escalation step (1 °C at least): a room that
        keeps warming behind its closed covers is notified."""
        too_hot = room.alerts.get(KIND_TOO_HOT)
        covers_enough = (
            temperature is None
            or too_hot is None
            or too_hot.threshold is None
            or temperature < too_hot.threshold + max(too_hot.escalation, 1.0)
        )
        for entity_id in room.devices:
            target, state = self.targets.get(entity_id), states.get(entity_id)
            if state is None or not state.available:
                continue
            if cooling(target) and state.hvac_mode == "cool":
                return True
            if target in BLOWING and state.on and any(f.entity_id == entity_id for f in room.fans):
                return True
            if covers_enough and target in SHADING and _shading_now(state, state.awning):
                return True  # Closed for the sun: the room is kept from warming.
        return False

    def handled_keys(self, room: Room, states: dict[str, DeviceState]) -> set[str]:
        """Problems of the room a device of its works on, on Smart Comfort's command: "room|kind" keys.

        Damp (high humidity, condensation risk): a dehumidifier drying. Too cold: a heater heating.
        """
        keys: set[str] = set()
        for dev in room.dehumidifiers:
            state = states.get(dev.entity_id)
            if state is not None and state.available and state.on and self.targets.get(dev.entity_id) in DRYING:
                keys |= {f"{room.id}|{kind}" for kind in (KIND_HUMIDITY, KIND_CONDENSATION, KIND_AIR_TO_DRY)}
        for dev in room.heating:
            state = states.get(dev.entity_id)
            if (
                state is not None
                and state.available
                and state.hvac_mode not in (None, "off")
                and state.hvac_action != "idle"  # A plug on whose heater draws no power doesn't heat.
                and heating(self.targets.get(dev.entity_id))
            ):
                keys.add(f"{room.id}|{KIND_TOO_COLD}")
        for dev in room.climate:
            state = states.get(dev.entity_id)
            if (
                heating(self.targets.get(dev.entity_id))
                and state is not None
                and state.available
                and state.hvac_mode == "heat"
            ):
                keys.add(f"{room.id}|{KIND_TOO_COLD}")  # A reversible air conditioner heating it.
        return keys

    def served(self, room: Room, states: dict[str, DeviceState]) -> set[str]:
        """What the room's devices serving other rooms work on there, on Smart Comfort's command: the ids of the rooms
        they cool or blow air into (too hot), "room|kind" keys of those they purify (polluted air) or dry (damp)."""
        out: set[str] = set()
        for dev in room.controlled():
            serves = getattr(dev, "serves", ())
            state = states.get(dev.entity_id)
            if not serves or state is None or not state.available:
                continue
            target = self.targets.get(dev.entity_id)
            if (isinstance(dev, ClimateDevice) and cooling(target) and state.hvac_mode == "cool") or (
                isinstance(dev, FanDevice) and target in BLOWING and state.on
            ):
                out |= set(serves)
            elif isinstance(dev, PurifierDevice) and target in BOOSTING and state.on:
                out |= {f"{r}|{KIND_POLLUTED}" for r in serves}
            elif isinstance(dev, DehumidifierDevice) and target in DRYING and state.on:
                out |= {f"{r}|{kind}" for r in serves for kind in (KIND_HUMIDITY, KIND_CONDENSATION, KIND_AIR_TO_DRY)}
        return out

    def heater_setpoints(self, room: Room, states: dict[str, DeviceState]) -> list[float]:
        """Setpoints of the heaters of the room heating on Smart Comfort's command: the one each device reports
        (a pilot wire preset aims at its own temperature), else the target's — none for a preset that reports none."""
        out = []
        for dev in room.heating:
            target = self.targets.get(dev.entity_id)
            state = states.get(dev.entity_id)
            if not heating(target) or state is None or not state.available or state.hvac_mode in (None, "off"):
                continue
            mode, setpoint = heat_mode(target)
            if state.setpoint is not None:
                out.append(state.setpoint)
            elif setpoint is not None and not dev.preset(MODE_FROST if mode == MODE_FROST_OPEN else str(mode)):
                out.append(setpoint)
        # A reversible air conditioner heating on Smart Comfort's command (#190): its rate is learnt, its fault told.
        for ac in room.climate:
            if not heating(target := self.targets.get(ac.entity_id)):
                continue
            state = states.get(ac.entity_id)
            setpoint = target_setpoint(target) if state is None or state.setpoint is None else state.setpoint
            if state is not None and state.available and state.hvac_mode == "heat" and setpoint is not None:
                out.append(setpoint)
        return out

    def heats(self, room: Room) -> bool:
        """A heater of the room has a heating target of Smart Comfort's."""
        return any(heating(self.targets.get(h.entity_id)) for h in room.heating)

    def ac_heating(self, room: Room, temperature: float | None, states: dict[str, DeviceState]) -> dict[str, Any]:
        """The room's air conditioners as heaters (reversible ones), for the Climate tab: `heats` when one can (its
        program heats, or it is in heat mode now), `now` when one does, `setpoints` of those in heat mode."""
        out: dict[str, Any] = {"heats": False, "now": False, "setpoints": []}
        for ac in room.climate:
            state = states.get(ac.entity_id)
            on = state is not None and state.available and state.hvac_mode == "heat"
            out["heats"] = out["heats"] or on or ac.mode != AC_MODE_COOL
            if state is None or not on:
                continue
            if state.setpoint is not None:
                out["setpoints"].append(state.setpoint)
            if state.hvac_action is not None:
                out["now"] = out["now"] or state.hvac_action in HEATING_ACTIONS
            elif state.setpoint is not None and temperature is not None:
                out["now"] = out["now"] or temperature < state.setpoint
        return out

    def warming(self, room: Room, ctx: RoomContext, states: dict[str, DeviceState]) -> Warming:
        """How the room's heaters heat, whoever set them (Smart Comfort, by hand, their own schedule): see `Warming`.
        Only the heat mode counts: a reversible heat pump in auto or heat_cool may well be cooling."""
        active, setpoint = ctx.heating, None
        for dev in room.heating:
            state = states.get(dev.entity_id)
            if state is None or not state.available or state.hvac_mode != "heat":
                continue
            if state.hvac_action == "heating":
                active = True
            if state.setpoint is not None:
                setpoint = state.setpoint if setpoint is None else max(setpoint, state.setpoint)
        return Warming(active, setpoint)

    def heat_demand(self, room: Room, ctx: RoomContext, states: dict[str, DeviceState]) -> bool:
        """A heater of the room really heats, whoever set it: hvac_action heating (a heater on a smart plug: switched
        on and drawing power); one in a heating mode that doesn't report hvac_action, while the room is below its
        setpoint minus the central heating's hysteresis, and until it reaches it (preheating counts as heating). Kept in
        `demanding`."""
        central = self.settings.central
        hysteresis = central.hysteresis if central is not None else 0.5
        was = room.id in self.demanding
        heats = False
        for dev in room.heating:
            state = states.get(dev.entity_id)
            if state is None or not state.available or state.hvac_mode in (None, "off", "cool", "dry", "fan_only"):
                continue
            if state.hvac_action is not None:
                heats = heats or state.hvac_action in HEATING_ACTIONS
                continue
            setpoint = state.setpoint
            if setpoint is None:
                setpoint = heat_mode(self.targets.get(dev.entity_id))[1]
            temp = ctx.temperature
            if setpoint is None or temp is None:
                continue
            if temp < setpoint - hysteresis or (was and temp < setpoint):
                heats = True
        if heats:
            self.demanding.add(room.id)
        else:
            self.demanding.discard(room.id)
        return heats

    def central(self, now: datetime, demand: bool, state: DeviceState | None, rooms: list[str]) -> list[Command]:
        """The central heating switch: on while a room calls for heat, off once none has for its off_delay. Left as
        it is when unavailable or changed by hand (for the manual override)."""
        central = self.settings.central
        if central is None or not self.settings.control_enabled:
            return []
        if demand:
            self.no_demand_since = None
            target = TARGET_CENTRAL_ON
        else:
            if self.no_demand_since is None:
                self.no_demand_since = now
            if now - self.no_demand_since < timedelta(minutes=central.off_delay):
                return []
            target = TARGET_CENTRAL_OFF
        on = target == TARGET_CENTRAL_ON
        domain = central.entity_id.split(".", 1)[0]

        def commands(_state: DeviceState) -> list[Command]:
            info = {"rooms": rooms} if on and rooms else None
            return [Command(central.entity_id, domain, "turn_on" if on else "turn_off", info=info)]

        return self._device(
            now,
            central.entity_id,
            {central.entity_id: state} if state else {},
            (target, commands, lambda s: s.on is on),
        )

    def showering(self, room: Room, now: datetime, humidity: float | None) -> bool:
        """The room's humidity rose like after a shower (shower_rise within SHOWER_WINDOW): boosted for shower_boost."""
        rise = self.settings.shower_rise
        if rise is None or not (room.dehumidifiers or any(f.shower for f in room.fans)):
            return False
        log = self.humidity_log.setdefault(room.id, deque())
        if humidity is not None and (not log or log[-1][0] != now):
            log.append((now, humidity))
        while log and now - log[0][0] > timedelta(minutes=SHOWER_WINDOW):
            log.popleft()
        if humidity is not None and log and humidity - min(v for _t, v in log) >= rise:
            self.shower_until[room.id] = now + timedelta(minutes=self.settings.shower_boost)
        until = self.shower_until.get(room.id)
        if until is not None and now >= until:
            del self.shower_until[room.id]
            return False
        return until is not None

    def lead(self, room: Room, gap: float, cap: int) -> timedelta:
        """How long the room takes to warm up by `gap` °C, from its learnt rate, at most `cap` minutes."""
        rate = self.heat_rates.get(room.id, HEAT_RATE_DEFAULT)
        return timedelta(minutes=min(cap, max(0.0, gap / rate * 60)))

    def track_heating(self, room: Room, ctx: RoomContext, states: dict[str, DeviceState], now: datetime) -> None:
        """Learn the room's warm-up rate while it heats towards its setpoint, and tell a heating that doesn't warm it.

        Measured only while a heater heats on Smart Comfort's command, the openings closed and the room more than
        WARM_MARGIN below the setpoint. No rise of WARM_MARGIN within fault_after minutes: a fault (`faults`).
        """
        temp = ctx.temperature
        setpoints = self.heater_setpoints(room, states)
        aired = ctx.has_openings and ctx.any_open is not False
        if not setpoints or temp is None or aired or temp >= max(setpoints) - WARM_MARGIN:
            self.rate_mark.pop(room.id, None)
            self.heat_start.pop(room.id, None)
            if temp is not None or not setpoints:
                self.faults.pop(room.id, None)
            return
        mark = self.rate_mark.setdefault(room.id, (now, temp))
        if now - mark[0] >= timedelta(minutes=RATE_SPAN):
            rise = temp - mark[1]
            if rise > 0:
                measured = rise / ((now - mark[0]).total_seconds() / 3600)
                learnt = self.heat_rates.get(room.id)
                rate = measured if learnt is None else learnt + RATE_WEIGHT * (measured - learnt)
                self.heat_rates[room.id] = round(min(HEAT_RATE_MAX, max(HEAT_RATE_MIN, rate)), 2)
            self.rate_mark[room.id] = (now, temp)
        if temp >= max(setpoints) - FAULT_GAP:
            self.heat_start.pop(room.id, None)  # Close to its setpoint: regulating, not failing.
            self.faults.pop(room.id, None)
            return
        start = self.heat_start.setdefault(room.id, (now, temp))
        if temp >= start[1] + WARM_MARGIN:
            self.heat_start[room.id] = start = (now, temp)  # Warming: the wait starts again.
        # A room heated by its air conditioner alone has no heater to say: the default wait.
        fault_after = min(
            (h.fault_after for h in room.heating), default=DEFAULT_CONTROL[CONF_HEATING][CONF_FAULT_AFTER]
        )
        if now - start[0] >= timedelta(minutes=fault_after):
            self.faults[room.id] = max(setpoints)
        else:
            self.faults.pop(room.id, None)

    def cooling_setpoint(self, room: Room) -> float | None:
        """The lowest setpoint of the room's air conditioners cooling on Smart Comfort's command (None: none cools)."""
        targets = [(dev, self.targets.get(dev.entity_id)) for dev in room.climate]
        return min((target_setpoint(t) or dev.setpoint for dev, t in targets if cooling(t)), default=None)

    def track_cooling(self, room: Room, ctx: RoomContext, now: datetime) -> None:
        """Learn the room's cooling rate while an air conditioner of it cools on Smart Comfort's command, openings
        closed."""
        temp, setpoint = ctx.temperature, self.cooling_setpoint(room)
        aired = ctx.has_openings and ctx.any_open is not False
        if setpoint is None or temp is None or aired or temp <= setpoint + WARM_MARGIN:
            self.cool_mark.pop(room.id, None)
            return
        mark = self.cool_mark.setdefault(room.id, (now, temp))
        if now - mark[0] >= timedelta(minutes=RATE_SPAN):
            drop = mark[1] - temp
            if drop > 0:
                measured = drop / ((now - mark[0]).total_seconds() / 3600)
                learnt = self.cool_rates.get(room.id)
                rate = measured if learnt is None else learnt + RATE_WEIGHT * (measured - learnt)
                self.cool_rates[room.id] = round(min(HEAT_RATE_MAX, max(HEAT_RATE_MIN, rate)), 2)
            self.cool_mark[room.id] = (now, temp)

    def eta(self, room: Room, temperature: float | None, states: dict[str, DeviceState]) -> dict[str, Any] | None:
        """How long the room takes to reach its setpoint, from its learnt rate: while it heats towards the heaters'
        setpoint or cools towards the air conditioner's. None otherwise."""
        if temperature is None:
            return None
        if (target := self.cooling_setpoint(room)) is not None and temperature > target:
            rate = self.cool_rates.get(room.id, HEAT_RATE_DEFAULT)
            return {
                "mode": "cool",
                "target": target,
                "minutes": round((temperature - target) / rate * 60),
                "rate": rate,
            }
        setpoints = self.heater_setpoints(room, states)
        if setpoints and temperature < max(setpoints):
            target = max(setpoints)
            rate = self.heat_rates.get(room.id, HEAT_RATE_DEFAULT)
            return {
                "mode": "heat",
                "target": target,
                "minutes": round((target - temperature) / rate * 60),
                "rate": rate,
            }
        return None

    def purifying(self, room: Room, states: dict[str, DeviceState]) -> bool:
        """A purifier of the room is boosted on Smart Comfort's command (polluted air or window open)."""
        for purifier in room.purifiers:
            state = states.get(purifier.entity_id)
            if state is not None and state.available and state.on and self.targets.get(purifier.entity_id) in BOOSTING:
                return True
        return False

    # Decisions.

    def evaluate(
        self,
        now: datetime,
        local: Any,
        room: Room,
        ctx: RoomContext,
        states: dict[str, DeviceState],
        families: Mapping[str, bool] | None = None,
        shared: Mapping[str, RoomContext] | None = None,
    ) -> list[Command]:
        """Commands for the devices of a room. `local` is the local time of day.

        `families`: the device families controlled (climate, fans, purifiers); the others are left alone. `shared`: the
        contexts of every room, for a device that also serves others (driven by the one that needs it most).
        """

        def serving(dev: Any) -> RoomContext:
            others = [shared[r] for r in dev.serves if r != room.id and r in shared] if shared else []
            return neediest(ctx, others) if others else ctx

        if not self.settings.control_enabled:
            return []
        on = families or {}
        boost_hours = in_window(local, self.settings.control_start, self.settings.control_end)
        night = self.settings.night(local)
        cmds: list[Command] = []
        shower = self.showering(room, now, ctx.humidity)
        ctx.heating = on.get("heating", True) and self.heats(room)
        # The covers first: the air conditioner and the fans wait for those closing for the sun.
        ctx.covers_shading_at = None
        if on.get("covers", True):
            napping = room.napping(ctx.local) if ctx.local is not None else False
            for cover in room.covers:
                cmds += self._cover_device(now, cover, room, ctx, states, night, napping)
            ctx.covers_shading_at = self.covers_shading_at(room)
        warming = self.warming(room, ctx, states) if on.get("heating", True) else Warming(ctx.heating)
        climates = room.climate if on.get("climate", True) else ()
        # Each on its own settings and program; none cools while another one heats the room: those on heat go first, so
        # that the others know in the same evaluation. One left alone (changed by hand, paused) doesn't count.
        for ac in sorted(climates, key=lambda d: self._climate_program(d, serving(d), now, room)[1] != AC_MODE_HEAT):
            others = any(
                heating(self.targets.get(o.entity_id))
                and not self.overridden(o.entity_id, now)
                and not self.held(o.entity_id, now)
                for o in climates
                if o is not ac
            )
            against = Warming(True, warming.setpoint) if others else warming
            decision = self._climate(ac, serving(ac), now, night, against, room)
            cmds += self._device(now, ac.entity_id, states, decision)
        ctx.cooling = any(cooling(self.targets.get(ac.entity_id)) for ac in climates)
        if any(heating(self.targets.get(ac.entity_id)) for ac in climates):
            warming = Warming(True, warming.setpoint)  # A reversible air conditioner heating: no fan cools the room.
        for fan in room.fans if on.get("fans", True) else ():
            # No window boost at night for a device that has night settings: it would be loud.
            boost = boost_hours and not (night and fan.quiet)
            shower_now = shower and not (night and fan.quiet)
            cmds += self._device(
                now, fan.entity_id, states, self._fan(fan, serving(fan), boost, night, shower_now, now, warming)
            )
        for purifier in room.purifiers if on.get("purifiers", True) else ():
            state = states.get(purifier.entity_id)
            boost = boost_hours and not (night and purifier.quiet)
            cmds += self._keep_on(now, purifier, state)
            decision = self._purifier(purifier, serving(purifier), boost, night)
            cmds += self._device(now, purifier.entity_id, states, decision)
        for dehumidifier in room.dehumidifiers if on.get("dehumidifiers", True) else ():
            cmds += self._device(
                now,
                dehumidifier.entity_id,
                states,
                self._dehumidifier(dehumidifier, serving(dehumidifier), now, night, shower),
            )
        if on.get("heating", True):
            for heater in room.heating:
                decision = self._heater(heater, room, ctx, now, states.get(heater.entity_id))
                cmds += self._device(now, heater.entity_id, states, decision)
            self.track_heating(room, ctx, states, now)
        if climates:
            self.track_cooling(room, ctx, now)
        return cmds

    def _device(self, now: datetime, entity_id: str, states: dict[str, DeviceState], decision: Any) -> list[Command]:
        state = states.get(entity_id)
        if self.held(entity_id, now):
            return []
        if (boosted := self.ending.pop(entity_id, None)) is not None and (decision is None or decision[0] is None):
            # A boost over and the room needs nothing of the device: back to rest, not left on.
            dev = self.device(entity_id)
            decision = None if dev is None else self._rest_decision(now, dev, states, boosted)
        if decision is None or state is None or not state.available or self.overridden(entity_id, now):
            return []
        target, commands_for, satisfied = self._safety(now, entity_id, state, decision)
        if target is None:
            return []
        if self.targets.get(entity_id) == target:
            return self._confirm(now, entity_id, state, target, commands_for, satisfied)
        retry = self.retry.get(entity_id)
        if retry is not None and retry[0] != target:
            del self.retry[entity_id]  # Another target goes now, and holding the failed one is over.
            retry = None
        if satisfied(state):
            self.targets[entity_id] = target
            self.pending.pop(entity_id, None)
            if retry is not None:
                # The failed command was applied after all (slow cloud device timing out…): done.
                self.command_succeeded(entity_id)
            return []
        if retry is not None and now < retry[1]:
            return []  # Failed a moment ago: tried again once the delay is over.
        self.targets[entity_id] = target
        cmds = commands_for(state)
        for c in cmds:
            c.target, c.device = target, entity_id
        if cmds:
            self.pending[entity_id] = (now, 0)
        return cmds

    # Device safety.

    def _safety(self, now: datetime, entity_id: str, state: DeviceState, decision: Any) -> Any:
        """A device with a max_runtime that has run that long in a row on Smart Comfort's command goes off for its
        rest_time, whatever the room needs; then what the room needs is applied again."""
        dev = self._index.get(entity_id)
        limit = getattr(dev, "max_runtime", 0) if dev is not None else 0
        if not limit:
            self.on_since.pop(entity_id, None)
            self.resting.pop(entity_id, None)
            return decision
        if (until := self.resting.get(entity_id)) is not None:
            if now < until:
                return self._rest_now(dev)
            del self.resting[entity_id]
        if _running(self.targets.get(entity_id)) and state.on and _running(decision[0]):
            since = self.on_since.setdefault(entity_id, now)
            if now - since >= timedelta(minutes=limit):
                del self.on_since[entity_id]
                self.resting[entity_id] = now + timedelta(minutes=dev.rest_time)  # type: ignore[union-attr]
                return self._rest_now(dev)
        else:
            self.on_since.pop(entity_id, None)
        return decision

    def _rest_now(self, dev: Any) -> Any:
        """Off for a rest: an air conditioner turned off, a fan (its off_preset first) or a dehumidifier."""
        entity_id = dev.entity_id
        if isinstance(dev, ClimateDevice):

            def climate_off(_state: DeviceState) -> list[Command]:
                return [Command(entity_id, "climate", "turn_off")]

            return TARGET_REST, climate_off, lambda state: state.hvac_mode != "cool"
        if isinstance(dev, FanDevice):

            def fan_off(_state: DeviceState) -> list[Command]:
                preset = [Command(entity_id, "fan", "set_preset_mode", {"preset_mode": dev.off_preset})]
                return [*(preset if dev.off_preset else []), Command(entity_id, "fan", "turn_off")]

            return TARGET_REST, fan_off, lambda state: state.on is False
        _target, commands, satisfied = self._dehumidifier_decision(dev, TARGET_OFF)
        return TARGET_REST, commands, satisfied

    def _confirm(
        self, now: datetime, entity_id: str, state: DeviceState, target: str, commands_for: Any, satisfied: Any
    ) -> list[Command]:
        """A command sent that the device doesn't show after CONFIRM_AFTER minutes: sent again, confirm_tries times at
        most; then the device is unresponsive (a repair) until it shows one. Changed by hand since: left alone."""
        if (pending := self.pending.get(entity_id)) is None:
            return []
        if satisfied(state):
            del self.pending[entity_id]
            self.unresponsive.discard(entity_id)
            return []
        sent, tries = pending
        if state.cover_state in ("opening", "closing") or now - sent < timedelta(minutes=CONFIRM_AFTER):
            return []
        if tries >= self.settings.confirm_tries:
            if self.settings.confirm_tries:
                self.unresponsive.add(entity_id)
            return []
        self.pending[entity_id] = (now, tries + 1)
        cmds = commands_for(state)
        for c in cmds:
            c.target, c.device = target, entity_id
        return cmds

    # Air conditioner: cool / heat (a reversible one) / off, on its program (#190).

    def _climate(
        self,
        dev: ClimateDevice,
        ctx: RoomContext,
        now: datetime,
        night: bool = False,
        warming: Warming = NO_WARMING,
        room: Room | None = None,
    ) -> Any:
        level, way, slot_setpoint = self._climate_program(dev, ctx, now, room)
        if way == AC_MODE_HEAT:
            return self._climate_heat(dev, ctx, now, level, slot_setpoint, bool(room and room.heating))
        temp, current = ctx.temperature, self.targets.get(dev.entity_id)
        # Followed at each evaluation, needed or not: how long it has lasted is known when the room gets warm.
        surplus = self._surplus(dev, ctx, now, cooling(current))
        target = current
        open_for = now - ctx.open_since if ctx.open_since else None
        closed_for = now - ctx.closed_since if ctx.closed_since else None
        if ctx.has_openings and ctx.any_open is None:
            return None
        # Its setpoint: comfort's (or the slot's), eco's; the thresholds move with it.
        setpoint = (
            slot_setpoint if slot_setpoint is not None and level == AC_LEVEL_COMFORT else dev.cool_setpoint(level)
        )
        shift = setpoint - dev.setpoint
        if ctx.any_open and open_for is not None and open_for >= timedelta(minutes=dev.off_on_open):
            target = TARGET_OFF_OPEN
        elif level == AC_LEVEL_OFF:
            target = TARGET_OFF  # Outside its schedule, or nobody home: off.
        elif temp is None:
            return None
        elif temp >= dev.cool_above + shift + ctx.cool_offset and (
            not ctx.has_openings or (closed_for is not None and closed_for >= timedelta(minutes=dev.closed_for))
        ):
            target = TARGET_COOL
        elif temp <= dev.off_below + shift:
            target = TARGET_OFF
        elif ctx.any_open:
            return None  # Opening just opened: wait for off_on_open.
        elif cooling(current) and current != cool_target(
            level, setpoint, night and bool(dev.night_fan_mode), dev.setpoint
        ):
            target = TARGET_COOL  # Cooling already, its level or setpoint changed (comfort to eco…): follows it.
        was_cooling = cooling(current)
        heated = ctx.heating or warming.against(dev.off_below + shift)
        if cooling(target) and (heated or self._cool_outdoors(dev, ctx, was_cooling)):
            # Cool enough outdoors (autumn, winter…), or the room's heaters heat: no cooling. Smart Comfort's own
            # cooling stops, a device cooled by hand is left alone.
            if not was_cooling:
                return None
            target = TARGET_OFF
        if cooling(target) and not (surplus and (was_cooling or self._hot_enough(dev, ctx))):
            if not was_cooling:
                return None
            target = TARGET_OFF
        if cooling(target) and not was_cooling and self._waits_for_covers(dev.wait_covers, ctx, now):
            return None  # The covers closing for the sun may be enough: cooling waits for them.
        quiet = night and bool(dev.night_fan_mode)
        if cooling(target):
            # Cooling, with the night fan mode in the night hours, at its level's setpoint.
            target = cool_target(level, setpoint, quiet, dev.setpoint)
        elif target is None:
            return None
        elif heating(target):
            target = TARGET_OFF  # Heating before (the season, its slot's mode): cooling isn't needed, it stops.
        fan_mode = dev.night_fan_mode if quiet else dev.fan_mode
        # Its program changes the setpoint (eco, a slot's), or did: the setpoint is checked, else only the mode.
        retune = bool(shift) or str(current or "").startswith(COOL_PREFIX)
        if target in (TARGET_OFF, TARGET_OFF_OPEN) and heating(current):
            return self._climate_off(dev, True, target)  # Its heating (a program gone to cool or off) stops.

        def commands(state: DeviceState) -> list[Command]:
            if target in (TARGET_OFF, TARGET_OFF_OPEN):
                return [Command(dev.entity_id, "climate", "turn_off")]
            if state.hvac_mode == "cool":
                # Already cooling (day <-> night, comfort <-> eco): the fan mode and the setpoint change.
                cmds = [Command(dev.entity_id, "climate", "set_fan_mode", {"fan_mode": fan_mode})] if fan_mode else []
                if retune and (state.setpoint is None or abs(state.setpoint - setpoint) >= SETPOINT_TOLERANCE):
                    cmds.append(Command(dev.entity_id, "climate", "set_temperature", {"temperature": setpoint}))
                return cmds
            cmds = [
                # Two actions: some integrations (generic_thermostat…) ignore hvac_mode in set_temperature.
                Command(dev.entity_id, "climate", "set_hvac_mode", {"hvac_mode": "cool"}),
                Command(dev.entity_id, "climate", "set_temperature", {"temperature": setpoint}),
            ]
            if fan_mode:
                cmds.append(Command(dev.entity_id, "climate", "set_fan_mode", {"fan_mode": fan_mode}))
            return cmds

        def satisfied(state: DeviceState) -> bool:
            if target == TARGET_OFF_OPEN:
                return state.hvac_mode == "off"  # Any mode, heating included, while an opening stays open.
            if heating(current) and state.hvac_mode == "heat":
                return False  # Its own heating, the program now cooling: switched over.
            if state.hvac_mode not in (None, "off", "cool"):
                return True  # Heating, drying…: left alone by the temperature control.
            if not cooling(target):
                return state.hvac_mode != "cool"
            if retune and state.setpoint is not None and abs(state.setpoint - setpoint) >= SETPOINT_TOLERANCE:
                return False  # At another level's setpoint: set it.
            return state.hvac_mode == "cool" and (not fan_mode or state.fan_mode is None or state.fan_mode == fan_mode)

        return target, commands, satisfied

    @staticmethod
    def _hot_enough(dev: ClimateDevice, ctx: RoomContext) -> bool:
        """The day's forecast high reaches min_forecast (unknown: it does)."""
        return dev.min_forecast is None or ctx.forecast_high is None or ctx.forecast_high >= dev.min_forecast

    def _surplus(self, dev: ClimateDevice, ctx: RoomContext, now: datetime, was_cooling: bool) -> bool:
        """The solar surplus lets it cool (#234). It starts from min_surplus and goes on while anything is left: what it
        draws itself comes off the surplus. Both changes wait surplus_for minutes."""
        if not dev.surplus:
            return True
        state = ctx.states.get(dev.surplus)
        if (watts := _number(state)) is None:
            enough = state == "on"  # An on/off signal; unknown: nothing left.
        else:
            enough = watts > 0 if was_cooling else watts > 0 and watts >= dev.min_surplus
        mark = self.surplus_mark.get(dev.entity_id)
        if mark is None or mark[0] != enough:
            mark = self.surplus_mark[dev.entity_id] = (enough, now)
        return enough if now - mark[1] >= timedelta(minutes=dev.surplus_for) else was_cooling

    def _climate_program(
        self, dev: ClimateDevice, ctx: RoomContext, now: datetime, room: Room | None = None
    ) -> tuple[str, str, float | None]:
        """The air conditioner's level (comfort, eco, off), way (cool or heat) and the setpoint of its schedule's slot
        now on (None: its own). No program set: comfort, cooling, as it always did."""
        between = dev.schedule is not None and ctx.states.get(dev.schedule) == "off"
        slot = ctx.slots.get(dev.schedule, {}) if dev.schedule and not between else {}
        level = dev.schedule_off if between else AC_LEVEL_COMFORT
        if slot.get("mode") in (AC_MODE_COOL, AC_MODE_HEAT):
            way = slot["mode"]
        elif dev.mode == AC_MODE_BOTH:
            way = AC_MODE_HEAT if ctx.heating_season else AC_MODE_COOL
        else:
            way = AC_MODE_HEAT if dev.mode == AC_MODE_HEAT else AC_MODE_COOL
        preheating = (
            between
            and level == AC_LEVEL_ECO
            and way == AC_MODE_HEAT
            and room is not None
            and (cold := ctx.coldest if ctx.coldest is not None else ctx.temperature) is not None
            and (next_on := ctx.next_on.get(dev.schedule or "")) is not None
            and next_on - now <= self.lead(room, dev.heat_comfort - cold, AC_PREHEAT_MAX)
        )
        if preheating:
            level = AC_LEVEL_COMFORT  # Warming up for the next comfort slot, from the room's learnt rate.
        if ctx.away and dev.away in (AC_LEVEL_ECO, AC_LEVEL_OFF) and level != AC_LEVEL_OFF:
            level = dev.away  # Nobody home.
        if level == AC_LEVEL_COMFORT and not preheating and self._vacant(dev, ctx, now):
            level = AC_LEVEL_ECO  # Nobody in the room for a while.
        temperature = slot.get("temperature")
        return level, way, float(temperature) if isinstance(temperature, (int, float)) else None

    def _vacant(self, dev: ClimateDevice, ctx: RoomContext, now: datetime) -> bool:
        """The air conditioner's presence sensor has seen nobody for its vacant_after minutes."""
        if not dev.presence or not dev.vacant_after:
            return False
        state = ctx.states.get(dev.presence)
        if state is None:
            return False  # Unknown: as if someone were there.
        if slugify(state) in PRESENT_STATES:
            self.vacant_since.pop(dev.presence, None)
            return False
        since = self.vacant_since.setdefault(dev.presence, now)
        return now - since >= timedelta(minutes=dev.vacant_after)

    def _climate_heat(
        self,
        dev: ClimateDevice,
        ctx: RoomContext,
        now: datetime,
        level: str,
        slot_setpoint: float | None,
        heaters: bool = False,
    ) -> Any:
        """A reversible air conditioner heating at its level's setpoint; in a room with heaters, only as a backup
        (from AC_BACKUP_MARGIN below it until it reaches it). Off: outside its schedule (off), a window open, warm
        outdoors. A device cooled by hand is left alone."""
        # Serving several rooms, it heats for the coldest (it cools for the warmest).
        temp = ctx.coldest if ctx.coldest is not None else ctx.temperature
        current = self.targets.get(dev.entity_id)
        if (window := _window(ctx, now, dev.off_on_open)) == WINDOW_WAIT:
            return None
        if window == WINDOW_OPEN:
            return self._climate_off(dev, heating(current), TARGET_OFF_OPEN)
        if cooling(current):
            return self._climate_off(dev, False)  # Its cooling (a program now heating) stops.
        warm = (
            dev.max_outdoor is not None
            and ctx.outdoor is not None
            and (ctx.outdoor >= dev.max_outdoor - (SEASON_HYSTERESIS if not heating(current) else 0))
        )
        if level == AC_LEVEL_OFF or warm:
            return self._climate_off(dev, True) if heating(current) or level == AC_LEVEL_OFF else None
        base = slot_setpoint if slot_setpoint is not None and level == AC_LEVEL_COMFORT else dev.heat_setpoint(level)
        setpoint = round((base + ctx.heat_offset) * 2) / 2
        if heaters:
            if temp is None:
                return None
            on = temp < setpoint if heating(current) else temp <= setpoint - AC_BACKUP_MARGIN
            if not on:
                return self._climate_off(dev, True) if heating(current) else None
        target = heat_target(level, setpoint)

        def commands(state: DeviceState) -> list[Command]:
            cmds = (
                []
                if state.hvac_mode == "heat"
                else [Command(dev.entity_id, "climate", "set_hvac_mode", {"hvac_mode": "heat"})]
            )
            return [*cmds, Command(dev.entity_id, "climate", "set_temperature", {"temperature": setpoint})]

        def satisfied(state: DeviceState) -> bool:
            return (
                state.hvac_mode == "heat"
                and state.setpoint is not None
                and abs(state.setpoint - setpoint) < SETPOINT_TOLERANCE
            )

        return target, commands, satisfied

    @staticmethod
    def _climate_off(dev: ClimateDevice, heated: bool, target: str = TARGET_OFF) -> Any:
        """The air conditioner turned off: a heating of Smart Comfort's stops; else, as for its cooling, a device
        heating or drying by hand is left alone (an open window turns any mode off)."""

        def commands(_state: DeviceState) -> list[Command]:
            return [Command(dev.entity_id, "climate", "turn_off")]

        def satisfied(state: DeviceState) -> bool:
            if heated or target == TARGET_OFF_OPEN:
                return state.hvac_mode in (None, "off")
            return state.hvac_mode != "cool"

        return target, commands, satisfied

    @staticmethod
    def _cool_outdoors(dev: ClimateDevice, ctx: RoomContext, cooling: bool) -> bool:
        """Cooler than min_outdoor outdoors: no cooling (1 °C lower to stop, not to toggle around it)."""
        if dev.min_outdoor is None or ctx.outdoor is None:
            return False
        return ctx.outdoor < dev.min_outdoor - (OUTDOOR_HYSTERESIS if cooling else 0)

    # Fan: boost (opening open, in the hours) / on (warm) / off.

    def _fan(
        self,
        dev: FanDevice,
        ctx: RoomContext,
        boost_hours: bool,
        night: bool = False,
        shower: bool = False,
        now: datetime | None = None,
        warming: Warming = NO_WARMING,
    ) -> Any:
        current = self.targets.get(dev.entity_id)
        retry = self.retry.get(dev.entity_id)
        # Boosted by Smart Comfort, even when a boost command failed (target forgotten, held for a retry):
        # the fan was turned on all the same (slow cloud device timing out…) and must go off on closing.
        boosts = (TARGET_BOOST, TARGET_SHOWER)
        boosted = current in boosts or (retry is not None and retry[0] in boosts)
        temp = ctx.temperature
        boost = bool(ctx.any_open) and boost_hours and (dev.open_percentage is not None or dev.open_preset)
        if ctx.has_openings and ctx.any_open is None:
            return None
        temperature_control = dev.on_above is not None and dev.off_below is not None
        if boost:
            target = TARGET_BOOST
        elif shower and dev.shower:
            target = TARGET_SHOWER
        elif not temperature_control:
            target = TARGET_OFF if boosted else None
        elif temp is None:
            return None
        elif temp >= dev.on_above:
            target = TARGET_ON
        elif temp <= dev.off_below or boosted:
            target = TARGET_OFF
        else:
            target = current
        if target in (TARGET_ON, TARGET_ON_NIGHT) and warming.against(dev.off_below):
            # The room's heaters heat (winter, a heating overshoot…): no blowing to cool it. Smart Comfort's own
            # blowing stops, a fan turned on by hand is left alone.
            if current not in (TARGET_ON, TARGET_ON_NIGHT):
                return None
            target = TARGET_OFF
        if (
            target == TARGET_ON
            and current not in BLOWING
            and now is not None
            and self._waits_for_covers(dev.wait_covers, ctx, now)
        ):
            return None  # The covers closing for the sun may be enough: blowing waits for them.
        if target in (TARGET_ON, TARGET_ON_NIGHT):
            target = TARGET_ON_NIGHT if night and dev.quiet else TARGET_ON
        night_pct = dev.night_percentage if dev.night_percentage is not None else dev.percentage
        night_preset = dev.night_preset or dev.preset

        def wanted() -> tuple[int | None, str | None]:
            if target == TARGET_BOOST:
                return dev.open_percentage, dev.open_preset
            if target == TARGET_SHOWER:
                return dev.shower_percentage, dev.shower_preset
            if target == TARGET_ON_NIGHT:
                return night_pct, night_preset
            return dev.percentage, dev.preset

        def commands(state: DeviceState) -> list[Command]:
            if target in (TARGET_BOOST, TARGET_SHOWER, TARGET_ON, TARGET_ON_NIGHT):
                return _fan_commands(dev.entity_id, *wanted())
            cmds = []
            if dev.off_preset:
                cmds.append(Command(dev.entity_id, "fan", "set_preset_mode", {"preset_mode": dev.off_preset}))
            return [*cmds, Command(dev.entity_id, "fan", "turn_off")]

        def satisfied(state: DeviceState) -> bool:
            if target == TARGET_OFF:
                return state.on is False
            pct, preset = wanted()
            return (
                bool(state.on) and (pct is None or state.percentage == pct) and (not preset or state.preset == preset)
            )

        return target, commands, satisfied

    # Air purifier: boost (opening open, in the hours) / purify (polluted air) / night / normal.

    def _purifier(self, dev: PurifierDevice, ctx: RoomContext, boost_hours: bool, night: bool = False) -> Any:
        if ctx.has_openings and ctx.any_open is None and not ctx.polluted:
            return None
        if ctx.any_open and boost_hours:
            target = TARGET_BOOST
        elif ctx.polluted and not (night and dev.quiet):
            # Polluted air: at any hour, but quiet at night for a purifier that has night settings.
            target = TARGET_PURIFY
        elif night and dev.quiet:
            target = TARGET_NIGHT
        else:
            target = TARGET_NORMAL
        # Without a "windows closed" preset or mode, normal is the state the purifier had before the boost.
        restore = None if dev.closed_preset or (dev.mode_select and dev.closed_mode) else self.before_boost
        saved = (restore or {}).get(dev.entity_id) if target == TARGET_NORMAL else None
        if saved is not None and dev.keep_on:
            saved = {**saved, "on": True}  # Kept on: never turned off by the restore.

        def restored(state: DeviceState) -> bool:
            if saved is None:
                return True
            if saved.get("on") is False:
                return state.on is False
            if dev.mode_select and saved.get("option") and state.option != saved["option"]:
                return False
            if saved.get("preset"):
                return bool(state.on) and state.preset == saved["preset"]
            return bool(state.on) and (saved.get("percentage") is None or state.percentage == saved["percentage"])

        def commands(state: DeviceState) -> list[Command]:
            cmds = []
            if target == TARGET_NIGHT:
                # Like the boost, the state before the night is restored when it ends (no closed preset/mode).
                if restore is not None and dev.entity_id not in restore:
                    restore[dev.entity_id] = self._snapshot(dev, state)
                if not state.on:
                    return cmds  # Off stays off at night (keep_on turns it back on, quietly next time).
                if dev.mode_select and dev.night_mode:
                    cmds.append(Command(dev.mode_select, "select", "select_option", {"option": dev.night_mode}))
                if dev.night_preset:
                    cmds.append(Command(dev.entity_id, "fan", "set_preset_mode", {"preset_mode": dev.night_preset}))
                if dev.night_percentage is not None:
                    cmds.append(Command(dev.entity_id, "fan", "set_percentage", {"percentage": dev.night_percentage}))
            elif target in BOOSTING:
                if restore is not None and dev.entity_id not in restore:
                    restore[dev.entity_id] = self._snapshot(dev, state)
                if not state.on:
                    cmds.append(Command(dev.entity_id, "fan", "turn_on"))
                if dev.mode_select and dev.open_mode:
                    cmds.append(Command(dev.mode_select, "select", "select_option", {"option": dev.open_mode}))
                if dev.open_preset:
                    cmds.append(Command(dev.entity_id, "fan", "set_preset_mode", {"preset_mode": dev.open_preset}))
                if dev.open_percentage is not None:
                    cmds.append(Command(dev.entity_id, "fan", "set_percentage", {"percentage": dev.open_percentage}))
            else:
                if dev.mode_select and dev.closed_mode:
                    cmds.append(Command(dev.mode_select, "select", "select_option", {"option": dev.closed_mode}))
                if dev.closed_preset:
                    cmds.append(Command(dev.entity_id, "fan", "set_preset_mode", {"preset_mode": dev.closed_preset}))
                if saved is not None:
                    # Forgotten now, put back by command_failed() if the restore can't be sent.
                    self.before_boost.pop(dev.entity_id, None)
                    if dev.mode_select and saved.get("option") and saved.get("on") is not False:
                        cmds.append(
                            Command(
                                dev.mode_select,
                                "select",
                                "select_option",
                                {"option": saved["option"]},
                                restores=saved,
                            )
                        )
                    if saved.get("on") is False:
                        cmds.append(Command(dev.entity_id, "fan", "turn_off", restores=saved))
                    elif saved.get("preset"):
                        cmds.append(
                            Command(
                                dev.entity_id,
                                "fan",
                                "set_preset_mode",
                                {"preset_mode": saved["preset"]},
                                restores=saved,
                            )
                        )
                    elif saved.get("percentage") is not None:
                        cmds.append(
                            Command(
                                dev.entity_id,
                                "fan",
                                "set_percentage",
                                {"percentage": saved["percentage"]},
                                restores=saved,
                            )
                        )
            return cmds

        def satisfied(state: DeviceState) -> bool:
            if target == TARGET_NIGHT:
                return state.on is False or (
                    (not (dev.mode_select and dev.night_mode) or state.option == dev.night_mode)
                    and (not dev.night_preset or state.preset == dev.night_preset)
                    and (dev.night_percentage is None or state.percentage == dev.night_percentage)
                )
            if target in BOOSTING:
                return (
                    bool(state.on)
                    and (not (dev.mode_select and dev.open_mode) or state.option == dev.open_mode)
                    and (not dev.open_preset or state.preset == dev.open_preset)
                    and (dev.open_percentage is None or state.percentage == dev.open_percentage)
                )
            if saved is not None and restored(state):
                self.before_boost.pop(dev.entity_id, None)
            return (
                (not (dev.mode_select and dev.closed_mode) or state.option == dev.closed_mode)
                and (not dev.closed_preset or state.preset == dev.closed_preset)
                and restored(state)
            )

        return target, commands, satisfied

    # Dehumidifier: dry (humid or condensation risk) / boost (after a shower) / off (dry enough, opening open, night).

    def _dehumidifier(self, dev: DehumidifierDevice, ctx: RoomContext, now: datetime, night: bool, shower: bool) -> Any:
        current = self.targets.get(dev.entity_id)
        hum = ctx.humidity
        if ctx.has_openings and ctx.any_open is None:
            return None
        open_for = now - ctx.open_since if ctx.open_since else None
        if dev.tank and dev.tank in ctx.full_tanks:
            # Its tank full: it can't run (it stopped by itself), the alert says so. Its target is forgotten, so that
            # it is turned on again once the tank is emptied.
            self.targets.pop(dev.entity_id, None)
            return None
        if ctx.any_open:
            if open_for is None or open_for < timedelta(minutes=dev.off_on_open):
                return None  # Opening just opened: wait for off_on_open.
            target: str | None = TARGET_OFF_OPEN
        elif shower and not (night and dev.quiet):
            target = TARGET_SHOWER
        elif hum is None and not ctx.damp:
            return None
        elif ctx.damp or (hum is not None and hum >= dev.on_above):
            target = TARGET_DRY
        elif hum is not None and hum <= dev.off_below:
            target = TARGET_OFF
        elif current in (TARGET_SHOWER, TARGET_OFF_OPEN):
            # Shower boost or airing over, still between the thresholds: drying again after a boost, else off.
            target = TARGET_DRY if current == TARGET_SHOWER else TARGET_OFF
        else:
            target = current  # In the hysteresis band: the previous target holds.
        if target in (TARGET_DRY, TARGET_DRY_NIGHT, TARGET_OFF_NIGHT) and night and dev.quiet:
            target = TARGET_OFF_NIGHT if dev.night_off else TARGET_DRY_NIGHT
        elif target in (TARGET_DRY_NIGHT, TARGET_OFF_NIGHT):
            target = TARGET_DRY
        if (
            target in (TARGET_DRY, TARGET_DRY_NIGHT)
            and current not in DRYING
            and dev.prefer_airing
            and ctx.airing_since is not None
            and now - ctx.airing_since < timedelta(minutes=dev.airing_wait)
        ):
            return None  # Airing would dry the room: the windows get a chance first.
        if target is None:
            return None
        return self._dehumidifier_decision(dev, target)

    @staticmethod
    def _dehumidifier_decision(dev: DehumidifierDevice, target: str) -> Any:
        domain = dev.entity_id.split(".", 1)[0]
        mode = {
            TARGET_DRY: dev.mode,
            TARGET_DRY_NIGHT: dev.night_mode or dev.mode,
            TARGET_SHOWER: dev.boost_mode or dev.mode,
        }
        wanted_mode = mode.get(target) if domain == "humidifier" else None
        wanted_humidity = dev.target_humidity if domain == "humidifier" and target in DRYING else None

        def commands(state: DeviceState) -> list[Command]:
            if target not in DRYING:
                return [Command(dev.entity_id, domain, "turn_off")]
            cmds = [] if state.on else [Command(dev.entity_id, domain, "turn_on")]
            if wanted_mode and state.mode != wanted_mode:
                cmds.append(Command(dev.entity_id, domain, "set_mode", {"mode": wanted_mode}))
            if wanted_humidity is not None and state.target_humidity != wanted_humidity:
                cmds.append(Command(dev.entity_id, domain, "set_humidity", {"humidity": wanted_humidity}))
            return cmds

        def satisfied(state: DeviceState) -> bool:
            if target not in DRYING:
                return state.on is False
            return (
                bool(state.on)
                and (not wanted_mode or state.mode == wanted_mode)
                and (wanted_humidity is None or state.target_humidity == wanted_humidity)
            )

        return target, commands, satisfied

    # Heater: comfort / eco (schedule) / away / frost (annex, opening open) / off (warm outdoors, the AC cooling).

    def _heater(
        self, dev: HeatingDevice, room: Room, ctx: RoomContext, now: datetime, state: DeviceState | None = None
    ) -> Any:
        wanted = self._heater_mode(dev, room, ctx, now)
        if wanted is None:
            return None
        mode, setpoint = wanted
        idle = dev.switch and setpoint is not None and self._switch_idle(dev, ctx, setpoint, state)
        return self._heater_decision(dev, mode, setpoint, idle)

    def _switch_idle(
        self, dev: HeatingDevice, ctx: RoomContext, setpoint: float, state: DeviceState | None = None
    ) -> bool:
        """A heater on a smart plug: off at its setpoint, back on at it minus its hysteresis, kept as it is in
        between — as Smart Comfort last set it, else as it is now (a pause for a change by hand just over). Off while
        the room's temperature is unknown: a heater with no thermostat is never left on blind."""
        temp = ctx.temperature
        if temp is None or temp >= setpoint:
            return True
        if temp <= setpoint - dev.hysteresis:
            return False
        if (current := self.targets.get(dev.entity_id)) is not None:
            return not switched_on(current)
        return not (state is not None and state.on)

    def _heater_mode(
        self, dev: HeatingDevice, room: Room, ctx: RoomContext, now: datetime
    ) -> tuple[str, float | None] | None:
        """The heater's mode and setpoint (None: off); None to leave it as it is for now."""
        current = self.targets.get(dev.entity_id)
        temp = ctx.temperature
        if (window := _window(ctx, now, dev.off_on_open)) == WINDOW_WAIT:
            return None
        if window == WINDOW_OPEN:
            return MODE_FROST_OPEN, dev.frost
        if self._warm_outdoors(dev, ctx, current) or ctx.cooling:
            return "off", None
        between = dev.schedule is not None and ctx.states.get(dev.schedule) == "off"
        if dev.schedule is None:
            mode = MODE_FROST if room.is_annex else MODE_COMFORT
        elif between:
            mode = MODE_FROST if dev.schedule_off == MODE_FROST else MODE_ECO  # Outside its slots: eco, or frost.
        else:
            mode = MODE_COMFORT
        if (
            between
            and dev.preheat
            and temp is not None
            and (next_on := ctx.next_on.get(dev.schedule or "")) is not None
            and next_on - now <= self.lead(room, dev.comfort - temp, dev.preheat_max)
        ):
            mode = MODE_COMFORT  # Warming up for the next comfort slot.
        colour = tempo_colour(ctx.states.get(dev.tempo)) if dev.tempo else None
        if (
            mode == MODE_COMFORT
            and dev.backup
            and (ctx.stove_heating or colour == "red")
            and (temp is None or temp >= dev.comfort - dev.backup_margin)
        ):
            mode = MODE_ECO  # A backup heater: the stove heats.
        if mode == MODE_COMFORT and colour == "red" and dev.tempo_red > 0 and dev.comfort_preset and dev.eco_preset:
            mode = MODE_ECO  # Presets can't be lowered by a few degrees: a red day is spent at eco.
        setpoint = self._setpoint(dev, mode, ctx)
        gone = ctx.away_since is None or now - ctx.away_since >= timedelta(minutes=dev.away_after)
        if ctx.away and gone and mode != MODE_FROST and dev.away < setpoint:
            # Nobody home: the away setpoint, only when it is lower (never warmer than eco, nor than frost protection).
            mode, setpoint = MODE_AWAY, dev.away
        return mode, setpoint

    @staticmethod
    def _warm_outdoors(dev: HeatingDevice, ctx: RoomContext, current: str | None) -> bool:
        """At least max_outdoor outdoors: the heating season is over (back on 1 °C below)."""
        if dev.max_outdoor is None or ctx.outdoor is None:
            return current == HEAT_OFF and ctx.outdoor is None and dev.max_outdoor is not None
        off = current == HEAT_OFF
        return ctx.outdoor >= dev.max_outdoor - (SEASON_HYSTERESIS if off else 0)

    @staticmethod
    def _setpoint(dev: HeatingDevice, mode: str, ctx: RoomContext) -> float:
        """The mode's setpoint, lowered on red (and white) Tempo days, raised in the off-peak hours before a red day."""
        setpoint = dev.setpoint(mode)
        if mode not in (MODE_COMFORT, MODE_ECO):
            return setpoint
        setpoint += ctx.heat_offset
        today = tempo_colour(ctx.states.get(dev.tempo)) if dev.tempo else None
        tomorrow = tempo_colour(ctx.states.get(dev.tempo_tomorrow)) if dev.tempo_tomorrow else None
        if today == "red":
            setpoint -= dev.tempo_red
        elif today == "white":
            setpoint -= dev.tempo_white
        elif tomorrow == "red" and Controller._offpeak(dev, ctx):
            setpoint += dev.tempo_preheat
        return round(max(dev.frost, setpoint) * 2) / 2

    @staticmethod
    def _offpeak(dev: HeatingDevice, ctx: RoomContext) -> bool:
        if dev.offpeak:
            state = ctx.states.get(dev.offpeak)
            return state is not None and slugify(state) in OFFPEAK_STATES
        if ctx.local is None or dev.offpeak_start is None or dev.offpeak_end is None:
            return False
        return in_window(ctx.local.time(), dev.offpeak_start, dev.offpeak_end)

    @staticmethod
    def _heater_decision(dev: HeatingDevice, mode: str, setpoint: float | None, idle: bool = False) -> Any:
        target = heat_target(mode, setpoint, idle)
        if dev.switch:
            on = setpoint is not None and not idle

            def switch_commands(_state: DeviceState) -> list[Command]:
                return [Command(dev.entity_id, "switch", "turn_on" if on else "turn_off")]

            return target, switch_commands, lambda state: state.on is on
        preset = dev.preset(MODE_FROST if mode == MODE_FROST_OPEN else mode) if setpoint is not None else None

        def commands(state: DeviceState) -> list[Command]:
            if setpoint is None:
                return [Command(dev.entity_id, "climate", "turn_off")]
            cmds = []
            if state.hvac_mode in (None, "off"):
                cmds.append(Command(dev.entity_id, "climate", "set_hvac_mode", {"hvac_mode": heat_mode_of(state)}))
            if preset:
                cmds.append(Command(dev.entity_id, "climate", "set_preset_mode", {"preset_mode": preset}))
            else:
                cmds.append(Command(dev.entity_id, "climate", "set_temperature", {"temperature": setpoint}))
            return cmds

        def satisfied(state: DeviceState) -> bool:
            if setpoint is None:
                return state.hvac_mode == "off"
            if state.hvac_mode in (None, "off"):
                return False
            if preset:
                return state.preset == preset
            return state.setpoint is not None and abs(state.setpoint - setpoint) < SETPOINT_TOLERANCE

        return target, commands, satisfied

    # Covers: shade (closed for the sun) / shade_open (an opening open behind) / restore (its position before) / wind.

    def covers_shading_at(self, room: Room) -> datetime | None:
        """When the room's covers that want to shade closed (or will close, after their delay); None: none wants."""
        times = [
            since + timedelta(minutes=cover.delay)
            for cover in room.covers
            if (want := self.cover_want.get(cover.entity_id)) is not None and want[0]
            for since in (want[1],)
        ]
        return max(times, default=None)

    @staticmethod
    def _waits_for_covers(wait: int, ctx: RoomContext, now: datetime) -> bool:
        """A device about to start for the heat waits `wait` minutes after the room's covers closed for the sun."""
        return wait > 0 and ctx.covers_shading_at is not None and now < ctx.covers_shading_at + timedelta(minutes=wait)

    def _cover_device(
        self,
        now: datetime,
        dev: CoverDevice,
        room: Room,
        ctx: RoomContext,
        states: dict[str, DeviceState],
        night: bool,
        napping: bool,
    ) -> list[Command]:
        state = states.get(dev.entity_id)
        if state is None or not state.available:
            return []
        decision = self._cover(dev, room, ctx, now, state, night, napping)
        if decision is not None and decision[0] in REOPENING and self._close_only(dev, state):
            self._forget_cover(dev.entity_id)  # Opened by hand only: its protection is over all the same.
            decision = None
        if decision is not None and decision[0] in (TARGET_WIND, TARGET_LOCK):
            # Retracted for the wind whatever was done by hand, before or during the wind: an awning out in a gust is
            # damaged. One deployed again since it was retracted gets the command again.
            self.overrides.pop(dev.entity_id, None)
            self.holds.pop(dev.entity_id, None)
            if not _cover_at(0, state) and state.cover_state not in ("opening", "closing"):
                self.targets.pop(dev.entity_id, None)
        return self._device(now, dev.entity_id, states, decision)

    @staticmethod
    def _close_only(dev: CoverDevice, state: DeviceState) -> bool:
        return dev.direction == DIRECTION_CLOSE and not state.awning

    def _forget_cover(self, entity_id: str) -> None:
        """The cover is no longer driven: nothing to put back, to confirm or to try again."""
        for kept in (self.targets, self.retry, self.pending, self.before_boost):
            kept.pop(entity_id, None)

    def _cover(
        self,
        dev: CoverDevice,
        room: Room,
        ctx: RoomContext,
        now: datetime,
        state: DeviceState,
        night: bool,
        napping: bool,
    ) -> Any:
        entity_id = dev.entity_id
        retry = self.retry.get(entity_id)
        # Closed by Smart Comfort, even when a command failed (target forgotten, held for a retry).
        driven = self.targets.get(entity_id) or (retry[0] if retry else None)
        shading = driven in SHADING
        restored = driven in RESTORED
        if any(ctx.values.get(e) in LOCK_STATES for e in dev.lock):
            # A weather warning: to its safe position (an awning retracted), held there; else left where it is.
            position = dev.lock_position if dev.lock_position is not None else (0 if state.awning else None)
            return None if position is None else self._cover_decision(entity_id, TARGET_LOCK, position)
        wind = _number(ctx.values.get(dev.wind)) if dev.wind else None
        if wind is not None and wind >= dev.max_wind:
            self.wind_until[entity_id] = now + timedelta(minutes=WIND_HOLD)
        if (until := self.wind_until.get(entity_id)) is not None:
            if now < until:
                if state.awning:
                    return self._cover_decision(entity_id, TARGET_WIND, 0)
                return self._cover_restore(dev, state) if shading else None
            del self.wind_until[entity_id]
        # The quiet night, a nap, someone in the room, outside its hours: it doesn't move.
        if ctx.local is not None and dev.asleep(ctx.local.time(), (ctx.sun_elevation or 0) < 0):
            return None
        if napping or (dev.presence and ctx.values.get(dev.presence) in PRESENT_STATES):
            return None
        # Closed for the night even in the quiet night: the summer sun sets after it starts.
        if (closing := self._night_close(dev, room, ctx, state, driven)) is not None:
            return closing
        if night:
            return None
        heat = self._wants_shade(dev, ctx, shading)
        glare = None if state.awning else self._glare(dev, ctx, driven == TARGET_GLARE)
        if dev.direction == DIRECTION_OPEN and not state.awning:
            heat, glare = False, None  # Closed by hand only.
        want = True if glare is not None else heat
        if want is None:
            return self._by_season(dev, room, ctx, state, driven)
        mark = self.cover_want.get(entity_id)
        if mark is None or mark[0] != want:
            mark = self.cover_want[entity_id] = (want, now)
        saved = self.before_boost.get(entity_id) or {}
        if not want and not restored and not saved.get(RESTORE_PENDING):
            self.before_boost.pop(entity_id, None)  # A position kept from before a manual change: stale.
            return self._by_season(dev, room, ctx, state, driven)  # Nothing to put back: no delay to wait.
        if now - mark[1] < timedelta(minutes=dev.delay):
            return None
        if not want:
            # Back to its position before; again when that command failed or could not be sent (its target lost).
            if (winter := self._by_season(dev, room, ctx, state, driven)) is not None:
                self.before_boost.pop(entity_id, None)
                return winter  # The winter mode decides from here.
            return self._cover_restore(dev, state)
        protect = dev.position if dev.position is not None else (100 if state.awning else 0)
        if not heat:
            protect = glare  # type: ignore[assignment]  # Lowered for the glare only.
        elif glare is not None:
            protect = min(protect, glare)
        behind = dev.openings or room.openings
        if not state.awning and any(e in ctx.open_entities for e in behind):
            if dev.open_position is None:
                return None  # Doesn't move while an opening is open behind it.
            target, position = TARGET_SHADE_OPEN, max(protect, dev.open_position)
        else:
            target, position = (TARGET_SHADE if heat else TARGET_GLARE), protect
        if not restored:
            # Its position before the protection, put back when it ends (taken once: not by a change of target). A
            # restore still pending is no longer: the cover shades again from where it is.
            saved = {k: v for k, v in saved.items() if k != RESTORE_PENDING} or {
                "position": state.position,
                "state": state.cover_state,
            }
            if driven == TARGET_NIGHT_CLOSE:
                saved = {"position": 100, "state": "open"}  # Still closed for the night: open once the sun has left.
            self.before_boost[entity_id] = saved
        position = _no_higher(position, saved, state.awning)
        at = state.position if state.supports_position else None
        if at is None:
            at = 0 if state.cover_state == "closed" else 100
        if self._close_only(dev, state) and dev.clamp(position) > at:
            return None  # A window opened behind it, a zone of glare left: not raised.
        info = {"outdoor": round(ctx.outdoor, 1)} if ctx.outdoor is not None else None
        return self._cover_decision(entity_id, target, position, info=info)

    @staticmethod
    def _bright(dev: CoverDevice, ctx: RoomContext, shading: bool) -> bool:
        """Sunny enough by its illuminance sensor and its solar production sensor (unknown or none: yes)."""
        ratio = ILLUMINANCE_RATIO if shading else 1
        lux = _number(ctx.values.get(dev.illuminance)) if dev.illuminance else None
        if lux is not None and lux < dev.min_illuminance * ratio:
            return False
        solar = _number(ctx.values.get(dev.solar)) if dev.solar else None
        return solar is None or solar >= dev.min_solar * ratio

    @staticmethod
    def _approaching(dev: CoverDevice, azimuth: float) -> bool:
        """The sun reaches its facade within `preventive` minutes (by its mean course)."""
        if not dev.preventive or dev.azimuth is None:
            return False
        ahead = (dev.azimuth[0] - azimuth) % 360
        return 0 < ahead <= SUN_DEGREES_PER_HOUR * dev.preventive / 60

    @classmethod
    def _wants_shade(cls, dev: CoverDevice, ctx: RoomContext, shading: bool) -> bool | None:
        """The cover should shade: the sun on its facade, bright (illuminance or solar production sensor) and warm,
        outdoors from close_above or in the room from room_above; held until below open_below and room_above minus the
        gap. On a hot day, a cover with `preventive` minutes shades from that long before the sun reaches the facade
        until it leaves it, however cool it still is. None: not known."""
        elevation, azimuth = ctx.sun_elevation, ctx.sun_azimuth
        if elevation is None or (dev.azimuth is not None and azimuth is None):
            return None
        ahead = ctx.hot_day and dev.preventive > 0 and dev.azimuth is not None and azimuth is not None
        if ahead and elevation >= 0:
            if cls._approaching(dev, azimuth):
                return True  # A hot day: closed before the sun gets there.
            if shading and azimuth < 180 and elevation < dev.min_elevation and dev.faces(azimuth):
                return True  # There, still low in the morning: no opening before it climbs.
        if elevation < dev.min_elevation - (ELEVATION_HYSTERESIS if shading else 0):
            return False
        if azimuth is not None and not dev.faces(azimuth):
            return False
        if not cls._bright(dev, ctx, shading):
            return False
        if ahead:
            return True  # The morning of a hot day is cool: the thresholds would open it in full sun.
        outdoor, room = ctx.outdoor, ctx.temperature
        hot = []
        if dev.close_above is not None and outdoor is not None:
            hot.append(outdoor >= dev.open_below if shading else outdoor >= dev.close_above)
        if dev.room_above is not None and room is not None:
            hot.append(room >= dev.room_above - dev.gap if shading else room >= dev.room_above)
        if not hot:
            return None
        return any(hot)

    def _glare(self, dev: CoverDevice, ctx: RoomContext, glaring: bool) -> int | None:
        """The position its glare zones want (the lowest), while the sun is in one and bright; None: no glare."""
        elevation, azimuth = ctx.sun_elevation, ctx.sun_azimuth
        if not dev.glare or elevation is None or azimuth is None or not self._bright(dev, ctx, glaring):
            return None
        return min((g.position for g in dev.glare if g.reaches(azimuth, elevation)), default=None)

    def _night_close(
        self, dev: CoverDevice, room: Room, ctx: RoomContext, state: DeviceState, driven: str | None
    ) -> Any:
        """Closed from sunset (close_at_night, not for an awning), never on an open window: once it is closed. After
        midnight, only one already closed: a shutter opened by hand before sunrise is left open."""
        if not dev.close_at_night or state.awning or ctx.sun_elevation is None or ctx.sun_elevation >= 0:
            return None
        closed = _cover_at(0, state)
        evening = ctx.local is None or ctx.local.hour >= 12
        # Moved by hand since: no longer its closing to finish, not even once the manual override is over.
        closing = driven == TARGET_NIGHT_CLOSE and dev.entity_id not in self.overrides
        if not closed and (dev.direction == DIRECTION_OPEN or not (evening or closing)):
            return None
        if not closed and any(e in ctx.open_entities for e in dev.openings or room.openings):
            return None
        self.before_boost.pop(dev.entity_id, None)  # The morning opens it: no position of the day to put back.
        decision = self._cover_decision(dev.entity_id, TARGET_NIGHT_CLOSE, 0)
        # Closed by hand below its lowest position: left closed, not raised to it.
        return (*decision[:2], lambda _state: True) if closed else decision

    def _by_season(self, dev: CoverDevice, room: Room, ctx: RoomContext, state: DeviceState, driven: str | None) -> Any:
        """No sun to keep out: what the winter mode wants, else opened in the morning after a night closed."""
        if (winter := self._winter(dev, room, ctx, state, driven)) is not None:
            return winter
        if driven == TARGET_NIGHT_CLOSE and ctx.sun_elevation is not None and ctx.sun_elevation >= 0:
            return self._cover_decision(dev.entity_id, TARGET_NIGHT_OPEN, 100)
        return None

    def _winter(self, dev: CoverDevice, room: Room, ctx: RoomContext, state: DeviceState, driven: str | None) -> Any:
        """Winter mode (not for an awning): opened while the sun is on its facade (free heat), closed after sunset and
        in hard cold out of the sun (insulation), opened again in the morning. None: left as it is."""
        on = dev.winter == WINTER_ON or (dev.winter == WINTER_AUTO and ctx.winter)
        elevation, azimuth = ctx.sun_elevation, ctx.sun_azimuth
        if not on or state.awning or elevation is None:
            return None
        sunny = (
            elevation >= dev.min_elevation
            and (azimuth is None or dev.faces(azimuth))
            and self._bright(dev, ctx, driven == TARGET_WINTER_OPEN)
        )
        frost = ctx.outdoor is not None and ctx.outdoor <= dev.frost_below
        if elevation < 0 or (frost and not sunny):
            if dev.direction == DIRECTION_OPEN and not _cover_at(0, state):
                return None
            if any(e in ctx.open_entities for e in dev.openings or room.openings):
                return None  # Not closed on an open window.
            return self._cover_decision(dev.entity_id, TARGET_WINTER_CLOSE, 0)
        if sunny or driven == TARGET_WINTER_CLOSE:
            return self._cover_decision(dev.entity_id, TARGET_WINTER_OPEN, 100)
        return None

    def _cover_restore(self, dev: CoverDevice, state: DeviceState) -> Any:
        """Back to the position it had before the protection: open (retracted for an awning) when not known."""
        saved = self.before_boost.get(dev.entity_id) or {}
        position = saved.get("position")
        if not isinstance(position, (int, float)):
            closed = saved.get("state") == "closed"
            position = 0 if closed or state.awning else 100
        # Kept with the commands: put back if they fail or are not sent, so that the restore is tried again.
        return self._cover_decision(dev.entity_id, TARGET_RESTORE, int(position), {**saved, RESTORE_PENDING: True})

    def _cover_decision(
        self,
        entity_id: str,
        target: str,
        position: int,
        saved: dict[str, Any] | None = None,
        info: dict[str, Any] | None = None,
    ) -> Any:
        """`saved`: the position before the protection that this restores (dropped once applied, kept for a retry).
        The position is kept within the cover's limits, except to retract it for the wind or a weather warning."""
        restoring = target == TARGET_RESTORE
        if isinstance(dev := self._index.get(entity_id), CoverDevice) and target not in (TARGET_WIND, TARGET_LOCK):
            position = dev.clamp(position)

        def commands(state: DeviceState) -> list[Command]:
            if restoring:
                self.before_boost.pop(entity_id, None)
            cmds = _cover_commands(entity_id, position, state, saved)
            for cmd in cmds:
                cmd.info = info
            return cmds

        def satisfied(state: DeviceState) -> bool:
            done = _cover_at(position, state)
            if done and restoring:
                self.before_boost.pop(entity_id, None)
            return done

        return target, commands, satisfied

    @staticmethod
    def _snapshot(dev: PurifierDevice, state: DeviceState) -> dict[str, Any]:
        """State of a purifier to put back after its boost or the night."""
        snapshot = {"on": state.on, "preset": state.preset, "percentage": state.percentage}
        if dev.mode_select and state.option:
            snapshot["option"] = state.option
        return snapshot

    def _keep_on(self, now: datetime, dev: PurifierDevice, state: DeviceState | None) -> list[Command]:
        """Turn a purifier back on when it has been off for a few seconds (power cut, glitch…)."""
        if not dev.keep_on or state is None or not state.available or state.on is not False:
            return []
        if self.overridden(dev.entity_id, now) or self.held(dev.entity_id, now):
            return []  # Turned off by hand (left alone for the manual override), or paused by an action.
        if state.off_since is None or now - state.off_since < timedelta(seconds=KEEP_ON_DELAY):
            return []
        last = self.keep_on_sent.get(dev.entity_id)
        if last is not None and now - last < timedelta(minutes=1):
            return []
        self.keep_on_sent[dev.entity_id] = now
        return [Command(dev.entity_id, "fan", "turn_on", target="keep_on")]
