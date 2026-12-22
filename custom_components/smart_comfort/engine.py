"""Alert engine: episodes with delay and hysteresis, reminders, escalation, snoozes and digests.

Pure Python, driven by `evaluate()` with readings and `step()` with the gates of the moment.
An episode is one problem of one room (room + kind). It starts pending when its condition becomes
true, becomes active once the condition has held for the delay, and ends when the condition is
false beyond the hysteresis. Unknown readings (unavailable sensors) leave it as it is.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Any

from .config import AlertSettings, Room, Settings
from .const import (
    CLEAR_RETRIES,
    CLEAR_RETRY,
    FLOOD_SUMMARY_AFTER,
    HISTORY_DAYS,
    HISTORY_SIZE,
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
    KINDS,
    SEVERITIES,
    SEVERITY_CRITICAL,
)

REASON_NEW = "new"
REASON_REMINDER = "reminder"
REASON_WORSE = "worse"
REASON_ONGOING = "ongoing"

# Kinds a household alert stands for once enough living spaces have them at once.
HOUSEHOLD_KINDS = (KIND_TOO_HOT, KIND_TOO_COLD)

# Kinds a running device takes care of: not notified when suppress_when_handled. Too hot: an air conditioner
# cooling or a fan blowing (the room id in `handled`); polluted air: a purifier boosting; damp: a dehumidifier
# drying; too cold: a heater heating (the episode key).
HANDLED_KINDS = frozenset(
    {KIND_TOO_HOT, KIND_POLLUTED, KIND_HUMIDITY, KIND_CONDENSATION, KIND_AIR_TO_DRY, KIND_TOO_COLD}
)
# Kinds that need the outdoor temperature.
OUTDOOR_KINDS = frozenset({KIND_VENTILATE, KIND_CLOSE_WINDOWS, KIND_WINDOW_OPEN_COLD, KIND_CAN_CLOSE, KIND_AIR_TO_DRY})
# Kinds that need the outdoor humidity.
HUMIDITY_OUTDOOR_KINDS = frozenset({KIND_AIR_TO_DRY})
# Damp problems airing can dry: while the room has one, air_to_dry tells whether opening would.
DAMP_KINDS = frozenset({KIND_HUMIDITY, KIND_CONDENSATION})
# Kinds that need the outdoor noise.
NOISE_OUTDOOR_KINDS = frozenset({KIND_NOISY_OUTSIDE})
# Kinds that need the outdoor air quality.
AIR_OUTDOOR_KINDS = frozenset({KIND_BAD_AIR_OUTSIDE})
# Kinds about an open opening.
OPENING_KINDS = frozenset(
    {KIND_CLOSE_WINDOWS, KIND_WINDOW_OPEN_COLD, KIND_CAN_CLOSE, KIND_NOISY_OUTSIDE, KIND_BAD_AIR_OUTSIDE}
)
# Comfort problems an open window works on: while the room has one (pending or active), an opening open in the
# cold is no alert. window_open_cold is evaluated after them.
AIRING_KINDS = frozenset(
    {KIND_TOO_HOT, KIND_CO2, KIND_TVOC, KIND_HCHO, KIND_POLLUTED, KIND_HUMIDITY, KIND_CONDENSATION}
)
# air_to_dry after the damp kinds, can_close after CO₂, window_open_cold last (quiet while can_close tells it).
_LAST = (KIND_AIR_TO_DRY, KIND_CAN_CLOSE, KIND_WINDOW_OPEN_COLD)
EVALUATION_ORDER = (*(k for k in KINDS if k not in _LAST), *_LAST)
# Readings each kind is computed from (RoomReading field names, "outdoor" for the outdoor temperature,
# "outdoor_noise" and "outdoor_air" for the outdoor noise and air quality).
SOURCES: dict[str, tuple[str, ...]] = {
    KIND_TOO_HOT: ("temperature",),
    KIND_TOO_COLD: ("temperature",),
    KIND_VENTILATE: ("temperature", "outdoor"),
    KIND_CLOSE_WINDOWS: ("temperature", "outdoor"),
    KIND_WINDOW_OPEN_COLD: ("outdoor",),
    KIND_CAN_CLOSE: ("co2", "outdoor"),
    KIND_CO2: ("co2",),
    # Volatile organic compounds and formaldehyde (µg/m³), each its own sensor.
    KIND_TVOC: ("tvoc",),
    KIND_HCHO: ("hcho",),
    # Any of the room's PM2.5, PM10 and air quality index sensors.
    KIND_POLLUTED: ("indoor_air",),
    KIND_HUMIDITY: ("humidity",),
    # The room's temperature and humidity, its surface temperature (or the outdoor one to estimate it).
    KIND_CONDENSATION: ("temperature", "humidity"),
    KIND_AIR_TO_DRY: ("humidity", "outdoor", "outdoor_humidity"),
    KIND_TANK_FULL: ("tanks",),
    KIND_HEATING_FAULT: ("heating",),
    KIND_PELLETS_LOW: ("pellets",),
    KIND_NOISE: ("noise",),
    KIND_NOISY_OUTSIDE: ("outdoor_noise",),
    KIND_BAD_AIR_OUTSIDE: ("outdoor_air",),
}
GLOBAL_SOURCES = frozenset({"outdoor", "outdoor_noise", "outdoor_air", "outdoor_humidity"})
# How far below the setpoint of its heating a room is too cold.
HEATED_MARGIN = 1.0
# Kinds whose value gets worse when it goes down.
DOWNWARD_KINDS = frozenset({KIND_TOO_COLD, KIND_WINDOW_OPEN_COLD, KIND_CONDENSATION, KIND_PELLETS_LOW})


@dataclass
class RoomReading:
    """What a room looks like right now. None: unknown (no sensor, or unavailable)."""

    temperature: float | None = None
    co2: float | None = None
    # Volatile organic compounds and formaldehyde (µg/m³), normalised from the unit of their sensor.
    tvoc: float | None = None
    hcho: float | None = None
    humidity: float | None = None
    noise: float | None = None
    # Indoor air: the worst PM2.5 and PM10 (µg/m³), the worst air quality level (1 good … 6 extremely poor).
    pm25: float | None = None
    pm10: float | None = None
    aqi: float | None = None
    # Outdoor noise level (same for every room), None when unknown or without a sensor.
    outdoor_noise: float | None = None
    # Outdoor air quality level, 1 (good) to 6 (extremely poor), None when unknown or without a sensor.
    outdoor_air: float | None = None
    # Names of the openings that are open; None when one of them is unknown.
    open: list[str] | None = field(default_factory=list)
    has_openings: bool = False
    # How far (°C) the coldest surface is above the dew point of the room's air (condensation below 0).
    dew_margin: float | None = None
    surface: float | None = None
    surface_measured: bool = False  # By its sensor, else estimated.
    dew_point: float | None = None
    # How much less water (g/m³) the outdoor air holds than the room's (positive: airing dries).
    drier: float | None = None
    # The setpoint the room is heated to on Smart Comfort's command (its heaters'), None when it isn't.
    heat_setpoint: float | None = None
    # A dehumidifier's tank is full; the heating doesn't warm the room (its setpoint); the lowest pellet level (%).
    tank_full: bool | None = None
    heating_fault: float | None = None
    pellets: float | None = None
    # CO₂ when the room's openings were opened (None while closed) and how well they air it (airing.efficiency).
    aired_co2: float | None = None
    airing: dict[str, Any] | None = None
    # A fan or air conditioner of the room is working on it.
    handled: bool = False
    # Readings (field names) whose entity no longer exists: their problems end instead of holding.
    missing: frozenset[str] = frozenset()

    @property
    def any_open(self) -> bool | None:
        return None if self.open is None else bool(self.open)


@dataclass
class Check:
    """Result of a condition: state True/False, or None when it can't be told."""

    state: bool | None
    value: float | None = None
    details: dict[str, Any] = field(default_factory=dict)


