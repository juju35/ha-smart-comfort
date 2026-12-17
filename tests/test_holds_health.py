"""Pause and boost of the device control, the repairs (entities gone, sensors gone quiet), the time-in-state sensors."""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.smart_comfort.const import DOMAIN, ISSUE_MISSING_ENTITIES, ISSUE_STALE_SENSORS
from custom_components.smart_comfort.health import referenced, without
from custom_components.smart_comfort.repairs import async_create_fix_flow

OPTIONS = {
    "notify": ["notify.phone"],
    "outdoor_temperature": ["sensor.out"],
    "digest_window": 0,
    "startup_grace": 0,
    "alerts": {"too_hot": {"delay": 0}, "ventilate": {"enabled": False}},
    "rooms": [
        {
            "name": "Séjour",
            "temperature": "sensor.t_sejour",
            "openings": ["binary_sensor.w_sejour"],
            "fans": ["fan.sejour"],
        },
        {"name": "Chambre", "temperature": "sensor.t_chambre"},
    ],
}


def _states(hass: HomeAssistant, sejour: float = 21.0, window: str = "off", fan: str = "off") -> None:
    hass.states.async_set("sensor.out", "24")
    hass.states.async_set("sensor.t_sejour", str(sejour))
    hass.states.async_set("sensor.t_chambre", "21")
    hass.states.async_set("binary_sensor.w_sejour", window)
    hass.states.async_set("fan.sejour", fan, {"percentage": 100 if fan == "on" else 0})


async def _setup(hass: HomeAssistant, options: dict | None = None) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Smart Comfort", data={}, options=options or OPTIONS)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _evaluate(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await entry.runtime_data.async_evaluate()
    await hass.async_block_till_done()


@pytest.fixture
def notify(hass: HomeAssistant):
    return async_mock_service(hass, "notify", "phone")


@pytest.fixture
def fan_calls(hass: HomeAssistant):
    return {s: async_mock_service(hass, "fan", s) for s in ("turn_on", "turn_off", "set_percentage", "set_preset_mode")}


async def test_pause_control(hass: HomeAssistant, notify, fan_calls, freezer) -> None:
    _states(hass)
    entry = await _setup(hass)
    result = await hass.services.async_call(
        DOMAIN, "pause_control", {"rooms": ["Séjour"], "duration": 30}, blocking=True, return_response=True
    )
    assert result == {"devices": ["fan.sejour"]}
    _states(hass, sejour=27.0)
    await _evaluate(hass, entry)
    assert fan_calls["turn_on"] == []  # Hot, but paused: left alone.
    devices = hass.states.get("sensor.smart_comfort_sejour_comfort").attributes["devices"]
    assert devices["fan.sejour"]["paused_until"] is not None
    freezer.tick(timedelta(minutes=31))
    await _evaluate(hass, entry)
    assert len(fan_calls["turn_on"]) == 1  # The pause is over: what the room needs is applied.


async def test_pause_survives_a_reload(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass)
    entry = await _setup(hass)
    await hass.services.async_call(DOMAIN, "pause_control", {"devices": ["fan.sejour"]}, blocking=True)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert "fan.sejour" in entry.runtime_data.controller.holds
    _states(hass, sejour=27.0)
    await _evaluate(hass, entry)
    assert fan_calls["turn_on"] == []


