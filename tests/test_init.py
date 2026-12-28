"""Setup, YAML import, notifications, device commands, actions and options flow in Home Assistant."""

from __future__ import annotations

import asyncio
import copy
import os
from datetime import UTC, timedelta
from unittest.mock import patch

import pytest
import yaml
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import EVENT_CALL_SERVICE
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.smart_comfort import async_import_yaml, yaml_hash
from custom_components.smart_comfort.config import build_settings
from custom_components.smart_comfort.const import ACTION_SNOOZE, COMMAND_RETRY, DOMAIN

OPTIONS = {
    "notify": ["notify.phone"],
    "outdoor_temperature": ["sensor.out1", "sensor.out2"],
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


def _states(hass: HomeAssistant, sejour: float = 21.0, chambre: float = 21.0, window: str = "off") -> None:
    hass.states.async_set("sensor.out1", "24")
    hass.states.async_set("sensor.out2", "26")
    hass.states.async_set("sensor.t_sejour", str(sejour))
    hass.states.async_set("sensor.t_chambre", str(chambre))
    hass.states.async_set("binary_sensor.w_sejour", window)
    hass.states.async_set("fan.sejour", "off", {"percentage": 0})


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


async def test_one_grouped_notification(hass: HomeAssistant, notify, fan_calls) -> None:
    mobile = async_mock_service(hass, "notify", "mobile_app_phone")
    _states(hass, sejour=27.5, chambre=28.0)
    entry = await _setup(hass, {**OPTIONS, "notify": ["notify.phone", "notify.mobile_app_phone"]})
    await _evaluate(hass, entry)
    assert len(notify) == 1
    data = notify[0].data
    assert "2" in data["title"]
    assert "Séjour" in data["message"] and "Chambre" in data["message"]
    assert data["data"]["tag"] == "smart_comfort"
    assert [a["action"] for a in data["data"]["actions"]] == [ACTION_SNOOZE, "SMART_COMFORT_ACK"]
    # Still hot: nothing more, on the interval either.
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=5))
    await _evaluate(hass, entry)
    assert len(notify) == 1
    assert hass.states.get("sensor.smart_comfort_active_alerts").state == "2"
    # The fan of the room was turned on (23 °C by default), so the Séjour too_hot is handled now.
    assert fan_calls["turn_on"]
    # Back to normal: the notification is cleared, on the Companion app only.
    _states(hass)
    await _evaluate(hass, entry)
    assert mobile[-1].data == {"message": "clear_notification", "data": {"tag": "smart_comfort"}}
    assert len(mobile) == 2
    assert len(notify) == 1


async def test_snooze_action_from_notification(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, chambre=28.0)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    assert len(notify) == 1
    hass.bus.async_fire("mobile_app_notification_action", {"action": ACTION_SNOOZE})
    await hass.async_block_till_done()
    ep = entry.runtime_data.engine.episodes["chambre|too_hot"]
    assert ep.snoozed_until is not None


async def test_services(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass)
    entry = await _setup(hass)
    await hass.services.async_call(DOMAIN, "snooze", {"rooms": ["Chambre"], "duration": 30}, blocking=True)
    _states(hass, chambre=28.0)
    await _evaluate(hass, entry)
    assert notify == []
    await hass.services.async_call(DOMAIN, "unsnooze", {}, blocking=True)
    await hass.async_block_till_done()
    assert len(notify) == 1
    result = await hass.services.async_call(DOMAIN, "notify_now", {}, blocking=True, return_response=True)
    assert result == {"sent": True}
    assert len(notify) == 2
    config = await hass.services.async_call(DOMAIN, "get_config", {}, blocking=True, return_response=True)
    assert config == {"options": dict(entry.options)}


async def test_notifications_switch(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass)
    entry = await _setup(hass)
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.smart_comfort_notifications"}, blocking=True
    )
    _states(hass, chambre=28.0)
    await _evaluate(hass, entry)
    assert notify == []
    assert hass.states.get("sensor.smart_comfort_chambre_comfort").state == "too_hot"


async def test_comfort_score(hass: HomeAssistant, notify, fan_calls) -> None:
    """100 with nothing wrong, a share kept for each problem under way by its severity (too hot: a warning, 56 %)."""
    _states(hass)
    entry = await _setup(hass)
    state = hass.states.get("sensor.smart_comfort_chambre_comfort_score")
    assert state.state == "100"
    assert state.attributes["unit_of_measurement"] == "%"
    assert state.attributes["state_class"] == "measurement"
    _states(hass, chambre=28.0)
    await _evaluate(hass, entry)
    assert hass.states.get("sensor.smart_comfort_chambre_comfort_score").state == "56"


async def test_state_survives_reload(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, chambre=28.0)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    assert len(notify) == 1
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _evaluate(hass, entry)
    assert len(notify) == 1


async def test_yaml_import(hass: HomeAssistant, notify) -> None:
    _states(hass)
    yaml = {"notify": ["notify.phone"], "rooms": [{"name": "Séjour", "temperature": "sensor.t_sejour"}]}
    assert await async_setup_component(hass, DOMAIN, {DOMAIN: yaml})
    await hass.async_block_till_done()
    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 1
    entry = entries[0]
    assert entry.state is ConfigEntryState.LOADED
    assert entry.data["yaml_hash"] == yaml_hash(dict(entry.options))
    assert entry.options["rooms"][0]["name"] == "Séjour"


async def test_config_and_options_flow(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"notify": ["phone"], "outdoor_temperature": [], "outdoor_aggregate": "min"}
    )
    assert result["type"] == "create_entry"
    entry = result["result"]
    assert entry.options["notify"] == ["notify.phone"]
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == "menu"
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "add_room"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "name": "Chambre Léa",
            "temperature": ["sensor.t_lea"],
            "fans": ["fan.lea"],
            "overrides": {"too_hot_threshold": 25, "fan_preset": "Brise Naturelle"},
        },
    )
    assert result["type"] == "create_entry"
    room = entry.options["rooms"][0]
    assert room["alerts"] == {"too_hot": {"threshold": 25.0}}
    assert room["control"] == {"fans": {"preset": "Brise Naturelle"}}

    # Same name again: refused.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "add_room"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"name": "chambre lea", "overrides": {}}
    )
    assert result["errors"] == {"name": "name_exists"}

    # Alert settings.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "alerts"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"kind": "co2_high"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"enabled": True, "threshold": 1000, "hysteresis": 100, "delay": 5, "severity": "warning", "escalation": 300},
    )
    assert result["type"] == "create_entry"
    assert entry.options["alerts"]["co2_high"]["threshold"] == 1000
    assert entry.options["rooms"][0]["name"] == "Chambre Léa"


async def test_yaml_reimport_only_when_changed(hass: HomeAssistant) -> None:
    yaml = {"rooms": [{"name": "A"}]}

    async def import_(options: dict) -> None:
        async_import_yaml(hass, options)
        await hass.async_block_till_done()

    await import_(yaml)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    # Changed in the UI, same YAML at the next start: the UI change stays.
    hass.config_entries.async_update_entry(entry, options={"rooms": [{"name": "A"}, {"name": "B"}]})
    await hass.async_block_till_done()
    await import_(yaml)
    assert len(entry.options["rooms"]) == 2
    # YAML changed: only its changes apply (A removed, C added), the room added in the UI stays.
    await import_({"rooms": [{"name": "C"}]})
    assert entry.options["rooms"] == [{"name": "B"}, {"name": "C"}]
    assert entry.data["yaml"] == {"rooms": [{"name": "C"}]}


async def test_yaml_change_replacing_a_ui_change_is_reported(hass: HomeAssistant) -> None:
    async_import_yaml(hass, {"digest_window": 5})
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    hass.config_entries.async_update_entry(entry, options={"digest_window": 10, "quiet_start": "22:00:00"})
    await hass.async_block_till_done()
    assert async_import_yaml(hass, {"digest_window": 3}) == ["digest_window"]
    await hass.async_block_till_done()
    assert entry.options == {"digest_window": 3, "quiet_start": "22:00:00"}
    assert ir.async_get(hass).async_get_issue(DOMAIN, "yaml_conflicts") is not None
    # A later change without conflict clears the repair.
    assert async_import_yaml(hass, {"digest_window": 4}) == []
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, "yaml_conflicts") is None


async def test_yaml_from_before_the_merge(hass: HomeAssistant) -> None:
    """An entry with only the hash keeps its UI changes while the YAML is the same, and records that YAML."""
    yaml = {"rooms": [{"name": "A"}]}
    entry = MockConfigEntry(
        domain=DOMAIN, data={"yaml_hash": yaml_hash(yaml)}, options={"rooms": [{"name": "A"}, {"name": "B"}]}
    )
    entry.add_to_hass(hass)
    assert async_import_yaml(hass, yaml) is None
    assert entry.data["yaml"] == yaml
    assert len(entry.options["rooms"]) == 2


async def test_reload_action(hass: HomeAssistant) -> None:
    yaml = {"digest_window": 5}
    with patch("custom_components.smart_comfort.async_integration_yaml_config", return_value={DOMAIN: yaml}) as conf:
        assert await async_setup_component(hass, DOMAIN, {DOMAIN: yaml})
        await hass.async_block_till_done()
        entry = hass.config_entries.async_entries(DOMAIN)[0]
        hass.config_entries.async_update_entry(entry, options={"digest_window": 5, "reminder": 30})
        await hass.async_block_till_done()
        result = await hass.services.async_call(DOMAIN, "reload", blocking=True, return_response=True)
        assert result == {"applied": False, "conflicts": []}
        conf.return_value = {DOMAIN: {"digest_window": 7}}
        result = await hass.services.async_call(DOMAIN, "reload", blocking=True, return_response=True)
        await hass.async_block_till_done()
        assert result == {"applied": True, "conflicts": []}
        assert entry.options == {"digest_window": 7, "reminder": 30}
        conf.return_value = None
        with pytest.raises(ServiceValidationError):
            await hass.services.async_call(DOMAIN, "reload", blocking=True, return_response=True)


async def test_failed_notification_is_sent_again(hass: HomeAssistant, fan_calls) -> None:
    calls = []

    async def failing(call) -> None:
        calls.append(call)
        if len(calls) == 1:
            raise RuntimeError("offline")

    hass.services.async_register("notify", "phone", failing)
    _states(hass, chambre=28.0)
    entry = await _setup(hass)  # First evaluation: the notifier fails.
    assert len(calls) == 1
    assert entry.runtime_data.last_notification is None
    assert entry.runtime_data.engine.episodes["chambre|too_hot"].notified_at is None
    await _evaluate(hass, entry)
    assert len(calls) == 2
    assert entry.runtime_data.last_notification is not None
    await _evaluate(hass, entry)
    assert len(calls) == 2


async def test_failed_command_is_retried(hass: HomeAssistant, notify, freezer) -> None:
    calls = []

    async def failing(call) -> None:
        calls.append(call)
        raise RuntimeError("timeout")

    hass.services.async_register("fan", "turn_on", failing)
    for service in ("set_percentage", "set_preset_mode", "turn_off"):
        async_mock_service(hass, "fan", service)
    _states(hass, sejour=24.0)
    entry = await _setup(hass)
    sent = len(calls)
    assert sent >= 1
    assert "fan.sejour" not in entry.runtime_data.controller.targets
    # Not at every evaluation (a lasting error would flood the log), but once the retry delay is over.
    await _evaluate(hass, entry)
    assert len(calls) == sent
    freezer.tick(timedelta(minutes=COMMAND_RETRY))
    await _evaluate(hass, entry)
    assert len(calls) == sent + 1


