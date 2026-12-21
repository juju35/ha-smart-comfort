"""Several air conditioners in a room, each on its own settings, and several temperature or humidity sensors averaged
(#193)."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_comfort.config import build_settings
from custom_components.smart_comfort.const import DOMAIN
from custom_components.smart_comfort.control import Controller, DeviceState, RoomContext
from custom_components.smart_comfort.discovery import Found, merge
from custom_components.smart_comfort.merge import merge as merge_yaml
from custom_components.smart_comfort.schema import ROOM

T0 = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)
NOON = time(12, 0)
LEFT, RIGHT = "climate.left", "climate.right"


def _room(*climate, **extra):
    s = build_settings({"rooms": [{"name": "Loft", "temperature": "sensor.t", "climate": list(climate), **extra}]})
    return Controller(s), s.rooms[0]


def _ctx(temp, **extra):
    return RoomContext(
        temperature=temp, any_open=False, closed_since=T0, open_since=None, has_openings=False, outdoor=25.0, **extra
    )


def _states(**modes):
    return {f"climate.{name}": DeviceState(on=mode != "off", hvac_mode=mode) for name, mode in modes.items()}


def _calls(cmds):
    return [(c.entity_id, c.service, c.data) for c in cmds]


def test_each_air_conditioner_follows_its_own_settings():
    c, room = _room(LEFT, {"entity_id": RIGHT, "cool_above": 26, "off_below": 24, "setpoint": 25})
    assert [d.entity_id for d in room.climate] == [LEFT, RIGHT] and room.devices == [LEFT, RIGHT]
    # 24 °C: only the first one starts; 26.5 °C: the second one too.
    off = _states(left="off", right="off")
    assert {e for e, _s, _d in _calls(c.evaluate(T0, NOON, room, _ctx(24.0), off))} == {LEFT}
    cmds = _calls(c.evaluate(T0, NOON, room, _ctx(26.5), _states(left="cool", right="off")))
    assert cmds == [(RIGHT, "set_hvac_mode", {"hvac_mode": "cool"}), (RIGHT, "set_temperature", {"temperature": 25.0})]
    assert c.cooling_setpoint(room) == 22.0
    assert c.eta(room, 26.5, {})["target"] == 22.0
    # Back under 24 °C: the second one stops, the first one goes on.
    ctx = _ctx(23.5)
    assert _calls(c.evaluate(T0, NOON, room, ctx, _states(left="cool", right="cool"))) == [(RIGHT, "turn_off", {})]
    assert ctx.cooling


def test_none_cools_while_another_one_heats():
    c, room = _room({"entity_id": LEFT, "mode": "heat", "heat_comfort": 24, "max_outdoor": None}, RIGHT)
    off = _states(left="off", right="off")
    assert {e for e, _s, _d in _calls(c.evaluate(T0, NOON, room, _ctx(23.5), off))} == {LEFT}
    assert not c.targets.get(RIGHT, "").startswith("cool")


def test_the_one_heating_goes_first_whatever_the_order():
    heat = {"mode": "heat", "heat_comfort": 24, "max_outdoor": None}
    c, room = _room(LEFT, {"entity_id": RIGHT, **heat})
    off = _states(left="off", right="off")
    assert {e for e, _s, _d in _calls(c.evaluate(T0, NOON, room, _ctx(23.5), off))} == {RIGHT}
    # Changed by hand, the one that heated no longer keeps the other from cooling.
    c.overrides[RIGHT] = T0 + timedelta(hours=1)
    assert LEFT in {e for e, _s, _d in _calls(c.evaluate(T0, NOON, room, _ctx(23.5), off))}


def test_yaml_change_keeps_the_devices_added_in_the_panel():
    def options(climate):
        return {"rooms": [{"name": "Loft", "climate": climate}]}

    changed = {"entity_id": LEFT, "cool_above": 25}
    # One in the file, a second one added in the panel, the first one then changed in the file.
    assert merge_yaml(options(LEFT), options([LEFT, RIGHT]), options(changed)) == (options([changed, RIGHT]), [])
    # The other way round: a list in the file, one removed in the panel.
    assert merge_yaml(options([LEFT, RIGHT]), options(LEFT), options([changed, RIGHT])) == (options(changed), [])
    sensors = [
        {"rooms": [{"name": "Loft", "temperature": t}]} for t in ("sensor.a", ["sensor.a", "sensor.b"], "sensor.c")
    ]
    assert merge_yaml(*sensors)[0]["rooms"][0]["temperature"] == ["sensor.b", "sensor.c"]
    # Not entities: still one value, the file's, and a conflict.
    assert merge_yaml({"tag": "a"}, {"tag": ["b"]}, {"tag": "c"}) == ({"tag": "c"}, ["tag"])


def test_each_schedule_gives_its_own_slot():
    own = {"mode": "cool", "schedule": "schedule.right"}
    c, room = _room({"entity_id": LEFT, "schedule": "schedule.left"}, {"entity_id": RIGHT, **own})
    ctx = _ctx(
        30.0,
        states={"schedule.left": "on", "schedule.right": "on"},
        slots={"schedule.left": {"temperature": 24.0}, "schedule.right": {"temperature": 26.0}},
    )
    cmds = _calls(c.evaluate(T0, NOON, room, ctx, _states(left="off", right="off")))
    assert {e: d["temperature"] for e, s, d in cmds if s == "set_temperature"} == {LEFT: 24.0, RIGHT: 26.0}


def test_one_air_conditioner_or_sensor_stays_as_written():
    alone = {"name": "A", "temperature": "sensor.t", "humidity": "sensor.h", "climate": {"entity_id": LEFT}}
    assert ROOM(alone) == alone
    several = {"name": "A", "temperature": ["sensor.a", "sensor.b"], "climate": [LEFT, {"entity_id": RIGHT}]}
    assert ROOM(several) == several


def test_discover_adds_the_other_air_conditioners():
    found = Found(
        rooms=[{"name": "Loft", "area": "loft", "climate": [LEFT, {"entity_id": RIGHT, "display": "light.x"}]}]
    )
    first = {"name": "Loft", "area": "loft", "climate": {"entity_id": LEFT, "setpoint": 23}}
    merged, report = merge({"rooms": [first]}, found)
    assert merged["rooms"][0]["climate"] == [first["climate"], {"entity_id": RIGHT, "display": "light.x"}]
    assert report.updated == ["Loft"]
    # The same one alone: nothing changes, no list. One set as a heater is left so.
    alone = Found(rooms=[{"name": "Loft", "area": "loft", "climate": LEFT}])
    assert merge({"rooms": [first]}, alone)[0]["rooms"][0]["climate"] == first["climate"]
    heater = {**first, "heating": [RIGHT]}
    assert merge({"rooms": [heater]}, found)[0]["rooms"][0]["climate"] == first["climate"]


async def test_temperature_and_humidity_are_averaged(hass: HomeAssistant) -> None:
    for entity_id, value in (("sensor.t1", "20"), ("sensor.t2", "23"), ("sensor.h1", "40"), ("sensor.h2", "50")):
        hass.states.async_set(entity_id, value)
    room = {"name": "Loft", "temperature": ["sensor.t1", "sensor.t2"], "humidity": ["sensor.h1", "sensor.h2"]}
    entry = MockConfigEntry(
        domain=DOMAIN, title="Smart Comfort", data={}, options={"rooms": [room], "startup_grace": 0}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    manager = entry.runtime_data
    loft = manager.settings.rooms[0]
    reading, ctx = manager.reading(loft)
    assert (reading.temperature, reading.humidity) == (21.5, 45.0) and ctx.temperature == 21.5
    # One of them down: the other one alone. A Fahrenheit sensor is converted first.
    hass.states.async_set("sensor.t1", "unavailable")
    hass.states.async_remove("sensor.h1")
    reading, _ctx_now = manager.reading(loft)
    assert (reading.temperature, reading.humidity) == (23.0, 50.0) and "humidity" not in reading.missing
    hass.states.async_set("sensor.t1", "68", {"unit_of_measurement": "°F"})
    assert manager.reading(loft)[0].temperature == 21.5
    # Every one gone.
    hass.states.async_remove("sensor.h2")
    assert "humidity" in manager.reading(loft)[0].missing
