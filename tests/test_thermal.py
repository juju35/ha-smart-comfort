"""The Climate tab: heat loss and solar gain learnt from the temperature, the water heater, the options."""

from __future__ import annotations

import math
from datetime import UTC, date, datetime, timedelta

import pytest
import voluptuous as vol
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

from custom_components.smart_comfort.config import build_settings
from custom_components.smart_comfort.const import DOMAIN
from custom_components.smart_comfort.schema import OPTIONS
from custom_components.smart_comfort.status import status
from custom_components.smart_comfort.thermal import (
    LOSS_MAX,
    Thermal,
    ThermalReading,
    insulation,
)

START = datetime(2026, 12, 21, 18, 0, tzinfo=UTC)
DAY = date(2026, 12, 21)


def reading(temperature, outdoor=5.0, **values):
    return ThermalReading(
        **{
            "temperature": temperature,
            "outdoor": outdoor,
            "active": False,
            "closed": True,
            "sun_up": False,
            "sunlit": False,
            **values,
        }
    )


def cool(thermal, k, hours=8, step=5, start=START, **values):
    """A night of a room at 20 °C cooling with this heat loss, read every `step` minutes."""
    for i in range(int(hours * 60 / step)):
        t = 5 + 15 * math.exp(-k * i * step / 60)
        thermal.track("office", reading(round(t, 2), **values), start + timedelta(minutes=i * step), DAY)


@pytest.mark.parametrize(("k", "grade"), [(0.015, "good"), (0.03, "average"), (0.07, "poor")])
def test_heat_loss_learnt_at_night(k, grade):
    thermal = Thermal()
    cool(thermal, k)
    assert thermal.losses["office"] == pytest.approx(k, rel=0.1)
    info = thermal.info("office", 20, 5, DAY)
    assert info["insulation"] == insulation(thermal.losses["office"]) == grade
    assert info["loss_now"] == pytest.approx(k * 15, abs=0.05)
    # In milder weather the same room loses less an hour, and is graded the same.
    assert thermal.info("office", 20, 15, DAY)["loss_now"] < info["loss_now"]


@pytest.mark.parametrize(
    "values",
    [{"active": True}, {"active": None}, {"closed": False}, {"sun_up": True}, {"sun_up": None}, {"outdoor": None}],
)
def test_heat_loss_needs_a_quiet_night(values):
    """Not while something heats, a window is open, the sun is up, or without an outdoor temperature."""
    thermal = Thermal()
    cool(thermal, 0.05, **values)
    assert thermal.losses == {}
    assert thermal.info("office", 20, 5, DAY)["insulation"] is None


def test_heat_loss_waits_for_the_radiators_and_the_cold():
    thermal = Thermal()
    cool(thermal, 0.05, hours=1)
    assert thermal.losses == {}  # The hour the radiators take to cool down.
    mild = Thermal()
    for i in range(100):
        mild.track("office", reading(20 - i * 0.02, outdoor=17), START + timedelta(minutes=i * 5), DAY)
    assert mild.losses == {}  # Too close to the outdoor temperature to tell.


def test_heat_loss_hole_in_the_readings_and_bounds():
    thermal = Thermal()
    for i, (minutes, t) in enumerate([(0, 20), (61, 20), (65, 20), (300, 14)]):
        thermal.track("office", reading(t), START + timedelta(minutes=minutes), DAY)
        assert thermal.losses == {}, i
    cool(thermal, 2.0, hours=4, start=START + timedelta(days=1))
    assert thermal.losses.get("office", LOSS_MAX) <= LOSS_MAX


def test_a_new_measure_moves_the_learnt_loss_a_little():
    thermal = Thermal()
    thermal.losses["office"] = 0.02
    cool(thermal, 0.05, hours=2.2)
    assert 0.02 < thermal.losses["office"] < 0.04


def test_solar_gain():
    thermal = Thermal()
    noon = datetime(2026, 12, 21, 11, 0, tzinfo=UTC)
    thermal.losses["office"] = 0.02
    for i in range(25):
        thermal.track("office", reading(19 + i * 0.05, sun_up=True, sunlit=True), noon + timedelta(minutes=5 * i), DAY)
    info = thermal.info("office", 20.2, 5, DAY)
    assert info["sun_minutes"] == 120
    # 1.2 °C won, and what the room would have lost in two hours (0.02 × 15 × 2).
    assert info["sun_gain"] == pytest.approx(1.8, abs=0.1)
    # The next day starts again.
    assert thermal.info("office", 20, 5, DAY + timedelta(days=1))["sun_gain"] is None
    thermal.track("office", reading(20), noon + timedelta(days=1), DAY + timedelta(days=1))
    assert thermal.suns == {}


