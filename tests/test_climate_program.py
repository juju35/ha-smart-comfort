"""Air conditioners on a program (#190): schedule, eco, away, an empty room, the schedule's slot data, and the heating
of a reversible unit (heat, both, a backup to the room's heaters). No Home Assistant needed."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, time, timedelta

import pytest
import voluptuous as vol

from custom_components.smart_comfort.config import build_settings
from custom_components.smart_comfort.control import Controller, DeviceState, RoomContext
from custom_components.smart_comfort.schema import CLIMATE

T0 = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)
NOON = time(12, 0)
AC = "climate.ac"
SCHEDULE = "schedule.ac"
OFF = {AC: DeviceState(on=False, hvac_mode="off")}


def setup(heating=None, **climate):
    room = {"name": "Living room", "temperature": "sensor.t", "openings": ["binary_sensor.w"]}
    room["climate"] = {"entity_id": AC, **climate}
    if heating:
        room["heating"] = heating
    s = build_settings({"rooms": [room]})
    return Controller(s), s.rooms[0]


def ctx(temp, **extra):
    return RoomContext(
        temperature=temp,
        any_open=False,
        closed_since=T0 - timedelta(minutes=10),
        open_since=None,
        has_openings=True,
        outdoor=extra.pop("outdoor", 25.0),
        **extra,
    )


def calls(cmds):
    return [(c.entity_id, f"{c.domain}.{c.service}", c.data) for c in cmds]


def cooling_at(setpoint):
    return {AC: DeviceState(on=True, hvac_mode="cool", setpoint=setpoint)}


def test_no_program_cools_as_before():
    c, room = setup()
    assert calls(c.evaluate(T0, NOON, room, ctx(24.0), OFF)) == [
        (AC, "climate.set_hvac_mode", {"hvac_mode": "cool"}),
        (AC, "climate.set_temperature", {"temperature": 22.0}),
    ]
    assert c.targets[AC] == "cool"


def test_eco_outside_the_schedule_raises_setpoint_and_thresholds():
    c, room = setup(schedule=SCHEDULE)
    between = {"states": {SCHEDULE: "off"}}
    # 24 °C: warm enough at comfort (23), not at eco (23 + 5 = 28).
    assert c.evaluate(T0, NOON, room, ctx(24.0, **between), OFF) == []
    assert calls(c.evaluate(T0, NOON, room, ctx(28.5, **between), OFF)) == [
        (AC, "climate.set_hvac_mode", {"hvac_mode": "cool"}),
        (AC, "climate.set_temperature", {"temperature": 27.0}),
    ]
    assert c.targets[AC] == "cool:eco:27"
    # The slot begins: cooling goes on at the comfort setpoint, the setpoint only changes.
    on = {"states": {SCHEDULE: "on"}}
    assert calls(c.evaluate(T0, NOON, room, ctx(26.0, **on), cooling_at(27.0))) == [
        (AC, "climate.set_temperature", {"temperature": 22.0}),
    ]
    assert c.targets[AC] == "cool"


def test_off_outside_the_schedule():
    c, room = setup(schedule=SCHEDULE, schedule_off="off")
    c.targets[AC] = "cool"
    assert calls(c.evaluate(T0, NOON, room, ctx(27.0, states={SCHEDULE: "off"}), cooling_at(22.0))) == [
        (AC, "climate.turn_off", {}),
    ]


def test_yaml_unquoted_off_reads_as_off():
    data = vol.Schema(CLIMATE)({"schedule_off": False, "away": False, "mode": "both"})
    assert data["schedule_off"] == "off" and data["away"] == "off"
    with pytest.raises(vol.Invalid):
        vol.Schema(CLIMATE)({"mode": "dry"})
    _c, room = setup(schedule=SCHEDULE, schedule_off=False)
    assert room.climate[0].schedule_off == "off"


def test_nobody_home_off_or_eco():
    c, room = setup(away="off")
    c.targets[AC] = "cool"
    assert calls(c.evaluate(T0, NOON, room, ctx(27.0, away=True), cooling_at(22.0))) == [(AC, "climate.turn_off", {})]
    c, room = setup(away="eco")
    assert calls(c.evaluate(T0, NOON, room, ctx(28.5, away=True), OFF))[1] == (
        AC,
        "climate.set_temperature",
        {"temperature": 27.0},
    )
    # Unset (the default): nothing changes while away.
    c, room = setup()
    assert calls(c.evaluate(T0, NOON, room, ctx(24.0, away=True), OFF))[1][2] == {"temperature": 22.0}


def test_empty_room_goes_eco_after_vacant_after():
    c, room = setup(presence="binary_sensor.presence", vacant_after=30)
    empty = {"states": {"binary_sensor.presence": "off"}}
    assert calls(c.evaluate(T0, NOON, room, ctx(24.0, **empty), OFF))[1][2] == {"temperature": 22.0}
    later = T0 + timedelta(minutes=31)
    assert calls(c.evaluate(later, NOON, room, ctx(27.0, **empty), cooling_at(22.0))) == [
        (AC, "climate.set_temperature", {"temperature": 27.0}),
    ]
    # Someone comes back: comfort at once.
    back = {"states": {"binary_sensor.presence": "on"}}
    assert calls(c.evaluate(later, NOON, room, ctx(26.0, **back), cooling_at(27.0))) == [
        (AC, "climate.set_temperature", {"temperature": 22.0}),
    ]


def test_slot_data_sets_the_setpoint_and_the_way():
    c, room = setup(schedule=SCHEDULE, mode="both")
    slot = {"states": {SCHEDULE: "on"}, "slots": {SCHEDULE: {"temperature": 25.0}}}
    assert calls(c.evaluate(T0, NOON, room, ctx(27.0, **slot), OFF))[1][2] == {"temperature": 25.0}
    assert c.targets[AC] == "cool:comfort:25"
    # Data ignored outside the slots, and a mode of the slot wins over the season.
    c, room = setup(schedule=SCHEDULE, mode="both")
    heat = {"states": {SCHEDULE: "on"}, "slots": {SCHEDULE: {"mode": "heat", "temperature": 20.0}}}
    assert calls(c.evaluate(T0, NOON, room, ctx(18.0, outdoor=8.0, **heat), OFF)) == [
        (AC, "climate.set_hvac_mode", {"hvac_mode": "heat"}),
        (AC, "climate.set_temperature", {"temperature": 20.0}),
    ]


def test_heat_mode_comfort_eco_and_off():
    c, room = setup(mode="heat", schedule=SCHEDULE)
    cold = {"outdoor": 5.0}
    assert calls(c.evaluate(T0, NOON, room, ctx(18.0, states={SCHEDULE: "on"}, **cold), OFF)) == [
        (AC, "climate.set_hvac_mode", {"hvac_mode": "heat"}),
        (AC, "climate.set_temperature", {"temperature": 21.0}),
    ]
    assert c.targets[AC] == "heat:comfort:21"
    heating = {AC: DeviceState(on=True, hvac_mode="heat", setpoint=21.0)}
    assert calls(c.evaluate(T0, NOON, room, ctx(20.0, states={SCHEDULE: "off"}, **cold), heating)) == [
        (AC, "climate.set_temperature", {"temperature": 18.0}),
    ]
    # Warm outdoors: its heating stops.
    eco = {AC: DeviceState(on=True, hvac_mode="heat", setpoint=18.0)}
    assert calls(c.evaluate(T0, NOON, room, ctx(20.0, states={SCHEDULE: "off"}, outdoor=17.0), eco)) == [
        (AC, "climate.turn_off", {}),
    ]


def test_heat_off_when_a_window_stays_open():
    c, room = setup(mode="heat")
    c.targets[AC] = "heat:comfort:21"
    opened = replace(ctx(19.0, outdoor=5.0), any_open=True, open_since=T0 - timedelta(minutes=5), closed_since=None)
    heating = {AC: DeviceState(on=True, hvac_mode="heat", setpoint=21.0)}
    assert calls(c.evaluate(T0, NOON, room, opened, heating)) == [(AC, "climate.turn_off", {})]


def test_both_heats_in_winter_cools_in_summer():
    c, room = setup(mode="both")
    assert calls(c.evaluate(T0, NOON, room, ctx(18.0, outdoor=6.0, heating_season=True), OFF))[0] == (
        AC,
        "climate.set_hvac_mode",
        {"hvac_mode": "heat"},
    )
    # Summer: its own heating stops first, then it cools when warm.
    heating = {AC: DeviceState(on=True, hvac_mode="heat", setpoint=21.0)}
    assert calls(c.evaluate(T0, NOON, room, ctx(24.0, outdoor=26.0), heating)) == [
        (AC, "climate.set_hvac_mode", {"hvac_mode": "cool"}),
        (AC, "climate.set_temperature", {"temperature": 22.0}),
    ]


def test_backup_to_the_room_heaters():
    c, room = setup(heating=["climate.radiator"], mode="heat")
    cold = {"outdoor": 4.0}
    # 20.5 °C, its setpoint 21: the radiators are enough.
    assert c.evaluate(T0, NOON, room, ctx(20.5, **cold), OFF) == []
    # 1 °C below: it helps, until 21.
    assert calls(c.evaluate(T0, NOON, room, ctx(19.9, **cold), OFF))[0][1] == "climate.set_hvac_mode"
    heating = {AC: DeviceState(on=True, hvac_mode="heat", setpoint=21.0)}
    assert c.evaluate(T0, NOON, room, ctx(20.6, **cold), heating) == []
    assert calls(c.evaluate(T0, NOON, room, ctx(21.0, **cold), heating)) == [(AC, "climate.turn_off", {})]


def test_heating_by_hand_left_alone_in_cool_mode():
    c, room = setup(schedule=SCHEDULE)
    by_hand = {AC: DeviceState(on=True, hvac_mode="heat", setpoint=23.0)}
    assert c.evaluate(T0, NOON, room, ctx(20.0, states={SCHEDULE: "off"}), by_hand) == []


def test_reasons_of_the_program_targets():
    from custom_components.smart_comfort.reasons import reason, render_reason

    assert reason("cool:eco:27") == ("cool_eco", {"setpoint": "27"})
    assert reason("cool:comfort_night:25") == ("cool_comfort", {"setpoint": "25"})
    assert reason("cool") == ("cooling", {})
    assert render_reason({}, *reason("cool:eco:27")) == "Cooling: eco, 27 °C"


def test_both_follows_the_heating_season_not_the_weather():
    c, room = setup(mode="both")
    # A cold day in summer (winter for the covers): still the cooling season, no heating.
    assert c.evaluate(T0, NOON, room, ctx(18.0, outdoor=10.0, winter=True), OFF) == []


def test_shared_unit_heats_for_the_coldest_room():
    from custom_components.smart_comfort.control import neediest

    c, room = setup(mode="heat", schedule=SCHEDULE)
    own = ctx(21.5, outdoor=4.0, states={SCHEDULE: "on"})
    shared = neediest(own, [ctx(18.0, outdoor=4.0)])
    assert shared.temperature == 21.5 and shared.coldest == 18.0
    # Heating as a backup to radiators would stop at 21 °C for the warm room: the cold one keeps it on.
    c, room = setup(heating=["climate.radiator"], mode="heat")
    assert calls(c.evaluate(T0, NOON, room, ctx(21.5, outdoor=4.0), OFF)) == []
    heats = c._climate_heat(
        room.climate[0], neediest(ctx(21.5, outdoor=4.0), [ctx(19.5, outdoor=4.0)]), T0, "comfort", None, True
    )
    assert heats[0] == "heat:comfort:21"


def test_its_heating_is_learnt_like_the_heaters():
    c, room = setup(mode="heat")
    c.targets[AC] = "heat:comfort:21"
    heating = {AC: DeviceState(on=True, hvac_mode="heat", setpoint=21.0)}
    assert c.heater_setpoints(room, heating) == [21.0]
    assert c.heater_setpoints(room, OFF) == []


SURPLUS = "sensor.surplus"


def _at(c, room, minutes, watts, states=OFF, temp=27.0, **extra):
    context = ctx(temp, states={SURPLUS: watts}, **extra)
    return calls(c.evaluate(T0 + timedelta(minutes=minutes), NOON, room, context, states))


def test_surplus_starts_cooling_and_what_it_draws_does_not_stop_it():
    """#234: from min_surplus for surplus_for minutes; then until nothing has been left for as long."""
    c, room = setup(surplus=SURPLUS)
    assert _at(c, room, 0, "1400") == []
    assert _at(c, room, 1, "1600") == []
    assert _at(c, room, 10, "1600") == []
    assert _at(c, room, 11, "1600")[0] == (AC, "climate.set_hvac_mode", {"hvac_mode": "cool"})
    on = cooling_at(22.0)
    assert _at(c, room, 12, "300", on) == [], "its own consumption"
    assert _at(c, room, 60, "300", on) == []
    assert _at(c, room, 61, "-200", on) == []
    assert _at(c, room, 65, "50", on) == [], "a cloud"
    assert _at(c, room, 66, "0", on) == []
    assert _at(c, room, 75, "0", on) == []
    assert _at(c, room, 76, "0", on) == [(AC, "climate.turn_off", {})]


