"""Dehumidifiers and heaters: control decisions, moist air, alerts. No Home Assistant needed."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, time, timedelta

from custom_components.smart_comfort.config import build_settings
from custom_components.smart_comfort.control import Controller, DeviceState, RoomContext, heat_mode, tempo_colour
from custom_components.smart_comfort.engine import Check, Engine, RoomReading, check
from custom_components.smart_comfort.moisture import absolute_humidity, dew_point, surface_temperature

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
NOON = time(12, 0)
NIGHT = time(23, 0)


def settings(**room):
    return build_settings(
        {
            "rooms": [
                {
                    "name": "Cave",
                    "temperature": "sensor.t",
                    "humidity": "sensor.h",
                    "openings": ["binary_sensor.w"],
                    **room,
                }
            ]
        }
    )


def ctx(temp=19.0, humidity=None, opened=False, minutes=10, **extra):
    since = T0 - timedelta(minutes=minutes)
    return RoomContext(
        temperature=temp,
        any_open=opened,
        closed_since=None if opened else since,
        open_since=since if opened else None,
        has_openings=True,
        outdoor=extra.pop("outdoor", 5.0),
        humidity=humidity,
        local=T0,
        **extra,
    )


def calls(cmds):
    return [(c.entity_id, f"{c.domain}.{c.service}", c.data) for c in cmds]


# Moist air.


def test_moisture():
    assert dew_point(20, 50) == 9.3
    assert dew_point(None, 50) is None
    assert absolute_humidity(20, 50) == 8.62
    assert surface_temperature(20, 0) == 15.0
    assert surface_temperature(20, 25) == 20
    assert surface_temperature(20, 0, measured=12.5) == 12.5
    assert surface_temperature(None, 0) is None


# Dehumidifiers.


def test_dehumidifier_hysteresis_modes_and_night():
    s = settings(
        dehumidifiers=[{"entity_id": "humidifier.d", "mode": "dry", "night_mode": "sleep", "target_humidity": 50}]
    )
    c, room = Controller(s), s.rooms[0]
    off = {"humidifier.d": DeviceState(on=False)}
    assert calls(c.evaluate(T0, NOON, room, ctx(humidity=70), off)) == [
        ("humidifier.d", "humidifier.turn_on", {}),
        ("humidifier.d", "humidifier.set_mode", {"mode": "dry"}),
        ("humidifier.d", "humidifier.set_humidity", {"humidity": 50}),
    ]
    on = {"humidifier.d": DeviceState(on=True, mode="dry", target_humidity=50)}
    assert c.evaluate(T0, NOON, room, ctx(humidity=60), on) == []  # In the band: holds.
    assert calls(c.evaluate(T0, NIGHT, room, ctx(humidity=60), on)) == [
        ("humidifier.d", "humidifier.set_mode", {"mode": "sleep"})
    ]
    night = {"humidifier.d": DeviceState(on=True, mode="sleep", target_humidity=50)}
    assert calls(c.evaluate(T0, NOON, room, ctx(humidity=54), night)) == [("humidifier.d", "humidifier.turn_off", {})]


def test_dehumidifier_condensation_window_and_tank():
    s = settings(dehumidifiers=[{"entity_id": "switch.plug", "tank": "binary_sensor.tank"}])
    c, room = Controller(s), s.rooms[0]
    off = {"switch.plug": DeviceState(on=False)}
    # Below on_above, but a condensation risk under way: dries.
    assert calls(c.evaluate(T0, NOON, room, ctx(humidity=60, damp=True), off)) == [
        ("switch.plug", "switch.turn_on", {})
    ]
    on = {"switch.plug": DeviceState(on=True)}
    # A window just opened: waits; open for off_on_open: off.
    assert c.evaluate(T0, NOON, room, ctx(humidity=70, opened=True, minutes=1), on) == []
    assert calls(c.evaluate(T0, NOON, room, ctx(humidity=70, opened=True, minutes=6), on)) == [
        ("switch.plug", "switch.turn_off", {})
    ]
    # Tank full: left alone.
    c2 = Controller(s)
    assert c2.evaluate(T0, NOON, room, ctx(humidity=80, full_tanks=frozenset({"binary_sensor.tank"})), off) == []
    assert c.handled_keys(room, {"switch.plug": DeviceState(on=True)}) == set()


def test_dehumidifier_prefers_airing():
    s = settings(dehumidifiers=["switch.plug"])
    c, room = Controller(s), s.rooms[0]
    off = {"switch.plug": DeviceState(on=False)}
    suggested = T0 - timedelta(minutes=10)
    assert c.evaluate(T0, NOON, room, ctx(humidity=75, airing_since=suggested), off) == []
    later = T0 + timedelta(minutes=25)
    assert calls(c.evaluate(later, NOON, room, ctx(humidity=75, airing_since=suggested), off)) == [
        ("switch.plug", "switch.turn_on", {})
    ]
    assert c.handled_keys(room, {"switch.plug": DeviceState(on=True)}) == {
        "cave|humidity_high",
        "cave|condensation_risk",
        "cave|air_to_dry",
    }


def test_shower_boost():
    s = settings(
        dehumidifiers=[{"entity_id": "humidifier.d", "mode": "dry", "boost_mode": "turbo"}],
        fans=[{"entity_id": "fan.vmc", "on_above": None, "off_below": None, "shower_percentage": 80}],
    )
    c, room = Controller(s), s.rooms[0]
    states = {"humidifier.d": DeviceState(on=False), "fan.vmc": DeviceState(on=False)}
    assert c.evaluate(T0, NOON, room, ctx(humidity=50), states) == []
    cmds = calls(c.evaluate(T0 + timedelta(minutes=4), NOON, room, ctx(humidity=62), states))
    assert ("humidifier.d", "humidifier.set_mode", {"mode": "turbo"}) in cmds
    assert ("fan.vmc", "fan.set_percentage", {"percentage": 80}) in cmds
    # Boost over: the fan off, the dehumidifier drying while still humid.
    after = T0 + timedelta(minutes=40)
    states = {"humidifier.d": DeviceState(on=True, mode="turbo"), "fan.vmc": DeviceState(on=True, percentage=80)}
    cmds = calls(c.evaluate(after, NOON, room, ctx(humidity=60), states))
    assert ("fan.vmc", "fan.turn_off", {}) in cmds
    assert ("humidifier.d", "humidifier.set_mode", {"mode": "dry"}) in cmds


# Heaters.


def test_tempo_colour():
    assert tempo_colour("Rouge") == "red"
    assert tempo_colour("TEMPO_BLANC") == "white"
    assert tempo_colour("blue") == "blue"
    assert tempo_colour("unknown") is None


def test_heater_schedule_open_and_season():
    s = settings(type="living_space", heating=[{"entity_id": "climate.r", "schedule": "schedule.h"}])
    c, room = Controller(s), s.rooms[0]
    off = {"climate.r": DeviceState(on=False, hvac_mode="off")}
    assert calls(c.evaluate(T0, NOON, room, ctx(states={"schedule.h": "on"}), off)) == [
        ("climate.r", "climate.set_hvac_mode", {"hvac_mode": "heat"}),
        ("climate.r", "climate.set_temperature", {"temperature": 20.0}),
    ]
    heat = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=20.0)}
    assert calls(c.evaluate(T0, NOON, room, ctx(states={"schedule.h": "off"}), heat)) == [
        ("climate.r", "climate.set_temperature", {"temperature": 17.0})
    ]
    eco = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=17.0)}
    assert calls(c.evaluate(T0, NOON, room, ctx(opened=True, minutes=6, states={"schedule.h": "off"}), eco)) == [
        ("climate.r", "climate.set_temperature", {"temperature": 7.0})
    ]
    assert calls(c.evaluate(T0, NOON, room, ctx(outdoor=17.0, states={"schedule.h": "on"}), eco)) == [
        ("climate.r", "climate.turn_off", {})
    ]
    # Back on only 1 °C below max_outdoor.
    stopped = {"climate.r": DeviceState(on=False, hvac_mode="off")}
    assert c.evaluate(T0, NOON, room, ctx(outdoor=15.5, states={"schedule.h": "on"}), stopped) == []
    assert c.evaluate(T0, NOON, room, ctx(outdoor=14.5, states={"schedule.h": "on"}), stopped) != []


def test_heater_annex_away_presets_tempo():
    s = settings(
        type="annex",
        heating=[{"entity_id": "climate.fp", "frost_preset": "frost", "tempo": "sensor.tempo"}],
    )
    c, room = Controller(s), s.rooms[0]
    on = {"climate.fp": DeviceState(on=True, hvac_mode="heat", preset="comfort")}
    # Annex without schedule: frost protection, by its preset.
    assert calls(c.evaluate(T0, NOON, room, ctx(), on)) == [
        ("climate.fp", "climate.set_preset_mode", {"preset_mode": "frost"})
    ]
    s = settings(heating=[{"entity_id": "climate.r", "tempo": "sensor.tempo", "tempo_tomorrow": "sensor.tomorrow"}])
    c, room = Controller(s), s.rooms[0]
    heat = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=20.0)}
    assert calls(c.evaluate(T0, NOON, room, ctx(states={"sensor.tempo": "Rouge"}), heat)) == [
        ("climate.r", "climate.set_temperature", {"temperature": 18.0})
    ]
    # Off-peak (22:00-06:00) before a red day: a little warmer.
    late = ctx(states={"sensor.tempo": "Bleu", "sensor.tomorrow": "Rouge"})
    late.local = T0.replace(hour=23)
    assert calls(c.evaluate(T0, NOON, room, late, heat)) == [
        ("climate.r", "climate.set_temperature", {"temperature": 21.0})
    ]
    assert calls(c.evaluate(T0, NOON, room, ctx(away=True), heat)) == [
        ("climate.r", "climate.set_temperature", {"temperature": 16.0})
    ]


def test_heater_preheat_backup_and_cooling_lock():
    s = settings(heating=[{"entity_id": "climate.r", "schedule": "schedule.h"}])
    c, room = Controller(s), s.rooms[0]
    c.heat_rates["cave"] = 2.0  # °C/h: 3 °C take 90 min.
    eco = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=17.0)}
    soon = {"schedule.h": T0 + timedelta(minutes=80)}
    assert calls(c.evaluate(T0, NOON, room, ctx(temp=17.0, states={"schedule.h": "off"}, next_on=soon), eco)) == [
        ("climate.r", "climate.set_temperature", {"temperature": 20.0})
    ]
    s = settings(heating=[{"entity_id": "climate.r", "backup": True}])
    c, room = Controller(s), s.rooms[0]
    heat = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=20.0)}
    assert calls(c.evaluate(T0, NOON, room, ctx(temp=19.5, stove_heating=True), heat)) == [
        ("climate.r", "climate.set_temperature", {"temperature": 17.0})
    ]
    c.targets.clear()
    assert c.evaluate(T0, NOON, room, ctx(temp=18.5, stove_heating=True), heat) == []  # Cold room: stays comfort.
    # A room that heats: its air conditioner doesn't cool.
    s = settings(climate="climate.ac", heating=["climate.r"])
    c, room = Controller(s), s.rooms[0]
    c.targets["climate.r"] = "heat:comfort:20"
    states = {"climate.ac": DeviceState(on=False, hvac_mode="off"), "climate.r": heat["climate.r"]}
    assert all(
        cmd.entity_id != "climate.ac" for cmd in c.evaluate(T0, NOON, room, ctx(temp=25.0, outdoor=25.0), states)
    )


def test_heating_rate_and_fault():
    s = settings(heating=[{"entity_id": "climate.r", "fault_after": 60}])
    c, room = Controller(s), s.rooms[0]
    heat = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=20.0)}
    c.evaluate(T0, NOON, room, ctx(temp=17.0), heat)
    assert heat_mode(c.targets["climate.r"]) == ("comfort", 20.0)
    c.evaluate(T0 + timedelta(minutes=30), NOON, room, ctx(temp=18.0), heat)
    assert c.heat_rates["cave"] == 2.0
    # No warming for an hour: a fault.
    for minutes in (60, 90, 100):
        c.evaluate(T0 + timedelta(minutes=minutes), NOON, room, ctx(temp=18.0), heat)
    assert c.faults == {"cave": 20.0}
    c.evaluate(T0 + timedelta(minutes=110), NOON, room, ctx(temp=19.8), heat)
    assert c.faults == {}
    assert Controller(s).as_dict()["heat_rates"] == {}
    restored = Controller(s)
    restored.restore(c.as_dict())
    assert restored.heat_rates == {"cave": 2.0}


def test_a_slow_room_is_no_fault_before_three_hours():
    """#231: balanced radiators warm the room slowly."""
    s = settings(heating=["climate.r"])
    c, room = Controller(s), s.rooms[0]
    heat = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=20.0)}
    for minutes in range(0, 180, 10):
        c.evaluate(T0 + timedelta(minutes=minutes), NOON, room, ctx(temp=17.0), heat)
    assert c.faults == {}
    c.evaluate(T0 + timedelta(minutes=180), NOON, room, ctx(temp=17.0), heat)
    assert c.faults == {"cave": 20.0}