async def test_failed_command_applied_anyway_follows_manual_changes(hass: HomeAssistant, notify, freezer) -> None:
    calls = []

    async def failing(call) -> None:
        calls.append(call)
        raise RuntimeError("timeout")

    hass.services.async_register("fan", "turn_on", failing)
    for service in ("set_percentage", "set_preset_mode", "turn_off"):
        async_mock_service(hass, "fan", service)
    _states(hass, sejour=24.0)
    entry = await _setup(hass)
    controller = entry.runtime_data.controller
    sent = len(calls)
    # The command timed out but the fan turned on anyway: Smart Comfort's target, the room is handled.
    freezer.tick(timedelta(minutes=2))
    hass.states.async_set("fan.sejour", "on", {"percentage": 50})
    await _evaluate(hass, entry)
    assert controller.targets["fan.sejour"] == "on"
    assert "sejour" in entry.runtime_data.handled
    assert controller.failures == {}
    # Turned off by hand during what was the retry delay: a manual override, not turned on again.
    hass.states.async_set("fan.sejour", "off", {"percentage": 0})
    await hass.async_block_till_done()
    assert "fan.sejour" in controller.overrides
    freezer.tick(timedelta(minutes=COMMAND_RETRY))
    await _evaluate(hass, entry)
    assert len(calls) == sent


async def test_no_command_to_an_unavailable_device(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, sejour=24.0)
    hass.states.async_set("fan.sejour", "unavailable")
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    assert fan_calls["turn_on"] == []
    assert "fan.sejour" not in entry.runtime_data.controller.targets
    # Back: the command goes at once, without a retry delay.
    hass.states.async_set("fan.sejour", "off", {"percentage": 0})
    await _evaluate(hass, entry)
    assert len(fan_calls["turn_on"]) == 1


async def test_failed_device_paused(hass: HomeAssistant, notify, fan_calls, freezer, caplog) -> None:
    from custom_components.smart_comfort.const import FAILURE_PAUSE
    from custom_components.smart_comfort.control import Command

    calls = []

    async def broken(call) -> None:
        calls.append(call)
        raise TypeError("a coroutine was expected, got None")

    hass.services.async_register("light", "turn_on", broken)
    _states(hass)
    entry = await _setup(hass)
    m = entry.runtime_data
    commands = [
        Command("light.a", "light", "turn_on", {"brightness_pct": 40}),
        Command("light.a", "light", "turn_on", {"color_temp_kelvin": 3000}),
    ]
    sent = await m._run(commands, dt_util.utcnow())
    # The second command of the light is not sent after the first one failed.
    assert [ok for _, ok in sent] == [False]
    assert len(calls) == 1
    assert "no command to it for" in caplog.text
    caplog.clear()
    # Paused: nothing sent, nothing logged.
    freezer.tick(timedelta(minutes=FAILURE_PAUSE - 1))
    assert await m._run(commands[:1], dt_util.utcnow()) == []
    assert len(calls) == 1
    assert "failed" not in caplog.text
    freezer.tick(timedelta(minutes=1))
    await m._run(commands[:1], dt_util.utcnow())
    assert len(calls) == 2


async def test_timeout_logged_at_debug(hass: HomeAssistant, notify, fan_calls, caplog) -> None:
    import logging

    from custom_components.smart_comfort.control import Command

    async def slow(call) -> None:
        raise TimeoutError

    hass.services.async_register("light", "turn_on", slow)
    _states(hass)
    entry = await _setup(hass)
    caplog.set_level(logging.DEBUG, logger="custom_components.smart_comfort")
    sent = await entry.runtime_data._run([Command("light.a", "light", "turn_on")], dt_util.utcnow())
    assert [ok for _, ok in sent] == [False]
    records = [r for r in caplog.records if "light.a" in r.getMessage()]
    assert records and all(r.levelno == logging.DEBUG for r in records)


async def test_removed_outdoor_entity_ends_episodes(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, window="on")
    hass.states.async_set("sensor.out1", "5")
    hass.states.async_set("sensor.out2", "6")
    alerts = {**OPTIONS["alerts"], "window_open_cold": {"enabled": True, "delay": 0}}
    entry = await _setup(hass, {**OPTIONS, "alerts": alerts})
    await _evaluate(hass, entry)
    episodes = entry.runtime_data.engine.episodes
    assert "sejour|window_open_cold" in episodes
    # One outdoor sensor deleted, the other one still there: still known.
    hass.states.async_remove("sensor.out1")
    await _evaluate(hass, entry)
    assert "sejour|window_open_cold" in episodes
    # The other one unavailable: unknown for now, the episode holds.
    hass.states.async_set("sensor.out2", "unavailable")
    await _evaluate(hass, entry)
    assert "sejour|window_open_cold" in episodes
    # Both deleted: gone for good, the episode ends.
    hass.states.async_remove("sensor.out2")
    await _evaluate(hass, entry)
    assert "sejour|window_open_cold" not in episodes


async def test_snooze_keys_survive_restart(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, sejour=28.0, chambre=28.0)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    assert len(notify) == 1
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    # A new problem comes up after the notification: the Snooze button only covers what it showed.
    engine = entry.runtime_data.engine
    assert sorted(engine.last_keys) == ["chambre|too_hot", "sejour|too_hot"]
    hass.bus.async_fire("mobile_app_notification_action", {"action": ACTION_SNOOZE})
    await hass.async_block_till_done()
    assert "*" not in engine.snoozes
    assert engine.episodes["chambre|too_hot"].snoozed_until is not None


async def test_weather_and_fahrenheit_outdoor(hass: HomeAssistant, notify) -> None:
    entry = await _setup(hass, {**OPTIONS, "outdoor_temperature": ["weather.home", "sensor.out_f"]})
    hass.states.async_set("weather.home", "sunny", {"temperature": 20.0, "temperature_unit": "°C"})
    hass.states.async_set("sensor.out_f", "77", {"unit_of_measurement": "°F"})
    assert entry.runtime_data.outdoor() == 20.0
    hass.states.async_set("weather.home", "sunny", {"temperature": 86.0, "temperature_unit": "°F"})
    assert entry.runtime_data.outdoor() == 25.0


async def test_unavailable_opening_left_out(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass)
    entry = await _setup(hass)
    m = entry.runtime_data
    room = m.settings.rooms[0]
    hass.states.async_set("binary_sensor.w_sejour", "unavailable")
    now = dt_util.utcnow()
    assert m.reading(room, now)[0].open is None
    later = now + timedelta(minutes=11)
    assert m.reading(room, later)[0].open == []
    assert m.ignored_openings(room, later) == ["binary_sensor.w_sejour"]


async def test_removed_sensor_entity_ends_episode(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, chambre=28.0)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    assert "chambre|too_hot" in entry.runtime_data.engine.episodes
    hass.states.async_set("sensor.t_chambre", "unavailable")
    await _evaluate(hass, entry)
    assert "chambre|too_hot" in entry.runtime_data.engine.episodes
    hass.states.async_remove("sensor.t_chambre")
    await _evaluate(hass, entry)
    assert "chambre|too_hot" not in entry.runtime_data.engine.episodes


async def test_stop_waits_for_the_evaluation(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass)
    entry = await _setup(hass)
    m = entry.runtime_data
    await m._lock.acquire()
    stop = hass.async_create_task(m.async_stop())
    await asyncio.sleep(0)
    assert not stop.done()
    m.engine.shown = True  # Changed by the evaluation in progress.
    m._lock.release()
    await stop
    assert hass.data[DOMAIN]["state"]["engine"]["shown"] is True


async def test_switch_states_restored_before_entities(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass)
    entry = await _setup(hass)
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.smart_comfort_device_control"}, blocking=True
    )
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.data[DOMAIN]["state"]["control_enabled"] is False


async def test_family_switch_restored_before_entities(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass)
    entry = await _setup(hass)
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.smart_comfort_fan_control"}, blocking=True
    )
    assert entry.runtime_data.families == {
        "climate": True,
        "fans": False,
        "purifiers": True,
        "dehumidifiers": True,
        "heating": True,
        "covers": True,
    }
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.data[DOMAIN]["state"]["families"]["fans"] is False


async def test_family_off_puts_back_to_rest_what_it_started(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, sejour=24.0)
    entry = await _setup(hass)
    assert fan_calls["turn_on"], "turned on by Smart Comfort: too warm"
    hass.states.async_set("fan.sejour", "on", {"percentage": 50})
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.smart_comfort_fan_control"}, blocking=True
    )
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in fan_calls["turn_off"]] == ["fan.sejour"], "back to rest, once"
    assert "fan.sejour" not in entry.runtime_data.controller.targets
    # Left alone from now on: no command any more, even still too warm.
    hass.states.async_set("fan.sejour", "off", {"percentage": 0})
    await _evaluate(hass, entry)
    assert len(fan_calls["turn_on"]) == 1


async def test_remove_entry_forgets_the_state(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, chambre=28.0)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert "state" not in hass.data.get(DOMAIN, {})


async def test_options_flow_keeps_emptied_fields_empty(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Smart Comfort", data={}, options={})
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "control"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "enabled": True,
            "manual_override": 60,
            "suppress_when_handled": True,
            "climate": {"cool_above": 23, "off_below": 21, "setpoint": 22, "closed_for": 2, "off_on_open": 1},
            "fans": {},
            "purifiers": {"keep_on": False, "open_preset": "Turbo"},
        },
    )
    assert result["type"] == "create_entry"
    settings = build_settings(dict(entry.options))
    assert settings.control_start is None and settings.control_end is None
    assert "wait_covers" not in entry.options["control"]["climate"]
    control = entry.options["control"]
    assert control["fans"]["on_above"] is None and control["fans"]["off_below"] is None
    assert control["purifiers"]["open_percentage"] is None

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "alerts"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"kind": "ventilate"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"enabled": True, "threshold": 2, "hysteresis": 0.5, "delay": 15, "severity": "info", "escalation": 2},
    )
    assert result["type"] == "create_entry"
    assert build_settings(dict(entry.options)).rooms == ()
    assert entry.options["alerts"]["ventilate"]["min_indoor"] is None


async def test_options_flow_invalid_value_shows_error(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Smart Comfort", data={}, options={})
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "general"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "notify": ["notify."],
            "outdoor_temperature": [],
            "outdoor_aggregate": "min",
            "digest_window": 5,
            "reminder": 0,
            "snooze_duration": 240,
            "startup_grace": 10,
            "clear_when_resolved": True,
            "critical_volume": 0.5,
            "tag": "smart_comfort",
        },
    )
    assert result["type"] == "form"
    assert result["errors"] == {"base": "invalid_options"}


async def test_renamed_room_keeps_its_sensor(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"notify": [], "outdoor_temperature": [], "outdoor_aggregate": "min"}
    )
    entry = result["result"]
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "add_room"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"name": "Bureau", "overrides": {}})
    assert entry.options["rooms"][0]["id"] == "bureau"
    await hass.async_block_till_done()
    assert hass.states.get("sensor.smart_comfort_bureau_comfort") is not None

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "edit_room"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"room": "0"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"name": "Office", "overrides": {}})
    await hass.async_block_till_done()
    assert entry.options["rooms"][0]["id"] == "bureau"
    registry = er.async_get(hass)
    sensors = [e for e in er.async_entries_for_config_entry(registry, entry.entry_id) if "_room_" in e.unique_id]
    assert [e.unique_id for e in sensors] == [f"{entry.entry_id}_room_bureau"]

    # Removed: its sensor leaves the registry.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "remove_room"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"rooms": ["0"]})
    await hass.async_block_till_done()
    sensors = [e for e in er.async_entries_for_config_entry(registry, entry.entry_id) if "_room_" in e.unique_id]
    assert sensors == []
    scores = [e for e in er.async_entries_for_config_entry(registry, entry.entry_id) if "_comfort_" in e.unique_id]
    assert scores == []