def _above(value: float | None, threshold: float | None, hysteresis: float) -> bool | None:
    if value is None or threshold is None:
        return None
    return value > threshold - hysteresis


def _below(value: float | None, threshold: float | None, hysteresis: float) -> bool | None:
    if value is None or threshold is None:
        return None
    return value < threshold + hysteresis


def _polluted(s: AlertSettings, r: RoomReading, active: bool) -> Check:
    """PM2.5, PM10 or the air quality index above its threshold; the value is the first one that is (in that order).

    Unknown only when none of them is known; once the episode exists, each one ends below its own hysteresis.
    """
    metrics = (
        ("pm25", r.pm25, s.threshold, s.hysteresis),
        ("pm10", r.pm10, s.pm10_threshold, s.pm10_hysteresis),
        ("aqi", r.aqi, s.aqi_threshold, s.aqi_hysteresis),
    )
    known = [(name, value, threshold, h) for name, value, threshold, h in metrics if value is not None]
    if not known:
        return Check(None)
    values = {name: value for name, value, _threshold, _h in known}
    for name, value, threshold, h in known:
        if _above(value, threshold, h if active else 0.0):
            return Check(True, value, {"metric": name, "threshold": threshold, **values})
    name, value, threshold, _h = known[0]
    return Check(False, value, {"metric": name, "threshold": threshold, **values})