def test_rest_puts_heaters_back_to_comfort_and_dehumidifiers_off():
    s = settings(heating=["climate.r"], dehumidifiers=["switch.plug"])
    c, room = Controller(s), s.rooms[0]
    c.targets.update({"climate.r": "heat:eco:17", "switch.plug": "dry"})
    states = {
        "climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=17.0),
        "switch.plug": DeviceState(on=True),
    }
    assert calls(c.rest(T0, room, "heating", states)) == [
        ("climate.r", "climate.set_temperature", {"temperature": 20.0})
    ]
    assert calls(c.rest(T0, room, "dehumidifiers", states)) == [("switch.plug", "switch.turn_off", {})]


# Alerts.


def test_new_alert_checks():
    s = settings(dehumidifiers=[{"entity_id": "switch.plug", "tank": "binary_sensor.tank"}]).rooms[0].alerts
    r = RoomReading(temperature=20, humidity=70, dew_margin=1.0, drier=3.0, has_openings=True, open=[])
    assert check("condensation_risk", s["condensation_risk"], r, 5.0, False).state is True
    assert check("air_to_dry", s["air_to_dry"], r, 5.0, False).state is True
    assert check("air_to_dry", s["air_to_dry"], replace(r, open=["binary_sensor.w"]), 5.0, False).state is False
    assert check("air_to_dry", s["air_to_dry"], r, -3.0, False).state is False  # Too cold outdoors.
    assert check("tank_full", s["tank_full"], replace(r, tank_full=True), 5.0, False) == Check(True)
    fault = check("heating_fault", s["heating_fault"], replace(r, heating_fault=20.0), 5.0, False)
    assert fault.state is True and fault.details == {"threshold": 20.0}
    assert check("pellets_low", s["pellets_low"], replace(r, pellets=15.0), 5.0, False).state is True