PURIFIER_OPTIONS = {
    "notify": [],
    "outdoor_temperature": ["sensor.out1"],
    "digest_window": 0,
    "startup_grace": 0,
    "control": {"start": "00:00", "end": "00:00"},
    "rooms": [
        {
            "name": "Séjour",
            "temperature": "sensor.t_sejour",
            "openings": ["binary_sensor.w_sejour"],
            "purifiers": [
                {"entity_id": "fan.p", "mode_select": "select.p_mode", "open_mode": "manual", "closed_mode": "auto"}
            ],
        }
    ],
}


async def _purifier_setup(hass: HomeAssistant):
    # The select integration first (Smart Comfort's household mode loads it): its services, then the mock over them.
    assert await async_setup_component(hass, "select", {})
    select = async_mock_service(hass, "select", "select_option")
    for service in ("turn_on", "turn_off", "set_percentage", "set_preset_mode"):
        async_mock_service(hass, "fan", service)
    hass.states.async_set("sensor.out1", "20")
    hass.states.async_set("sensor.t_sejour", "21")
    hass.states.async_set("binary_sensor.w_sejour", "on")
    hass.states.async_set("fan.p", "on", {"preset_mode": "Auto", "percentage": 30})
    hass.states.async_set("select.p_mode", "auto")
    entry = await _setup(hass, PURIFIER_OPTIONS)
    await _evaluate(hass, entry)
    # The purifier applies the boost.
    hass.states.async_set("select.p_mode", "manual")
    hass.states.async_set("fan.p", "on", {"preset_mode": None, "percentage": 100})
    await hass.async_block_till_done()
    return entry, select


async def test_purifier_answer_to_mode_select_is_not_manual(hass: HomeAssistant, freezer) -> None:
    entry, select = await _purifier_setup(hass)
    controller = entry.runtime_data.controller
    # Window closed long after the boost: only the mode select is sent.
    freezer.tick(timedelta(minutes=10))
    hass.states.async_set("binary_sensor.w_sejour", "off")
    await _evaluate(hass, entry)
    assert [c.data["option"] for c in select] == ["manual", "auto"]
    # The purifier answers on its fan entity, in its own context: not a manual change.
    hass.states.async_set("select.p_mode", "auto")
    hass.states.async_set("fan.p", "on", {"preset_mode": "Auto", "percentage": 30})
    await hass.async_block_till_done()
    assert "fan.p" not in controller.overrides
    # Window opened again: boosted again.
    freezer.tick(timedelta(minutes=10))
    hass.states.async_set("binary_sensor.w_sejour", "on")
    await _evaluate(hass, entry)
    assert [c.data["option"] for c in select] == ["manual", "auto", "manual"]


async def test_purifier_changed_by_hand_after_mode_select_is_manual(hass: HomeAssistant, freezer) -> None:
    entry, select = await _purifier_setup(hass)
    controller = entry.runtime_data.controller
    freezer.tick(timedelta(minutes=10))
    hass.states.async_set("binary_sensor.w_sejour", "off")
    await _evaluate(hass, entry)
    hass.states.async_set("select.p_mode", "auto")
    hass.states.async_set("fan.p", "on", {"preset_mode": "Auto", "percentage": 30})
    await hass.async_block_till_done()
    # Changed by hand once the grace period of the command is over: control paused.
    freezer.tick(timedelta(minutes=5))
    hass.states.async_set("fan.p", "on", {"preset_mode": "Sleep", "percentage": 10})
    await hass.async_block_till_done()
    assert "fan.p" in controller.overrides
    hass.states.async_set("binary_sensor.w_sejour", "on")
    await _evaluate(hass, entry)
    assert [c.data["option"] for c in select] == ["manual", "auto"]


async def test_noise(hass: HomeAssistant, notify) -> None:
    hass.states.async_set("sensor.t", "21")
    hass.states.async_set("sensor.n", "72")
    hass.states.async_set("sensor.street", "70")
    hass.states.async_set("sensor.street2", "64")
    hass.states.async_set("binary_sensor.w", "on")
    options = {
        "notify": ["notify.phone"],
        "digest_window": 0,
        "startup_grace": 0,
        "outdoor_noise": ["sensor.street", "sensor.street2"],
        "alerts": {"noise_high": {"delay": 0}, "noisy_outside": {"delay": 0}},
        "rooms": [{"name": "Bureau", "temperature": "sensor.t", "noise": "sensor.n", "openings": ["binary_sensor.w"]}],
    }
    entry = await _setup(hass, options)
    await _evaluate(hass, entry)
    manager = entry.runtime_data
    assert manager.outdoor_noise() == 67.0  # Mean of the outdoor sensors.
    assert sorted(manager.engine.episodes) == ["bureau|noise_high", "bureau|noisy_outside"]
    assert len(notify) == 1
    assert "72 dB" in notify[0].data["message"]
    attrs = hass.states.get("sensor.smart_comfort_bureau_comfort").attributes
    assert attrs["noise"] == 72.0


async def test_outdoor_air(hass: HomeAssistant, notify) -> None:
    hass.states.async_set("sensor.t", "21")
    hass.states.async_set("sensor.atmo", "4")
    hass.states.async_set("sensor.aqi", "120", {"device_class": "aqi"})
    hass.states.async_set("binary_sensor.w", "on")
    options = {
        "notify": ["notify.phone"],
        "digest_window": 0,
        "startup_grace": 0,
        "outdoor_air_quality": ["sensor.atmo"],
        "outdoors": [{"name": "Terrasse", "air_quality": ["sensor.aqi"]}],
        "alerts": {"bad_air_outside": {"delay": 0}},
        "rooms": [{"name": "Bureau", "temperature": "sensor.t", "openings": ["binary_sensor.w"]}],
    }
    entry = await _setup(hass, options)
    await _evaluate(hass, entry)
    manager = entry.runtime_data
    # The worst: Atmo 4 (poor) against a US AQI of 120 (level 3).
    assert manager.outdoor_air() == 4.0
    assert sorted(manager.engine.episodes) == ["bureau|bad_air_outside"]
    assert "4/6" in notify[0].data["message"]
    attrs = hass.states.get("sensor.smart_comfort_active_alerts").attributes
    assert attrs["outdoor_air_quality"] == 4.0


def test_air_level() -> None:
    from homeassistant.core import State

    from custom_components.smart_comfort.manager import air_level

    def level(state: str, **attrs):
        return air_level(State("sensor.x", state, attrs))

    assert level("2") == 2.0  # European index.
    assert level("0") is None  # Atmo: no data.
    assert level("35", device_class="aqi") == 1.0
    assert level("160") == 4.0  # Above 6: a US AQI.
    assert level("400", device_class="aqi") == 6.0
    assert level("poor") == 4.0
    assert level("Très mauvais") == 5.0
    assert level("unavailable") is None
    assert level("whatever") is None


async def test_alerts_calendar(hass: HomeAssistant, notify, fan_calls, freezer) -> None:
    """An alert is an event from when it started; once over it stays in the calendar, with its worst value."""
    _states(hass, chambre=28.0)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    calendar = next(s.entity_id for s in hass.states.async_all("calendar"))
    state = hass.states.get(calendar)
    assert state.state == "on"
    assert "Chambre" in state.attributes["message"]
    freezer.tick(timedelta(minutes=20))
    _states(hass, chambre=29.5)
    await _evaluate(hass, entry)
    freezer.tick(timedelta(minutes=20))
    _states(hass)
    await _evaluate(hass, entry)
    assert hass.states.get(calendar).state == "off"

    history = entry.runtime_data.engine.history
    assert [(h["room"], h["kind"], h["peak"]) for h in history][-1][1:] == ("too_hot", 29.5)
    now = dt_util.utcnow()
    response = await hass.services.async_call(
        "calendar",
        "get_events",
        {"entity_id": calendar, "start_date_time": now - timedelta(hours=2), "end_date_time": now},
        blocking=True,
        return_response=True,
    )
    events = response[calendar]["events"]
    chambre = [e for e in events if "Chambre" in e["summary"]]
    assert len(chambre) == 1
    assert "Too hot" in chambre[0]["summary"]
    # The worst value of the episode, not the last one.
    assert "29.5 °C" in chambre[0]["description"]
    assert chambre[0]["location"] == "Chambre"

    # Kept across a reload.
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(entry.runtime_data.engine.history) == len(history)


def test_history_kept_90_days_and_pending_episodes_dropped() -> None:
    from datetime import datetime

    from custom_components.smart_comfort.engine import Engine, Episode

    engine = Engine(build_settings(OPTIONS))
    now = datetime(2026, 11, 7, 12, tzinfo=UTC)
    engine._finish(Episode("x", "too_hot", now - timedelta(minutes=5)), now)
    assert engine.history == []
    active = Episode("x", "too_hot", now - timedelta(days=100), value=27.0, active=True)
    engine._finish(active, now - timedelta(days=95))
    engine._finish(Episode("x", "too_hot", now - timedelta(hours=2), value=27.0, active=True), now)
    engine.evaluate(now, {}, None)
    assert len(engine.history) == 1
    restored = Engine(build_settings(OPTIONS))
    restored.restore(engine.as_dict())
    assert restored.history == engine.history


async def test_commands_of_different_devices_run_together_lights_first(hass: HomeAssistant, notify, fan_calls) -> None:
    from custom_components.smart_comfort.control import Command

    _states(hass)
    entry = await _setup(hass)
    m = entry.runtime_data
    log: list[tuple[str, str]] = []
    running: set[str] = set()
    seen_together: list[int] = []

    async def command(cmd: Command, now) -> bool:
        log.append(("start", cmd.entity_id))
        running.add(cmd.entity_id)
        seen_together.append(len(running))
        await asyncio.sleep(0.01)
        running.discard(cmd.entity_id)
        log.append(("end", cmd.entity_id))
        return cmd.entity_id != "fan.b"

    m._command = command
    commands = [
        Command("fan.a", "fan", "turn_on", device="fan.a"),
        Command("light.a", "light", "turn_on", device="light.a"),
        Command("fan.a", "fan", "set_percentage", {"percentage": 50}, device="fan.a"),
        Command("fan.b", "fan", "turn_on", device="fan.b"),
        Command("light.b", "light", "turn_on", device="light.b"),
        Command("select.a_mode", "select", "select_option", {"option": "auto"}, device="fan.a"),
    ]
    sent = await m._run(commands, dt_util.utcnow())
    # Results in the order of the commands.
    assert [(c, ok) for c, ok in sent] == [(c, c.entity_id != "fan.b") for c in commands]
    # The lights first, both at once.
    assert log[:2] == [("start", "light.a"), ("start", "light.b")]
    last_light = max(i for i, (_, e) in enumerate(log) if e.startswith("light."))
    assert all(e.startswith("light.") for _, e in log[: last_light + 1])
    # Then the two fans at once, the commands of one device in order.
    assert max(seen_together) == 2
    fan_a = [e for kind, e in log if kind == "start" and e in ("fan.a", "select.a_mode")]
    assert fan_a == ["fan.a", "fan.a", "select.a_mode"]
    assert log.index(("start", "fan.b")) < log.index(("end", "fan.a"))