def test_solar_gain_unknown_while_heating():
    """The sun is on the facade but a heater runs: the minutes count, the gain is not told."""
    thermal = Thermal()
    for i in range(5):
        now = START + timedelta(minutes=5 * i)
        thermal.track("office", reading(19 + i, active=True, sun_up=True, sunlit=True), now, DAY)
    info = thermal.info("office", 20, 5, DAY)
    assert (info["sun_gain"], info["sun_minutes"]) == (None, 20)


def test_kept_across_restarts():
    thermal = Thermal()
    thermal.losses["office"] = 0.03
    noon = START - timedelta(hours=7)
    for i in range(7):
        thermal.track("office", reading(19 + i * 0.1, sun_up=True, sunlit=True), noon + timedelta(minutes=5 * i), DAY)
    other = Thermal()
    other.restore(thermal.as_dict())
    assert other.losses == {"office": 0.03}
    assert other.info("office", 20, 5, DAY)["sun_minutes"] == 30
    other.restore({"losses": {"bad": "x"}, "suns": {"bad": [1]}})
    other.keep(["bedroom"])
    assert other.losses == {} and other.suns == {}


def test_facades_of_a_room():
    rooms = build_settings(
        OPTIONS(
            {
                "rooms": [
                    {"name": "South", "facing": "south"},
                    {"name": "North", "facing": "north", "covers": [{"entity_id": "cover.a", "facing": "south"}]},
                    {"name": "Cover", "covers": [{"entity_id": "cover.b", "facing": "east"}]},
                    {"name": "None"},
                ]
            }
        )
    ).rooms
    south, north, cover, none = rooms
    assert south.sunlit(30, 180) and not south.sunlit(-1, 180) and not south.sunlit(None, 180)
    assert north.sunlit(30, 350) and not north.sunlit(30, 180)  # Its own facade before its covers'.
    assert cover.sunlit(30, 90) and not cover.sunlit(30, 270)
    assert none.facades == () and not none.sunlit(30, 180)


def test_options():
    OPTIONS({"house": "chalet", "water_heater": "sensor.tank", "rooms": [{"name": "A", "illustration": "guest"}]})
    OPTIONS({"rooms": [{"name": "A", "basement": False, "hidden": True}, {"name": "B", "basement": "outside"}]})
    OPTIONS({"rooms": [{"name": "Garage", "model": "renault-espace", "paint": "#aa3322"}]})
    for bad in (
        {"house": "castle"},
        {"water_heater": "switch.boiler"},
        {"rooms": [{"name": "A", "facing": "up"}]},
        {"rooms": [{"name": "A", "illustration": "castle"}]},
        {"rooms": [{"name": "A", "basement": "deep"}]},
        {"rooms": [{"name": "A", "model": "../x"}]},
        {"rooms": [{"name": "A", "model": "renault-espace", "paint": "red"}]},
    ):
        with pytest.raises(vol.Invalid):
            OPTIONS(bad)


async def _manager(hass, options):
    assert await async_setup_component(hass, DOMAIN, {DOMAIN: options})
    await hass.async_block_till_done()
    return hass.config_entries.async_entries(DOMAIN)[0].runtime_data


async def test_status(hass):
    hass.states.async_set("sensor.t", "17.2", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.h", "66", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.out", "4.2", {"unit_of_measurement": "°C"})
    hass.states.async_set("climate.r", "heat", {"temperature": 19, "hvac_action": "heating", "hvac_modes": ["heat"]})
    hass.states.async_set("water_heater.tank", "eco", {"current_temperature": 54, "temperature": 55})
    manager = await _manager(
        hass,
        {
            "outdoor_temperature": ["sensor.out"],
            "water_heater": "water_heater.tank",
            "rooms": [
                {"name": "Office", "temperature": "sensor.t", "humidity": "sensor.h", "heating": ["climate.r"]},
                {"name": "Hall", "temperature": "sensor.t"},
            ],
        },
    )
    found = status(manager, dt_util.utcnow())
    office, hall = found["rooms"]
    assert office["setpoint"] == 19 and office["heating_now"] and office["heated"]
    assert office["dew_margin"] == pytest.approx(3.2, abs=0.2) and not office["surface_measured"]
    assert office["insulation"] is None and not office["sun_known"]
    assert not hall["heated"] and hall["setpoint"] is None
    tank = found["water_heater"]
    assert (tank["temperature"], tank["target"], tank["state"]) == (54, 55, "on")
    for state, attributes, expected in (
        ("off", {}, "off"),
        ("eco", {"away_mode": "on"}, "away"),
        ("unavailable", {}, "unavailable"),
    ):
        hass.states.async_set("water_heater.tank", state, attributes)
        assert manager.water_heater()["state"] == expected