def check(kind: str, s: AlertSettings, r: RoomReading, outdoor: float | None, active: bool) -> Check:
    """Evaluate one condition. `active`: the episode exists, hysteresis applies."""
    h = s.hysteresis if active else 0.0
    if kind == KIND_TOO_HOT:
        return Check(_above(r.temperature, s.threshold, h), r.temperature, {"threshold": s.threshold})
    if kind == KIND_TOO_COLD:
        # Heated by Smart Comfort to a lower setpoint (eco at night, away, frost protection): too cold only a degree
        # below it, so that the eco night is no alert.
        threshold = s.threshold
        if threshold is not None and r.heat_setpoint is not None:
            threshold = min(threshold, r.heat_setpoint - HEATED_MARGIN)
        return Check(_below(r.temperature, threshold, h), r.temperature, {"threshold": threshold})
    if kind == KIND_CO2:
        return Check(_above(r.co2, s.threshold, h), r.co2, {"threshold": s.threshold})
    if kind == KIND_TVOC:
        return Check(_above(r.tvoc, s.threshold, h), r.tvoc, {"threshold": s.threshold})
    if kind == KIND_HCHO:
        return Check(_above(r.hcho, s.threshold, h), r.hcho, {"threshold": s.threshold})
    if kind == KIND_POLLUTED:
        return _polluted(s, r, active)
    if kind == KIND_HUMIDITY:
        return Check(_above(r.humidity, s.threshold, h), r.humidity, {"threshold": s.threshold})
    if kind == KIND_NOISE:
        return Check(_above(r.noise, s.threshold, h), r.noise, {"threshold": s.threshold})
    if kind == KIND_CONDENSATION:
        details = {"threshold": s.threshold, "surface": r.surface, "dew_point": r.dew_point}
        return Check(_below(r.dew_margin, s.threshold, h), r.dew_margin, details)
    if kind == KIND_AIR_TO_DRY:
        if r.drier is None or outdoor is None or s.threshold is None:
            return Check(None)
        details = {"outdoor": outdoor, "humidity": r.humidity}
        if r.has_openings:
            if r.any_open is None:
                return Check(None, r.drier, details)
            if r.any_open:  # Already aired.
                return Check(False, r.drier, details)
        mild = s.min_outdoor is None or outdoor >= s.min_outdoor - h
        noisy = s.max_noise is not None and r.outdoor_noise is not None and r.outdoor_noise > s.max_noise
        polluted = s.max_air is not None and r.outdoor_air is not None and r.outdoor_air > s.max_air
        return Check(mild and not noisy and not polluted and r.drier >= s.threshold - h, r.drier, details)
    if kind == KIND_TANK_FULL:
        return Check(r.tank_full)
    if kind == KIND_HEATING_FAULT:
        if r.heating_fault is None:
            return Check(False)
        return Check(True, r.temperature, {"threshold": r.heating_fault})
    if kind == KIND_PELLETS_LOW:
        return Check(_below(r.pellets, s.threshold, h), r.pellets, {"threshold": s.threshold})
    if kind == KIND_NOISY_OUTSIDE:
        if not r.has_openings:
            return Check(False)
        if r.outdoor_noise is None or r.any_open is None or s.threshold is None:
            return Check(None)
        details = {"outdoor_noise": r.outdoor_noise, "openings": list(r.open or [])}
        return Check(bool(r.any_open) and r.outdoor_noise > s.threshold - h, r.outdoor_noise, details)
    if kind == KIND_BAD_AIR_OUTSIDE:
        if not r.has_openings:
            return Check(False)
        if r.outdoor_air is None or r.any_open is None or s.threshold is None:
            return Check(None)
        details = {"outdoor_air": r.outdoor_air, "openings": list(r.open or [])}
        return Check(bool(r.any_open) and r.outdoor_air > s.threshold - h, r.outdoor_air, details)
    if kind == KIND_VENTILATE:
        if r.temperature is None or outdoor is None or s.threshold is None:
            return Check(None)
        diff = r.temperature - outdoor
        details = {"outdoor": outdoor, "temperature": r.temperature}
        if r.has_openings:
            if r.any_open is None:
                return Check(None, diff, details)
            if r.any_open:  # Already aired.
                return Check(False, diff, details)
        warm = s.min_indoor is None or r.temperature >= s.min_indoor - h
        # Not when it is too noisy outside to open (unknown noise: no objection).
        noisy = s.max_noise is not None and r.outdoor_noise is not None and r.outdoor_noise > s.max_noise
        # Nor when the outdoor air is poor.
        polluted = s.max_air is not None and r.outdoor_air is not None and r.outdoor_air > s.max_air
        return Check(warm and not noisy and not polluted and diff >= s.threshold - h, diff, details)
    if kind == KIND_CLOSE_WINDOWS:
        if not r.has_openings:
            return Check(False)
        if r.temperature is None or outdoor is None or r.any_open is None or s.threshold is None:
            return Check(None)
        diff = outdoor - r.temperature
        details = {"outdoor": outdoor, "temperature": r.temperature, "openings": list(r.open or [])}
        hot = s.min_outdoor is None or outdoor >= s.min_outdoor - h
        return Check(bool(r.any_open) and hot and diff >= s.threshold - h, diff, details)
    if kind == KIND_CAN_CLOSE:
        if not r.has_openings:
            return Check(False)
        if r.co2 is None or outdoor is None or r.any_open is None or s.threshold is None:
            return Check(None)
        if not r.any_open or r.aired_co2 is None or r.aired_co2 <= s.threshold:
            return Check(False)  # Closed, or opened while the CO₂ was fine: nothing aired out.
        cold = s.max_outdoor is None or outdoor <= s.max_outdoor + h
        details = {"outdoor": outdoor, "openings": list(r.open or []), "threshold": s.threshold, **(r.airing or {})}
        return Check(cold and r.co2 <= s.threshold + h, r.co2, details)
    if kind == KIND_WINDOW_OPEN_COLD:
        if not r.has_openings:
            return Check(False)
        if outdoor is None or r.any_open is None:
            return Check(None)
        details = {"outdoor": outdoor, "openings": list(r.open or [])}
        cold = s.max_outdoor is None or outdoor <= s.max_outdoor + h
        return Check(bool(r.any_open) and cold, outdoor, details)
    raise ValueError(kind)