async def test_notification_sent_after_the_evaluation_lock(hass: HomeAssistant, fan_calls) -> None:
    calls: list = []
    release = asyncio.Event()

    async def phone(call) -> None:
        calls.append(call)
        await release.wait()

    _states(hass)
    entry = await _setup(hass)
    m = entry.runtime_data
    hass.services.async_register("notify", "phone", phone)
    hass.states.async_set("sensor.t_chambre", "28.0")
    evaluation = hass.async_create_task(m.async_evaluate())
    while not calls:
        await asyncio.sleep(0)
    # The notifier is slow: the lock is free, another evaluation goes through without sending it again.
    assert not m._lock.locked()
    await asyncio.wait_for(m.async_evaluate(), 1)
    assert len(calls) == 1
    assert m.engine.episodes["chambre|too_hot"].notified_at is None
    release.set()
    await evaluation
    await hass.async_block_till_done()
    assert m.engine.episodes["chambre|too_hot"].notified_at is not None
    assert m._deliveries == 0
    # Sent once, so nothing more at the next evaluation.
    await _evaluate(hass, entry)
    assert len(calls) == 1


async def test_stop_waits_for_the_notification(hass: HomeAssistant, fan_calls) -> None:
    calls: list = []
    release = asyncio.Event()

    async def phone(call) -> None:
        calls.append(call)
        await release.wait()

    _states(hass)
    entry = await _setup(hass)
    m = entry.runtime_data
    hass.services.async_register("notify", "phone", phone)
    hass.states.async_set("sensor.t_chambre", "28.0")
    evaluation = hass.async_create_task(m.async_evaluate())
    while not calls:
        await asyncio.sleep(0)
    stop = hass.async_create_task(m.async_stop())
    await asyncio.sleep(0.01)
    assert not stop.done()
    release.set()
    await evaluation
    await stop
    # The state handed to the next instance knows the notification went out.
    episodes = hass.data[DOMAIN]["state"]["engine"]["episodes"]
    assert [e["notified_at"] is not None for e in episodes if e["room"] == "chambre"] == [True]


async def test_failed_clear_is_tried_again(hass: HomeAssistant, notify, fan_calls, freezer, caplog) -> None:
    """A clear no phone got is tried again later (not at every evaluation), reported once."""
    calls: list = []
    fail = False

    async def mobile(call) -> None:
        calls.append(call)
        if fail:
            raise RuntimeError("phone unreachable")

    hass.services.async_register("notify", "mobile_app_phone", mobile)
    _states(hass, chambre=28.0)
    entry = await _setup(hass, {**OPTIONS, "notify": ["notify.mobile_app_phone"]})
    m = entry.runtime_data
    await _evaluate(hass, entry)
    assert m.engine.shown
    fail = True
    _states(hass)
    await _evaluate(hass, entry)
    assert calls[-1].data["message"] == "clear_notification"
    assert m.engine.shown
    tried = len(calls)
    # Not at the next evaluation: after a minute.
    await _evaluate(hass, entry)
    assert len(calls) == tried
    freezer.tick(timedelta(minutes=1))
    await _evaluate(hass, entry)
    assert len(calls) == tried + 1
    warnings = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert sum("Could not clear the notification" in w for w in warnings) == 1
    assert sum("Notification with notify.mobile_app_phone failed" in w for w in warnings) == 1
    fail = False
    freezer.tick(timedelta(minutes=2))
    await _evaluate(hass, entry)
    assert calls[-1].data["message"] == "clear_notification"
    assert not m.engine.shown
    assert m.engine.clear_failures == 0
    sent = len(calls)
    await _evaluate(hass, entry)
    assert len(calls) == sent


async def test_clear_not_lost_on_stop(hass: HomeAssistant, fan_calls) -> None:
    """A clear still waiting when the integration stops is handed to the next instance."""
    mobile = async_mock_service(hass, "notify", "mobile_app_phone")
    _states(hass, chambre=28.0)
    entry = await _setup(hass, {**OPTIONS, "notify": ["notify.mobile_app_phone"]})
    m = entry.runtime_data
    await _evaluate(hass, entry)
    assert m.engine.shown
    _states(hass)
    await m._notify_lock.acquire()  # A notification on its way: the clear waits for it.
    evaluation = hass.async_create_task(m.async_evaluate())
    await asyncio.sleep(0.01)
    assert m._deliveries == 1
    stop = hass.async_create_task(m.async_stop())
    await asyncio.sleep(0)
    m._notify_lock.release()
    await evaluation
    await stop
    assert len(mobile) == 1
    assert hass.data[DOMAIN]["state"]["engine"]["shown"] is True


async def test_state_written_only_when_changed(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, chambre=28.0)
    entry = await _setup(hass)
    m = entry.runtime_data
    writes: list = []
    original = m.store.async_delay_save
    m.store.async_delay_save = lambda data, delay: (writes.append(delay), original(data, delay))
    # Nothing changed since the evaluation at setup: nothing written.
    await _evaluate(hass, entry)
    await _evaluate(hass, entry)
    assert writes == []
    _states(hass, chambre=29.0)
    await _evaluate(hass, entry)
    assert writes


async def test_calendar_parses_the_history_once(hass: HomeAssistant, notify, fan_calls, freezer) -> None:
    _states(hass, chambre=28.0)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    freezer.tick(timedelta(minutes=20))
    _states(hass)
    await _evaluate(hass, entry)
    freezer.tick(timedelta(minutes=5))
    calendar = hass.data["entity_components"]["calendar"].get_entity(
        next(s.entity_id for s in hass.states.async_all("calendar"))
    )
    parsed: list = []
    original = calendar._event
    calendar._event = lambda record: (parsed.append(record), original(record))[1]
    # Already parsed when the state was written: nothing parsed again.
    assert calendar.event is None
    assert calendar.event is None
    assert parsed == []
    # A new finished alert: the history is parsed again, once.
    _states(hass, sejour=28.0)
    await _evaluate(hass, entry)
    freezer.tick(timedelta(minutes=20))
    _states(hass)
    await _evaluate(hass, entry)
    await _evaluate(hass, entry)
    history = entry.runtime_data.engine.history
    assert len(history) == 2
    # Its state only looks at the alerts going on: the history isn't parsed at each state write.
    assert not any(any(r is h for h in history) for r in parsed)
    # Listing the events parses it once, then reuses it.
    now = dt_util.utcnow()
    for _ in range(2):
        await calendar.async_get_events(hass, now - timedelta(days=1), now + timedelta(days=1))
    assert sum(any(r is h for h in history) for r in parsed) == 2


async def test_polluted_air_boosts_the_purifier_then_restores_it(hass: HomeAssistant, notify, freezer) -> None:
    """The living room at 47 µg/m³ with its purifier in manual: the alert, the purifier boosted (handled), restored."""
    assert await async_setup_component(hass, "select", {})
    select = async_mock_service(hass, "select", "select_option")
    fans = {s: async_mock_service(hass, "fan", s) for s in ("turn_on", "set_percentage", "set_preset_mode")}
    registry = er.async_get(hass)
    homekit = registry.async_get_or_create("sensor", "homekit_controller", "aq1", suggested_object_id="p_air_quality")
    hass.states.async_set("sensor.p_pm2_5_density", "47", {"device_class": "pm25"})
    hass.states.async_set(homekit.entity_id, "2", {"device_class": "aqi"})
    hass.states.async_set("select.p_mode", "automatic", {"options": ["automatic", "manual"]})
    hass.states.async_set("fan.p", "on", {"percentage": 30})
    options = {
        "notify": ["notify.phone"],
        "digest_window": 0,
        "startup_grace": 0,
        "alerts": {"polluted_air": {"delay": 0}},
        "rooms": [
            {
                "name": "Séjour",
                "pm25": ["sensor.p_pm2_5_density"],
                "air_quality": [homekit.entity_id],
                "purifiers": [{"entity_id": "fan.p", "mode_select": "select.p_mode", "open_mode": "manual"}],
            }
        ],
    }
    entry = await _setup(hass, options)
    await _evaluate(hass, entry)
    manager = entry.runtime_data
    assert manager.engine.episodes["sejour|polluted_air"].active
    # Boosted in the same evaluation, so handled by the purifier: no notification.
    assert [c.data["option"] for c in select] == ["manual"]
    assert [c.data["percentage"] for c in fans["set_percentage"]] == [100]
    assert manager.controller.targets["fan.p"] == "purify"
    assert "sejour|polluted_air" in manager.handled
    assert notify == []
    attrs = hass.states.get("sensor.smart_comfort_sejour_comfort").attributes
    assert attrs["pm25"] == 47.0 and attrs["air_quality"] == 2.0 and attrs["handled"]
    alert = hass.states.get("sensor.smart_comfort_active_alerts").attributes["alerts"][0]
    assert (alert["kind"], alert["value"], alert["metric"], alert["handled"]) == ("polluted_air", 47.0, "pm25", True)
    # The HomeKit index (1 to 5) is taken as is: 5 (poor) alone keeps the alert.
    hass.states.async_set("select.p_mode", "manual", {"options": ["automatic", "manual"]})
    hass.states.async_set("fan.p", "on", {"percentage": 100})  # Its answer, within the grace: not by hand.
    await hass.async_block_till_done()
    assert "fan.p" not in manager.controller.overrides
    freezer.tick(timedelta(minutes=5))
    hass.states.async_set("sensor.p_pm2_5_density", "12", {"device_class": "pm25"})
    hass.states.async_set(homekit.entity_id, "5", {"device_class": "aqi"})
    await _evaluate(hass, entry)
    assert manager.engine.episodes["sejour|polluted_air"].details["metric"] == "aqi"
    # Clean air: back to automatic, at its speed before.
    hass.states.async_set(homekit.entity_id, "1", {"device_class": "aqi"})
    await _evaluate(hass, entry)
    assert not manager.engine.episodes
    assert [c.data["option"] for c in select] == ["manual", "automatic"]
    assert [c.data["percentage"] for c in fans["set_percentage"]] == [100, 30]


def test_indoor_air_level() -> None:
    from homeassistant.core import State

    from custom_components.smart_comfort.manager import indoor_air_level

    homekit = State("sensor.x", "4", {"device_class": "aqi"})
    assert indoor_air_level(homekit, homekit=True) == 4.0  # HomeKit 4: inferior.
    assert indoor_air_level(homekit) == 1.0  # A US AQI of 4: good.
    assert indoor_air_level(State("sensor.x", "0", {}), homekit=True) is None
    assert indoor_air_level(State("sensor.x", "160", {"device_class": "aqi"})) == 4.0


async def _file_setup(hass: HomeAssistant, tmp_path, text: str | None, config: dict | None = None):
    hass.config.config_dir = str(tmp_path)
    path = tmp_path / "smart_comfort.yaml"
    if text is not None:
        path.write_text(text)
    assert await async_setup_component(hass, DOMAIN, config or {})
    await hass.async_block_till_done()
    return path


def _edit(path, text: str) -> None:
    """Write the file with a later modification time than the last one seen."""
    mtime = path.stat().st_mtime
    path.write_text(text)
    os.utime(path, (mtime + 10, mtime + 10))


