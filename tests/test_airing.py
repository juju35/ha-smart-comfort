"""Airing advice and efficiency, the "you can close it now" alert, shared devices and device safety."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta

from custom_components.smart_comfort.airing import (
    ADVICE_CLOSE,
    ADVICE_KEEP_CLOSED,
    ADVICE_KEEP_OPEN,
    ADVICE_OPEN,
    REASON_CO2,
    REASON_COLD,
    REASON_COOL,
    REASON_HEAT,
    advise,
    efficiency,
)
from custom_components.smart_comfort.config import build_settings
from custom_components.smart_comfort.const import CONFIRM_AFTER, KIND_CAN_CLOSE
from custom_components.smart_comfort.control import Controller, DeviceState, RoomContext
from custom_components.smart_comfort.engine import Engine, RoomReading, check
from custom_components.smart_comfort.message import problem_text

T0 = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)
NOON = time(12, 0)


def _advise(**kwargs):
    base = {
        "open_now": False,
        "temperature": 21.0,
        "outdoor": 8.0,
        "co2": 600.0,
        "co2_target": 800.0,
        "drier": 0.0,
        "damp": False,
        "dry_margin": 1.0,
        "warm_from": 24.0,
        "cool_margin": 2.0,
        "hot_margin": 0.5,
        "cold_below": 15.0,
    }
    return advise(**(base | kwargs))


def test_advice_winter_airs_the_co2_then_closes():
    assert _advise(co2=1300.0).advice == ADVICE_OPEN and _advise(co2=1300.0).reason == REASON_CO2
    assert _advise(co2=1300.0, open_now=True).advice == ADVICE_KEEP_OPEN
    # CO₂ back to its target, cold outside: close.
    closing = _advise(co2=750.0, open_now=True)
    assert (closing.advice, closing.reason) == (ADVICE_CLOSE, REASON_COLD)
    assert _advise(co2=750.0).advice == ADVICE_KEEP_CLOSED


def test_advice_summer_cools_at_night_and_keeps_the_heat_out():
    night = _advise(temperature=26.0, outdoor=19.0)
    assert (night.advice, night.reason) == (ADVICE_OPEN, REASON_COOL)
    hot = _advise(temperature=25.0, outdoor=31.0, open_now=True)
    assert (hot.advice, hot.reason) == (ADVICE_CLOSE, REASON_HEAT)
    # Mild and nothing to air: as it is.
    assert _advise(temperature=22.0, outdoor=20.0, open_now=True).advice == ADVICE_KEEP_OPEN
    assert _advise(temperature=22.0, outdoor=20.0).reason is None


def test_advice_damp_room_dries_with_drier_air():
    assert _advise(damp=True, drier=2.5, outdoor=16.0).reason == "dry"
    assert _advise(drier=-3.0, outdoor=18.0, temperature=20.0).reason == "humid"


def test_efficiency_air_changes_and_time_left():
    assert efficiency(T0, 1400.0, T0 + timedelta(minutes=1), 1300.0, 800.0) is None
    rate = efficiency(T0, 1400.0, T0 + timedelta(minutes=10), 1000.0, 800.0)
    assert rate["drop"] == 40.0 and rate["minutes"] == 10
    assert rate["ach"] == 3.1  # 60 · ln(980 / 580) / 10 min
    assert rate["eta"] == 9  # 60 · ln(580 / 380) / 3.15, rounded up
    assert "eta" not in efficiency(T0, 1400.0, T0 + timedelta(minutes=10), 780.0, 800.0)


def _can_close(**reading):
    s = build_settings({"rooms": [{"name": "Bureau", "co2": "sensor.co2", "openings": ["binary_sensor.w"]}]})
    values = {"co2": 780.0, "aired_co2": 1350.0} | reading
    r = RoomReading(has_openings=True, open=["binary_sensor.w"], **values)
    return s.rooms[0].alerts[KIND_CAN_CLOSE], r


def test_can_close_once_the_co2_is_back_and_it_is_cold():
    settings, reading = _can_close(airing={"ach": 3.2, "drop": 40.0})
    result = check(KIND_CAN_CLOSE, settings, reading, 9.0, False)
    assert result.state is True and result.value == 780.0 and result.details["ach"] == 3.2
    assert check(KIND_CAN_CLOSE, settings, reading, 18.0, False).state is False  # Mild outside.
    settings, reading = _can_close(co2=900.0)
    assert check(KIND_CAN_CLOSE, settings, reading, 9.0, False).state is False  # Still airing.
    assert check(KIND_CAN_CLOSE, settings, reading, 9.0, True).state is False  # Above the hysteresis too.
    settings, reading = _can_close(aired_co2=700.0)
    assert check(KIND_CAN_CLOSE, settings, reading, 9.0, False).state is False  # Opened with the CO₂ fine.
    settings, reading = _can_close()
    reading.open = []
    assert check(KIND_CAN_CLOSE, settings, reading, 9.0, False).state is False  # Closed: over.
    text = problem_text({}, KIND_CAN_CLOSE, 780.0, {"outdoor": 9.0, "ach": 3.2, "openings": ["binary_sensor.w"]})
    assert text == "CO₂ back to 780 ppm (3.2 air changes an hour), 9.0 °C outside — you can close binary_sensor.w"


def test_can_close_keeps_window_open_cold_quiet():
    s = build_settings(
        {
            "alerts": {"window_open_cold": {"enabled": True, "delay": 0}},
            "rooms": [{"name": "Bureau", "co2": "sensor.co2", "openings": ["binary_sensor.w"]}],
        }
    )
    engine = Engine(s)
    reading = RoomReading(has_openings=True, open=["binary_sensor.w"], co2=780.0, aired_co2=1350.0)
    engine.evaluate(T0, {"bureau": reading}, 8.0)
    assert set(engine.episodes) == {"bureau|can_close"}
    reading.open = []
    engine.evaluate(T0 + timedelta(minutes=5), {"bureau": reading}, 8.0)
    assert engine.episodes == {}


def _room(**device):
    return build_settings(
        {
            "control": {"confirm_tries": 2},
            "rooms": [
                {"name": "Séjour", "temperature": "sensor.t", "fans": [{"entity_id": "fan.f", **device}]},
                {"name": "Chambre", "temperature": "sensor.t2"},
            ],
        }
    )


def _ctx(temp):
    return RoomContext(temperature=temp, any_open=False, closed_since=None, open_since=None, has_openings=False)


def test_max_runtime_rests_the_fan_then_resumes():
    s = _room(max_runtime=60, rest_time=10)
    c, room = Controller(s), s.rooms[0]
    on = {"fan.f": DeviceState(on=True, percentage=50)}
    assert c.evaluate(T0, NOON, room, _ctx(24.0), {"fan.f": DeviceState(on=False)})
    assert c.evaluate(T0 + timedelta(minutes=1), NOON, room, _ctx(24.0), on) == []
    rest = c.evaluate(T0 + timedelta(minutes=62), NOON, room, _ctx(24.0), on)
    assert [(x.service, x.target) for x in rest] == [("turn_off", "rest")]
    off = {"fan.f": DeviceState(on=False)}
    assert c.evaluate(T0 + timedelta(minutes=65), NOON, room, _ctx(24.0), off) == []
    back = c.evaluate(T0 + timedelta(minutes=73), NOON, room, _ctx(24.0), off)
    assert back[0].service == "turn_on" and back[0].target == "on"


def test_command_sent_again_until_the_device_shows_it():
    s = _room()
    c, room = Controller(s), s.rooms[0]
    off = {"fan.f": DeviceState(on=False)}
    assert c.evaluate(T0, NOON, room, _ctx(24.0), off)
    # Not shown yet: sent again after CONFIRM_AFTER minutes, twice, then the device is unresponsive.
    assert c.evaluate(T0 + timedelta(minutes=1), NOON, room, _ctx(24.0), off) == []
    later = T0 + timedelta(minutes=CONFIRM_AFTER)
    assert c.evaluate(later, NOON, room, _ctx(24.0), off)[0].service == "turn_on"
    assert c.evaluate(later + timedelta(minutes=CONFIRM_AFTER), NOON, room, _ctx(24.0), off)
    assert c.evaluate(later + timedelta(minutes=2 * CONFIRM_AFTER), NOON, room, _ctx(24.0), off) == []
    assert c.unresponsive == {"fan.f"}
    on = {"fan.f": DeviceState(on=True, percentage=50)}
    assert c.evaluate(later + timedelta(minutes=10), NOON, room, _ctx(24.0), on) == []
    assert c.unresponsive == set() and c.pending == {}


def test_changed_by_hand_is_not_fought():
    s = build_settings(
        {
            "control": {"manual_override": 0},
            "rooms": [{"name": "Séjour", "temperature": "sensor.t", "fans": ["fan.f"]}],
        }
    )
    c, room = Controller(s), s.rooms[0]
    off = {"fan.f": DeviceState(on=False)}
    assert c.evaluate(T0, NOON, room, _ctx(24.0), off)
    c.manual_change("fan.f", T0 + timedelta(minutes=1))
    assert c.evaluate(T0 + timedelta(minutes=10), NOON, room, _ctx(24.0), off) == []


def test_shared_fan_runs_for_the_warmest_room():
    s = _room(serves=["Chambre"])
    c, room = Controller(s), s.rooms[0]
    assert s.rooms[0].fans[0].serves == ("chambre",)
    off = {"fan.f": DeviceState(on=False)}
    contexts = {"sejour": _ctx(21.0), "chambre": _ctx(25.0)}
    cmds = c.evaluate(T0, NOON, room, contexts["sejour"], off, None, contexts)
    assert cmds[0].service == "turn_on"
    on = {"fan.f": DeviceState(on=True, percentage=50)}
    assert c.served(room, on) == {"chambre"}
    # Alone, its own room is cool enough: off.
    c2 = Controller(s)
    assert c2.evaluate(T0, NOON, room, contexts["sejour"], off) == []