def test_air_to_dry_needs_a_damp_room():
    s = build_settings(
        {
            "outdoor_temperature": "sensor.out",
            "outdoor_humidity": "sensor.out_h",
            "rooms": [{"name": "Cave", "temperature": "sensor.t", "humidity": "sensor.h"}],
        }
    )
    e = Engine(s)
    dry = RoomReading(temperature=18, humidity=50, dew_margin=8.0, drier=3.0)
    e.evaluate(T0, {"cave": dry}, 5.0)
    assert "cave|air_to_dry" not in e.episodes
    damp = RoomReading(temperature=18, humidity=75, dew_margin=4.0, drier=3.0)
    e.evaluate(T0, {"cave": damp}, 5.0)
    assert "cave|humidity_high" in e.episodes and "cave|air_to_dry" in e.episodes


# Review fixes.


def test_family_off_leaves_heaters_off_for_the_season_off():
    s = settings(heating=["climate.r"])
    c, room = Controller(s), s.rooms[0]
    c.targets["climate.r"] = "heat:off"
    assert c.rest(T0, room, "heating", {"climate.r": DeviceState(on=False, hvac_mode="off")}) == []


def test_away_only_lowers_the_setpoint():
    annex = settings(type="annex", heating=["climate.r"])
    c, room = Controller(annex), annex.rooms[0]
    frost = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=7.0)}
    assert c.evaluate(T0, NOON, room, ctx(away=True), frost) == []  # Frost protection stays.
    s = settings(heating=[{"entity_id": "climate.r", "schedule": "schedule.h", "away": 18}])
    c, room = Controller(s), s.rooms[0]
    eco = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=17.0)}
    assert c.evaluate(T0, NOON, room, ctx(away=True, states={"schedule.h": "off"}), eco) == []  # Eco is lower.
    comfort = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=20.0)}
    assert calls(c.evaluate(T0, NOON, room, ctx(away=True, states={"schedule.h": "on"}), comfort)) == [
        ("climate.r", "climate.set_temperature", {"temperature": 18.0})
    ]