async def _poll(hass: HomeAssistant) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=6))
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_file_both_ways(hass: HomeAssistant, tmp_path) -> None:
    original = "# My comfort\ndigest_window: 5  # five minutes\nreminder: 30\n"
    path = await _file_setup(hass, tmp_path, original, {DOMAIN: {"digest_window": 9}})
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    # The file is the configuration: the block of configuration.yaml is left out.
    assert entry.options == {"digest_window": 5, "reminder": 30}
    # Saved in the UI: only what changed is written, comments and the rest kept; the previous file in .bak.
    hass.config_entries.async_update_entry(
        entry, options={"digest_window": 7, "reminder": 30, "quiet_start": "22:00:00", "rooms": [{"name": "Séjour"}]}
    )
    await hass.async_block_till_done()
    text = path.read_text()
    assert text.startswith("# My comfort\ndigest_window: 7  # five minutes\nreminder: 30\n")
    assert yaml.safe_load(text)["quiet_start"] == "22:00:00"  # Quoted: YAML 1.1 would read a number.
    assert (tmp_path / "smart_comfort.yaml.bak").read_text() == original
    # Edited file: applied at the next check, unless the watch is off.
    _edit(path, "smart_comfort:\n  digest_window: 3\n")
    await _poll(hass)
    assert entry.options == {"digest_window": 3}
    hass.config_entries.async_update_entry(entry, options={"digest_window": 3, "file_watch": False})
    await hass.async_block_till_done()
    _edit(path, path.read_text().replace("digest_window: 3", "digest_window: 2"))
    await _poll(hass)
    assert entry.options["digest_window"] == 3
    # Removed: the options stay, the file is not written again.
    path.unlink()
    await _poll(hass)
    hass.config_entries.async_update_entry(entry, options={"digest_window": 4})
    await hass.async_block_till_done()
    assert not path.exists()


async def test_file_write_off(hass: HomeAssistant, tmp_path) -> None:
    path = await _file_setup(hass, tmp_path, "digest_window: 5\nfile_write: false\n")
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    hass.config_entries.async_update_entry(entry, options={"digest_window": 8, "file_write": False})
    await hass.async_block_till_done()
    assert path.read_text() == "digest_window: 5\nfile_write: false\n"


async def test_empty_file_gets_the_options(hass: HomeAssistant, tmp_path) -> None:
    path = await _file_setup(hass, tmp_path, None, {DOMAIN: {"digest_window": 6}})
    path.write_text("")
    await _poll(hass)
    text = path.read_text()
    assert text.startswith("# Smart Comfort configuration")
    assert yaml.safe_load(text) == {"digest_window": 6}


async def test_invalid_file_is_left_alone(hass: HomeAssistant, tmp_path) -> None:
    path = await _file_setup(hass, tmp_path, "digest_window: 5\n")
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    _edit(path, "digest_window: [oops\n")
    await _poll(hass)
    assert entry.options == {"digest_window": 5}
    assert ir.async_get(hass).async_get_issue(DOMAIN, "file_invalid") is not None
    # A UI save doesn't overwrite the file being edited.
    hass.config_entries.async_update_entry(entry, options={"digest_window": 8})
    await hass.async_block_till_done()
    assert path.read_text() == "digest_window: [oops\n"
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "reload", blocking=True, return_response=True)
    _edit(path, "digest_window: 2\n")
    result = await hass.services.async_call(DOMAIN, "reload", blocking=True, return_response=True)
    await hass.async_block_till_done()
    assert result == {"applied": True, "conflicts": []}
    assert entry.options == {"digest_window": 2}
    assert ir.async_get(hass).async_get_issue(DOMAIN, "file_invalid") is None


async def test_file_secret_and_includes(hass: HomeAssistant, tmp_path) -> None:
    (tmp_path / "secrets.yaml").write_text("phone: notify.phone\n")
    rooms = tmp_path / "comfort_rooms"
    rooms.mkdir()
    (rooms / "living.yaml").write_text("# Living room\n- name: Séjour  # main room\n  temperature: sensor.t1\n")
    (rooms / "office.yaml").write_text("- name: Bureau\n")
    (tmp_path / "alerts.yaml").write_text("too_hot:\n  threshold: 27  # summer\n")
    path = await _file_setup(
        hass,
        tmp_path,
        "notify:\n  - !secret phone\nalerts: !include alerts.yaml\nrooms: !include_dir_merge_list comfort_rooms/\n",
    )
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.options["notify"] == ["notify.phone"]
    assert [r["name"] for r in entry.options["rooms"]] == ["Séjour", "Bureau"]
    options = {
        "notify": ["notify.phone"],
        "alerts": {"too_hot": {"threshold": 28}},
        "rooms": [{"name": "Séjour", "temperature": "sensor.t2"}, {"name": "Cuisine"}],
    }
    hass.config_entries.async_update_entry(entry, options=options)
    await hass.async_block_till_done()
    # The main file keeps its tags; each change lands in the file it comes from.
    assert path.read_text() == (
        "notify:\n  - !secret phone\nalerts: !include alerts.yaml\nrooms: !include_dir_merge_list comfort_rooms/\n"
    )
    assert (tmp_path / "alerts.yaml").read_text() == "too_hot:\n  threshold: 28  # summer\n"
    assert (
        rooms / "living.yaml"
    ).read_text() == "# Living room\n- name: Séjour  # main room\n  temperature: sensor.t2\n"
    assert (rooms / "office.yaml").read_text() == ""
    assert yaml.safe_load((rooms / "cuisine.yaml").read_text()) == [{"name": "Cuisine"}]
    # Read back: the same options, nothing applied.
    await _poll(hass)
    assert entry.options == options


async def test_panel_conflict_and_file_creation(hass: HomeAssistant, tmp_path, hass_ws_client) -> None:
    path = await _file_setup(hass, tmp_path, None, {DOMAIN: {"digest_window": 6}})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/file/create"})
    result = (await client.receive_json())["result"]
    assert result["file"]["name"] == "smart_comfort.yaml"
    assert yaml.safe_load(path.read_text()) == {"digest_window": 6}
    await client.send_json_auto_id({"type": f"{DOMAIN}/config"})
    config = (await client.receive_json())["result"]
    assert config["file"]["name"] == "smart_comfort.yaml"
    # The file changes while the panel edits: saving shows a conflict, until forced.
    _edit(path, "digest_window: 9\n")
    await _poll(hass)
    save = {"type": f"{DOMAIN}/config/save", "options": {"digest_window": 1}, "revision": config["revision"]}
    await client.send_json_auto_id(save)
    conflict = (await client.receive_json())["result"]["conflict"]
    assert conflict["options"] == {"digest_window": 9}
    await client.send_json_auto_id({**save, "force": True})
    assert (await client.receive_json())["result"]["options"] == {"digest_window": 1}
    await hass.async_block_till_done()
    assert yaml.safe_load(path.read_text()) == {"digest_window": 1}


async def test_presence_moved_to_house_rules(hass: HomeAssistant) -> None:
    # Lights on presence (2.0): still read, no longer applied, and a repair proposes the migration to House Rules.
    hass.states.async_set("binary_sensor.entrance", "on")
    hass.states.async_set("light.entrance", "off", {"supported_color_modes": ["brightness"]})
    turn_on = async_mock_service(hass, "light", "turn_on")
    options = {
        "startup_grace": 0,
        "rooms": [
            {"name": "Entrance", "presence": {"sensors": ["binary_sensor.entrance"], "lights": ["light.entrance"]}},
            {"name": "Office"},
        ],
    }
    entry = MockConfigEntry(domain=DOMAIN, title="Smart Comfort", data={}, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await entry.runtime_data.async_evaluate()
    await hass.async_block_till_done()
    assert turn_on == []
    assert [room.presence_moved for room in entry.runtime_data.settings.rooms] == [True, False]
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "presence_moved")
    assert issue is not None and issue.translation_placeholders["rooms"] == "- Entrance"
    # Removed from the room: the repair goes.
    hass.config_entries.async_update_entry(entry, options={**options, "rooms": [{"name": "Entrance"}]})
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, "presence_moved") is None


async def test_dehumidifier_and_heating_in_home_assistant(hass: HomeAssistant, notify) -> None:
    """A damp cellar: its dehumidifier dries (the alerts it handles not notified), its tank and its stove watched."""
    humidifier = {s: async_mock_service(hass, "humidifier", s) for s in ("turn_on", "turn_off", "set_mode")}
    climate = {s: async_mock_service(hass, "climate", s) for s in ("set_hvac_mode", "set_temperature", "turn_off")}
    hass.states.async_set("sensor.out", "4")
    hass.states.async_set("sensor.out_h", "80")
    hass.states.async_set("sensor.t_cave", "12")
    hass.states.async_set("sensor.h_cave", "85")
    hass.states.async_set("humidifier.cave", "off", {"mode": "auto", "available_modes": ["auto", "dry"]})
    hass.states.async_set("binary_sensor.tank", "off")
    hass.states.async_set("climate.stove", "off", {"hvac_modes": ["off", "heat"], "temperature": 18})
    hass.states.async_set("sensor.pellets", "12")
    options = {
        "notify": ["notify.phone"],
        "outdoor_temperature": ["sensor.out"],
        "outdoor_humidity": ["sensor.out_h"],
        "digest_window": 0,
        "startup_grace": 0,
        "alerts": {"humidity_high": {"delay": 0}, "pellets_low": {"delay": 0}},
        "rooms": [
            {
                "name": "Cave",
                "type": "annex",
                "temperature": "sensor.t_cave",
                "humidity": "sensor.h_cave",
                "dehumidifiers": [
                    {
                        "entity_id": "humidifier.cave",
                        "mode": "dry",
                        "tank": "binary_sensor.tank",
                        "prefer_airing": False,
                    }
                ],
                "heating": [{"entity_id": "climate.stove", "stove": True, "pellets": "sensor.pellets"}],
            }
        ],
    }
    entry = await _setup(hass, {**options, "annex_alerts": {"humidity_high": {"delay": 0}}})
    await _evaluate(hass, entry)
    assert humidifier["turn_on"][0].data == {"entity_id": "humidifier.cave"}
    assert humidifier["set_mode"][0].data == {"entity_id": "humidifier.cave", "mode": "dry"}
    # The annex's stove: frost protection.
    assert climate["set_hvac_mode"][0].data == {"entity_id": "climate.stove", "hvac_mode": "heat"}
    assert climate["set_temperature"][0].data == {"entity_id": "climate.stove", "temperature": 7.0}
    hass.states.async_set("humidifier.cave", "on", {"mode": "dry"})
    hass.states.async_set("climate.stove", "heat", {"hvac_modes": ["off", "heat"], "temperature": 7.0})
    hass.states.async_set("binary_sensor.tank", "on")
    await _evaluate(hass, entry)
    await _evaluate(hass, entry)
    kinds = {e.kind for e in entry.runtime_data.engine.active()}
    assert {"humidity_high", "tank_full", "pellets_low"} <= kinds
    # Its tank full, the dehumidifier no longer dries: the high humidity is notified too, with the tank and pellets.
    message = notify[-1].data["message"]
    assert "tank" in message and "pellets" in message and "humidity" in message
    status = hass.states.get("switch.smart_comfort_dehumidifier_control")
    assert status is not None and status.state == "on"
    assert hass.states.get("switch.smart_comfort_heating_control").state == "on"


async def test_airing_wait_counts_from_the_damp_episode(hass: HomeAssistant, notify) -> None:
    """Closing the windows after airing starts the suggestion again, not the dehumidifier's wait."""
    hass.states.async_set("sensor.out", "8")
    hass.states.async_set("sensor.out_h", "60")
    hass.states.async_set("sensor.t", "18")
    hass.states.async_set("sensor.h", "80")
    hass.states.async_set("binary_sensor.w", "off")
    hass.states.async_set("switch.dry", "off")
    options = {
        "notify": ["notify.phone"],
        "outdoor_temperature": ["sensor.out"],
        "outdoor_humidity": ["sensor.out_h"],
        "startup_grace": 0,
        "alerts": {"humidity_high": {"delay": 0}},
        "rooms": [
            {
                "name": "Cave",
                "temperature": "sensor.t",
                "humidity": "sensor.h",
                "openings": ["binary_sensor.w"],
                "dehumidifiers": ["switch.dry"],
            }
        ],
    }
    entry = await _setup(hass, options)
    # Mocked once set up: the integration's own switches load the real switch actions.
    switch = {s: async_mock_service(hass, "switch", s) for s in ("turn_on", "turn_off")}
    m = entry.runtime_data
    await _evaluate(hass, entry)
    assert not switch["turn_on"]  # Airing would dry the room: the dehumidifier waits.
    damp = m.engine.episodes["cave|humidity_high"]
    # 40 min later the windows were opened and closed again: the suggestion starts over, the wait is over all the same.
    damp.since -= timedelta(minutes=40)
    m.engine.episodes.pop("cave|air_to_dry")
    await _evaluate(hass, entry)
    assert switch["turn_on"][0].data == {"entity_id": "switch.dry"}
    # The sensors read once per evaluation: the room's comfort and score from the same reading.
    assert m.readings["cave"].humidity == 80
    assert hass.states.get("sensor.smart_comfort_cave_comfort").attributes["humidity"] == 80