async def test_boost_then_back_to_rest(hass: HomeAssistant, notify, fan_calls, freezer) -> None:
    _states(hass)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    result = await hass.services.async_call(
        DOMAIN, "boost", {"rooms": ["sejour"], "duration": 20}, blocking=True, return_response=True
    )
    assert result == {"devices": ["fan.sejour"]}
    assert len(fan_calls["turn_on"]) == 1
    _states(hass, fan="on")
    await _evaluate(hass, entry)
    assert fan_calls["turn_off"] == []  # Cool room, but boosted: kept on.
    assert hass.states.get("sensor.smart_comfort_sejour_comfort").attributes["devices"]["fan.sejour"]["boost_until"]
    holds = hass.states.get("sensor.smart_comfort_active_alerts").attributes["holds"]
    assert [(h["entity_id"], h["room"], h["room_name"], h["family"], h["kind"]) for h in holds] == [
        ("fan.sejour", "sejour", "Séjour", "fans", "boost")
    ]
    assert hass.states.get("sensor.smart_comfort_sejour_comfort").attributes["families"] == ["fans"]
    assert hass.states.get("sensor.smart_comfort_chambre_comfort").attributes["families"] == []
    freezer.tick(timedelta(minutes=21))
    await _evaluate(hass, entry)
    assert len(fan_calls["turn_off"]) == 1  # Over: the room needs nothing, the fan goes back to rest.


async def test_boost_over_while_hot_keeps_going(hass: HomeAssistant, notify, fan_calls, freezer) -> None:
    _states(hass)
    entry = await _setup(hass)
    await hass.services.async_call(DOMAIN, "boost", {"devices": ["fan.sejour"], "duration": 20}, blocking=True)
    _states(hass, sejour=27.0, fan="on")
    freezer.tick(timedelta(minutes=21))
    await _evaluate(hass, entry)
    assert fan_calls["turn_off"] == []  # Hot now: the fan stays on, for the room this time.


async def test_resume_control_ends_a_boost(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass)
    entry = await _setup(hass)
    await hass.services.async_call(DOMAIN, "boost", {}, blocking=True)
    _states(hass, fan="on")
    result = await hass.services.async_call(DOMAIN, "resume_control", {}, blocking=True, return_response=True)
    assert result == {"devices": ["fan.sejour"]}
    await hass.async_block_till_done()
    assert len(fan_calls["turn_off"]) == 1
    assert entry.runtime_data.controller.holds == {}


async def test_boost_refusals(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass)
    await _setup(hass)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "boost", {"devices": ["fan.other"]}, blocking=True)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "boost", {"rooms": ["Chambre"]}, blocking=True)  # No device there.
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.smart_comfort_device_control"}, blocking=True
    )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "boost", {}, blocking=True)  # The control is off.
    assert fan_calls["turn_on"] == []


def test_referenced_and_without() -> None:
    options = {
        "notify": ["notify.phone"],
        "url": "https://example.com/a.b",
        "presence": ["person.anna"],
        "outdoor_temperature": ["sensor.out", "sensor.gone"],
        "control": {"central_heating": {"entity_id": "switch.boiler"}},
        "rooms": [
            {
                "name": "Séjour",
                "temperature": "sensor.gone",
                "fans": ["fan.a", {"entity_id": "fan.gone", "percentage": 40}],
                "climate": {"entity_id": "climate.gone", "cool_above": 26},
                "presence": {"lights": ["light.moved"]},
            }
        ],
    }
    found = referenced(options)
    assert found == {"person.anna", "sensor.out", "sensor.gone", "switch.boiler", "fan.a", "fan.gone", "climate.gone"}
    cleaned = without(options, {"sensor.gone", "fan.gone", "climate.gone", "switch.boiler"})
    assert cleaned["outdoor_temperature"] == ["sensor.out"]
    assert cleaned["control"] == {}
    room = cleaned["rooms"][0]
    assert "temperature" not in room and "climate" not in room
    assert room["fans"] == ["fan.a"]
    assert room["presence"] == {"lights": ["light.moved"]}
    assert cleaned["notify"] == ["notify.phone"]