def test_surplus_is_followed_while_the_room_is_cool():
    c, room = setup(surplus=SURPLUS)
    _at(c, room, 0, "2000", temp=20.0)
    _at(c, room, 5, "100", temp=20.0)
    _at(c, room, 30, "2000", temp=20.0)
    assert _at(c, room, 31, "2000") == [], "a drop meanwhile: it counts from the last return"
    assert _at(c, room, 40, "2000")


def test_surplus_on_off_entity_unknown_and_zero_threshold():
    c, room = setup(surplus=SURPLUS, surplus_for=0)
    assert _at(c, room, 0, None) == [] and _at(c, room, 1, "off") == []
    assert _at(c, room, 2, "on")
    assert _at(c, room, 3, None, cooling_at(22.0)) == [(AC, "climate.turn_off", {})]
    c, room = setup(surplus=SURPLUS, surplus_for=0, min_surplus=0)
    assert _at(c, room, 0, "0") == [], "nothing left: no start, else it would toggle"
    assert _at(c, room, 1, "1")


def test_surplus_leaves_cooling_by_hand_and_a_boost_alone():
    c, room = setup(surplus=SURPLUS, surplus_for=0)
    assert _at(c, room, 0, "0", cooling_at(22.0)) == []
    dev = room.climate[0]
    assert calls(c.boost(T0, dev, OFF, 30))[0] == (AC, "climate.set_hvac_mode", {"hvac_mode": "cool"})


def test_forecast_high_holds_the_start_only():
    c, room = setup(min_forecast=28)
    assert calls(c.evaluate(T0, NOON, room, ctx(27.0, forecast_high=27.0), OFF)) == []
    assert calls(c.evaluate(T0, NOON, room, ctx(27.0, forecast_high=28.0), OFF))
    assert calls(c.evaluate(T0, NOON, room, ctx(27.0, forecast_high=26.0), cooling_at(22.0))) == []
    c, room = setup(min_forecast=28)
    assert calls(c.evaluate(T0, NOON, room, ctx(27.0), OFF)), "forecast unknown: as without it"
