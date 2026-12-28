"""Validation of the YAML configuration and of the options. Defaults are applied by config.build_settings."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.helpers import config_validation as cv

from . import const as k
from .config import parse_time

MINUTES = vol.All(vol.Coerce(int), vol.Range(min=0, max=k.MAX_MINUTES))
NUMBER = vol.Coerce(float)
PERCENT = vol.All(vol.Coerce(int), vol.Range(min=0, max=100))
OPT_STR = vol.Any(None, cv.string)


def time_string(value: Any) -> str | None:
    """Validate "HH:MM[:SS]" and store it as a string (options must be JSON)."""
    if value in (None, ""):
        return None
    try:
        parsed = parse_time(value)
    except (TypeError, ValueError) as err:
        raise vol.Invalid(f"Invalid time: {value}") from err
    return parsed.strftime("%H:%M:%S") if parsed else None


def notify_service(value: Any) -> str:
    name = cv.string(value).strip().removeprefix("notify.")
    if not name:
        raise vol.Invalid("Empty notify action")
    return f"notify.{name}"


# Every device: its indicator light or display, and a time to go back to its normal state.
EQUIPMENT = {
    vol.Optional(k.CONF_DISPLAY): vol.Any(None, cv.entity_domain(list(k.DISPLAY_DOMAINS))),
    vol.Optional(k.CONF_RESET_AT): time_string,
}
# A device that also serves other rooms (their ids or names).
SERVES = {vol.Optional(k.CONF_SERVES): vol.Any(None, vol.All(cv.ensure_list, [cv.string]))}
# A device that runs on: its longest run in a row (0: no limit) and the rest after it, in minutes.
SAFETY = {
    vol.Optional(k.CONF_MAX_RUNTIME): MINUTES,
    vol.Optional(k.CONF_REST_TIME): MINUTES,
}

ALERT = vol.Schema(
    {
        vol.Optional(k.CONF_ENABLED): cv.boolean,
        vol.Optional(k.CONF_THRESHOLD): NUMBER,
        vol.Optional(k.CONF_HYSTERESIS): vol.All(NUMBER, vol.Range(min=0)),
        vol.Optional(k.CONF_DELAY): MINUTES,
        vol.Optional(k.CONF_SEVERITY): vol.In(k.SEVERITIES),
        vol.Optional(k.CONF_ESCALATION): vol.All(NUMBER, vol.Range(min=0)),
        vol.Optional(k.CONF_MIN_OUTDOOR): vol.Any(None, NUMBER),
        vol.Optional(k.CONF_MAX_OUTDOOR): vol.Any(None, NUMBER),
        vol.Optional(k.CONF_MIN_INDOOR): vol.Any(None, NUMBER),
        vol.Optional(k.CONF_MAX_NOISE): vol.Any(None, NUMBER),
        vol.Optional(k.CONF_MAX_AIR): vol.Any(None, NUMBER),
        vol.Optional(k.CONF_PM10_THRESHOLD): vol.Any(None, NUMBER),
        vol.Optional(k.CONF_PM10_HYSTERESIS): vol.All(NUMBER, vol.Range(min=0)),
        vol.Optional(k.CONF_AQI_THRESHOLD): vol.Any(None, NUMBER),
        vol.Optional(k.CONF_AQI_HYSTERESIS): vol.All(NUMBER, vol.Range(min=0)),
    }
)
ALERTS = vol.Schema({vol.Optional(kind): ALERT for kind in k.KINDS})


def _ac_level(value):
    """eco or off; YAML reads an unquoted off as false."""
    return vol.In(k.AC_LOW_LEVELS)(k.AC_LEVEL_OFF if value is False else value)


CLIMATE = {
    vol.Optional(k.CONF_MODE): vol.In(k.AC_MODES),
    vol.Optional(k.CONF_SCHEDULE): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_SCHEDULE_OFF): _ac_level,
    vol.Optional(k.CONF_ECO_SETPOINT): vol.All(NUMBER, vol.Range(min=0, max=35)),
    vol.Optional(k.CONF_HEAT_COMFORT): vol.All(NUMBER, vol.Range(min=0, max=35)),
    vol.Optional(k.CONF_HEAT_ECO): vol.All(NUMBER, vol.Range(min=0, max=35)),
    vol.Optional(k.CONF_AWAY): vol.Any(None, _ac_level),
    vol.Optional(k.CONF_PRESENCE): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_VACANT_AFTER): MINUTES,
    vol.Optional(k.CONF_SURPLUS): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_MIN_SURPLUS): vol.All(NUMBER, vol.Range(min=0)),
    vol.Optional(k.CONF_SURPLUS_FOR): MINUTES,
    vol.Optional(k.CONF_MIN_FORECAST): vol.Any(None, NUMBER),
    vol.Optional(k.CONF_MAX_OUTDOOR): vol.Any(None, NUMBER),
    vol.Optional(k.CONF_COOL_ABOVE): NUMBER,
    vol.Optional(k.CONF_OFF_BELOW): NUMBER,
    vol.Optional(k.CONF_SETPOINT): NUMBER,
    vol.Optional(k.CONF_FAN_MODE): OPT_STR,
    vol.Optional(k.CONF_CLOSED_FOR): MINUTES,
    vol.Optional(k.CONF_OFF_ON_OPEN): MINUTES,
    vol.Optional(k.CONF_MIN_OUTDOOR): vol.Any(None, NUMBER),
    vol.Optional(k.CONF_NIGHT_FAN_MODE): OPT_STR,
    vol.Optional(k.CONF_WAIT_COVERS): vol.Any(None, MINUTES),
    **SERVES,
    **SAFETY,
    **EQUIPMENT,
}
FAN = {
    vol.Optional(k.CONF_ON_ABOVE): vol.Any(None, NUMBER),
    vol.Optional(k.CONF_OFF_BELOW): vol.Any(None, NUMBER),
    vol.Optional(k.CONF_PERCENTAGE): vol.Any(None, PERCENT),
    vol.Optional(k.CONF_PRESET): OPT_STR,
    vol.Optional(k.CONF_OPEN_PERCENTAGE): vol.Any(None, PERCENT),
    vol.Optional(k.CONF_OPEN_PRESET): OPT_STR,
    vol.Optional(k.CONF_OFF_PRESET): OPT_STR,
    vol.Optional(k.CONF_NIGHT_PERCENTAGE): vol.Any(None, PERCENT),
    vol.Optional(k.CONF_NIGHT_PRESET): OPT_STR,
    vol.Optional(k.CONF_SHOWER_PERCENTAGE): vol.Any(None, PERCENT),
    vol.Optional(k.CONF_SHOWER_PRESET): OPT_STR,
    vol.Optional(k.CONF_WAIT_COVERS): vol.Any(None, MINUTES),
    **SERVES,
    **SAFETY,
    **EQUIPMENT,
}
PURIFIER = {
    vol.Optional(k.CONF_OPEN_PERCENTAGE): vol.Any(None, PERCENT),
    vol.Optional(k.CONF_OPEN_PRESET): OPT_STR,
    vol.Optional(k.CONF_CLOSED_PRESET): OPT_STR,
    vol.Optional(k.CONF_MODE_SELECT): vol.Any(None, cv.entity_domain("select")),
    vol.Optional(k.CONF_OPEN_MODE): OPT_STR,
    vol.Optional(k.CONF_CLOSED_MODE): OPT_STR,
    vol.Optional(k.CONF_KEEP_ON): cv.boolean,
    vol.Optional(k.CONF_NIGHT_PERCENTAGE): vol.Any(None, PERCENT),
    vol.Optional(k.CONF_NIGHT_PRESET): OPT_STR,
    vol.Optional(k.CONF_NIGHT_MODE): OPT_STR,
    **SERVES,
    **EQUIPMENT,
}
DEHUMIDIFIER = {
    vol.Optional(k.CONF_ON_ABOVE): vol.All(NUMBER, vol.Range(min=0, max=100)),
    vol.Optional(k.CONF_OFF_BELOW): vol.All(NUMBER, vol.Range(min=0, max=100)),
    vol.Optional(k.CONF_MODE): OPT_STR,
    vol.Optional(k.CONF_TARGET_HUMIDITY): vol.Any(None, PERCENT),
    vol.Optional(k.CONF_BOOST_MODE): OPT_STR,
    vol.Optional(k.CONF_NIGHT_MODE): OPT_STR,
    vol.Optional(k.CONF_NIGHT_OFF): cv.boolean,
    vol.Optional(k.CONF_TANK): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_OFF_ON_OPEN): MINUTES,
    vol.Optional(k.CONF_PREFER_AIRING): cv.boolean,
    vol.Optional(k.CONF_AIRING_WAIT): MINUTES,
    **SERVES,
    **SAFETY,
    **EQUIPMENT,
}
SETPOINT = vol.All(NUMBER, vol.Range(min=0, max=35))
HEATER = {
    vol.Optional(k.CONF_COMFORT): SETPOINT,
    vol.Optional(k.CONF_ECO): SETPOINT,
    vol.Optional(k.CONF_FROST): SETPOINT,
    vol.Optional(k.CONF_AWAY): SETPOINT,
    vol.Optional(k.CONF_COMFORT_PRESET): OPT_STR,
    vol.Optional(k.CONF_ECO_PRESET): OPT_STR,
    vol.Optional(k.CONF_FROST_PRESET): OPT_STR,
    vol.Optional(k.CONF_AWAY_PRESET): OPT_STR,
    vol.Optional(k.CONF_SCHEDULE): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_SCHEDULE_OFF): vol.In(k.SCHEDULE_OFF_MODES),
    vol.Optional(k.CONF_OFF_ON_OPEN): MINUTES,
    vol.Optional(k.CONF_MAX_OUTDOOR): vol.Any(None, NUMBER),
    vol.Optional(k.CONF_PREHEAT): cv.boolean,
    vol.Optional(k.CONF_PREHEAT_MAX): MINUTES,
    vol.Optional(k.CONF_TEMPO): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_TEMPO_TOMORROW): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_TEMPO_RED): vol.All(NUMBER, vol.Range(min=0, max=10)),
    vol.Optional(k.CONF_TEMPO_WHITE): vol.All(NUMBER, vol.Range(min=0, max=10)),
    vol.Optional(k.CONF_TEMPO_PREHEAT): vol.All(NUMBER, vol.Range(min=0, max=5)),
    vol.Optional(k.CONF_OFFPEAK): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_OFFPEAK_START): time_string,
    vol.Optional(k.CONF_OFFPEAK_END): time_string,
    vol.Optional(k.CONF_STOVE): cv.boolean,
    vol.Optional(k.CONF_PELLETS): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_BACKUP): cv.boolean,
    vol.Optional(k.CONF_BACKUP_MARGIN): vol.All(NUMBER, vol.Range(min=0, max=10)),
    vol.Optional(k.CONF_FAULT_AFTER): vol.All(MINUTES, vol.Range(min=10)),
    vol.Optional(k.CONF_AWAY_AFTER): MINUTES,
    # A heater on a smart plug: back on at the setpoint minus the hysteresis.
    vol.Optional(k.CONF_HYSTERESIS): vol.All(NUMBER, vol.Range(min=0, max=5)),
    **EQUIPMENT,
}
# A heater on a smart plug's own power sensor (W or kW): a device option, never a default.
HEATER_DEVICE = {**HEATER, vol.Optional(k.CONF_POWER): vol.Any(None, cv.entity_id)}
AZIMUTH = vol.All(NUMBER, vol.Range(min=0, max=360))
COVER = {
    vol.Optional(k.CONF_POSITION): vol.Any(None, PERCENT),
    vol.Optional(k.CONF_OPEN_POSITION): vol.Any(None, PERCENT),
    vol.Optional(k.CONF_FACING): vol.Any(None, vol.In(list(k.FACINGS))),
    vol.Optional(k.CONF_AZIMUTH): vol.Any(None, vol.All(vol.ExactSequence([AZIMUTH, AZIMUTH]), list)),
    vol.Optional(k.CONF_OPENINGS): vol.Any(None, cv.entity_ids),
    vol.Optional(k.CONF_CLOSE_ABOVE): vol.Any(None, NUMBER),
    vol.Optional(k.CONF_OPEN_BELOW): NUMBER,
    vol.Optional(k.CONF_ROOM_ABOVE): vol.Any(None, NUMBER),
    vol.Optional(k.CONF_DELAY): MINUTES,
    vol.Optional(k.CONF_MIN_ELEVATION): vol.All(NUMBER, vol.Range(min=-10, max=90)),
    vol.Optional(k.CONF_ILLUMINANCE): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_MIN_ILLUMINANCE): vol.All(NUMBER, vol.Range(min=0)),
    vol.Optional(k.CONF_WIND): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_MAX_WIND): vol.All(NUMBER, vol.Range(min=0)),
    vol.Optional(k.CONF_PRESENCE): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_MIN_POSITION): vol.Any(None, PERCENT),
    vol.Optional(k.CONF_MAX_POSITION): vol.Any(None, PERCENT),
    vol.Optional(k.CONF_GLARE): vol.Any(
        None,
        [
            vol.Schema(
                {
                    vol.Required(k.CONF_AZIMUTH): vol.All(vol.ExactSequence([AZIMUTH, AZIMUTH]), list),
                    vol.Optional(k.CONF_MAX_ELEVATION): vol.All(NUMBER, vol.Range(min=0, max=90)),
                    vol.Optional(k.CONF_POSITION): PERCENT,
                }
            )
        ],
    ),
    vol.Optional(k.CONF_WINTER): vol.In(k.WINTER_MODES),
    vol.Optional(k.CONF_FROST_BELOW): NUMBER,
    vol.Optional(k.CONF_PREVENTIVE): MINUTES,
    vol.Optional(k.CONF_NOT_BEFORE): vol.Any(None, time_string),
    vol.Optional(k.CONF_NOT_AFTER): vol.Any(None, time_string),
    vol.Optional(k.CONF_CLOSE_AT_NIGHT): cv.boolean,
    vol.Optional(k.CONF_DIRECTION): vol.In(k.DIRECTIONS),
    vol.Optional(k.CONF_SOLAR): vol.Any(None, cv.entity_id),
    vol.Optional(k.CONF_MIN_SOLAR): vol.All(NUMBER, vol.Range(min=0)),
    vol.Optional(k.CONF_LOCK): vol.Any(None, cv.entity_ids),
    vol.Optional(k.CONF_LOCK_POSITION): vol.Any(None, PERCENT),
}
DEVICE_SECTIONS = vol.Schema(
    {
        vol.Optional(k.CONF_CLIMATE): vol.Schema(CLIMATE),
        vol.Optional(k.CONF_FANS): vol.Schema(FAN),
        vol.Optional(k.CONF_PURIFIERS): vol.Schema(PURIFIER),
        vol.Optional(k.CONF_DEHUMIDIFIERS): vol.Schema(DEHUMIDIFIER),
        vol.Optional(k.CONF_HEATING): vol.Schema(HEATER),
        vol.Optional(k.CONF_COVERS): vol.Schema(COVER),
    }
)
CONTROL = DEVICE_SECTIONS.extend(
    {
        vol.Optional(k.CONF_ENABLED): cv.boolean,
        vol.Optional(k.CONF_START): time_string,
        vol.Optional(k.CONF_END): time_string,
        vol.Optional(k.CONF_MANUAL_OVERRIDE): MINUTES,
        vol.Optional(k.CONF_SUPPRESS_HANDLED): cv.boolean,
        vol.Optional(k.CONF_NIGHT_START): time_string,
        vol.Optional(k.CONF_NIGHT_END): time_string,
        vol.Optional(k.CONF_DISPLAY_OFF): time_string,
        vol.Optional(k.CONF_DISPLAY_ON): time_string,
        vol.Optional(k.CONF_SHOWER_RISE): vol.Any(None, vol.All(NUMBER, vol.Range(min=0, max=100))),
        vol.Optional(k.CONF_SHOWER_BOOST): MINUTES,
        vol.Optional(k.CONF_CONFIRM_TRIES): vol.All(vol.Coerce(int), vol.Range(min=0, max=10)),
        vol.Optional(k.CONF_SIMULATION_MINUTES): MINUTES,
        vol.Optional(k.CONF_CENTRAL_HEATING): vol.Schema(
            {
                vol.Optional(k.CONF_ENTITY_ID): vol.Any(None, cv.entity_domain(["switch", "input_boolean"])),
                vol.Optional(k.CONF_OFF_DELAY): MINUTES,
                vol.Optional(k.CONF_HYSTERESIS): vol.All(NUMBER, vol.Range(min=0, max=5)),
            }
        ),
    }
)


def _devices(domain: str | list[str], extra: dict) -> vol.All:
    item = vol.Any(
        cv.entity_domain(domain),
        vol.Schema({vol.Required(k.CONF_ENTITY_ID): cv.entity_domain(domain), **extra}),
    )
    return vol.All(cv.ensure_list, [item])


LIGHTING_LEVELS = {
    vol.Optional(k.CONF_DAY): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
    vol.Optional(k.CONF_EVENING): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
    vol.Optional(k.CONF_NIGHT): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
    vol.Optional(k.CONF_WARMTH): cv.boolean,
    vol.Optional(k.CONF_DAY_KELVIN): vol.All(vol.Coerce(int), vol.Range(min=1500, max=10000)),
    vol.Optional(k.CONF_EVENING_KELVIN): vol.All(vol.Coerce(int), vol.Range(min=1500, max=10000)),
    vol.Optional(k.CONF_NIGHT_KELVIN): vol.All(vol.Coerce(int), vol.Range(min=1500, max=10000)),
    vol.Optional(k.CONF_MORNING): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
    vol.Optional(k.CONF_MORNING_KELVIN): vol.All(vol.Coerce(int), vol.Range(min=1500, max=10000)),
    vol.Optional(k.CONF_QUIET_MORNING): cv.boolean,
    vol.Optional(k.CONF_NAP): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
    vol.Optional(k.CONF_NAP_KELVIN): vol.All(vol.Coerce(int), vol.Range(min=1500, max=10000)),
}
TIME_SLOT = {
    vol.Required("start"): time_string,
    vol.Required("end"): time_string,
    vol.Optional(k.CONF_DAYS): vol.All(cv.ensure_list, [vol.In(k.WEEKDAYS)]),
}
# A nap: a slot, or an on/off entity (a `schedule` helper shared with House Rules, an input_boolean…): a nap while on.
NAP = vol.Any(cv.entity_id, vol.Schema(TIME_SLOT))
LIGHTING = vol.Schema(
    {
        vol.Optional(k.CONF_ENABLED): cv.boolean,
        vol.Optional(k.CONF_TRANSITION): vol.All(vol.Coerce(int), vol.Range(min=0, max=3600)),
        vol.Optional(k.CONF_MORNING_END): time_string,
        **LIGHTING_LEVELS,
    }
)
LIGHT = {vol.Optional(k.CONF_NIGHT_ONLY): cv.boolean, **LIGHTING_LEVELS}


ROOM = vol.Schema(
    {
        vol.Required(k.CONF_NAME): cv.string,
        vol.Optional("id"): cv.slug,
        # Living space (the default) or annex (cellar, garage…): picks which alert defaults apply.
        vol.Optional(k.CONF_TYPE): vol.In(k.ROOM_TYPES),
        # Home Assistant area the room was discovered from (re-running the discovery updates it).
        vol.Optional(k.CONF_AREA): cv.string,
        # What the Climate tab draws it as, instead of what its name tells.
        vol.Optional(k.CONF_ILLUSTRATION): vol.In(k.ILLUSTRATIONS),
        # The car drawn in it when it is a garage: an id of the catalogue, and a paint (six hex digits).
        vol.Optional(k.CONF_MODEL): vol.All(cv.string, vol.Length(max=80), vol.Match(r"[a-z0-9]+(-[a-z0-9]+)*\Z")),
        vol.Optional(k.CONF_PAINT): vol.All(cv.string, vol.Match(r"#?[0-9a-fA-F]{6}\Z")),
        # Where it is drawn, against what goes by itself: true in the basement, false inside, or outside;
        # left out of the house, still watched.
        vol.Optional(k.CONF_BASEMENT): vol.Any("outside", cv.boolean),
        vol.Optional(k.CONF_HIDDEN): cv.boolean,
        # Who the room belongs to: its heating goes away while none of them is home.
        vol.Optional(k.CONF_PERSONS): vol.Any(None, cv.entity_id, [cv.entity_id]),
        # One sensor, or several averaged.
        vol.Optional(k.CONF_TEMPERATURE): vol.Any(None, cv.entity_id, [cv.entity_id]),
        vol.Optional(k.CONF_CO2): vol.Any(None, cv.entity_id),
        vol.Optional(k.CONF_TVOC): vol.Any(None, cv.entity_id),
        vol.Optional(k.CONF_HCHO): vol.Any(None, cv.entity_id),
        vol.Optional(k.CONF_HUMIDITY): vol.Any(None, cv.entity_id, [cv.entity_id]),
        vol.Optional(k.CONF_NOISE): vol.Any(None, cv.entity_id),
        vol.Optional(k.CONF_PM25): cv.entity_ids,
        vol.Optional(k.CONF_PM10): cv.entity_ids,
        vol.Optional(k.CONF_AIR_QUALITY): cv.entity_ids,
        vol.Optional(k.CONF_OPENINGS): cv.entity_ids,
        # An air conditioner, or a list of them (one alone stays as written).
        vol.Optional(k.CONF_CLIMATE): vol.Any(
            None,
            cv.entity_domain("climate"),
            vol.Schema({vol.Required(k.CONF_ENTITY_ID): cv.entity_domain("climate"), **CLIMATE}),
            _devices("climate", CLIMATE),
        ),
        vol.Optional(k.CONF_FANS): _devices("fan", FAN),
        vol.Optional(k.CONF_PURIFIERS): _devices("fan", PURIFIER),
        # Dehumidifiers: humidifier entities (dehumidifier class), or switches (a plug).
        vol.Optional(k.CONF_DEHUMIDIFIERS): _devices(["humidifier", "switch"], DEHUMIDIFIER),
        # Heaters: climate entities, or switches (a plain heater on a smart plug).
        vol.Optional(k.CONF_HEATING): _devices(["climate", "switch"], HEATER_DEVICE),
        # Shutters, blinds, curtains and awnings, closed (deployed) for solar protection.
        vol.Optional(k.CONF_COVERS): _devices("cover", COVER),
        vol.Optional(k.CONF_SURFACE_TEMPERATURE): vol.Any(None, cv.entity_id),
        # The facade its windows are on, for the sun's part of its warmth (else its covers').
        vol.Optional(k.CONF_FACING): vol.Any(None, vol.In(k.FACINGS)),
        vol.Optional(k.CONF_LIGHTS): _devices("light", LIGHT),
        vol.Optional(k.CONF_LIGHTING): vol.Schema(LIGHTING_LEVELS),
        vol.Optional(k.CONF_NAPS): vol.All(cv.ensure_list, [NAP]),
        # Lights on presence, moved to House Rules: still read (a repair proposes the migration), no longer applied.
        vol.Optional(k.CONF_PRESENCE_LIGHTS): vol.Any(None, dict),
        vol.Optional(k.CONF_ALERTS): ALERTS,
        vol.Optional(k.CONF_CONTROL): DEVICE_SECTIONS,
    }
)

OUTDOOR = vol.Schema(
    {
        vol.Required(k.CONF_NAME): cv.string,
        # Home Assistant area the place was discovered from (re-running the discovery updates it).
        vol.Optional(k.CONF_AREA): cv.string,
        vol.Optional(k.CONF_TEMPERATURE): cv.entity_ids,
        vol.Optional(k.CONF_AIR_QUALITY): cv.entity_ids,
        vol.Optional(k.CONF_NOISE): cv.entity_ids,
        vol.Optional(k.CONF_HUMIDITY): cv.entity_ids,
    }
)


# Seasonal targets: on/off, the heating season (month-day), and the targets by room type and season (°C, or none).
MONTH_DAY = vol.All(cv.string, vol.Match(r"^(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$"))
SEASONAL = vol.Schema(
    {
        vol.Optional(k.CONF_ENABLED): cv.boolean,
        vol.Optional(k.CONF_HEATING_FROM): MONTH_DAY,
        vol.Optional(k.CONF_HEATING_TO): MONTH_DAY,
        vol.Optional(k.CONF_TARGETS): {
            vol.In(k.ROOM_TYPES): {vol.In((k.SEASON_HEATING, k.SEASON_MID, k.SEASON_SUMMER)): vol.Any(None, NUMBER)}
        },
    }
)


def reminder_list(value: Any) -> list[int]:
    """Minutes between the reminders: a list, or a text such as "15, 30, 60" (the panel's field)."""
    if isinstance(value, str):
        value = [v for v in value.replace(";", ",").split(",") if v.strip()]
    return [vol.All(vol.Coerce(int), vol.Range(min=1, max=k.MAX_MINUTES))(v) for v in cv.ensure_list(value)]


OPTIONS = vol.Schema(
    {
        vol.Optional(k.CONF_NOTIFY): vol.All(cv.ensure_list, [notify_service]),
        vol.Optional(k.CONF_OUTDOOR): cv.entity_ids,
        vol.Optional(k.CONF_OUTDOOR_AGGREGATE): vol.In(k.AGGREGATES),
        vol.Optional(k.CONF_OUTDOOR_NOISE): cv.entity_ids,
        vol.Optional(k.CONF_OUTDOOR_AIR): cv.entity_ids,
        vol.Optional(k.CONF_OUTDOOR_HUMIDITY): cv.entity_ids,
        vol.Optional(k.CONF_DIGEST_WINDOW): MINUTES,
        vol.Optional(k.CONF_STARTUP_GRACE): MINUTES,
        vol.Optional(k.CONF_REMINDER): MINUTES,
        vol.Optional(k.CONF_CRITICAL_REMINDERS): vol.Any(None, reminder_list),
        vol.Optional(k.CONF_FLOOD_COUNT): vol.All(vol.Coerce(int), vol.Range(min=0, max=100)),
        vol.Optional(k.CONF_FLOOD_MINUTES): vol.All(MINUTES, vol.Range(min=1)),
        vol.Optional(k.CONF_HOUSEHOLD_ROOMS): vol.All(vol.Coerce(int), vol.Range(min=0, max=50)),
        vol.Optional(k.CONF_VACATION): vol.Any(None, cv.entity_id),
        vol.Optional(k.CONF_GUESTS): vol.Any(None, cv.entity_id),
        vol.Optional(k.CONF_GUEST_MARGIN): vol.All(NUMBER, vol.Range(min=0, max=5)),
        vol.Optional(k.CONF_BRIEFING_TIME): vol.Any(None, time_string),
        vol.Optional(k.CONF_BRIEFING_DETAIL): vol.In(k.BRIEFING_DETAILS),
        vol.Optional(k.CONF_FORECAST): vol.Any(None, cv.entity_domain("weather")),
        vol.Optional(k.CONF_DAY_CUTOFFS): vol.Any(None, cv.string, [NUMBER]),
        vol.Optional(k.CONF_TARIFF): vol.Any(None, cv.entity_id),
        vol.Optional(k.CONF_TARIFF_TOMORROW): vol.Any(None, cv.entity_id),
        vol.Optional(k.CONF_TARIFF_EXPENSIVE): vol.Any(None, cv.string, [cv.string]),
        vol.Optional(k.CONF_TARIFF_REDUCE): vol.All(NUMBER, vol.Range(min=0, max=10)),
        vol.Optional(k.CONF_TARIFF_COOL): vol.All(NUMBER, vol.Range(min=0, max=10)),
        vol.Optional(k.CONF_PRECOOL_MARGIN): vol.All(NUMBER, vol.Range(min=0, max=5)),
        vol.Optional(k.CONF_SNOOZE_DURATION): vol.All(MINUTES, vol.Range(min=1)),
        vol.Optional(k.CONF_QUIET_START): time_string,
        vol.Optional(k.CONF_QUIET_END): time_string,
        vol.Optional(k.CONF_PRESENCE): vol.Any(None, cv.entity_id, cv.entity_ids),
        vol.Optional(k.CONF_CLEAR_WHEN_RESOLVED): cv.boolean,
        vol.Optional(k.CONF_STALE_AFTER): MINUTES,
        vol.Optional(k.CONF_CRITICAL_VOLUME): vol.All(NUMBER, vol.Range(min=0, max=1)),
        vol.Optional(k.CONF_URL): OPT_STR,
        vol.Optional(k.CONF_TAG): cv.string,
        vol.Optional(k.CONF_HIDE_HEADER): vol.In(k.HIDE_HEADER_MODES),
        vol.Optional(k.CONF_PHONE_HEADER): vol.In(k.PHONE_HEADERS),
        vol.Optional(k.CONF_HOUSE): vol.In(k.HOUSES),
        # Shown in the Climate tab, never driven: a water heater, or the temperature sensor of its tank.
        vol.Optional(k.CONF_WATER_HEATER): vol.Any(None, cv.entity_domain(["water_heater", "sensor"])),
        vol.Optional(k.CONF_FILE_WATCH): cv.boolean,
        vol.Optional(k.CONF_FILE_WRITE): cv.boolean,
        vol.Optional(k.CONF_ALERTS): ALERTS,
        vol.Optional(k.CONF_ANNEX_ALERTS): ALERTS,
        vol.Optional(k.CONF_CONTROL): CONTROL,
        vol.Optional(k.CONF_SEASONAL): SEASONAL,
        vol.Optional(k.CONF_ROOMS): vol.All(cv.ensure_list, [ROOM]),
        vol.Optional(k.CONF_OUTDOORS): vol.All(cv.ensure_list, [OUTDOOR]),
        vol.Optional(k.CONF_LIGHTING): LIGHTING,
    }
)

CONFIG_SCHEMA = vol.Schema({vol.Optional(k.DOMAIN): OPTIONS}, extra=vol.ALLOW_EXTRA)
