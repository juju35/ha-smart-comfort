"""Constants for Smart Comfort."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "smart_comfort"
TITLE: Final = "Smart Comfort"

# Top-level options (same keys in YAML and in the config entry options).
CONF_NOTIFY: Final = "notify"
CONF_OUTDOOR: Final = "outdoor_temperature"
CONF_OUTDOOR_AGGREGATE: Final = "outdoor_aggregate"
CONF_OUTDOOR_NOISE: Final = "outdoor_noise"
CONF_OUTDOOR_AIR: Final = "outdoor_air_quality"
# Outdoor relative humidity (%): with the outdoor temperature, tells whether airing dries a room.
CONF_OUTDOOR_HUMIDITY: Final = "outdoor_humidity"
CONF_DIGEST_WINDOW: Final = "digest_window"
CONF_STARTUP_GRACE: Final = "startup_grace"
CONF_REMINDER: Final = "reminder"
# Reminders of the critical alerts until acknowledged: minutes after the notification, then after each reminder (the
# last one repeats). Empty: none beyond `reminder`.
CONF_CRITICAL_REMINDERS: Final = "critical_reminders"
# Flood guard: past `flood_guard_count` alerts in `flood_guard_minutes` for one room, its new alerts stay quiet and
# one summary goes out once the room settles (0: off).
CONF_FLOOD_COUNT: Final = "flood_guard_count"
CONF_FLOOD_MINUTES: Final = "flood_guard_minutes"
# Household alerts: once this many living spaces are too hot (or too cold), one alert stands for all of them (0: off).
CONF_HOUSEHOLD_ROOMS: Final = "household_min_rooms"
# Household mode: a boolean or calendar on means vacation, another one guests; the guests mode tightens the comfort
# thresholds by the margin.
CONF_VACATION: Final = "vacation"
CONF_GUESTS: Final = "guests"
CONF_GUEST_MARGIN: Final = "guest_margin"
# Morning briefing: sent at briefing_time (none: off), from the forecast of a weather entity (the first of
# outdoor_temperature by default); the day's type from its high against day_cutoffs.
CONF_BRIEFING_TIME: Final = "briefing_time"
CONF_BRIEFING_DETAIL: Final = "briefing_detail"
CONF_FORECAST: Final = "forecast"
CONF_DAY_CUTOFFS: Final = "day_cutoffs"
# Electricity tariff: while the entity's state is one of tariff_expensive, the heaters' comfort and eco setpoints
# are lowered and the air conditioners start later. Pre-cooling: on hot days they start this much earlier.
CONF_TARIFF: Final = "tariff"
CONF_TARIFF_EXPENSIVE: Final = "tariff_expensive"
# Tomorrow's tariff (a Tempo colour…): shown on the Schedule's week, and the day ahead of the expensive hours.
CONF_TARIFF_TOMORROW: Final = "tariff_tomorrow"
CONF_TARIFF_REDUCE: Final = "tariff_reduce"
CONF_TARIFF_COOL: Final = "tariff_cool_offset"
CONF_PRECOOL_MARGIN: Final = "precool_margin"
CONF_SNOOZE_DURATION: Final = "snooze_duration"
CONF_QUIET_START: Final = "quiet_start"
CONF_QUIET_END: Final = "quiet_end"
CONF_PRESENCE: Final = "presence"
# The persons a room belongs to: its heating goes away while none of them is home.
CONF_PERSONS: Final = "persons"
CONF_CLEAR_WHEN_RESOLVED: Final = "clear_when_resolved"
# Minutes without a report after which a sensor's last value is no longer trusted (0: never).
CONF_STALE_AFTER: Final = "stale_after"
CONF_CRITICAL_VOLUME: Final = "critical_volume"
CONF_URL: Final = "url"
CONF_TAG: Final = "tag"
CONF_HIDE_HEADER: Final = "hide_header"
CONF_PHONE_HEADER: Final = "phone_header"
CONF_HOUSE: Final = "house"
CONF_ILLUSTRATION: Final = "illustration"
# The car drawn in a garage: its id in the catalogue (juju35/vehicle-images) and its paint
CONF_MODEL: Final = "model"
CONF_PAINT: Final = "paint"
CONF_BASEMENT: Final = "basement"
CONF_HIDDEN: Final = "hidden"
CONF_WATER_HEATER: Final = "water_heater"
# smart_comfort.yaml (yaml_file.py): apply its changes / write the panel's changes into it (both on by default).
CONF_FILE_WATCH: Final = "file_watch"
CONF_FILE_WRITE: Final = "file_write"
CONF_ALERTS: Final = "alerts"
# Alert defaults of the annex rooms (cellar, garage…): same shape as CONF_ALERTS, tuned once for every annex.
CONF_ANNEX_ALERTS: Final = "annex_alerts"
CONF_CONTROL: Final = "control"
# Seasonal targets (ADEME): too cold / too hot by season and room type, off by default (DEFAULT_SEASONAL).
CONF_SEASONAL: Final = "seasonal"
CONF_HEATING_FROM: Final = "heating_from"
CONF_HEATING_TO: Final = "heating_to"
CONF_TARGETS: Final = "targets"
SEASON_HEATING: Final = "heating"
SEASON_MID: Final = "mid_season"
SEASON_SUMMER: Final = "summer"
CONF_ROOMS: Final = "rooms"
# Outdoor places (garden, terrace…): their sensors give the outdoor temperature, air quality and noise.
CONF_OUTDOORS: Final = "outdoors"
# Adaptive lighting: brightness (and warmth) of the lights that are on, by time of day.
CONF_LIGHTING: Final = "lighting"

# Rooms.
CONF_NAME: Final = "name"
CONF_AREA: Final = "area"
# Room type: a living space (its own alert defaults) or an annex (cellar, garage, workshop…) with its own.
CONF_TYPE: Final = "type"
CONF_TEMPERATURE: Final = "temperature"
CONF_CO2: Final = "co2"
# Volatile organic compounds and formaldehyde (µg/m³): air quality sensors of the room.
CONF_TVOC: Final = "tvoc"
CONF_HCHO: Final = "hcho"
CONF_HUMIDITY: Final = "humidity"
CONF_NOISE: Final = "noise"
CONF_OPENINGS: Final = "openings"
CONF_CLIMATE: Final = "climate"
CONF_FANS: Final = "fans"
CONF_PURIFIERS: Final = "purifiers"
CONF_DEHUMIDIFIERS: Final = "dehumidifiers"
# Heaters: thermostats, pilot wire radiators, pellet stoves (climate entities), or a plain heater on a smart plug
# (switch entity), driven on/off as a thermostat around the mode's setpoint.
CONF_HEATING: Final = "heating"
# Temperature of the coldest wall or window of a room (condensation risk); estimated from the outdoor one when unset.
CONF_SURFACE_TEMPERATURE: Final = "surface_temperature"
# Covers: roller shutters, blinds, curtains and awnings (cover entities), closed for solar protection.
CONF_COVERS: Final = "covers"
# Device families, each controlled or left alone with its own switch (under the device control one).
FAMILIES: Final = ("climate", "fans", "purifiers", "dehumidifiers", "heating", "covers")
CONF_ENTITY_ID: Final = "entity_id"
CONF_AIR_QUALITY: Final = "air_quality"
# Indoor air of a room: fine particles (µg/m³), from an air purifier or a monitor.
CONF_PM25: Final = "pm25"
CONF_PM10: Final = "pm10"
# The ppm and ppb readings of the VOC and formaldehyde sensors, in µg/m³ per ppb (toluene equivalent for the TVOC,
# at 25 °C).
GAS_PPB: Final[dict[str, float]] = {CONF_TVOC: 3.76, CONF_HCHO: 1.23}
CONF_LIGHTS: Final = "lights"

# Lighting settings.
CONF_DAY: Final = "day"
CONF_EVENING: Final = "evening"
CONF_NIGHT: Final = "night"
CONF_WARMTH: Final = "warmth"
CONF_DAY_KELVIN: Final = "day_kelvin"
CONF_EVENING_KELVIN: Final = "evening_kelvin"
CONF_NIGHT_KELVIN: Final = "night_kelvin"
CONF_TRANSITION: Final = "transition"
CONF_NIGHT_ONLY: Final = "night_only"
CONF_MORNING: Final = "morning"
CONF_MORNING_KELVIN: Final = "morning_kelvin"
CONF_MORNING_END: Final = "morning_end"
CONF_QUIET_MORNING: Final = "quiet_morning"
CONF_NAP: Final = "nap"
CONF_NAP_KELVIN: Final = "nap_kelvin"
# Nap slots of a room: start, end and optionally the days (mon … sun).
CONF_NAPS: Final = "naps"
CONF_DAYS: Final = "days"
WEEKDAYS: Final = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
# Lights on presence of a room: moved to House Rules in 2.0 (its import reads them); a repair proposes the migration.
CONF_PRESENCE_LIGHTS: Final = "presence"
ISSUE_PRESENCE_MOVED: Final = "presence_moved"
# Repairs: entities of the configuration that no longer exist (fixable: removed from it), sensors gone quiet.
ISSUE_MISSING_ENTITIES: Final = "missing_entities"
ISSUE_STALE_SENSORS: Final = "stale_sensors"
# Devices that never confirmed a command after it was sent again confirm_tries times.
ISSUE_UNRESPONSIVE: Final = "unresponsive_devices"
HOUSE_RULES_URL: Final = "https://github.com/juju35/ha-house-rules"

# Alert settings.
CONF_ENABLED: Final = "enabled"
CONF_THRESHOLD: Final = "threshold"
CONF_HYSTERESIS: Final = "hysteresis"
CONF_DELAY: Final = "delay"
CONF_SEVERITY: Final = "severity"
CONF_ESCALATION: Final = "escalation"
CONF_MIN_OUTDOOR: Final = "min_outdoor"
CONF_MAX_OUTDOOR: Final = "max_outdoor"
CONF_MIN_INDOOR: Final = "min_indoor"
CONF_MAX_NOISE: Final = "max_outdoor_noise"
CONF_MAX_AIR: Final = "max_outdoor_air"
# Polluted air: the PM10 and air quality index thresholds (the PM2.5 one is `threshold`).
CONF_PM10_THRESHOLD: Final = "pm10_threshold"
CONF_PM10_HYSTERESIS: Final = "pm10_hysteresis"
CONF_AQI_THRESHOLD: Final = "aqi_threshold"
CONF_AQI_HYSTERESIS: Final = "aqi_hysteresis"

# Control settings.
CONF_START: Final = "start"
CONF_END: Final = "end"
CONF_MANUAL_OVERRIDE: Final = "manual_override"
CONF_SUPPRESS_HANDLED: Final = "suppress_when_handled"
CONF_COOL_ABOVE: Final = "cool_above"
CONF_OFF_BELOW: Final = "off_below"
CONF_ON_ABOVE: Final = "on_above"
CONF_SETPOINT: Final = "setpoint"
CONF_FAN_MODE: Final = "fan_mode"
CONF_CLOSED_FOR: Final = "closed_for"
CONF_OFF_ON_OPEN: Final = "off_on_open"
CONF_PERCENTAGE: Final = "percentage"
CONF_PRESET: Final = "preset"
CONF_OPEN_PERCENTAGE: Final = "open_percentage"
CONF_OPEN_PRESET: Final = "open_preset"
CONF_OFF_PRESET: Final = "off_preset"
CONF_CLOSED_PRESET: Final = "closed_preset"
CONF_MODE_SELECT: Final = "mode_select"
CONF_OPEN_MODE: Final = "open_mode"
CONF_CLOSED_MODE: Final = "closed_mode"
CONF_KEEP_ON: Final = "keep_on"
# Quiet night: devices quieter between night_start and night_end.
CONF_NIGHT_START: Final = "night_start"
CONF_NIGHT_END: Final = "night_end"
CONF_NIGHT_FAN_MODE: Final = "night_fan_mode"
CONF_NIGHT_PERCENTAGE: Final = "night_percentage"
CONF_NIGHT_PRESET: Final = "night_preset"
CONF_NIGHT_MODE: Final = "night_mode"
# Indicator light or display of a device, off in its hours; time a device goes back to its normal state.
CONF_DISPLAY: Final = "display"
CONF_DISPLAY_OFF: Final = "display_off"
CONF_DISPLAY_ON: Final = "display_on"
CONF_RESET_AT: Final = "reset_at"
DISPLAY_DOMAINS: Final = ("light", "switch", "number", "select")
# Dehumidifiers: on from on_above (%), off below off_below, their mode by day / at night / for a boost.
CONF_MODE: Final = "mode"
CONF_BOOST_MODE: Final = "boost_mode"
CONF_NIGHT_OFF: Final = "night_off"
CONF_TARGET_HUMIDITY: Final = "target_humidity"
# Water tank full sensor (binary_sensor): an alert, the device left alone until emptied.
CONF_TANK: Final = "tank"
# Wait this long for the windows to be opened before drying, while airing would dry the room.
CONF_PREFER_AIRING: Final = "prefer_airing"
CONF_AIRING_WAIT: Final = "airing_wait"
# Shower: humidity up by shower_rise points within SHOWER_WINDOW minutes boosts the dehumidifiers (and the fans that
# have a shower speed or preset) for shower_boost minutes.
CONF_SHOWER_RISE: Final = "shower_rise"
CONF_SHOWER_BOOST: Final = "shower_boost"
# A device also serving other rooms (their ids): driven by the one that needs it most.
CONF_SERVES: Final = "serves"
# Device safety: off for rest_time minutes after max_runtime minutes on in a row (0: no limit); a command sent again
# until the device shows it applied, confirm_tries times at most (0: never).
CONF_MAX_RUNTIME: Final = "max_runtime"
CONF_REST_TIME: Final = "rest_time"
CONF_CONFIRM_TRIES: Final = "confirm_tries"
# Simulation: decided as usual, nothing sent; off by itself after this many minutes (0: until turned off).
CONF_SIMULATION_MINUTES: Final = "simulation_minutes"
# The home's central heating (a valve, a boiler relay or a circulator, as a switch): on while a heater heats.
CONF_CENTRAL_HEATING: Final = "central_heating"
CONF_OFF_DELAY: Final = "off_delay"
CONF_SHOWER_PERCENTAGE: Final = "shower_percentage"
CONF_SHOWER_PRESET: Final = "shower_preset"
# Heating: setpoints by mode, the preset that stands for each mode (pilot wire), the schedule (on: comfort, off: eco).
CONF_COMFORT: Final = "comfort"
CONF_ECO: Final = "eco"
CONF_FROST: Final = "frost"
CONF_AWAY: Final = "away"
CONF_COMFORT_PRESET: Final = "comfort_preset"
CONF_ECO_PRESET: Final = "eco_preset"
CONF_FROST_PRESET: Final = "frost_preset"
CONF_AWAY_PRESET: Final = "away_preset"
CONF_SCHEDULE: Final = "schedule"
# The mode outside the schedule's slots: eco, or frost protection (a room unused then, a guest room heated only
# while its boolean is on).
CONF_SCHEDULE_OFF: Final = "schedule_off"
SCHEDULE_OFF_MODES: Final = ("eco", "frost")
# Air conditioners on a program (#190): cool, heat (a reversible unit) or both (heat in the heating season, cool the
# rest of the year); comfort in the schedule's slots, eco (or off) outside them, while nobody is home (away) or once
# the room's presence sensor has seen nobody for vacant_after minutes. Eco: the cooling setpoint and thresholds raised
# to eco_setpoint, the heating setpoint lowered to heat_eco.
CONF_ECO_SETPOINT: Final = "eco_setpoint"
CONF_HEAT_COMFORT: Final = "heat_comfort"
CONF_HEAT_ECO: Final = "heat_eco"
CONF_VACANT_AFTER: Final = "vacant_after"
# Cooling on the solar surplus (#234): its entity (W, or on / off), from how much, for how long, and the forecast high
# of the days it starts on.
CONF_SURPLUS: Final = "surplus"
CONF_MIN_SURPLUS: Final = "min_surplus"
CONF_SURPLUS_FOR: Final = "surplus_for"
CONF_MIN_FORECAST: Final = "min_forecast"
AC_MODE_COOL: Final = "cool"
AC_MODE_HEAT: Final = "heat"
AC_MODE_BOTH: Final = "both"
AC_MODES: Final = (AC_MODE_COOL, AC_MODE_HEAT, AC_MODE_BOTH)
AC_LEVEL_COMFORT: Final = "comfort"
AC_LEVEL_ECO: Final = "eco"
AC_LEVEL_OFF: Final = "off"
AC_LOW_LEVELS: Final = (AC_LEVEL_ECO, AC_LEVEL_OFF)
# Start comfort early, from the room's learnt warm-up rate, at most preheat_max minutes before the schedule.
CONF_PREHEAT: Final = "preheat"
CONF_PREHEAT_MAX: Final = "preheat_max"
# EDF Tempo: today's and tomorrow's colour sensors; setpoints lowered on red (and white) days, a little higher in the
# off-peak hours before a red day.
CONF_TEMPO: Final = "tempo"
CONF_TEMPO_TOMORROW: Final = "tempo_tomorrow"
CONF_TEMPO_RED: Final = "tempo_red"
CONF_TEMPO_WHITE: Final = "tempo_white"
CONF_TEMPO_PREHEAT: Final = "tempo_preheat"
# Off-peak hours: an on/off entity, else from offpeak_start to offpeak_end.
CONF_OFFPEAK: Final = "offpeak"
CONF_OFFPEAK_START: Final = "offpeak_start"
CONF_OFFPEAK_END: Final = "offpeak_end"
# Pellet stove: the main heat source, its pellet level sensor (%).
CONF_STOVE: Final = "stove"
CONF_PELLETS: Final = "pellets"
# A backup heater: kept at eco while a stove heats (and on red Tempo days), unless the room is backup_margin below
# comfort.
CONF_BACKUP: Final = "backup"
CONF_BACKUP_MARGIN: Final = "backup_margin"
# Heating that doesn't warm the room for fault_after minutes: a fault alert.
CONF_FAULT_AFTER: Final = "fault_after"
# The away setpoint this many minutes after the last departure (#233).
CONF_AWAY_AFTER: Final = "away_after"
# A heater on a smart plug: turned off at the setpoint, back on below it minus the hysteresis; its power sensor tells
# whether it really heats (above SWITCH_HEATER_POWER watts).
CONF_POWER: Final = "power"
SWITCH_HEATER_POWER: Final = 5.0
# Covers: the solar protection position (None: closed, deployed for an awning) and the one with an opening open behind
# it (None: doesn't move then); the facade it faces (or an azimuth range) the sun must be in; outdoor thresholds to
# close and reopen, an optional room one; sun elevation, illuminance (lux) and wind (an awning retracted) sensors;
# a presence entity that holds it while someone is in the room.
CONF_POSITION: Final = "position"
CONF_OPEN_POSITION: Final = "open_position"
CONF_FACING: Final = "facing"
CONF_AZIMUTH: Final = "azimuth"
CONF_CLOSE_ABOVE: Final = "close_above"
CONF_OPEN_BELOW: Final = "open_below"
CONF_ROOM_ABOVE: Final = "room_above"
CONF_MIN_ELEVATION: Final = "min_elevation"
CONF_ILLUMINANCE: Final = "illuminance"
CONF_MIN_ILLUMINANCE: Final = "min_illuminance"
CONF_WIND: Final = "wind"
CONF_MAX_WIND: Final = "max_wind"
# Covers: the positions Smart Comfort keeps them within (plants on the sill, an airing gap), glare zones (YAML: azimuth
# range, highest sun elevation, position), the winter mode (auto, on, off) and its hard cold, preventive closing on a
# hot day (minutes before the sun reaches the facade), sunshine from a solar production sensor (W), and the weather
# lock: entities whose warning moves the covers to their lock_position and holds them.
CONF_MIN_POSITION: Final = "min_position"
CONF_MAX_POSITION: Final = "max_position"
CONF_GLARE: Final = "glare"
CONF_MAX_ELEVATION: Final = "max_elevation"
CONF_WINTER: Final = "winter"
CONF_FROST_BELOW: Final = "frost_below"
CONF_PREVENTIVE: Final = "preventive"
# The hours a cover may move in (#235).
CONF_NOT_BEFORE: Final = "not_before"
CONF_NOT_AFTER: Final = "not_after"
# Closed at sunset and opened in the morning, all year; which way Smart Comfort may move it (#235).
CONF_CLOSE_AT_NIGHT: Final = "close_at_night"
CONF_DIRECTION: Final = "direction"
DIRECTION_BOTH: Final = "both"
DIRECTION_CLOSE: Final = "close"
DIRECTION_OPEN: Final = "open"
DIRECTIONS: Final = (DIRECTION_BOTH, DIRECTION_CLOSE, DIRECTION_OPEN)
CONF_SOLAR: Final = "solar"
CONF_MIN_SOLAR: Final = "min_solar"
CONF_LOCK: Final = "lock"
CONF_LOCK_POSITION: Final = "lock_position"
WINTER_AUTO: Final = "auto"
WINTER_ON: Final = "on"
WINTER_OFF: Final = "off"
WINTER_MODES: Final = (WINTER_OFF, WINTER_AUTO, WINTER_ON)
# Winter in auto: the heating season of the seasonal targets, else a day (its forecast high, else the outdoor
# temperature) below this.
WINTER_BELOW: Final = 12.0
# States of a weather lock entity that lock the covers (a boolean on, an orange or red warning level).
LOCK_STATES: Final = frozenset({"on", "true", "orange", "red", "rouge", "3", "4"})
# Air conditioners and fans: wait this long for the covers closing for the sun before starting.
CONF_WAIT_COVERS: Final = "wait_covers"
# Facades: the sun's azimuth (degrees) at their centre; a cover facing one shades while the sun is within
# FACING_HALF_WIDTH of it.
FACINGS: Final[dict[str, float]] = {
    "north": 0.0,
    "northeast": 45.0,
    "east": 90.0,
    "southeast": 135.0,
    "south": 180.0,
    "southwest": 225.0,
    "west": 270.0,
    "northwest": 315.0,
}
FACING_HALF_WIDTH: Final = 67.5
# Cover device classes discovered and driven (garage doors, gates, doors, windows and dampers left out).
COVER_CLASSES: Final = ("shutter", "blind", "curtain", "shade", "awning")

# Alert kinds, in display order.
KIND_TOO_HOT: Final = "too_hot"
KIND_TOO_COLD: Final = "too_cold"
KIND_VENTILATE: Final = "ventilate"
KIND_CLOSE_WINDOWS: Final = "close_windows"
KIND_WINDOW_OPEN_COLD: Final = "window_open_cold"
KIND_CO2: Final = "co2_high"
# Volatile organic compounds and formaldehyde above their threshold (µg/m³).
KIND_TVOC: Final = "tvoc_high"
KIND_HCHO: Final = "hcho_high"
KIND_HUMIDITY: Final = "humidity_high"
KIND_NOISE: Final = "noise_high"
KIND_NOISY_OUTSIDE: Final = "noisy_outside"
KIND_BAD_AIR_OUTSIDE: Final = "bad_air_outside"
KIND_POLLUTED: Final = "polluted_air"
KIND_CONDENSATION: Final = "condensation_risk"
KIND_AIR_TO_DRY: Final = "air_to_dry"
KIND_TANK_FULL: Final = "tank_full"
KIND_HEATING_FAULT: Final = "heating_fault"
KIND_PELLETS_LOW: Final = "pellets_low"
# A window opened to air out CO₂ that is back to its target while it is cold outdoors: it can be closed.
KIND_CAN_CLOSE: Final = "can_close"
KINDS: Final = (
    KIND_TOO_HOT,
    KIND_CLOSE_WINDOWS,
    KIND_VENTILATE,
    KIND_TOO_COLD,
    KIND_WINDOW_OPEN_COLD,
    KIND_CAN_CLOSE,
    KIND_CO2,
    KIND_TVOC,
    KIND_HCHO,
    KIND_POLLUTED,
    KIND_HUMIDITY,
    KIND_CONDENSATION,
    KIND_AIR_TO_DRY,
    KIND_TANK_FULL,
    KIND_HEATING_FAULT,
    KIND_PELLETS_LOW,
    KIND_NOISE,
    KIND_NOISY_OUTSIDE,
    KIND_BAD_AIR_OUTSIDE,
)

SEVERITY_INFO: Final = "info"
SEVERITY_WARNING: Final = "warning"
SEVERITY_CRITICAL: Final = "critical"
SEVERITIES: Final = (SEVERITY_INFO, SEVERITY_WARNING, SEVERITY_CRITICAL)

# Room types: a living space (the default), or an annex (cellar, garage, workshop…) with its own alert defaults.
ROOM_TYPE_LIVING: Final = "living_space"
ROOM_TYPE_ANNEX: Final = "annex"
# Bedrooms and bathrooms: living spaces (same alert defaults), with their own seasonal targets (CONF_SEASONAL).
ROOM_TYPE_BEDROOM: Final = "bedroom"
ROOM_TYPE_BATHROOM: Final = "bathroom"
ROOM_TYPES: Final = (ROOM_TYPE_LIVING, ROOM_TYPE_BEDROOM, ROOM_TYPE_BATHROOM, ROOM_TYPE_ANNEX)

AGGREGATES: Final = ("min", "max", "mean")
# Household mode (select entity): automatic from the presence and vacation entities, or forced.
MODE_AUTO: Final = "auto"
MODE_HOME: Final = "home"
MODE_AWAY_HOUSEHOLD: Final = "away"
MODE_VACATION: Final = "vacation"
MODE_GUESTS: Final = "guests"
HOUSEHOLD_MODES: Final = (MODE_AUTO, MODE_HOME, MODE_AWAY_HOUSEHOLD, MODE_VACATION, MODE_GUESTS)
# Who the dashboards' top bar is hidden for (smart-comfort-header.js, loaded on every page).
HIDE_HEADER_MODES: Final = ("off", "everyone", "non_admins")
# The panel's header on phones: "normal" (90 px) or "tall" (118 px, the scene under the title)
PHONE_HEADERS: Final = ("normal", "tall")
# The home drawn in the panel's Climate tab.
HOUSES: Final = ("juju35", "country", "chalet", "coastal", "modern", "apartment", "cabin")
# What a room is drawn as there, when picked rather than told by its name (rooms[].illustration).
ILLUSTRATIONS: Final = (
    "living",
    "lounge",
    "open_plan",
    "kitchen",
    "dining",
    "office",
    "games",
    "cinema",
    "gym",
    "bedroom",
    "baby",
    "kids",
    "teen",
    "guest",
    "bathroom",
    "toilet",
    "laundry",
    "hall",
    "corridor",
    "garage",
    "workshop",
    "cellar",
    "attic",
    "facade",
    "garden",
    "pool",
    "terrace",
    "balcony",
    "veranda",
)

# Defaults. Durations are minutes.
DEFAULT_DIGEST_WINDOW: Final = 5
DEFAULT_STARTUP_GRACE: Final = 10
DEFAULT_REMINDER: Final = 0
DEFAULT_CRITICAL_REMINDERS: Final = (15, 30, 60)
DEFAULT_FLOOD_COUNT: Final = 5
DEFAULT_FLOOD_MINUTES: Final = 30
# A flood summary goes out at the latest this long after the flood started, even if the room is still restless.
FLOOD_SUMMARY_AFTER: Final = 120
DEFAULT_HOUSEHOLD_ROOMS: Final = 3
DEFAULT_GUEST_MARGIN: Final = 1.0
DEFAULT_BRIEFING_DETAIL: Final = "normal"
BRIEFING_DETAILS: Final = ("summary", "normal", "detailed")
# Forecast high (°C) under which a day is cold, cool, mild, hot; very hot above the last one.
DEFAULT_DAY_CUTOFFS: Final = (7.0, 15.0, 24.0, 30.0)
DEFAULT_TARIFF_EXPENSIVE: Final = ("hp", "heures_pleines", "peak", "on_peak", "rouge", "red", "rouge_hp", "hp_rouge")
DEFAULT_TARIFF_REDUCE: Final = 1.5
DEFAULT_TARIFF_COOL: Final = 1.0
DEFAULT_PRECOOL_MARGIN: Final = 1.0
DEFAULT_SNOOZE: Final = 240
DEFAULT_MANUAL_OVERRIDE: Final = 60
DEFAULT_STALE_AFTER: Final = 240
# Pause and boost of the device control (actions): their default length.
DEFAULT_HOLD: Final = 60
DEFAULT_CRITICAL_VOLUME: Final = 0.5
DEFAULT_TAG: Final = "smart_comfort"
MAX_MINUTES: Final = 1440

DEFAULT_ALERTS: Final[dict[str, dict]] = {
    # Room above the threshold.
    KIND_TOO_HOT: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 27.0,
        CONF_HYSTERESIS: 0.5,
        CONF_DELAY: 15,
        CONF_SEVERITY: SEVERITY_WARNING,
        CONF_ESCALATION: 1.0,
    },
    # Room below the threshold.
    KIND_TOO_COLD: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 17.0,
        CONF_HYSTERESIS: 0.5,
        CONF_DELAY: 15,
        CONF_SEVERITY: SEVERITY_WARNING,
        CONF_ESCALATION: 1.0,
    },
    # Room warm (threshold) and warmer than outside by the margin, openings closed: open them.
    KIND_VENTILATE: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 2.0,
        CONF_MIN_INDOOR: 24.0,
        # Not suggested while the outdoor noise is above this (with an outdoor noise sensor).
        CONF_MAX_NOISE: 65.0,
        # Nor while the outdoor air quality is worse than this level (1 good … 6 extremely poor).
        CONF_MAX_AIR: 3.0,
        CONF_HYSTERESIS: 0.5,
        CONF_DELAY: 15,
        CONF_SEVERITY: SEVERITY_INFO,
        CONF_ESCALATION: 2.0,
    },
    # Opening open while outside is warmer than the room by the margin, and at least min_outdoor.
    KIND_CLOSE_WINDOWS: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 0.5,
        CONF_MIN_OUTDOOR: 25.0,
        CONF_HYSTERESIS: 0.3,
        CONF_DELAY: 5,
        CONF_SEVERITY: SEVERITY_WARNING,
        CONF_ESCALATION: 2.0,
    },
    # Opening open for the delay while outside is at most max_outdoor.
    KIND_WINDOW_OPEN_COLD: {
        CONF_ENABLED: False,
        CONF_MAX_OUTDOOR: 12.0,
        CONF_HYSTERESIS: 0.5,
        CONF_DELAY: 20,
        CONF_SEVERITY: SEVERITY_INFO,
        CONF_ESCALATION: 0,
    },
    # Opened while CO₂ was above the threshold (ppm), now back to it, outside at most max_outdoor: close it.
    KIND_CAN_CLOSE: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 800.0,
        CONF_MAX_OUTDOOR: 15.0,
        CONF_HYSTERESIS: 50.0,
        CONF_DELAY: 0,
        CONF_SEVERITY: SEVERITY_INFO,
        CONF_ESCALATION: 0,
    },
    KIND_CO2: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 1200.0,
        CONF_HYSTERESIS: 150.0,
        CONF_DELAY: 10,
        CONF_SEVERITY: SEVERITY_INFO,
        CONF_ESCALATION: 400.0,
    },
    # Volatile organic compounds (µg/m³) above the threshold: the German UBA's RW I, where airing is recommended.
    KIND_TVOC: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 1000.0,
        CONF_HYSTERESIS: 150.0,
        CONF_DELAY: 10,
        CONF_SEVERITY: SEVERITY_WARNING,
        CONF_ESCALATION: 500.0,
    },
    # Formaldehyde (µg/m³) above the threshold: the WHO's 30-minute guideline.
    KIND_HCHO: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 100.0,
        CONF_HYSTERESIS: 20.0,
        CONF_DELAY: 10,
        CONF_SEVERITY: SEVERITY_WARNING,
        CONF_ESCALATION: 50.0,
    },
    # Polluted indoor air: PM2.5 above the threshold (µg/m³), or PM10 above its own, or the air quality index of
    # the room worse than its level (1 good … 6 extremely poor; US AQI by its bands).
    KIND_POLLUTED: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 25.0,
        CONF_HYSTERESIS: 10.0,
        CONF_PM10_THRESHOLD: 50.0,
        CONF_PM10_HYSTERESIS: 20.0,
        CONF_AQI_THRESHOLD: 3.0,
        CONF_AQI_HYSTERESIS: 1.0,
        CONF_DELAY: 10,
        CONF_SEVERITY: SEVERITY_WARNING,
        CONF_ESCALATION: 25.0,
    },
    KIND_HUMIDITY: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 70.0,
        CONF_HYSTERESIS: 5.0,
        CONF_DELAY: 15,
        CONF_SEVERITY: SEVERITY_INFO,
        CONF_ESCALATION: 10.0,
    },
    # Condensation (mould) risk: the coldest surface less than the threshold (°C) above the dew point of the room's air.
    KIND_CONDENSATION: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 2.0,
        CONF_HYSTERESIS: 0.5,
        CONF_DELAY: 30,
        CONF_SEVERITY: SEVERITY_INFO,
        CONF_ESCALATION: 1.0,
    },
    # A damp room (high humidity or condensation risk) whose windows are closed while the outdoor air holds at least
    # the threshold (g/m³) less water: open them rather than run a dehumidifier. Not when colder than min_outdoor
    # outdoors, nor noisy or polluted outside.
    KIND_AIR_TO_DRY: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 2.0,
        # Colder air is nearly always drier: below this, opening would mostly cool the room.
        CONF_MIN_OUTDOOR: 5.0,
        CONF_MAX_NOISE: 65.0,
        CONF_MAX_AIR: 3.0,
        CONF_HYSTERESIS: 0.5,
        CONF_DELAY: 0,
        CONF_SEVERITY: SEVERITY_INFO,
        CONF_ESCALATION: 0,
    },
    # A dehumidifier's water tank is full.
    KIND_TANK_FULL: {
        CONF_ENABLED: True,
        CONF_DELAY: 0,
        CONF_SEVERITY: SEVERITY_WARNING,
        CONF_ESCALATION: 0,
    },
    # Heating on (by Smart Comfort) that doesn't warm the room (control heating.fault_after).
    KIND_HEATING_FAULT: {
        CONF_ENABLED: True,
        CONF_DELAY: 0,
        CONF_SEVERITY: SEVERITY_WARNING,
        CONF_ESCALATION: 0,
    },
    # Pellet level of a stove below the threshold (%).
    KIND_PELLETS_LOW: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 20.0,
        CONF_HYSTERESIS: 5.0,
        CONF_DELAY: 0,
        CONF_SEVERITY: SEVERITY_WARNING,
        CONF_ESCALATION: 10.0,
    },
    # Room noise level above the threshold (sound pressure sensor, dB).
    KIND_NOISE: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 60.0,
        CONF_HYSTERESIS: 5.0,
        CONF_DELAY: 10,
        CONF_SEVERITY: SEVERITY_INFO,
        CONF_ESCALATION: 10.0,
    },
    # Opening open while the outdoor noise is above the threshold: close it.
    KIND_NOISY_OUTSIDE: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 65.0,
        CONF_HYSTERESIS: 5.0,
        CONF_DELAY: 5,
        CONF_SEVERITY: SEVERITY_INFO,
        CONF_ESCALATION: 10.0,
    },
    # Opening open while the outdoor air quality is worse than the threshold level (1 good … 6 extremely poor).
    KIND_BAD_AIR_OUTSIDE: {
        CONF_ENABLED: True,
        CONF_THRESHOLD: 3.0,
        CONF_HYSTERESIS: 0.5,
        CONF_DELAY: 5,
        CONF_SEVERITY: SEVERITY_INFO,
        CONF_ESCALATION: 1.0,
    },
}

# Alert defaults of the annex rooms (cellar, garage, workshop, laundry, attic…): the living-space defaults with the
# comfort alerts off and only the ones that matter in an unlived space left on — frost (too cold at 5 °C) and mould
# (high humidity at 80 %), plus polluted air. Each annex can still be tuned once for all of them, or overridden room
# by room. Same fields as DEFAULT_ALERTS, so the form and the merge stay in step.
_ANNEX_OVERRIDES: Final[dict[str, dict]] = {
    KIND_TOO_HOT: {CONF_ENABLED: False},
    KIND_TOO_COLD: {CONF_THRESHOLD: 5.0},
    KIND_VENTILATE: {CONF_ENABLED: False},
    KIND_CLOSE_WINDOWS: {CONF_ENABLED: False},
    KIND_WINDOW_OPEN_COLD: {CONF_ENABLED: False},
    KIND_CAN_CLOSE: {CONF_ENABLED: False},
    KIND_CO2: {CONF_ENABLED: False},
    KIND_TVOC: {CONF_ENABLED: False},
    KIND_HCHO: {CONF_ENABLED: False},
    KIND_HUMIDITY: {CONF_THRESHOLD: 80.0},
    KIND_NOISE: {CONF_ENABLED: False},
    KIND_NOISY_OUTSIDE: {CONF_ENABLED: False},
    KIND_BAD_AIR_OUTSIDE: {CONF_ENABLED: False},
    # Polluted air stays on with the living-space defaults.
}
DEFAULT_ANNEX_ALERTS: Final[dict[str, dict]] = {
    kind: {**DEFAULT_ALERTS[kind], **_ANNEX_OVERRIDES.get(kind, {})} for kind in KINDS
}

# Seasonal targets, after the ADEME's guidance: 19 °C in living spaces, 16 °C in bedrooms, 22 °C in a bathroom in use
# while heating (mid-season a little lower), no cooling below 26 °C. Too cold below the heating value in the heating
# season (heating_from to heating_to, month-day), the mid-season value the rest of the year; too hot above the summer
# value. A threshold set on a room wins; a lower heating setpoint (eco while nobody is in) lowers it as for any room.
DEFAULT_SEASONAL: Final[dict] = {
    CONF_ENABLED: False,
    CONF_HEATING_FROM: "10-15",
    CONF_HEATING_TO: "04-15",
    CONF_TARGETS: {
        ROOM_TYPE_LIVING: {SEASON_HEATING: 19.0, SEASON_MID: 18.0, SEASON_SUMMER: 26.0},
        ROOM_TYPE_BEDROOM: {SEASON_HEATING: 16.0, SEASON_MID: 16.0, SEASON_SUMMER: 26.0},
        ROOM_TYPE_BATHROOM: {SEASON_HEATING: 22.0, SEASON_MID: 20.0, SEASON_SUMMER: 27.0},
        ROOM_TYPE_ANNEX: {SEASON_HEATING: 5.0, SEASON_MID: None, SEASON_SUMMER: None},
    },
}

DEFAULT_CONTROL: Final[dict] = {
    CONF_ENABLED: True,
    # Window boosts (fans and purifiers at full speed when an opening is open) only in these hours.
    CONF_START: "09:00",
    CONF_END: "21:00",
    CONF_MANUAL_OVERRIDE: DEFAULT_MANUAL_OVERRIDE,
    CONF_SUPPRESS_HANDLED: True,
    # Quiet night: the night settings of each device apply in these hours, and no window boost.
    CONF_NIGHT_START: "22:00",
    CONF_NIGHT_END: "07:00",
    # Indicator lights and displays of the devices: off in these hours (the quiet night when unset).
    CONF_DISPLAY_OFF: None,
    CONF_DISPLAY_ON: None,
    CONF_CLIMATE: {
        CONF_COOL_ABOVE: 23.0,
        CONF_OFF_BELOW: 21.0,
        CONF_SETPOINT: 22.0,
        CONF_FAN_MODE: None,
        CONF_CLOSED_FOR: 2,
        CONF_OFF_ON_OPEN: 1,
        # No cooling while it is cooler than this outdoors (opening the windows does it): None, always.
        CONF_MIN_OUTDOOR: 18.0,
        CONF_NIGHT_FAN_MODE: None,
        CONF_WAIT_COVERS: 15,
        CONF_MAX_RUNTIME: 0,
        CONF_REST_TIME: 15,
        CONF_DISPLAY: None,
        CONF_RESET_AT: None,
        # Its program (#190): cool only unless set, no schedule (comfort all the time), nothing changed while away.
        CONF_MODE: AC_MODE_COOL,
        CONF_SCHEDULE: None,
        CONF_SCHEDULE_OFF: AC_LEVEL_ECO,
        CONF_ECO_SETPOINT: 27.0,
        CONF_HEAT_COMFORT: 21.0,
        CONF_HEAT_ECO: 18.0,
        CONF_AWAY: None,
        CONF_PRESENCE: None,
        CONF_VACANT_AFTER: 30,
        # Cools whatever the solar surplus and the forecast, unless set.
        CONF_SURPLUS: None,
        CONF_MIN_SURPLUS: 1500.0,
        CONF_SURPLUS_FOR: 10,
        CONF_MIN_FORECAST: None,
        # No heating while it is at least this warm outdoors (heat and both): None, never.
        CONF_MAX_OUTDOOR: 16.0,
    },
    CONF_FANS: {
        CONF_ON_ABOVE: 23.0,
        CONF_OFF_BELOW: 22.0,
        CONF_PERCENTAGE: 50,
        CONF_PRESET: None,
        CONF_OPEN_PERCENTAGE: 100,
        CONF_OPEN_PRESET: None,
        CONF_OFF_PRESET: None,
        CONF_NIGHT_PERCENTAGE: None,
        CONF_NIGHT_PRESET: None,
        CONF_SHOWER_PERCENTAGE: None,
        CONF_SHOWER_PRESET: None,
        CONF_WAIT_COVERS: 15,
        CONF_MAX_RUNTIME: 0,
        CONF_REST_TIME: 15,
        CONF_DISPLAY: None,
        CONF_RESET_AT: None,
    },
    # Humidity rise of a shower (points within SHOWER_WINDOW minutes; None: no detection) and the boost it gets.
    CONF_SHOWER_RISE: 10.0,
    CONF_SHOWER_BOOST: 30,
    # A command sent again (after CONFIRM_AFTER minutes) while the device doesn't show it, this many times at most.
    CONF_CONFIRM_TRIES: 3,
    CONF_SIMULATION_MINUTES: 240,
    # The central heating switch: on while a heater of a room heats, off once none has for off_delay minutes; a heater
    # without hvac_action heats while its room is below its setpoint minus the hysteresis (until it reaches it).
    CONF_CENTRAL_HEATING: {
        CONF_ENTITY_ID: None,
        CONF_OFF_DELAY: 5,
        CONF_HYSTERESIS: 0.5,
    },
    CONF_PURIFIERS: {
        CONF_OPEN_PERCENTAGE: 100,
        CONF_OPEN_PRESET: None,
        CONF_CLOSED_PRESET: None,
        CONF_MODE_SELECT: None,
        CONF_OPEN_MODE: None,
        CONF_CLOSED_MODE: None,
        CONF_KEEP_ON: False,
        CONF_NIGHT_PERCENTAGE: None,
        CONF_NIGHT_PRESET: None,
        CONF_NIGHT_MODE: None,
        CONF_DISPLAY: None,
        CONF_RESET_AT: None,
    },
    CONF_DEHUMIDIFIERS: {
        CONF_ON_ABOVE: 65.0,
        CONF_OFF_BELOW: 55.0,
        CONF_MODE: None,
        CONF_TARGET_HUMIDITY: None,
        CONF_BOOST_MODE: None,
        CONF_NIGHT_MODE: None,
        CONF_NIGHT_OFF: False,
        CONF_TANK: None,
        CONF_OFF_ON_OPEN: 5,
        CONF_PREFER_AIRING: True,
        CONF_AIRING_WAIT: 30,
        CONF_MAX_RUNTIME: 0,
        CONF_REST_TIME: 15,
        CONF_DISPLAY: None,
        CONF_RESET_AT: None,
    },
    CONF_HEATING: {
        CONF_COMFORT: 20.0,
        CONF_ECO: 17.0,
        CONF_FROST: 7.0,
        CONF_AWAY: 16.0,
        CONF_COMFORT_PRESET: None,
        CONF_ECO_PRESET: None,
        CONF_FROST_PRESET: None,
        CONF_AWAY_PRESET: None,
        CONF_SCHEDULE: None,
        CONF_SCHEDULE_OFF: "eco",
        # Frost protection when an opening stays open this long.
        CONF_OFF_ON_OPEN: 5,
        # Off while it is at least this warm outdoors (the heating season is over): None, never.
        CONF_MAX_OUTDOOR: 16.0,
        CONF_PREHEAT: True,
        CONF_PREHEAT_MAX: 120,
        CONF_TEMPO: None,
        CONF_TEMPO_TOMORROW: None,
        CONF_TEMPO_RED: 2.0,
        CONF_TEMPO_WHITE: 0.0,
        CONF_TEMPO_PREHEAT: 1.0,
        CONF_OFFPEAK: None,
        CONF_OFFPEAK_START: "22:00",
        CONF_OFFPEAK_END: "06:00",
        CONF_STOVE: False,
        CONF_PELLETS: None,
        CONF_BACKUP: False,
        CONF_BACKUP_MARGIN: 1.0,
        # Slow rooms (balanced radiators, underfloor heating) take hours: 90 minutes was a false alert (#231).
        CONF_FAULT_AFTER: 180,
        CONF_AWAY_AFTER: 0,
        # Heaters on a smart plug only (their power sensor is a per-device option).
        CONF_HYSTERESIS: 0.5,
        CONF_DISPLAY: None,
        CONF_RESET_AT: None,
    },
    CONF_COVERS: {
        CONF_POSITION: None,
        CONF_OPEN_POSITION: 50,
        CONF_FACING: None,
        CONF_AZIMUTH: None,
        CONF_OPENINGS: None,
        # Closed from close_above outdoors, or room_above in the room (None: the outdoor one only); reopened once
        # below open_below outdoors and below room_above minus the same gap in the room.
        CONF_CLOSE_ABOVE: 24.0,
        CONF_OPEN_BELOW: 23.0,
        CONF_ROOM_ABOVE: None,
        CONF_DELAY: 10,
        CONF_MIN_ELEVATION: 10.0,
        CONF_ILLUMINANCE: None,
        CONF_MIN_ILLUMINANCE: 20000.0,
        CONF_WIND: None,
        CONF_MAX_WIND: 40.0,
        CONF_PRESENCE: None,
        CONF_MIN_POSITION: None,
        CONF_MAX_POSITION: None,
        CONF_WINTER: WINTER_OFF,
        CONF_FROST_BELOW: 0.0,
        CONF_PREVENTIVE: 0,
        CONF_NOT_BEFORE: None,
        CONF_NOT_AFTER: None,
        CONF_CLOSE_AT_NIGHT: False,
        CONF_DIRECTION: DIRECTION_BOTH,
        CONF_SOLAR: None,
        CONF_MIN_SOLAR: 1000.0,
        CONF_LOCK: None,
        CONF_LOCK_POSITION: None,
    },
}

# Brightness (%) by time of day: day (sun up), evening (sun down), night (quiet night hours, control
# night_start/night_end); warmth in kelvin with the same steps, for the lights that support it.
DEFAULT_LIGHTING: Final[dict] = {
    CONF_ENABLED: True,
    CONF_DAY: 100,
    CONF_EVENING: 60,
    CONF_NIGHT: 15,
    CONF_WARMTH: True,
    CONF_DAY_KELVIN: 4000,
    CONF_EVENING_KELVIN: 2700,
    CONF_NIGHT_KELVIN: 2200,
    # Quiet morning of the rooms that have it (bedrooms): from the end of the night until morning_end.
    CONF_MORNING: 40,
    CONF_MORNING_KELVIN: 3000,
    CONF_MORNING_END: "09:30",
    CONF_QUIET_MORNING: False,
    # During the nap slots of a room.
    CONF_NAP: 15,
    CONF_NAP_KELVIN: 2200,
    # Seconds of the gradual changes (a light just turned on gets its brightness at once).
    CONF_TRANSITION: 120,
}
# Sun elevation (degrees) from which it is day, and under which it is evening; in between, a blend.
SUN_DAY: Final = 6.0
SUN_EVENING: Final = -6.0
# Smallest gap worth a command: brightness points, kelvin.
LIGHT_STEP: Final = 3
KELVIN_STEP: Final = 100

# Seconds.
EVALUATE_INTERVAL: Final = 30
DEBOUNCE: Final = 3
NOTIFY_TIMEOUT: Final = 20
SERVICE_TIMEOUT: Final = 15
KEEP_ON_DELAY: Final = 10
# Minutes over which a shower's humidity rise is measured.
SHOWER_WINDOW: Final = 10
# Warm-up rate (°C/h) of a room before one is learnt, and the bounds of a learnt one.
HEAT_RATE_DEFAULT: Final = 1.0
HEAT_RATE_MIN: Final = 0.2
HEAT_RATE_MAX: Final = 6.0
# Minutes an awning stays retracted after the wind dropped below max_wind.
WIND_HOLD: Final = 15
# Minutes after which an unavailable opening is left out of its room instead of blocking it.
OPENING_UNAVAILABLE: Final = 10
# Minutes before a failed device command is tried again, doubled at each new failure up to the maximum.
COMMAND_RETRY: Final = 5
COMMAND_RETRY_MAX: Final = 60
# Minutes a device has to show a command applied before it is sent again (confirm_tries).
CONFIRM_AFTER: Final = 3
# Minutes during which a device whose command failed gets no command at all (lights and displays included).
FAILURE_PAUSE: Final = 5
# Minutes before a clear that no phone got is tried again, doubled at each new failure; given up after CLEAR_RETRIES.
CLEAR_RETRY: Final = 1
CLEAR_RETRIES: Final = 6

STORAGE_VERSION: Final = 1
STORAGE_KEY: Final = DOMAIN

ACTION_SNOOZE: Final = "SMART_COMFORT_SNOOZE"
ACTION_ACK: Final = "SMART_COMFORT_ACK"

SERVICE_SNOOZE: Final = "snooze"
SERVICE_UNSNOOZE: Final = "unsnooze"
SERVICE_ACKNOWLEDGE: Final = "acknowledge"
SERVICE_NOTIFY_NOW: Final = "notify_now"
SERVICE_SEND_BRIEFING: Final = "send_briefing"
SERVICE_GET_CONFIG: Final = "get_config"
SERVICE_RELOAD: Final = "reload"
SERVICE_PAUSE_CONTROL: Final = "pause_control"
SERVICE_RESUME_CONTROL: Final = "resume_control"
SERVICE_BOOST: Final = "boost"
# The families a boost turns on (covers have no boost).
BOOST_FAMILIES: Final = ("climate", "fans", "purifiers", "dehumidifiers", "heating")

EVENT_NOTIFIED: Final = f"{DOMAIN}_notified"
EVENT_CONTROL: Final = f"{DOMAIN}_control"

PANEL_URL: Final = "smart-comfort"
PANEL_ICON: Final = "mdi:home-thermometer"
# Dispatched after every evaluation and setup/unload of the entry (configuration panel status).
SIGNAL_UPDATE: Final = f"{DOMAIN}_update"
# New activity entries (a list), for the panel and the activity card.
SIGNAL_ACTIVITY: Final = f"{DOMAIN}_activity"
ACTIVITY_SIZE: Final = 300
# Finished episodes kept for the calendar: at most this many, none older than HISTORY_DAYS.
HISTORY_SIZE: Final = 1000
HISTORY_DAYS: Final = 90

# Air quality services: their sensors are outdoor air quality indexes (some, like Atmo France's, without a device
# class). Listed in the panel's pickers too (src/smart-comfort-panel/form.js).
AIR_PLATFORMS = ("atmofrance", "waqi", "airvisual", "airly", "airnow", "google_air_quality")