def test_red_tempo_day_with_presets_is_spent_at_eco():
    s = settings(
        heating=[{"entity_id": "climate.fp", "comfort_preset": "comfort", "eco_preset": "eco", "tempo": "sensor.t"}]
    )
    c, room = Controller(s), s.rooms[0]
    on = {"climate.fp": DeviceState(on=True, hvac_mode="heat", preset="comfort")}
    assert calls(c.evaluate(T0, NOON, room, ctx(states={"sensor.t": "Rouge"}), on)) == [
        ("climate.fp", "climate.set_preset_mode", {"preset_mode": "eco"})
    ]


def test_no_fault_for_a_preset_or_a_regulating_thermostat():
    s = settings(heating=[{"entity_id": "climate.fp", "comfort_preset": "comfort", "fault_after": 60}])
    c, room = Controller(s), s.rooms[0]
    # The preset aims at 19 °C (reported), the room holds 19: no fault, though comfort is set at 20.
    state = {"climate.fp": DeviceState(on=True, hvac_mode="heat", preset="comfort", setpoint=19.0)}
    for minutes in range(0, 120, 10):
        c.evaluate(T0 + timedelta(minutes=minutes), NOON, room, ctx(temp=19.0), state)
    assert c.faults == {}
    # A preset that reports no setpoint: nothing to judge.
    state = {"climate.fp": DeviceState(on=True, hvac_mode="heat", preset="comfort")}
    assert c.heater_setpoints(room, state) == []
    # A thermostat half a degree under its setpoint for hours: regulating, no fault.
    s = settings(heating=[{"entity_id": "climate.r", "fault_after": 60}])
    c, room = Controller(s), s.rooms[0]
    state = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=20.0)}
    for minutes in range(0, 120, 10):
        c.evaluate(T0 + timedelta(minutes=minutes), NOON, room, ctx(temp=19.5), state)
    assert c.faults == {}


