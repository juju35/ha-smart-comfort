"""Morning briefing, tariff and pre-cooling: the day's type, its gestures, the offsets and the time to the setpoint."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta

from custom_components.smart_comfort.briefing import (
    DETAIL_DETAILED,
    DETAIL_SUMMARY,
    day_type,
    plan,
    render_briefing,
)
from custom_components.smart_comfort.config import build_settings
from custom_components.smart_comfort.control import Controller, DeviceState, RoomContext

CUTS = (7.0, 15.0, 24.0, 30.0)
T0 = datetime(2026, 7, 14, 7, 0, tzinfo=UTC)
NOON = time(12, 0)


def test_day_types_from_the_forecast_high():
    assert [day_type(h, CUTS) for h in (2, 7, 14.9, 15, 23, 24, 29.9, 30, 38)] == [
        "cold", "cool", "cool", "mild", "mild", "hot", "hot", "very_hot", "very_hot",
    ]  # fmt: skip
    assert day_type(None, CUTS) is None


def test_hot_day_plan_with_an_hourly_forecast():
    hourly = [
        (T0 + timedelta(hours=h), t)
        for h, t in enumerate([19, 21, 23, 25, 27, 29, 31, 31, 30, 28, 26, 24, 23, 22, 21, 20])
    ]
    day = plan(T0, 31.0, 18.0, 33.0, 27.0, hourly, 25.0, CUTS, covers=True, cooled=["Séjour"], precool_margin=1.0)
    assert (day.kind, day.change) == ("very_hot", 4.0)
    assert [(a.key, a.at, a.auto) for a in day.actions] == [
        ("air_morning", "10:00", False),  # 25 °C outdoors, as indoors, from 10:00
        ("shade", None, True),
        ("precool", None, True),
        ("night_cooling", "19:00", False),  # 23 °C outdoors at 19:00, 2 °C below indoors
    ]
    title, message = render_briefing(day, {})
    assert title == "Very hot day · 31.0 °C"
    lines = message.split("\n")
    assert lines[0] == "4.0 °C warmer than yesterday · low 18.0 °C · tomorrow 33.0 °C"
    assert lines[1] == "• 10:00 Air the rooms now, close them before 10:00"
    assert "• Pre-cooling: Séjour from 1.0 °C below the cooling threshold" in lines
    assert render_briefing(day, {}, DETAIL_SUMMARY)[1] == lines[0]
    detailed = render_briefing(day, {"decimal": ","}, DETAIL_DETAILED, [("Séjour", 25.4)])[1]
    assert detailed.endswith("Séjour 25,4 °C")


def test_plan_without_hourly_forecast_and_tariff():
    day = plan(T0, 26.0, 16.0, None, None, [], 24.0, CUTS, expensive=True, tariff_reduce=1.5)
    assert [(a.key, a.at) for a in day.actions] == [
        ("air_morning", "10:00"),
        ("night_cooling", "22:00"),
        ("tariff", None),
    ]
    mild = plan(T0, 18.0, 9.0, None, None, [], 21.0, CUTS)
    assert (mild.kind, mild.actions, mild.change) == ("mild", [], None)
    assert render_briefing(plan(T0, None, None, None, None, [], None, CUTS), {})[0] == "Comfort for today"


def _ctx(temp, **extra):
    since = T0 - timedelta(minutes=30)
    return RoomContext(
        temperature=temp, any_open=False, closed_since=since, open_since=None, has_openings=True, local=T0, **extra
    )


def test_offsets_move_the_cooling_threshold_and_the_heating_setpoint():
    s = build_settings(
        {
            "rooms": [
                {
                    "name": "Séjour",
                    "temperature": "sensor.t",
                    "openings": ["binary_sensor.w"],
                    "climate": {"entity_id": "climate.ac"},
                    "heating": [{"entity_id": "climate.r"}],
                }
            ]
        }
    )
    room = s.rooms[0]
    cool_above = room.climate[0].cool_above
    off = {"climate.ac": DeviceState(on=False, hvac_mode="off")}
    # Pre-cooling on a hot day: from the threshold less the margin.
    assert Controller(s).evaluate(T0, NOON, room, _ctx(cool_above - 0.5), off) == []
    cmds = Controller(s).evaluate(T0, NOON, room, _ctx(cool_above - 0.5, cool_offset=-1.0), off)
    assert any(c.service == "set_hvac_mode" for c in cmds)
    # Expensive hours: later.
    assert not Controller(s).evaluate(T0, NOON, room, _ctx(cool_above + 0.5, cool_offset=1.0), off)
    heat = {"climate.r": DeviceState(on=True, hvac_mode="heat", setpoint=20.0)}
    cmds = Controller(s).evaluate(T0, NOON, room, _ctx(18.0, heat_offset=-1.5), heat)
    assert [c.data for c in cmds if c.service == "set_temperature"] == [{"temperature": 18.5}]


def test_cooling_rate_and_time_to_the_setpoint():
    s = build_settings(
        {"rooms": [{"name": "Séjour", "temperature": "sensor.t", "climate": {"entity_id": "climate.ac"}}]}
    )
    c, room = Controller(s), s.rooms[0]
    ctx = RoomContext(temperature=27.0, any_open=None, closed_since=None, open_since=None, has_openings=False, local=T0)
    off = {"climate.ac": DeviceState(on=False, hvac_mode="off")}
    c.evaluate(T0, NOON, room, ctx, off)
    assert c.targets["climate.ac"] in ("cool", "cool_night")
    c.track_cooling(room, ctx, T0)
    ctx.temperature = 26.4
    c.track_cooling(room, ctx, T0 + timedelta(minutes=20))
    assert c.cool_rates["sejour"] == 1.8  # 0.6 °C in 20 min
    eta = c.eta(room, 26.4, {"climate.ac": DeviceState(on=True, hvac_mode="cool")})
    assert eta == {
        "mode": "cool",
        "target": room.climate[0].setpoint,
        "minutes": round((26.4 - room.climate[0].setpoint) / 1.8 * 60),
        "rate": 1.8,
    }