async def test_missing_entities_repair(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass)
    options = {**OPTIONS, "outdoor_humidity": ["sensor.h_gone"]}
    entry = await _setup(hass, options)
    await _evaluate(hass, entry)
    registry = ir.async_get(hass)
    issue = registry.async_get_issue(DOMAIN, ISSUE_MISSING_ENTITIES)
    assert issue is not None and issue.is_fixable and issue.data == {"entities": ["sensor.h_gone"]}
    flow = await async_create_fix_flow(hass, ISSUE_MISSING_ENTITIES, issue.data)
    flow.hass = hass
    form = await flow.async_step_init()
    assert form["type"] == "form"
    assert "sensor.h_gone" in form["description_placeholders"]["entities"]
    done = await flow.async_step_confirm({})
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()
    assert "outdoor_humidity" not in entry.options or entry.options["outdoor_humidity"] == []
    await _evaluate(hass, entry)
    assert registry.async_get_issue(DOMAIN, ISSUE_MISSING_ENTITIES) is None


async def test_stale_sensor(hass: HomeAssistant, notify, fan_calls, freezer) -> None:
    _states(hass, sejour=28.0)
    entry = await _setup(hass, {**OPTIONS, "stale_after": 60})
    await _evaluate(hass, entry)
    assert hass.states.get("sensor.smart_comfort_sejour_comfort").state == "too_hot"
    registry = ir.async_get(hass)
    assert registry.async_get_issue(DOMAIN, ISSUE_STALE_SENSORS) is None
    freezer.tick(timedelta(minutes=61))
    # Everything else still reports; the Séjour's thermometer has gone quiet.
    hass.states.async_set("sensor.out", "24", force_update=True)
    hass.states.async_set("sensor.t_chambre", "21", force_update=True)
    await _evaluate(hass, entry)
    issue = registry.async_get_issue(DOMAIN, ISSUE_STALE_SENSORS)
    assert issue is not None and "sensor.t_sejour" in issue.translation_placeholders["entities"]
    assert "sensor.t_chambre" not in issue.translation_placeholders["entities"]
    # Its too hot alert ends instead of holding on a value no longer known.
    assert hass.states.get("sensor.smart_comfort_sejour_comfort").state == "ok"
    assert hass.states.get("sensor.smart_comfort_sejour_comfort").attributes["stale_sensors"] == ["sensor.t_sejour"]
    hass.states.async_set("sensor.t_sejour", "28", force_update=True)
    await _evaluate(hass, entry)
    assert registry.async_get_issue(DOMAIN, ISSUE_STALE_SENSORS) is None


async def test_stale_after_zero_never(hass: HomeAssistant, notify, fan_calls, freezer) -> None:
    _states(hass, sejour=28.0)
    entry = await _setup(hass, {**OPTIONS, "stale_after": 0})
    freezer.tick(timedelta(days=2))
    await _evaluate(hass, entry)
    assert hass.states.get("sensor.smart_comfort_sejour_comfort").state == "too_hot"
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_STALE_SENSORS) is None


async def test_time_in_state_sensors(hass: HomeAssistant, notify, fan_calls, freezer) -> None:
    _states(hass)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    assert hass.states.get("sensor.smart_comfort_sejour_open_since").state == "unknown"
    assert hass.states.get("sensor.smart_comfort_chambre_open_since") is None  # No openings there.
    assert hass.states.get("sensor.smart_comfort_sejour_alert_since").state == "unknown"
    opened = dt_util.utcnow()
    _states(hass, sejour=28.0, window="on")
    await _evaluate(hass, entry)
    since = dt_util.parse_datetime(hass.states.get("sensor.smart_comfort_sejour_open_since").state)
    assert abs(since - opened) < timedelta(seconds=2)
    assert hass.states.get("sensor.smart_comfort_sejour_alert_since").state != "unknown"
    # A restart: the window's last_changed starts again, the time it opened is kept.
    freezer.tick(timedelta(minutes=30))
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    hass.states.async_set("binary_sensor.w_sejour", "on", force_update=True)
    await _evaluate(hass, entry)
    assert dt_util.parse_datetime(hass.states.get("sensor.smart_comfort_sejour_open_since").state) == since
    _states(hass)
    await _evaluate(hass, entry)
    assert hass.states.get("sensor.smart_comfort_sejour_open_since").state == "unknown"