async def test_water_heater_in_fahrenheit_and_as_a_sensor(hass):
    hass.config.units = US_CUSTOMARY_SYSTEM
    hass.states.async_set("water_heater.tank", "eco", {"current_temperature": 131, "temperature": 140})
    manager = await _manager(hass, {"water_heater": "water_heater.tank"})
    assert (manager.water_heater()["temperature"], manager.water_heater()["target"]) == (55, 60)
    hass.states.async_set("sensor.tank", "122", {"unit_of_measurement": "°F"})
    manager.settings.__dict__["water_heater"] = "sensor.tank"
    assert (manager.water_heater()["temperature"], manager.water_heater()["state"]) == (50, "on")


async def test_no_water_heater(hass):
    assert (await _manager(hass, {})).water_heater() is None


async def test_a_reversible_air_conditioner_heats(hass):
    """A room without a heater whose air conditioner heats: its setpoint, whether it heats now, what it can learn."""
    hass.states.async_set("sensor.t", "18", {"unit_of_measurement": "°C"})
    modes = {"hvac_modes": ["heat", "cool", "off"], "temperature": 21}
    hass.states.async_set("climate.ac", "heat", {**modes, "hvac_action": "heating"})
    manager = await _manager(hass, {"rooms": [{"name": "A", "temperature": "sensor.t", "climate": "climate.ac"}]})

    def room():
        found = status(manager, dt_util.utcnow())["rooms"][0]
        return found["heated"], found["heating_now"], found["setpoint"], found["learns"]

    assert room() == (True, True, 21, True)
    for state, extra, expected in (
        ("heat", {"hvac_action": "idle"}, (True, False, 21, True)),
        ("heat", {}, (True, True, 21, True)),  # It doesn't tell: below its setpoint.
        ("cool", {}, (False, False, None, True)),
    ):
        hass.states.async_set("climate.ac", state, {**modes, **extra})
        await hass.async_block_till_done()
        await manager.async_evaluate()
        assert room() == expected, (state, extra)


async def test_the_sun_behind_the_clouds(hass, monkeypatch):
    hass.states.async_set("weather.home", "sunny", {"temperature": 5, "temperature_unit": "°C"})
    manager = await _manager(hass, {"forecast": "weather.home", "rooms": [{"name": "A", "facing": "south"}]})
    monkeypatch.setattr(manager, "sun_elevation", lambda: 20.0)
    monkeypatch.setattr(manager, "sun_azimuth", lambda: 180.0)
    room = manager.settings.rooms[0]
    for condition, sunny, sunlit in (
        ("partlycloudy", True, True),
        ("rainy", False, False),
        ("exceptional", None, True),
        ("unavailable", None, True),
    ):
        hass.states.async_set("weather.home", condition)
        assert (manager.sunny(), manager.sunlit(room)) == (sunny, sunlit), condition


async def test_surface_measured_or_estimated(hass):
    hass.states.async_set("sensor.t", "20", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.h", "60", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.out", "4", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.wall", "13", {"unit_of_measurement": "°C"})
    room = {"name": "A", "temperature": "sensor.t", "humidity": "sensor.h", "surface_temperature": "sensor.wall"}
    alerts = {"condensation_risk": {"threshold": 3}}
    manager = await _manager(hass, {"outdoor_temperature": ["sensor.out"], "rooms": [{**room, "alerts": alerts}]})
    found = status(manager, dt_util.utcnow())["rooms"][0]
    assert (found["surface"], found["surface_measured"], found["dew_risk"]) == (13, True, 3)
    hass.states.async_set("sensor.wall", "unavailable")
    await hass.async_block_till_done()
    await manager.async_evaluate()
    found = status(manager, dt_util.utcnow())["rooms"][0]
    assert found["surface"] != 13 and not found["surface_measured"]