async def test_measurement_only_device_change_is_not_evaluated(hass: HomeAssistant, notify, fan_calls) -> None:
    """A thermostat's current temperature (what it measures) changing alone evaluates nothing again."""
    _states(hass)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    m = entry.runtime_data
    hass.states.async_set("fan.sejour", "off", {"percentage": 0, "current_temperature": 21})
    await hass.async_block_till_done()
    assert m._debounce is None
    hass.states.async_set("fan.sejour", "off", {"percentage": 30, "current_temperature": 21})
    await hass.async_block_till_done()
    assert m._debounce is not None


async def test_unchanged_status_not_sent_again(hass: HomeAssistant, hass_ws_client, notify, fan_calls) -> None:
    _states(hass)
    entry = await _setup(hass)
    await _evaluate(hass, entry)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "smart_comfort/subscribe"})
    assert (await client.receive_json())["success"]
    assert "status" in (await client.receive_json())["event"]
    await _evaluate(hass, entry)  # Nothing changed: no new message.
    _states(hass, sejour=27.5)
    await _evaluate(hass, entry)
    event = (await client.receive_json())["event"]
    assert next(r for r in event["status"]["rooms"] if r["room_id"] == "sejour")["temperature"] == 27.5


async def test_heating_setpoints_in_fahrenheit(hass: HomeAssistant, notify) -> None:
    """A °F system: setpoints sent in °F, the device's read back in °C, not sent again once applied."""
    from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

    hass.config.units = US_CUSTOMARY_SYSTEM
    hass.states.async_set("sensor.t", "62.6", {"unit_of_measurement": "°F"})  # 17 °C
    hass.states.async_set("climate.r", "heat", {"hvac_modes": ["off", "heat"], "temperature": 60})
    calls = async_mock_service(hass, "climate", "set_temperature")
    entry = await _setup(
        hass,
        {
            "startup_grace": 0,
            "rooms": [{"name": "Bureau", "temperature": "sensor.t", "heating": ["climate.r"]}],
        },
    )
    await _evaluate(hass, entry)
    assert calls[-1].data == {"entity_id": "climate.r", "temperature": 68}  # 20 °C
    hass.states.async_set("climate.r", "heat", {"hvac_modes": ["off", "heat"], "temperature": 68})
    await _evaluate(hass, entry)
    await _evaluate(hass, entry)
    assert len(calls) == 1


async def test_tank_full_stop_is_not_a_manual_change(hass: HomeAssistant, notify, freezer) -> None:
    """A dehumidifier stopping as its tank fills is not paused: it dries again once the tank is emptied."""
    hass.states.async_set("sensor.t", "18")
    hass.states.async_set("sensor.h", "80")
    hass.states.async_set("binary_sensor.tank", "off")
    hass.states.async_set("switch.dry", "off")
    entry = await _setup(
        hass,
        {
            "startup_grace": 0,
            "rooms": [
                {
                    "name": "Cave",
                    "temperature": "sensor.t",
                    "humidity": "sensor.h",
                    "dehumidifiers": [{"entity_id": "switch.dry", "tank": "binary_sensor.tank"}],
                }
            ],
        },
    )
    switch = {s: async_mock_service(hass, "switch", s) for s in ("turn_on", "turn_off")}
    m = entry.runtime_data
    await _evaluate(hass, entry)
    hass.states.async_set("switch.dry", "on")
    freezer.tick(timedelta(minutes=5))
    # The device stops (reported first), then its tank sensor turns on.
    hass.states.async_set("switch.dry", "off")
    await hass.async_block_till_done()
    hass.states.async_set("binary_sensor.tank", "on")
    await hass.async_block_till_done()
    assert "switch.dry" not in m.controller.overrides
    await _evaluate(hass, entry)
    hass.states.async_set("binary_sensor.tank", "off")
    await _evaluate(hass, entry)
    assert switch["turn_on"][-1].data == {"entity_id": "switch.dry"}


async def test_presence_from_a_calendar_and_several_entities(hass: HomeAssistant) -> None:
    """Away while a calendar of absences has an event on, or when none of the other entities sees anyone home."""
    entry = await _setup(hass, {**OPTIONS, "presence": ["person.a", "person.b", "calendar.absences"]})
    manager = entry.runtime_data
    assert manager.settings.presence == ("person.a", "person.b", "calendar.absences")
    hass.states.async_set("calendar.absences", "off")
    hass.states.async_set("person.a", "not_home")
    hass.states.async_set("person.b", "home")
    assert manager.nobody_home() is False
    hass.states.async_set("person.b", "not_home")
    assert manager.nobody_home() is True
    hass.states.async_set("person.b", "home")
    hass.states.async_set("calendar.absences", "on")
    assert manager.nobody_home() is True
    # A single entity (the option before 2.4) still works.
    entry2 = await _setup(hass, {**OPTIONS, "presence": "calendar.absences"})
    assert entry2.runtime_data.settings.presence == ("calendar.absences",)


COVER_OPTIONS = {
    "notify": ["notify.phone"],
    "outdoor_temperature": ["sensor.out1"],
    "digest_window": 0,
    "startup_grace": 0,
    "control": {"covers": {"delay": 0}},
    "rooms": [{"name": "Bureau", "temperature": "sensor.t", "covers": [{"entity_id": "cover.s", "facing": "south"}]}],
}


async def _cover_setup(hass: HomeAssistant, freezer, features: int = 15):
    # In the day: the quiet night (22:00-07:00 local) holds the covers.
    freezer.move_to(dt_util.now().replace(hour=14, minute=0, second=0, microsecond=0))
    hass.states.async_set("sensor.out1", "30")
    hass.states.async_set("sensor.t", "25")
    hass.states.async_set("sun.sun", "above_horizon", {"elevation": 50, "azimuth": 180})
    attrs = {"current_position": 100, "device_class": "shutter", "supported_features": features}
    hass.states.async_set("cover.s", "open", attrs)
    calls = {s: async_mock_service(hass, "cover", s) for s in ("set_cover_position", "open_cover", "close_cover")}
    entry = await _setup(hass, COVER_OPTIONS)
    await _evaluate(hass, entry)
    return entry, calls


async def test_cover_closes_for_the_sun_and_its_moves_are_not_manual(hass: HomeAssistant, freezer) -> None:
    entry, calls = await _cover_setup(hass, freezer)
    controller = entry.runtime_data.controller
    assert [c.data["position"] for c in calls["set_cover_position"]] == [0]
    # A slow shutter: closing, then closed two minutes later, both answers to the command.
    hass.states.async_set(
        "cover.s", "closing", {"current_position": 60, "device_class": "shutter", "supported_features": 15}
    )
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=2))
    hass.states.async_set(
        "cover.s", "closed", {"current_position": 0, "device_class": "shutter", "supported_features": 15}
    )
    await hass.async_block_till_done()
    assert "cover.s" not in controller.overrides
    await _evaluate(hass, entry)
    assert entry.runtime_data.handled == {"bureau"}
    # Raised by hand later: left alone.
    freezer.tick(timedelta(minutes=10))
    hass.states.async_set(
        "cover.s", "opening", {"current_position": 30, "device_class": "shutter", "supported_features": 15}
    )
    await hass.async_block_till_done()
    assert "cover.s" not in controller.overrides  # Still moving.
    hass.states.async_set(
        "cover.s", "open", {"current_position": 70, "device_class": "shutter", "supported_features": 15}
    )
    await hass.async_block_till_done()
    assert "cover.s" in controller.overrides


async def test_cover_without_position_is_closed(hass: HomeAssistant, freezer) -> None:
    _entry, calls = await _cover_setup(hass, freezer, features=3)
    assert len(calls["close_cover"]) == 1
    assert not calls["set_cover_position"]


async def test_options_flow_keeps_wait_covers(hass: HomeAssistant) -> None:
    """Not in the options form: set in the YAML or the panel, kept when the form is saved."""
    options = {"control": {"climate": {"wait_covers": 0}, "fans": {"wait_covers": 5}}}
    entry = MockConfigEntry(domain=DOMAIN, title="Smart Comfort", data={}, options=options)
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "control"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "enabled": True,
            "manual_override": 60,
            "suppress_when_handled": True,
            "climate": {"cool_above": 23, "off_below": 21, "setpoint": 22, "closed_for": 2, "off_on_open": 1},
            "fans": {},
            "purifiers": {"keep_on": False},
        },
    )
    assert result["type"] == "create_entry"
    settings = build_settings(dict(entry.options))
    assert entry.options["control"]["climate"]["wait_covers"] == 0
    assert entry.options["control"]["fans"]["wait_covers"] == 5
    assert settings.rooms == ()


async def test_change_by_a_user_during_the_startup_grace_is_manual(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, sejour=21.0)
    entry = await _setup(hass, {**OPTIONS, "startup_grace": 10})
    manager = entry.runtime_data
    manager.started_at = dt_util.utcnow()
    controller = manager.controller
    controller.targets["fan.sejour"] = "on"
    hass.states.async_set("fan.sejour", "on", {"percentage": 50})
    await hass.async_block_till_done()
    # The device settling on its state while Home Assistant starts: not a manual change.
    assert "fan.sejour" not in controller.overrides
    # Turned off from the dashboard or the app: a manual change, startup grace or not.
    hass.states.async_set("fan.sejour", "off", {"percentage": 0}, context=Context(user_id="user"))
    await hass.async_block_till_done()
    assert "fan.sejour" in controller.overrides


async def test_change_by_homekit_during_the_startup_grace_is_manual(hass: HomeAssistant, notify, fan_calls) -> None:
    _states(hass, sejour=21.0)
    entry = await _setup(hass, {**OPTIONS, "startup_grace": 10})
    manager = entry.runtime_data
    manager.started_at = dt_util.utcnow()
    controller = manager.controller
    controller.targets["fan.sejour"] = "on"
    hass.states.async_set("fan.sejour", "on", {"percentage": 50})
    await hass.async_block_till_done()
    # HomeKit, Siri or an automation call an action without a user: the change it causes is made by someone.
    context = Context()
    hass.bus.async_fire(EVENT_CALL_SERVICE, {"domain": "fan", "service": "turn_off"}, context=context)
    await hass.async_block_till_done()
    hass.states.async_set("fan.sejour", "off", {"percentage": 0}, context=context)
    await hass.async_block_till_done()
    assert "fan.sejour" in controller.overrides