def is_handled(ep: Episode, handled: set[str]) -> bool:
    """A device takes care of the problem: `handled` holds the rooms whose air conditioner or fan runs (too hot)
    and the keys of the problems a device works on (polluted air: a purifier boosting; damp: a dehumidifier; too
    cold: a heater)."""
    if ep.kind == KIND_TOO_HOT:
        return ep.room in handled
    return ep.kind in HANDLED_KINDS and ep.key in handled


def worsening(kind: str, value: float | None, previous: float | None) -> float:
    """How much worse value is than previous, in the unit of the kind (0 when better or unknown)."""
    if value is None or previous is None:
        return 0.0
    return max(0.0, previous - value if kind in DOWNWARD_KINDS else value - previous)


def _dt(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


@dataclass
class Episode:
    room: str
    kind: str
    since: datetime
    value: float | None = None
    details: dict[str, Any] = field(default_factory=dict)
    active: bool = False
    notified_at: datetime | None = None
    notified_value: float | None = None
    acknowledged: bool = False
    snoozed_until: datetime | None = None
    # The worst value seen during the episode (highest, or lowest for the kinds that go down).
    peak: float | None = None
    # Reminders sent since the first notification (the critical reminders' schedule moves on with it).
    reminders: int = 0

    @property
    def key(self) -> str:
        return f"{self.room}|{self.kind}"

    def as_dict(self) -> dict[str, Any]:
        return {
            "room": self.room,
            "kind": self.kind,
            "since": _iso(self.since),
            "value": self.value,
            "details": self.details,
            "active": self.active,
            "notified_at": _iso(self.notified_at),
            "notified_value": self.notified_value,
            "acknowledged": self.acknowledged,
            "snoozed_until": _iso(self.snoozed_until),
            "peak": self.peak,
            "reminders": self.reminders,
        }

    def finished(self, end: datetime) -> dict[str, Any]:
        """The record kept in the history once the episode is over (the calendar's events)."""
        return {
            "room": self.room,
            "kind": self.kind,
            "start": _iso(self.since),
            "end": _iso(end),
            "value": self.value,
            "peak": self.peak if self.peak is not None else self.value,
            "details": self.details,
            "notified": self.notified_at is not None,
            "acknowledged": self.acknowledged,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Episode:
        return cls(
            room=data["room"],
            kind=data["kind"],
            since=datetime.fromisoformat(data["since"]),
            value=data.get("value"),
            details=data.get("details") or {},
            active=bool(data.get("active")),
            notified_at=_dt(data.get("notified_at")),
            notified_value=data.get("notified_value"),
            acknowledged=bool(data.get("acknowledged")),
            snoozed_until=_dt(data.get("snoozed_until")),
            peak=data.get("peak"),
            reminders=int(data.get("reminders") or 0),
        )


@dataclass
class Gates:
    """What may be sent right now."""

    enabled: bool = True
    # During the startup grace period nothing is sent.
    starting: bool = False
    # Quiet hours or nobody home: only critical alerts go out, the rest waits.
    hold: bool = False


@dataclass
class Item:
    episode: Episode
    room_name: str
    severity: str
    reason: str
    # A household alert: every episode it stands for (the worst first, `episode`) and their rooms' names.
    episodes: list[Episode] = field(default_factory=list)
    rooms: list[str] = field(default_factory=list)
    # A household alert: why each of its episodes is in it (its own reason, by key), the item's being the strongest.
    reasons: dict[str, str] = field(default_factory=dict)

    @property
    def household(self) -> bool:
        return bool(self.rooms)

    @property
    def all_episodes(self) -> list[Episode]:
        return self.episodes or [self.episode]


@dataclass
class Digest:
    items: list[Item]
    severity: str

    @property
    def keys(self) -> list[str]:
        return [ep.key for i in self.items for ep in i.all_episodes]


@dataclass
class Summary:
    """The flood guard let a restless room go quiet: what happened meanwhile, sent once it settled."""

    room: str
    room_name: str
    count: int
    kinds: list[str]
    start: datetime
    end: datetime
    severity: str


@dataclass
class Clear:
    """Every notified problem is over: clear the notification."""


def _severity_rank(severity: str) -> int:
    return SEVERITIES.index(severity) if severity in SEVERITIES else 0


class Engine:
    """Episodes of every room and kind, and what to send about them."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.episodes: dict[str, Episode] = {}
        # Snoozes by room id, "*" for every room.
        self.snoozes: dict[str, datetime] = {}
        self.batch_started: datetime | None = None
        # Notified problems are on screen: a Clear is due once none is left.
        self.shown = False
        # A clear no phone got: tried again from `clear_after`, after `clear_failures` failures in a row.
        self.clear_after: datetime | None = None
        self.clear_failures = 0
        # Episode keys of the last notification sent, for its Snooze / Got it buttons.
        self.last_keys: list[str] | None = None
        # Finished episodes, oldest first (Episode.finished): what the calendar shows.
        self.history: list[dict[str, Any]] = []
        # Flood guard: when each room's alerts started (within the window), and the rooms gone quiet: since when,
        # how many alerts and of which kinds meanwhile.
        self.starts: dict[str, list[datetime]] = {}
        self.floods: dict[str, dict[str, Any]] = {}
        # Guests at home (household mode): the comfort thresholds tightened by the guest margin.
        self.guests = False

    # Settings and persistence.

    def update_settings(self, settings: Settings) -> None:
        """New settings: episodes of removed rooms, disabled kinds or removed sensors go away."""
        self.settings = settings
        for key, ep in list(self.episodes.items()):
            room = settings.room(ep.room)
            if room is None or not room.alerts[ep.kind].enabled or not self._has_sources(room, ep.kind):
                del self.episodes[key]
        if self.last_keys is not None:
            self.last_keys = [k for k in self.last_keys if k in self.episodes]

    def _has_sources(self, room: Room, kind: str) -> bool:
        """The room still has the sensors the kind is computed from."""
        if kind in OUTDOOR_KINDS and not self.settings.outdoor:
            return False
        if kind in NOISE_OUTDOOR_KINDS and not self.settings.outdoor_noise:
            return False
        if kind in AIR_OUTDOOR_KINDS and not self.settings.outdoor_air:
            return False
        if kind in HUMIDITY_OUTDOOR_KINDS and not self.settings.outdoor_humidity:
            return False
        if kind in OPENING_KINDS and not room.openings:
            return False
        return all(getattr(room, field) for field in SOURCES[kind] if field not in GLOBAL_SOURCES)

    def as_dict(self) -> dict[str, Any]:
        return {
            "episodes": [e.as_dict() for e in self.episodes.values()],
            "snoozes": {k: v.isoformat() for k, v in self.snoozes.items()},
            "shown": self.shown,
            "last_keys": self.last_keys,
            "history": self.history,
            "starts": {room: [t.isoformat() for t in times] for room, times in self.starts.items()},
            "floods": {
                room: {**f, "since": f["since"].isoformat(), "kinds": sorted(f["kinds"])}
                for room, f in self.floods.items()
            },
        }

    def restore(self, data: dict[str, Any]) -> None:
        for raw in data.get("episodes") or []:
            try:
                ep = Episode.from_dict(raw)
            except (KeyError, TypeError, ValueError):
                continue
            if ep.kind in KINDS:
                self.episodes[ep.key] = ep
        for room, until in (data.get("snoozes") or {}).items():
            try:
                self.snoozes[room] = datetime.fromisoformat(until)
            except (TypeError, ValueError):
                continue
        self.shown = bool(data.get("shown"))
        if isinstance(history := data.get("history"), list):
            self.history = [h for h in history if isinstance(h, dict) and h.get("start") and h.get("end")][
                -HISTORY_SIZE:
            ]
        if isinstance(last_keys := data.get("last_keys"), list):
            self.last_keys = [str(k) for k in last_keys]
        for room, times in (data.get("starts") or {}).items():
            try:
                self.starts[room] = [datetime.fromisoformat(t) for t in times]
            except (TypeError, ValueError):
                continue
        for room, flood in (data.get("floods") or {}).items():
            try:
                self.floods[room] = {
                    "since": datetime.fromisoformat(flood["since"]),
                    "count": int(flood.get("count") or 0),
                    "kinds": set(flood.get("kinds") or []),
                    "severity": str(flood.get("severity") or SEVERITIES[0]),
                }
            except (KeyError, TypeError, ValueError):
                continue
        self.update_settings(self.settings)

    # Evaluation.

    def evaluate(self, now: datetime, readings: dict[str, RoomReading], outdoor: float | None) -> None:
        """Update the episodes from the readings."""
        for room in self.settings.rooms:
            reading = readings.get(room.id)
            if reading is None:
                continue
            for kind in EVALUATION_ORDER:
                s = self._settings(room, kind)
                key = f"{room.id}|{kind}"
                ep = self.episodes.get(key)
                if not s.enabled:
                    continue
                result = check(kind, s, reading, outdoor, ep is not None)
                if (
                    kind == KIND_WINDOW_OPEN_COLD
                    and result.state
                    and (self._airing(room.id) or f"{room.id}|{KIND_CAN_CLOSE}" in self.episodes)
                ):
                    # Open for a reason: the delay starts again once that problem is over.
                    result = Check(False)
                if kind == KIND_AIR_TO_DRY and result.state and not self._damp(room.id):
                    result = Check(False)  # Nothing to dry.
                if result.state is None:
                    # Unknown: the episode holds, unless its sensor is gone for good.
                    if ep is not None and reading.missing.intersection(SOURCES[kind]):
                        self._finish(self.episodes.pop(key), now)
                    continue
                if not result.state:
                    if ep is not None:
                        self._finish(self.episodes.pop(key), now)
                    continue
                if ep is None:
                    ep = self.episodes[key] = Episode(room.id, kind, now)
                ep.value, ep.details = result.value, result.details
                if ep.peak is None or worsening(kind, ep.value, ep.peak) > 0:
                    ep.peak = ep.value
                if not ep.active and now - ep.since >= timedelta(minutes=s.delay):
                    ep.active = True
                    self._started(ep, s, now)
        self._settle(now)
        self.snoozes = {k: v for k, v in self.snoozes.items() if v > now}
        oldest = (now - timedelta(days=HISTORY_DAYS)).isoformat()
        if self.history and self.history[0]["end"] < oldest:
            self.history = [h for h in self.history if h["end"] >= oldest]

    def _settings(self, room: Room, kind: str) -> AlertSettings:
        """The room's settings for the kind; with guests, too hot and too cold come sooner by the guest margin."""
        s = room.alerts[kind]
        margin = self.settings.guest_margin
        if self.guests and margin and s.threshold is not None and not room.is_annex:
            if kind == KIND_TOO_HOT:
                return replace(s, threshold=s.threshold - margin)
            if kind == KIND_TOO_COLD:
                return replace(s, threshold=s.threshold + margin)
        return s

    # Flood guard.

    def _started(self, ep: Episode, s: AlertSettings, now: datetime) -> None:
        """An alert started: counted for the flood guard; past the limit, the room goes quiet."""
        limit = self.settings.flood_count
        if limit <= 0:
            return
        window = timedelta(minutes=self.settings.flood_minutes)
        times = [t for t in self.starts.get(ep.room, []) if now - t < window] + [now]
        self.starts[ep.room] = times
        flood = self.floods.get(ep.room)
        if flood is None and len(times) > limit:
            # The alerts of the window so far are part of it (notified or not).
            flood = self.floods[ep.room] = {
                "since": times[0],
                "count": len(times) - 1,
                "kinds": set(),
                "severity": s.severity,
            }
            # The restless kinds: the room's alerts on now, and those over within the window.
            flood["kinds"].update(e.kind for e in self.episodes.values() if e.room == ep.room and e.active)
            oldest = (now - window).isoformat()
            flood["kinds"].update(h["kind"] for h in self.history if h.get("room") == ep.room and h["end"] >= oldest)
            flood["kinds"].add(ep.kind)
        elif flood is not None and ep.kind not in flood["kinds"]:
            return  # Another kind than the restless ones: not held back, notified as usual.
        if flood is not None:
            flood["count"] += 1
            if _severity_rank(s.severity) > _severity_rank(flood["severity"]):
                flood["severity"] = s.severity

    def _settle(self, now: datetime) -> None:
        """Forget the starts out of the window."""
        window = timedelta(minutes=self.settings.flood_minutes)
        self.starts = {r: kept for r, t in self.starts.items() if (kept := [x for x in t if now - x < window])}

    def flooding(self, room_id: str) -> bool:
        return room_id in self.floods

    def held(self, ep: Episode) -> bool:
        """Kept quiet by the flood guard: never notified, in a restless room, of one of the kinds that made it so."""
        flood = self.floods.get(ep.room)
        return flood is not None and ep.notified_at is None and ep.kind in flood["kinds"]

    def _flood_over(self, room_id: str, now: datetime) -> bool:
        """The room settled (its alert rate back under the limit), or the summary can't wait any longer."""
        flood = self.floods[room_id]
        if now - flood["since"] >= timedelta(minutes=FLOOD_SUMMARY_AFTER):
            return True
        return len(self.starts.get(room_id, [])) <= self.settings.flood_count // 2

    def _summary(self, now: datetime, gates: Gates) -> Summary | None:
        """The summary of a flood that is over, if it may go out now. The room's alerts still on are told in it:
        notified again only when they get worse or are reminded."""
        if not gates.enabled or gates.starting:
            return None
        for room_id in list(self.floods):
            if not self._flood_over(room_id, now):
                continue
            if gates.hold and self.floods[room_id]["severity"] != SEVERITY_CRITICAL:
                continue
            flood = self.floods.pop(room_id)
            room = self.settings.room(room_id)
            if room is None or flood["count"] <= 0:
                continue
            for ep in self.episodes.values():
                if ep.room == room_id and ep.active and ep.notified_at is None:
                    ep.notified_at, ep.notified_value = now, ep.value
            return Summary(
                room_id, room.name, flood["count"], sorted(flood["kinds"]), flood["since"], now, flood["severity"]
            )
        return None

    def _airing(self, room_id: str) -> bool:
        """The room has a problem an open window works on (CO₂, polluted air, humidity, too hot)."""
        return any(f"{room_id}|{kind}" in self.episodes for kind in AIRING_KINDS)

    def _damp(self, room_id: str) -> bool:
        """The room has a damp problem (high humidity, condensation risk), pending or active."""
        return any(f"{room_id}|{kind}" in self.episodes for kind in DAMP_KINDS)

    def _finish(self, ep: Episode, now: datetime) -> None:
        """Keep an episode that was an alert (active) in the history; a pending one that never became one is dropped."""
        if not ep.active:
            return
        self.history.append(ep.finished(now))
        del self.history[:-HISTORY_SIZE]

    # Queries.

    def snoozed(self, ep: Episode, now: datetime) -> bool:
        until = [ep.snoozed_until, self.snoozes.get(ep.room), self.snoozes.get("*")]
        return any(u is not None and u > now for u in until)

    def suppressed(self, ep: Episode, room: Room, handled: set[str]) -> bool:
        return self.settings.suppress_handled and is_handled(ep, handled)

    def alerting(self, room_id: str, kind: str) -> bool:
        """The room has this problem now (an active episode, snoozed or not)."""
        ep = self.episodes.get(f"{room_id}|{kind}")
        return ep is not None and ep.active

    def active(self) -> list[Episode]:
        order = {k: i for i, k in enumerate(KINDS)}
        rooms = {r.id: i for i, r in enumerate(self.settings.rooms)}
        return sorted(
            (e for e in self.episodes.values() if e.active),
            key=lambda e: (rooms.get(e.room, 99), order.get(e.kind, 99)),
        )

    def _reason(self, ep: Episode, s: AlertSettings, now: datetime) -> str | None:
        """Why the episode has to be (re)notified now, None if it doesn't."""
        if ep.notified_at is None:
            return REASON_NEW
        if ep.acknowledged:
            return None
        if ep.snoozed_until is not None and ep.notified_at < ep.snoozed_until <= now:
            # Snooze over while the problem goes on: its notification was cleared, notify it again.
            return REASON_REMINDER
        if s.escalation > 0 and worsening(ep.kind, ep.value, ep.notified_value) >= s.escalation:
            return REASON_WORSE
        reminder = self.settings.reminder
        schedule = self.settings.critical_reminders
        if s.severity == SEVERITY_CRITICAL and schedule:
            # Until acknowledged: 15, 30, 60… minutes after the notification and each reminder, the last one repeats.
            reminder = schedule[min(ep.reminders, len(schedule) - 1)]
        if reminder > 0 and now - ep.notified_at >= timedelta(minutes=reminder):
            return REASON_REMINDER
        return None

    def visible(self, now: datetime, handled: set[str]) -> list[tuple[Episode, Room]]:
        out = []
        for ep in self.active():
            room = self.settings.room(ep.room)
            if room is None or self.snoozed(ep, now) or self.suppressed(ep, room, handled):
                continue
            out.append((ep, room))
        return out

    # Sending.

    def step(self, now: datetime, gates: Gates, handled: set[str]) -> Digest | Clear | Summary | None:
        """What to send now, if anything. The caller sends it, then marks a digest with `sent()`."""
        if (summary := self._summary(now, gates)) is not None:
            return summary
        visible = self.visible(now, handled)
        if (
            self.shown
            and not any(ep.notified_at for ep, _ in visible)
            and (self.clear_after is None or now >= self.clear_after)
        ):
            self.shown = False
            self.batch_started = None
            self.clear_after = None
            return Clear() if self.settings.clear_when_resolved else None
        # A clear waiting for its retry doesn't hold a new digest back (it replaces the notification).

        due: dict[str, str] = {}
        for ep, room in visible:
            if self.held(ep):
                continue  # Quiet until the room settles: told in its summary.
            if (reason := self._reason(ep, room.alerts[ep.kind], now)) is not None:
                due[ep.key] = reason
        if not due:
            self.batch_started = None
            return None
        if not gates.enabled or gates.starting:
            return None

        def sendable(ep: Episode, room: Room) -> bool:
            return not gates.hold or room.alerts[ep.kind].severity == SEVERITY_CRITICAL

        due_now = [(ep, room) for ep, room in visible if ep.key in due and sendable(ep, room)]
        if not due_now:
            return None
        if self.batch_started is None:
            self.batch_started = now
        urgent = any(room.alerts[ep.kind].severity == SEVERITY_CRITICAL for ep, room in due_now)
        if not urgent and now - self.batch_started < timedelta(minutes=self.settings.digest_window):
            return None
        # Not the ones the flood guard holds back either: they are told in the room's summary only.
        return self._digest([(ep, room) for ep, room in visible if sendable(ep, room) and not self.held(ep)], due)

    def household(self, items: list[tuple[Episode, Room]]) -> dict[str, list[tuple[Episode, Room]]]:
        """The household alerts among these problems: by kind, the living spaces having it, worst first."""
        limit = self.settings.household_rooms
        if limit <= 0:
            return {}
        out = {}
        for kind in HOUSEHOLD_KINDS:
            hit = [(ep, room) for ep, room in items if ep.kind == kind and not room.is_annex]
            if len(hit) >= limit:
                hit.sort(key=lambda er: worsening(kind, er[0].value, er[1].alerts[kind].threshold), reverse=True)
                out[kind] = hit
        return out

    def _digest(self, items: list[tuple[Episode, Room]], due: dict[str, str]) -> Digest:
        groups = self.household(items)
        grouped = {ep.key for hit in groups.values() for ep, _ in hit}
        out = [
            Item(ep, room.name, room.alerts[ep.kind].severity, due.get(ep.key, REASON_ONGOING))
            for ep, room in items
            if ep.key not in grouped
        ]
        for hit in groups.values():
            reasons = [due.get(ep.key, REASON_ONGOING) for ep, _ in hit]
            reason = next((r for r in (REASON_NEW, REASON_WORSE, REASON_REMINDER) if r in reasons), REASON_ONGOING)
            severity = max((room.alerts[ep.kind].severity for ep, room in hit), key=_severity_rank)
            own = {ep.key: due.get(ep.key, REASON_ONGOING) for ep, _ in hit}
            names = [room.name for _, room in hit]
            out.insert(0, Item(hit[0][0], hit[0][1].name, severity, reason, [ep for ep, _ in hit], names, own))
        changed = [i.severity for i in out if i.reason != REASON_ONGOING] or [i.severity for i in out]
        return Digest(out, max(changed, key=_severity_rank))

    def sent(self, digest: Digest, now: datetime) -> None:
        """The digest went out: its episodes are notified. Not called when it could not be sent."""
        self.batch_started = None
        self.shown = True
        self.cleared()
        for item in digest.items:
            for ep in item.all_episodes:
                reason = item.reasons.get(ep.key, item.reason)
                if ep.notified_at is not None and reason == REASON_REMINDER:
                    ep.reminders += 1
                elif ep.notified_at is not None and reason == REASON_ONGOING and self._reminded(ep):
                    continue  # Only in the digest: a critical alert's reminder schedule goes on from its last one.
                ep.notified_at, ep.notified_value = now, ep.value
        self.last_keys = digest.keys

    def _reminded(self, ep: Episode) -> bool:
        """A critical alert reminded on its own schedule until acknowledged (critical_reminders)."""
        room = self.settings.room(ep.room)
        s = room.alerts.get(ep.kind) if room else None
        return bool(self.settings.critical_reminders) and s is not None and s.severity == SEVERITY_CRITICAL

    def clear_failed(self, now: datetime) -> bool:
        """The clear got to no phone: tried again later, the delay doubled each time; False once given up."""
        self.clear_failures += 1
        if self.clear_failures > CLEAR_RETRIES:
            self.cleared()
            return False
        self.shown = True
        self.clear_after = now + timedelta(minutes=CLEAR_RETRY * 2 ** (self.clear_failures - 1))
        return True

    def cleared(self) -> None:
        """Nothing left to clear (cleared, given up, or replaced by a new notification)."""
        self.clear_failures = 0
        self.clear_after = None

    def summary(self, now: datetime, handled: set[str]) -> Digest | None:
        """Every visible problem, for "notify now": ignores the gates and the digest window."""
        visible = self.visible(now, handled)
        if not visible:
            return None
        due = {ep.key: (self._reason(ep, room.alerts[ep.kind], now) or REASON_ONGOING) for ep, room in visible}
        return self._digest(visible, due)

    # User actions.

    def _select(self, rooms: list[str] | None, kinds: list[str] | None, keys: list[str] | None) -> list[Episode]:
        return [
            e
            for e in self.episodes.values()
            if (rooms is None or e.room in rooms)
            and (kinds is None or e.kind in kinds)
            and (keys is None or e.key in keys)
        ]

    def snooze(
        self,
        now: datetime,
        minutes: int,
        rooms: list[str] | None = None,
        kinds: list[str] | None = None,
        keys: list[str] | None = None,
    ) -> int:
        """Snooze episodes. Without kinds nor keys, also the problems that come up meanwhile."""
        until = now + timedelta(minutes=minutes)
        if kinds is None and keys is None:
            for room in rooms or ["*"]:
                self.snoozes[room] = until
        selected = self._select(rooms, kinds, keys)
        for ep in selected:
            ep.snoozed_until = until
        return len(selected)

    def unsnooze(self, now: datetime, rooms: list[str] | None = None) -> None:
        if rooms is None:
            self.snoozes.clear()
        else:
            for room in rooms:
                self.snoozes.pop(room, None)
        for ep in self._select(rooms, None, None):
            # Ended now rather than forgotten, so that a problem notified before the snooze is notified again.
            if ep.snoozed_until is not None and ep.snoozed_until > now:
                ep.snoozed_until = now

    def acknowledge(
        self, rooms: list[str] | None = None, kinds: list[str] | None = None, keys: list[str] | None = None
    ) -> int:
        """No reminder nor escalation for these episodes until they end."""
        selected = self._select(rooms, kinds, keys)
        for ep in selected:
            ep.acknowledged = True
        return len(selected)
