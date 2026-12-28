"""Defects found by the full review of 4.10.1: each one held by a test."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.smart_comfort.const import DOMAIN
from custom_components.smart_comfort.schema import OPTIONS

CELSIUS = {"unit_of_measurement": "°C"}
AC = {"temperature": 21, "hvac_modes": ["heat", "cool", "off"]}
DISPLAY = {
    "control": {"display_off": "22:00", "display_on": "07:00"},
    "rooms": [{"name": "Office", "purifiers": [{"entity_id": "fan.p", "display": "light.d"}]}, {"name": "Hall"}],
}


async def start(hass: HomeAssistant, options: dict):
    entry = MockConfigEntry(domain=DOMAIN, title="Smart Comfort", data={}, options=dict(OPTIONS(options)))
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, entry.runtime_data


async def test_ac_heating_a_room_without_heater(hass: HomeAssistant, freezer) -> None:
    async_mock_service(hass, "climate", "set_temperature")
    hass.states.async_set("sensor.t", "16", CELSIUS)
    hass.states.async_set("climate.ac", "heat", AC | {"hvac_action": "heating"})
    room = {
        "name": "Office",
        "temperature": "sensor.t",
        "climate": {"entity_id": "climate.ac", "mode": "heat", "heat_comfort": 21},
    }
    _, manager = await start(hass, {"rooms": [room]})
    for _ in range(3):
        freezer.tick(600)
        await manager.async_evaluate()
    office = manager.settings.rooms[0]
    eta = manager.controller.eta(office, 16.0, manager.device_states(office))
    assert eta is not None
    assert (eta["mode"], eta["target"]) == ("heat", 21)
    freezer.tick(180 * 60)
    await manager.async_evaluate()
    assert manager.controller.faults == {"office": 21}


async def test_options_flow_keeps_what_it_does_not_show(hass: HomeAssistant) -> None:
    options = {
        "rooms": [{"name": "Office"}],
        "outdoors": [{"name": "Garden", "temperature": ["sensor.o"]}],
        "annex_alerts": {"too_cold": {"threshold": 4}},
        "seasonal": {"enabled": True},
        "lighting": {"day": 70},
        "outdoor_humidity": ["sensor.h"],
        "file_watch": False,
        "file_write": False,
        "control": {
            "display_off": "21:00",
            "display_on": "08:00",
            "heating": {"comfort": 20},
            "climate": {"mode": "both", "cool_above": 27},
            "fans": {"shower_percentage": 80},
        },
    }
    entry, _ = await start(hass, options)
    before = dict(entry.options)
    for step in ("general", "control"):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": step})
        data = {"climate": {}, "fans": {}, "purifiers": {}} if step == "control" else {}
        result = await hass.config_entries.options.async_configure(result["flow_id"], data)
        assert result["type"] == "create_entry"
        await hass.async_block_till_done()
        for key in before.keys() - {"control"}:
            assert entry.options[key] == before[key], (step, key)
    control = entry.options["control"]
    assert (control["display_off"], control["display_on"]) == (
        before["control"]["display_off"],
        before["control"]["display_on"],
    )
    assert control["heating"] == before["control"]["heating"]
    assert control["climate"]["mode"] == "both"
    assert control["fans"]["shower_percentage"] == 80


async def test_quiet_co2_sensor_ends_its_alert(hass: HomeAssistant, freezer) -> None:
    hass.states.async_set("sensor.t", "20", CELSIUS)
    hass.states.async_set("sensor.c", "2500", {"unit_of_measurement": "ppm"})
    room = {"name": "Office", "temperature": "sensor.t", "co2": "sensor.c"}
    _, manager = await start(hass, {"stale_after": 30, "rooms": [room]})
    for i in range(2):
        freezer.tick(600)
        hass.states.async_set("sensor.t", f"{20 + i / 10}", CELSIUS)
        await manager.async_evaluate()
    assert "office|co2_high" in manager.engine.episodes
    for i in range(3):
        freezer.tick(600)
        hass.states.async_set("sensor.t", f"{21 + i / 10}", CELSIUS)
        await manager.async_evaluate()
    assert "office|co2_high" not in manager.engine.episodes


async def test_boost_of_a_reversible_ac_follows_the_season(hass: HomeAssistant, freezer) -> None:
    calls = async_mock_service(hass, "climate", "set_hvac_mode")
    async_mock_service(hass, "climate", "set_temperature")
    hass.states.async_set("sensor.t", "22", CELSIUS)
    hass.states.async_set("climate.ac", "off", AC)
    room = {"name": "Office", "temperature": "sensor.t", "climate": {"entity_id": "climate.ac", "mode": "both"}}
    for day, mode in (("2026-12-22", "heat"), ("2027-07-01", "cool")):
        freezer.move_to(f"{day} 20:00:00+00:00")
        entry, manager = await start(hass, {"rooms": [room]})
        calls.clear()
        assert await manager.async_boost(30, None, ["climate.ac"], None) == ["climate.ac"]
        assert [c.data["hvac_mode"] for c in calls] == [mode]
        await hass.config_entries.async_remove(entry.entry_id)


async def test_forecast_kept_on_a_passing_error(hass: HomeAssistant) -> None:
    failing = False

    async def forecasts(_call):
        if failing:
            raise RuntimeError("passing")
        return {"weather.h": {"forecast": [{"datetime": dt_util.now().isoformat(), "temperature": 33}]}}

    hass.services.async_register("weather", "get_forecasts", forecasts, supports_response=SupportsResponse.ONLY)
    hass.states.async_set("weather.h", "sunny", {"temperature": 25, "temperature_unit": "°C"})
    _, manager = await start(hass, {"forecast": "weather.h", "rooms": [{"name": "Office"}]})
    now = dt_util.utcnow()
    await manager._refresh_forecast(now, force=True)
    daily = manager.forecast["daily"]
    failing = True
    await manager._refresh_forecast(now + timedelta(hours=1))
    assert manager.forecast["daily"] == daily


async def test_display_turned_off_by_hand_stays_off(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-22 20:00:00+00:00")  # Midday in the tests' time zone.
    on = async_mock_service(hass, "light", "turn_on")
    off = async_mock_service(hass, "light", "turn_off")
    hass.states.async_set("fan.p", "on", {"percentage": 50})
    hass.states.async_set("light.d", "off")
    _, manager = await start(hass, DISPLAY)
    for hour in ("2026-12-23 07:00", "2026-12-23 20:00"):  # Its night, then the next day: still left off.
        freezer.move_to(f"{hour}:00+00:00")
        await manager.async_evaluate()
    assert not on
    assert not off
    # On, turned off by Smart Comfort for the night, back on in the morning; again after a failed command.
    hass.states.async_set("light.d", "on")
    freezer.move_to("2026-12-24 07:00:00+00:00")
    await manager.async_evaluate()
    assert len(off) == 1
    hass.states.async_set("light.d", "off")
    freezer.move_to("2026-12-24 20:00:00+00:00")
    await manager.async_evaluate()
    assert len(on) == 1
    manager.displays.wanted.pop("light.d")  # What a failed command does.
    await manager.async_evaluate()
    assert len(on) == 2
    # The family turned off: its displays are forgotten, whatever the family and the room.
    manager.set_family("purifiers", False)
    await hass.async_block_till_done()
    assert "light.d" not in manager.displays.wanted


async def test_configuration_file_not_in_utf8(hass: HomeAssistant) -> None:
    path = Path(hass.config.path("smart_comfort.yaml"))
    path.write_bytes("rooms:\n  - name: Séjour\n".encode("latin-1"))
    try:
        assert await async_setup_component(hass, DOMAIN, {})
        await hass.async_block_till_done()
        issue = ir.async_get(hass).async_get_issue(DOMAIN, "file_invalid")
        assert issue is not None
        assert "UTF-8" in issue.translation_placeholders["error"]
    finally:
        path.unlink()


async def test_boost_while_simulating(hass: HomeAssistant) -> None:
    calls = async_mock_service(hass, "fan", "turn_on")
    hass.states.async_set("fan.f", "off", {"percentage": 0})
    _, manager = await start(hass, {"rooms": [{"name": "Office", "fans": [{"entity_id": "fan.f"}]}]})
    manager.set_simulation(True)
    await hass.async_block_till_done()
    await manager.async_boost(30, None, ["fan.f"], None)
    assert not calls
    assert manager.activity.entries[-1]["simulated"] is True
    manager.set_simulation(False)
    await hass.async_block_till_done()
    assert "fan.f" not in manager.controller.holds