def test_pilot_wire_away_and_frost_fall_back_to_a_preset():
    s = settings(heating=[{"entity_id": "climate.fp", "comfort_preset": "comfort", "eco_preset": "eco"}])
    c, room = Controller(s), s.rooms[0]
    on = {"climate.fp": DeviceState(on=True, hvac_mode="heat", preset="comfort")}
    assert calls(c.evaluate(T0, NOON, room, ctx(away=True), on)) == [
        ("climate.fp", "climate.set_preset_mode", {"preset_mode": "eco"})
    ]
    assert calls(c.evaluate(T0, NOON, room, ctx(opened=True, minutes=6), on)) == [
        ("climate.fp", "climate.set_preset_mode", {"preset_mode": "eco"})
    ]
    # A thermostat (no preset) keeps its setpoints.
    assert (
        build_settings({"rooms": [{"name": "R", "heating": ["climate.r"]}]}).rooms[0].heating[0].preset("away") is None
    )


def test_eco_night_is_not_too_cold():
    s = settings(heating=["climate.r"]).rooms[0].alerts["too_cold"]
    night = RoomReading(temperature=16.6, heat_setpoint=17.0)
    assert check("too_cold", s, night, 5.0, False).state is False
    assert check("too_cold", s, replace(night, temperature=15.9), 5.0, False).details == {"threshold": 16.0}
    # Heated to comfort: the alert's own threshold.
    assert check("too_cold", s, RoomReading(temperature=16.9, heat_setpoint=20.0), 5.0, False).state is True


def test_dehumidifier_shower_target():
    s = settings(dehumidifiers=["switch.plug"], fans=[{"entity_id": "fan.vmc", "shower_percentage": 80}])
    c, room = Controller(s), s.rooms[0]
    states = {"switch.plug": DeviceState(on=False), "fan.vmc": DeviceState(on=False)}
    c.evaluate(T0, NOON, room, ctx(humidity=50), states)
    c.evaluate(T0 + timedelta(minutes=3), NOON, room, ctx(humidity=62), states)
    assert c.targets == {"switch.plug": "shower", "fan.vmc": "shower"}
    # The fans family turned off: the extractor boosted for the shower goes back to rest too.
    assert calls(c.rest(T0, room, "fans", {"fan.vmc": DeviceState(on=True, percentage=80)}))[-1] == (
        "fan.vmc",
        "fan.turn_off",
        {},
    )


def test_eco_falls_back_on_comfort_not_frost():
    dev = (
        settings(heating=[{"entity_id": "climate.fp", "comfort_preset": "comfort", "frost_preset": "frost"}])
        .rooms[0]
        .heating[0]
    )
    assert dev.preset("eco") == "comfort"
    assert dev.preset("away") == "frost"


def test_condensation_line_at_the_dew_point():
    from custom_components.smart_comfort.message import problem_text

    assert problem_text({}, "condensation_risk", 1.2, {}).startswith("condensation risk: walls 1.2 °C above")
    assert problem_text({}, "condensation_risk", -0.4, {}) == (
        "condensation: walls at the dew point — air or dry the room"
    )


def test_heater_turned_on_in_a_mode_it_offers():
    s = settings(heating=["climate.valve"])
    c, room = Controller(s), s.rooms[0]
    off = {"climate.valve": DeviceState(on=False, hvac_mode="off", hvac_modes=("off", "auto"))}
    assert calls(c.evaluate(T0, NOON, room, ctx(), off))[0] == (
        "climate.valve",
        "climate.set_hvac_mode",
        {"hvac_mode": "auto"},
    )