async def test_switch_heater_power_and_cut_off(hass: HomeAssistant, notify, fan_calls) -> None:
    """A heater on a smart plug: read as a thermostat (heating from its power), switched off at the setpoint."""
    options = {
        **OPTIONS,
        "rooms": [
            {
                "name": "Bedroom",
                "temperature": "sensor.t_bedroom",
                "heating": [{"entity_id": "switch.heater", "comfort": 21, "power": "sensor.heater_power"}],
            }
        ],
    }
    _states(hass)
    hass.states.async_set("sensor.out1", "5")
    hass.states.async_set("sensor.out2", "5")
    hass.states.async_set("sensor.t_bedroom", "21.2")
    hass.states.async_set("switch.heater", "on")
    hass.states.async_set("sensor.heater_power", "1500")
    entry = await _setup(hass, options)
    # After the setup: its switch platform registers the real switch actions.
    switch_calls = {s: async_mock_service(hass, "switch", s) for s in ("turn_on", "turn_off")}
    manager = entry.runtime_data
    room = manager.settings.rooms[0]
    state = manager.device_states(room)["switch.heater"]
    assert (state.hvac_mode, state.hvac_action) == ("heat", "heating")
    hass.states.async_set("sensor.heater_power", "0.4")
    assert manager.device_states(room)["switch.heater"].hvac_action == "idle"
    hass.states.async_set("sensor.heater_power", "1.2", {"unit_of_measurement": "kW"})
    assert manager.device_states(room)["switch.heater"].hvac_action == "heating"
    hass.states.async_set("sensor.heater_power", "0.002", {"unit_of_measurement": "kW"})
    assert manager.device_states(room)["switch.heater"].hvac_action == "idle"
    manager.controller.targets.clear()
    await _evaluate(hass, entry)
    assert [c.data["entity_id"] for c in switch_calls["turn_off"]] == ["switch.heater"]
    assert switch_calls["turn_on"] == []


async def test_household_mode_select(hass: HomeAssistant) -> None:
    """The household mode: auto follows the vacation entity and the presence; a mode chosen wins; kept on reload."""
    _states(hass)
    hass.states.async_set("input_boolean.vacances", "off")
    entry = await _setup(hass, {**OPTIONS, "vacation": "input_boolean.vacances"})
    manager = entry.runtime_data
    state = hass.states.get("select.smart_comfort_household_mode")
    assert state is not None and state.state == "auto"
    assert state.attributes["options"] == ["auto", "home", "away", "vacation", "guests"]
    assert manager.mode() == "home"
    hass.states.async_set("input_boolean.vacances", "on")
    assert manager.mode() == "vacation" and manager.away()
    assert manager.gates(dt_util.utcnow()).hold, "on vacation only the critical alerts go out"
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.smart_comfort_household_mode", "option": "guests"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert manager.mode() == "guests" and not manager.away() and manager.engine.guests
    assert hass.states.get("select.smart_comfort_household_mode").attributes["in_force"] == "guests"
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.household_mode == "guests"


async def test_briefing_tariff_and_day_sensor(hass: HomeAssistant, notify) -> None:
    """The forecast read from the weather entity, the day sensor, the briefing sent on demand, the expensive hours."""
    from homeassistant.core import SupportsResponse

    today = dt_util.now().replace(hour=12, minute=0, second=0, microsecond=0)
    forecast = {
        "weather.home": {
            "forecast": [
                {"datetime": today.isoformat(), "temperature": 31.0, "templow": 18.0},
                {"datetime": (today + timedelta(days=1)).isoformat(), "temperature": 33.0, "templow": 19.0},
            ]
        }
    }
    calls = async_mock_service(
        hass, "weather", "get_forecasts", response=forecast, supports_response=SupportsResponse.ONLY
    )
    _states(hass)
    hass.states.async_set("sensor.tarif", "HP")
    entry = await _setup(
        hass, {**OPTIONS, "forecast": "weather.home", "tariff": "sensor.tarif", "briefing_time": "07:00"}
    )
    manager = entry.runtime_data
    await manager._refresh_forecast(dt_util.utcnow(), force=True)
    await _evaluate(hass, entry)
    assert {c.data["type"] for c in calls} == {"daily", "hourly"}
    assert manager.day.kind == "very_hot" and manager.day.high == 31.0 and manager.day.tomorrow_high == 33.0
    state = hass.states.get("sensor.smart_comfort_today")
    assert state.state == "very_hot" and state.attributes["expensive"] is True
    # Expensive hours: cooling later, heating lower (no pre-cooling while expensive).
    assert manager.offsets() == (1.0, -1.5)
    hass.states.async_set("sensor.tarif", "HC")
    assert manager.offsets() == (-1.0, 0.0)
    await hass.services.async_call(DOMAIN, "send_briefing", {}, blocking=True)
    await hass.async_block_till_done()
    assert notify[-1].data["title"] == "Very hot day · 31.0 °C"


async def test_can_close_airing_sensor_and_unresponsive_repair(hass: HomeAssistant, notify, freezer) -> None:
    """A window opened to air out CO₂: "you can close it now" once back to the target in the cold, the airing sensor
    telling to close; a fan that never shows its command: sent again, then listed in a repair."""
    options = {
        **OPTIONS,
        "control": {"confirm_tries": 1},
        "rooms": [{**OPTIONS["rooms"][0], "co2": "sensor.co2_sejour"}, OPTIONS["rooms"][1]],
    }
    # Midday, in the window boost hours: the fan's commands below depend on them (the test failed out of them).
    freezer.move_to(dt_util.now().replace(hour=12, minute=0, second=0, microsecond=0))
    _states(hass, sejour=24.0)
    hass.states.async_set("sensor.out1", "8")
    hass.states.async_set("sensor.out2", "9")
    hass.states.async_set("sensor.co2_sejour", "1400")
    fans = async_mock_service(hass, "fan", "turn_on")
    async_mock_service(hass, "fan", "set_percentage")
    entry = await _setup(hass, options)
    manager = entry.runtime_data
    await _evaluate(hass, entry)
    assert hass.states.get("sensor.smart_comfort_sejour_airing").state == "open"
    hass.states.async_set("binary_sensor.w_sejour", "on")
    await _evaluate(hass, entry)
    assert manager.aired["sejour"][1] == 1400.0
    assert hass.states.get("sensor.smart_comfort_sejour_airing").state == "keep_open"
    freezer.tick(timedelta(minutes=10))
    hass.states.async_set("sensor.co2_sejour", "760")
    await _evaluate(hass, entry)
    state = hass.states.get("sensor.smart_comfort_sejour_airing")
    assert state.state == "close" and state.attributes["reason"] == "cold" and state.attributes["ach"] > 0
    assert "sejour|can_close" in manager.engine.episodes
    assert any("you can close" in call.data["message"] for call in notify)
    # The fan turned on for the heat never shows it: sent again once, then a repair.
    hass.states.async_set("binary_sensor.w_sejour", "off")
    await _evaluate(hass, entry)
    assert "sejour|can_close" not in manager.engine.episodes
    sent = len(fans)
    for _ in range(2):
        freezer.tick(timedelta(minutes=4))
        await _evaluate(hass, entry)
    assert len(fans) == sent + 1
    assert manager.controller.unresponsive == {"fan.sejour"}
    assert ir.async_get(hass).async_get_issue(DOMAIN, "unresponsive_devices") is not None


async def test_cover_winter_mode_on_a_cold_day(hass: HomeAssistant, freezer) -> None:
    """Winter in auto from the outdoor temperature (no seasonal targets): the shutter opens for the sun."""
    freezer.move_to(dt_util.now().replace(hour=13, minute=0, second=0, microsecond=0))
    hass.states.async_set("sensor.out1", "5")
    hass.states.async_set("sensor.t", "19")
    hass.states.async_set("sun.sun", "above_horizon", {"elevation": 20, "azimuth": 180})
    attrs = {"current_position": 20, "device_class": "shutter", "supported_features": 15}
    hass.states.async_set("cover.s", "open", attrs)
    calls = async_mock_service(hass, "cover", "set_cover_position")
    options = {**COVER_OPTIONS, "control": {"covers": {"winter": "auto"}}}
    entry = await _setup(hass, options)
    await _evaluate(hass, entry)
    assert entry.runtime_data.winter() is True
    assert [c.data["position"] for c in calls] == [100]


async def test_simulation_sends_nothing_and_suggestions_apply(hass: HomeAssistant, hass_ws_client) -> None:
    """Simulation: the fan's commands logged as simulated, none sent, the reason shown; off: applied for real. A
    suggestion accepted from the panel changes the options."""
    _states(hass, sejour=25.0)
    fans = async_mock_service(hass, "fan", "turn_on")
    async_mock_service(hass, "fan", "set_percentage")
    entry = await _setup(hass)
    manager = entry.runtime_data
    fans.clear()
    manager.controller.targets.clear()
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.smart_comfort_simulation"}, blocking=True)
    await _evaluate(hass, entry)
    assert hass.states.get("switch.smart_comfort_simulation").state == "on"
    assert fans == [] and manager.simulation_until is not None
    assert manager.activity.as_list()[0]["simulated"] is True
    device = hass.states.get("sensor.smart_comfort_sejour_comfort").attributes["devices"]["fan.sejour"]
    assert device["reason"] == "Blowing: the room is warm" and device["reason_code"] == "blowing"
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.smart_comfort_simulation"}, blocking=True
    )
    await _evaluate(hass, entry)
    assert len(fans) == 1
    # A too hot alert notified again and again, never acknowledged: its threshold moved, from the panel.
    now = dt_util.utcnow()
    manager.engine.history = [
        {
            "room": "sejour",
            "kind": "too_hot",
            "end": (now - timedelta(hours=h)).isoformat(),
            "notified": True,
            "acknowledged": False,
        }
        for h in range(5)
    ]
    assert [g["id"] for g in manager.suggestions()] == ["alert_threshold:sejour:too_hot"]
    client = await hass_ws_client(hass)
    message = {"type": f"{DOMAIN}/suggestion", "suggestion": "alert_threshold:sejour:too_hot", "accept": True}
    await client.send_json({"id": 1, **message})
    assert (await client.receive_json())["result"] == {"done": True}
    await hass.async_block_till_done()
    assert entry.options["rooms"][0]["alerts"]["too_hot"]["threshold"] == 28.0


async def test_schedule_looks_back_at_the_tariff_and_ahead_in_the_vacation_calendar(hass: HomeAssistant):
    """Today's expensive hours from the tariff's history (none lost on a restart), yesterday's as the likely rest of
    today, and each forecast day's household mode from the vacation calendar."""
    from homeassistant.core import State, SupportsResponse

    _states(hass)
    hass.states.async_set("sensor.tariff", "hp")
    entry = await _setup(hass, {**OPTIONS, "tariff": "sensor.tariff", "vacation": "calendar.holidays"})
    manager = entry.runtime_data
    tz = dt_util.get_default_time_zone()
    now = dt_util.now().replace(hour=7, minute=0, second=0, microsecond=0)
    today = dt_util.start_of_local_day(now)
    yesterday = today - timedelta(days=1)
    states = [
        State("sensor.tariff", "hc", last_changed=yesterday),
        State("sensor.tariff", "hp", last_changed=yesterday + timedelta(hours=6)),
        State("sensor.tariff", "hc", last_changed=yesterday + timedelta(hours=8)),
        State("sensor.tariff", "hp", last_changed=today + timedelta(hours=6)),
    ]

    class Recorder:
        async def async_add_executor_job(self, job):
            return job()

    hass.config.components.add("recorder")
    tomorrow = (now + timedelta(days=1)).date().isoformat()

    async def events(call):
        return {
            "calendar.holidays": {"events": [{"start": tomorrow, "end": (now + timedelta(days=2)).date().isoformat()}]}
        }

    hass.services.async_register("calendar", "get_events", events, supports_response=SupportsResponse.ONLY)
    with (
        patch("homeassistant.components.recorder.get_instance", return_value=Recorder()),
        patch(
            "homeassistant.components.recorder.history.state_changes_during_period",
            return_value={"sensor.tariff": states},
        ),
    ):
        await manager._look_ahead(now.astimezone(tz), force=True)
    assert manager.expensive_spans == [["06:00", None]]
    assert manager.expensive_ahead == [["07:00", "08:00"]]
    assert manager.vacation_days == {tomorrow}
    assert manager.day_mode(tomorrow, False) == "vacation"