async def test_boost_over_with_the_control_off(hass: HomeAssistant, notify, fan_calls, freezer) -> None:
    _states(hass)
    entry = await _setup(hass)
    await hass.services.async_call(DOMAIN, "boost", {"duration": 20}, blocking=True)
    _states(hass, fan="on")
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.smart_comfort_device_control"}, blocking=True
    )
    freezer.tick(timedelta(minutes=21))
    await _evaluate(hass, entry)
    assert len(fan_calls["turn_off"]) == 1  # Not left on with nobody to turn it off.
    await _evaluate(hass, entry)
    assert len(fan_calls["turn_off"]) == 1


async def test_no_boost_with_the_control_off_in_the_yaml(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass)
    await _setup(hass, {**OPTIONS, "control": {"enabled": False}})
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "boost", {}, blocking=True)
    assert fan_calls["turn_on"] == []


async def test_stale_outdoor_sensors_are_gone(hass: HomeAssistant, notify, fan_calls, freezer) -> None:
    _states(hass)
    entry = await _setup(hass, {**OPTIONS, "stale_after": 60})
    freezer.tick(timedelta(minutes=61))
    for entity_id in ("sensor.t_sejour", "sensor.t_chambre"):
        hass.states.async_set(entity_id, "21", force_update=True)
    await _evaluate(hass, entry)
    reading = entry.runtime_data.readings["sejour"]
    assert "outdoor" in reading.missing
    assert entry.runtime_data.outdoor() is None


def test_names_are_not_entities() -> None:
    options = {"rooms": [{"name": "salon.tv", "area": "rez.bas", "temperature": "sensor.t"}]}
    assert referenced(options) == {"sensor.t"}


async def test_pause_keeps_an_alert_handled(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, sejour=27.0)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    assert fan_calls["turn_on"]
    _states(hass, sejour=27.0, fan="on")
    await _evaluate(hass, entry)
    assert "sejour" in entry.runtime_data.handled
    await hass.services.async_call(DOMAIN, "pause_control", {"rooms": ["Séjour"]}, blocking=True)
    await _evaluate(hass, entry)
    # Still blowing on Smart Comfort's command: still handled, no notification for the pause.
    assert "sejour" in entry.runtime_data.handled


async def test_failed_boost_is_not_held(hass: HomeAssistant, notify) -> None:
    async def fail(_call) -> None:
        raise RuntimeError("cloud timeout")

    for service in ("turn_off", "set_percentage", "set_preset_mode"):
        async_mock_service(hass, "fan", service)
    hass.services.async_register("fan", "turn_on", fail)
    _states(hass)
    entry = await _setup(hass)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "boost", {}, blocking=True)
    assert entry.runtime_data.controller.holds == {}
    assert hass.states.get("sensor.smart_comfort_active_alerts").attributes["holds"] == []


async def test_homekit_air_availability(hass: HomeAssistant, notify, fan_calls, freezer) -> None:
    _states(hass)
    room = dict(OPTIONS["rooms"][0])
    for key in ("pm25", "pm10", "air_quality"):
        entity = er.async_get(hass).async_get_or_create("sensor", "homekit_controller", key, suggested_object_id=key)
        room[key] = [entity.entity_id]
        hass.states.async_set(entity.entity_id, "1")
    room["pm25"].append("sensor.other_pm")
    hass.states.async_set("sensor.other_pm", "8")
    entry = await _setup(hass, {**OPTIONS, "rooms": [room], "stale_after": 240})
    freezer.tick(timedelta(hours=5))
    _states(hass)
    await _evaluate(hass, entry)
    manager = entry.runtime_data
    assert manager._stale_now == {"sensor.other_pm"}
    reading = manager.readings["sejour"]
    assert reading.pm25 == reading.pm10 == 1
    assert reading.aqi is not None
    for key in ("pm25", "pm10", "air_quality"):
        hass.states.async_set(room[key][0], "unavailable")
    await _evaluate(hass, entry)
    reading = manager.readings["sejour"]
    assert reading.pm25 is reading.pm10 is reading.aqi is None