def test_heater_frost_protection_outside_the_schedule():
    """A guest room: comfort while its boolean is on, frost protection otherwise (warmed up ahead of its next slot)."""
    s = settings(
        type="living_space",
        heating=[{"entity_id": "climate.r", "schedule": "input_boolean.guests", "schedule_off": "frost"}],
    )
    c, room = Controller(s), s.rooms[0]
    assert room.heating[0].schedule_off == "frost"
    heat = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=20.0)}
    assert calls(c.evaluate(T0, NOON, room, ctx(states={"input_boolean.guests": "off"}), heat)) == [
        ("climate.r", "climate.set_temperature", {"temperature": 7.0})
    ]
    frost = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=7.0)}
    assert calls(c.evaluate(T0, NOON, room, ctx(states={"input_boolean.guests": "on"}), frost)) == [
        ("climate.r", "climate.set_temperature", {"temperature": 20.0})
    ]
    # Anticipation works from frost protection too.
    c = Controller(s)
    c.heat_rates["cave"] = 2.0
    soon = {"input_boolean.guests": T0 + timedelta(minutes=80)}
    assert calls(
        c.evaluate(T0, NOON, room, ctx(temp=17.0, states={"input_boolean.guests": "off"}, next_on=soon), frost)
    ) == [("climate.r", "climate.set_temperature", {"temperature": 20.0})]
    # Eco by default.
    assert (
        settings(heating=[{"entity_id": "climate.r", "schedule": "schedule.h"}]).rooms[0].heating[0].schedule_off
        == "eco"
    )


# Heaters on a smart plug (switch entities).


def test_switch_heater_thermostat_with_hysteresis():
    s = settings(heating=[{"entity_id": "switch.heater", "comfort": 21, "hysteresis": 1}])
    c, room = Controller(s), s.rooms[0]
    heater = room.heating[0]
    assert heater.switch and heater.hysteresis == 1.0
    off, on = {"switch.heater": DeviceState(on=False)}, {"switch.heater": DeviceState(on=True)}
    assert calls(c.evaluate(T0, NOON, room, ctx(temp=19.5), off)) == [("switch.heater", "switch.turn_on", {})]
    assert heat_mode(c.targets["switch.heater"]) == ("comfort", 21.0)
    assert c.evaluate(T0, NOON, room, ctx(temp=20.5), on) == []  # Below the setpoint: keeps heating.
    assert calls(c.evaluate(T0, NOON, room, ctx(temp=21.2), on)) == [("switch.heater", "switch.turn_off", {})]
    assert heat_mode(c.targets["switch.heater"]) == ("comfort", 21.0)  # Still its mode: idle at the setpoint.
    assert c.evaluate(T0, NOON, room, ctx(temp=20.2), off) == []  # Within the hysteresis: stays off.
    assert calls(c.evaluate(T0, NOON, room, ctx(temp=20.0), off)) == [("switch.heater", "switch.turn_on", {})]
    # A pause for a change by hand just over (no target): kept as it is within the hysteresis.
    c.targets.clear()
    assert c.evaluate(T0, NOON, room, ctx(temp=20.5), on) == []
    assert c.evaluate(T0, NOON, room, ctx(temp=20.5), off) == []
    # Eco outside the schedule, an open window, the season over, an unknown temperature: off.
    assert calls(c.evaluate(T0, NOON, room, ctx(temp=19.9, opened=True, minutes=6), on)) == [
        ("switch.heater", "switch.turn_off", {})
    ]
    c.targets.clear()
    assert calls(c.evaluate(T0, NOON, room, ctx(temp=19.9, outdoor=17.0), on)) == [
        ("switch.heater", "switch.turn_off", {})
    ]
    c.targets.clear()
    assert calls(c.evaluate(T0, NOON, room, ctx(temp=None), on)) == [("switch.heater", "switch.turn_off", {})]
    s = settings(heating=[{"entity_id": "switch.heater", "schedule": "schedule.h"}])
    c, room = Controller(s), s.rooms[0]
    assert calls(c.evaluate(T0, NOON, room, ctx(temp=18.0, states={"schedule.h": "off"}), on)) == [
        ("switch.heater", "switch.turn_off", {})
    ]