async def test_briefing_waits_for_the_quiet_hours_and_skips_away(hass: HomeAssistant, notify) -> None:
    """Its time in the quiet hours: sent once they end. Away or on vacation: not sent."""
    _states(hass)
    options = {**OPTIONS, "briefing_time": "07:00", "quiet_start": "22:00", "quiet_end": "08:00"}
    entry = await _setup(hass, options)
    manager = entry.runtime_data
    sent = []

    async def send(now=None):
        sent.append(now)
        return True

    manager.async_send_briefing = send
    day = dt_util.now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    at = lambda h, m=0: dt_util.as_utc(day.replace(hour=h, minute=m))  # noqa: E731
    await manager._briefing_due(at(7, 5))
    assert sent == [], "in the quiet hours"
    await manager._briefing_due(at(8, 1))
    assert len(sent) == 1, "once they end"
    await manager._briefing_due(at(8, 30))
    assert len(sent) == 1, "once a day"
    manager.set_household_mode("vacation")
    await manager._briefing_due(at(8, 1) + timedelta(days=1))
    assert len(sent) == 1, "not on vacation"


async def test_yaml_tab_reads_and_saves_the_whole_file(hass: HomeAssistant, tmp_path, hass_ws_client) -> None:
    """The YAML tab: the file as written; saved whole (checked first, .bak kept, applied at once); a change made
    meanwhile is a conflict; an invalid file is refused, never written."""
    original = "# My comfort\ndigest_window: 5\n"
    path = await _file_setup(hass, tmp_path, original)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/get"})
    got = (await client.receive_json())["result"]
    assert got["mode"] == "yaml" and got["text"] == original and got["path"] == "/config/smart_comfort.yaml"
    # Invalid: refused, the file left as it is.
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/save", "text": "digest_window: [\n", "hash": got["hash"]})
    res = (await client.receive_json())["result"]
    assert res["result"] == "invalid" and "line 2" in res["error"] and path.read_text() == original
    # Checked, nothing written: what it changes, comments and all left to the file.
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/check", "text": "# Mine\ndigest_window: 7\n"})
    res = (await client.receive_json())["result"]
    assert res == {"valid": True, "errors": [], "changes": [{"path": "digest_window", "old": 5, "new": 7}]}
    assert path.read_text() == original
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/yaml/save", "text": "digest_window: nine\n", "hash": got["hash"]}
    )
    assert (await client.receive_json())["result"]["result"] == "invalid"
    # Empty: refused too (read empty, it would be filled again with the settings in use).
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/save", "text": "  \n", "hash": got["hash"]})
    res = (await client.receive_json())["result"]
    assert res["result"] == "invalid" and "empty" in res["error"] and path.read_text() == original
    assert not (tmp_path / ".smart_comfort.yaml.check").exists()
    # Saved: written whole, the previous one in .bak, applied at once.
    text = "# My comfort\ndigest_window: 8  # longer\n"
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/save", "text": text, "hash": got["hash"]})
    res = (await client.receive_json())["result"]
    await hass.async_block_till_done()
    assert res["result"] == "ok" and path.read_text() == text
    assert (tmp_path / "smart_comfort.yaml.bak").read_text() == original
    assert entry.options == {"digest_window": 8}
    # Changed meanwhile (the old hash): a conflict, with the file as it is now.
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/save", "text": "digest_window: 2\n", "hash": got["hash"]})
    res = (await client.receive_json())["result"]
    assert res["result"] == "conflict" and res["text"] == text and path.read_text() == text
    # Each status tells the file's modification time (a comment changed shows in the YAML tab).
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    await client.receive_json()
    event = (await client.receive_json())["event"]
    assert event["file_mtime"] == hass.data[DOMAIN]["file"].mtime


async def test_yaml_tab_without_the_file(hass: HomeAssistant, tmp_path, hass_ws_client) -> None:
    """Without smart_comfort.yaml: every option as one YAML document, checked (what it changes, or what is wrong
    path by path), then applied to the options."""
    await _file_setup(hass, tmp_path, None, {DOMAIN: {"digest_window": 9}})
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/get"})
    got = (await client.receive_json())["result"]
    assert got["mode"] == "storage" and got["text"] == "digest_window: 9\n"
    # Checked: what it changes, nothing saved.
    text = "digest_window: 4\nquiet_start: '22:00:00'\n"
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/check", "text": text})
    res = (await client.receive_json())["result"]
    assert res["valid"] and res["changes"] == [
        {"path": "digest_window", "old": 9, "new": 4},
        {"path": "quiet_start", "old": None, "new": "22:00:00"},
    ]
    assert entry.options == {"digest_window": 9}
    # Wrong: path by path.
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/check", "text": "digest_window: soon\n"})
    res = (await client.receive_json())["result"]
    assert not res["valid"] and res["errors"][0]["path"] == "digest_window"
    text_rooms = "rooms:\n  - name: Office\n    temperature: 5\n"
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/check", "text": text_rooms})
    assert (await client.receive_json())["result"]["errors"][0]["path"] == "rooms[Office].temperature"
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/check", "text": "- a\n"})
    assert (await client.receive_json())["result"]["errors"][0]["code"] == "not_a_map"
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/check", "text": "a: [\n"})
    assert (await client.receive_json())["result"]["errors"][0]["code"] == "syntax"
    # Applied: the options saved; an old hash is a conflict.
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/save", "text": text, "hash": got["hash"]})
    res = (await client.receive_json())["result"]
    await hass.async_block_till_done()
    assert res["result"] == "ok" and entry.options == {"digest_window": 4, "quiet_start": "22:00:00"}
    await client.send_json_auto_id({"type": f"{DOMAIN}/yaml/save", "text": "digest_window: 1\n", "hash": got["hash"]})
    assert (await client.receive_json())["result"]["result"] == "conflict"


async def test_ac_program_reads_the_slot_data_of_its_schedule(hass: HomeAssistant) -> None:
    """The schedule helper's block data (temperature, mode) set the air conditioner's setpoint while it is on (#190)."""
    _states(hass, sejour=27.0)
    calls = {s: async_mock_service(hass, "climate", s) for s in ("set_hvac_mode", "set_temperature", "turn_off")}
    hass.states.async_set("climate.ac", "off", {"hvac_modes": ["off", "cool", "heat"]})
    hass.states.async_set("schedule.ac", "on", {"temperature": 25, "mode": "cool"})
    options = copy.deepcopy(OPTIONS)
    options["rooms"][0]["climate"] = {"entity_id": "climate.ac", "schedule": "schedule.ac", "closed_for": 0}
    entry = await _setup(hass, options)
    await _evaluate(hass, entry)
    assert [c.data["temperature"] for c in calls["set_temperature"]] == [25]
    assert entry.runtime_data.controller.targets["climate.ac"] == "cool:comfort:25"
    # Outside its slots: no data, eco: it keeps cooling, at the eco setpoint.
    hass.states.async_set("climate.ac", "cool", {"hvac_modes": ["off", "cool", "heat"], "temperature": 25})
    hass.states.async_set("schedule.ac", "off", {})
    await _evaluate(hass, entry)
    assert [c.data["temperature"] for c in calls["set_temperature"]] == [25, 27]
    assert not calls["turn_off"]


async def test_away_since_is_kept_and_a_surplus_in_kw(hass: HomeAssistant) -> None:
    """The last departure is remembered across restarts, forgotten on the way back (#233); a surplus in kW reads in W,
    and its changes start no evaluation (#234)."""
    _states(hass)
    hass.states.async_set("person.anna", "not_home")
    hass.states.async_set("input_boolean.vacances", "off")
    hass.states.async_set("sensor.surplus", "1.6", {"unit_of_measurement": "kW"})
    hass.states.async_set("schedule.hall", "off", {"next_event": "2026-12-29T06:30:00+00:00"})
    room = {
        "name": "Hall",
        "heating": [{"entity_id": "climate.hall", "schedule": "schedule.hall"}],
        "climate": {"entity_id": "climate.ac", "surplus": "sensor.surplus"},
    }
    options = {**OPTIONS, "rooms": [room], "presence": ["person.anna"], "vacation": "input_boolean.vacances"}
    entry = await _setup(hass, options)
    manager = entry.runtime_data
    await _evaluate(hass, entry)
    hall = manager.settings.rooms[0]
    states, next_on = manager.heating_states(hall)
    assert float(states["sensor.surplus"]) == 1600 and next_on["schedule.hall"].hour == 6
    since = manager.away_since[hall.id]
    assert manager._data()["away_since"] == {hall.id: since.isoformat()}
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    manager = entry.runtime_data
    hass.states.async_set("person.anna", "unavailable")
    await _evaluate(hass, entry)
    assert manager.away_since == {hall.id: since}, "location unknown: kept"
    hass.states.async_set("person.anna", "home")
    await _evaluate(hass, entry)
    assert manager.away_since == {}
    hass.states.async_set("person.anna", "not_home")
    hass.states.async_set("input_boolean.vacances", "on")
    await _evaluate(hass, entry)
    assert manager.away_since == {}, "vacation: at once"
    if manager._debounce:
        manager._debounce()
        manager._debounce = None
    hass.states.async_set("sensor.surplus", "1.7", {"unit_of_measurement": "kW"})
    await hass.async_block_till_done()
    assert manager._debounce is None


async def test_guests_entity_and_the_persons_of_a_room(hass: HomeAssistant) -> None:
    """A room of its own persons goes away with them, the others stay as usual (#194); guests at home, or a mode chosen,
    and every room is heated as usual (#195)."""
    _states(hass)
    hass.states.async_set("person.paul", "home")
    hass.states.async_set("person.anna", "home")
    for entity_id in ("input_boolean.guests", "input_boolean.vacances"):
        hass.states.async_set(entity_id, "off")
    rooms = [
        {"name": "Paul", "persons": ["person.paul"], "heating": ["climate.paul"]},
        {"name": "Hall", "heating": ["climate.hall"]},
    ]
    entry = await _setup(
        hass,
        {
            **OPTIONS,
            "rooms": rooms,
            "presence": ["person.paul", "person.anna"],
            "vacation": "input_boolean.vacances",
            "guests": "input_boolean.guests",
        },
    )
    manager = entry.runtime_data

    def away() -> list[bool]:
        return [manager.room_away(room) for room in manager.settings.rooms]

    assert away() == [False, False]
    hass.states.async_set("person.paul", "not_home")
    assert manager.mode() == "home" and away() == [True, False]
    hass.states.async_set("person.paul", "unavailable")
    assert away() == [False, False], "unknown: as if at home"
    hass.states.async_set("person.paul", "Work")
    assert away() == [True, False], "in another zone"
    hass.states.async_set("person.anna", "not_home")
    assert manager.mode() == "away" and away() == [True, True]
    # Guests, even with everyone away or on vacation.
    hass.states.async_set("input_boolean.vacances", "on")
    assert manager.mode() == "vacation"
    hass.states.async_set("input_boolean.guests", "on")
    assert manager.mode() == "guests" and away() == [False, False]
    hass.states.async_set("input_boolean.guests", "off")
    hass.states.async_set("input_boolean.vacances", "off")
    manager.set_household_mode("home")
    assert away() == [False, False], "a mode chosen wins over the persons"
    await hass.async_block_till_done()