def test_switch_heater_counts_as_heating_and_rests_off():
    s = settings(climate="climate.ac", heating=["switch.heater"])
    c, room = Controller(s), s.rooms[0]
    heating = DeviceState(on=True, hvac_mode="heat", hvac_modes=("heat",), hvac_action="heating")
    states = {"climate.ac": DeviceState(on=False, hvac_mode="off"), "switch.heater": heating}
    cmds = c.evaluate(T0, NOON, room, ctx(temp=18.0), states)
    assert all(cmd.entity_id != "climate.ac" for cmd in cmds)
    assert c.handled_keys(room, states) == {"cave|too_cold"}
    assert c.heater_setpoints(room, states) == [20.0]
    # The family turned off: a plain heater is never left on.
    assert calls(c.rest(T0, room, "heating", states)) == [("switch.heater", "switch.turn_off", {})]
    c.targets["switch.heater"] = "heat:comfort:20:idle"
    assert c.rest(T0, room, "heating", {"switch.heater": DeviceState(on=False, hvac_mode="off")}) == []


def test_switch_heater_schema():
    from custom_components.smart_comfort.schema import ROOM

    room = ROOM(
        {
            "name": "Bedroom",
            "heating": [{"entity_id": "switch.heater", "hysteresis": 1, "power": "sensor.heater_power"}],
        }
    )
    assert room["heating"][0]["power"] == "sensor.heater_power"
    s = settings(heating=[{"entity_id": "switch.heater", "power": "sensor.heater_power"}])
    assert s.rooms[0].heating[0].power == "sensor.heater_power"


def test_switch_heater_drawing_no_power_doesnt_hide_too_cold():
    s = settings(heating=["switch.heater"])
    c, room = Controller(s), s.rooms[0]
    c.targets["switch.heater"] = "heat:comfort:20"
    idle = DeviceState(on=True, hvac_mode="heat", hvac_modes=("heat",), hvac_action="idle")
    assert c.handled_keys(room, {"switch.heater": idle}) == set()
    assert c.handled_keys(room, {"switch.heater": replace(idle, hvac_action="heating")}) == {"cave|too_cold"}


def test_switch_heater_ignores_stove_presets_and_default_power():
    s = build_settings(
        {
            "control": {"heating": {"comfort_preset": "comfort"}},
            "rooms": [
                {
                    "name": "Cave",
                    "temperature": "sensor.t",
                    "heating": [
                        {"entity_id": "switch.heater", "stove": True, "pellets": "sensor.p", "eco_preset": "eco"},
                        {"entity_id": "climate.r"},
                    ],
                }
            ],
        }
    )
    plug, radiator = s.rooms[0].heating
    assert (plug.stove, plug.pellets, plug.comfort_preset, plug.eco_preset, plug.power) == (
        False,
        None,
        None,
        None,
        None,
    )
    assert radiator.comfort_preset == "comfort" and radiator.power is None


# Central heating (#151).


def central_settings(**control):
    return build_settings(
        {
            "control": {"central_heating": {"entity_id": "switch.valve", **control}},
            "rooms": [
                {"name": "Living", "temperature": "sensor.t1", "heating": ["climate.living"]},
                {"name": "Bedroom", "temperature": "sensor.t2", "heating": ["climate.bedroom"]},
            ],
        }
    )


def test_central_heating_settings():
    s = central_settings()
    assert (s.central.entity_id, s.central.off_delay, s.central.hysteresis) == ("switch.valve", 5, 0.5)
    assert build_settings({"rooms": []}).central is None
    assert central_settings(off_delay=0, hysteresis=1).central.off_delay == 0


def test_heat_demand_from_hvac_action_or_the_setpoint():
    s = central_settings()
    c, living = Controller(s), s.rooms[0]
    heating = {"climate.living": DeviceState(on=True, hvac_mode="heat", hvac_action="heating", setpoint=20)}
    idle = {"climate.living": DeviceState(on=True, hvac_mode="heat", hvac_action="idle", setpoint=20)}
    # A heater in heat mode at its eco setpoint but idle: no demand, whatever the room.
    assert c.heat_demand(living, ctx(temp=15), heating)
    assert not c.heat_demand(living, ctx(temp=15), idle)
    assert not c.heat_demand(living, ctx(temp=15), {"climate.living": DeviceState(on=False, hvac_mode="off")})
    # Without hvac_action: below the setpoint minus the hysteresis, until the setpoint.
    blind = {"climate.living": DeviceState(on=True, hvac_mode="heat", setpoint=20)}
    assert not c.heat_demand(living, ctx(temp=19.6), blind)
    assert c.heat_demand(living, ctx(temp=19.4), blind)
    assert c.heat_demand(living, ctx(temp=19.8), blind), "kept until the setpoint"
    assert not c.heat_demand(living, ctx(temp=20.0), blind)
    assert not c.heat_demand(living, ctx(temp=19.8), blind), "not again before the hysteresis"


def test_central_heating_on_with_demand_off_after_the_delay():
    s = central_settings()
    c = Controller(s)
    off, on = DeviceState(on=False), DeviceState(on=True)
    assert calls(c.central(T0, True, off, ["Living"])) == [("switch.valve", "switch.turn_on", {})]
    cmd = Controller(s).central(T0, True, off, ["Living"])[0]
    assert (cmd.target, cmd.info) == ("central_on", {"rooms": ["Living"]})
    assert c.central(T0, True, on, ["Living"]) == []
    # No demand: kept on 5 minutes, then off.
    assert c.central(T0 + timedelta(minutes=1), False, on, []) == []
    assert c.central(T0 + timedelta(minutes=5), False, on, []) == []
    assert calls(c.central(T0 + timedelta(minutes=6), False, on, [])) == [("switch.valve", "switch.turn_off", {})]
    # Demand again before the delay: the wait starts over.
    assert calls(c.central(T0 + timedelta(minutes=7), True, off, ["Bedroom"])) == [
        ("switch.valve", "switch.turn_on", {})
    ]
    assert c.central(T0 + timedelta(minutes=8), False, on, []) == []
    assert c.central(T0 + timedelta(minutes=12), False, on, []) == []


def test_central_heating_left_alone_when_changed_by_hand_or_unavailable():
    s = central_settings(off_delay=0)
    c = Controller(s)
    assert c.central(T0, True, DeviceState(available=False), ["Living"]) == []
    assert c.central(T0, True, DeviceState(on=True), ["Living"]) == []
    c.manual_change("switch.valve", T0)
    assert c.central(T0 + timedelta(minutes=1), False, DeviceState(on=True), []) == []
    assert calls(c.central(T0 + timedelta(minutes=61), False, DeviceState(on=True), [])) == [
        ("switch.valve", "switch.turn_off", {})
    ]
    # Control off in the settings: left alone.
    quiet = build_settings(
        {"control": {"enabled": False, "central_heating": {"entity_id": "switch.valve"}}, "rooms": []}
    )
    assert Controller(quiet).central(T0, True, DeviceState(on=False), []) == []
    # An input_boolean works as well.
    boolean = build_settings({"control": {"central_heating": {"entity_id": "input_boolean.boiler"}}, "rooms": []})
    assert calls(Controller(boolean).central(T0, True, DeviceState(on=False), [])) == [
        ("input_boolean.boiler", "input_boolean.turn_on", {})
    ]


def test_central_heating_preheating_and_a_switch_used_by_a_room():
    s = central_settings()
    c, living = Controller(s), s.rooms[0]
    pre = {"climate.living": DeviceState(on=True, hvac_mode="heat", hvac_action="preheating", setpoint=20)}
    assert c.heat_demand(living, ctx(temp=15), pre), "preheating heats"
    # The central switch also a room's plug heater: left to the room.
    shared = build_settings(
        {
            "control": {"central_heating": {"entity_id": "switch.plug"}},
            "rooms": [{"name": "Office", "temperature": "sensor.t", "heating": ["switch.plug"]}],
        }
    )
    assert shared.central is None


def test_away_after_waits_after_the_last_departure():
    """#233: a short errand doesn't cool the home."""
    s = settings(heating=[{"entity_id": "climate.r", "schedule": "schedule.h", "away_after": 45}])
    c, room = Controller(s), s.rooms[0]
    comfort = {"climate.r": DeviceState(on=True, hvac_mode="heat", hvac_modes=("off", "heat"), setpoint=20.0)}
    on = {"schedule.h": "on"}
    assert c.evaluate(T0, NOON, room, ctx(states=on), comfort) == []

    def gone(minutes, since=T0):
        at = T0 + timedelta(minutes=minutes)
        return calls(c.evaluate(at, NOON, room, ctx(away=True, away_since=since, states=on), comfort))

    assert gone(0) == [] and gone(44) == []
    assert gone(45) == [("climate.r", "climate.set_temperature", {"temperature": 16.0})]
    c = Controller(s)
    assert c.evaluate(T0, NOON, room, ctx(states=on), comfort) == []
    assert gone(1, since=None), "vacation, or a mode set by hand: at once"
