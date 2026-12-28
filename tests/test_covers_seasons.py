"""Covers: limits, glare zones, winter mode, preventive closing, solar production and the weather lock."""

from __future__ import annotations

from datetime import time, timedelta

from custom_components.smart_comfort.control import Controller, DeviceState
from tests.test_covers import COVER, T0, closed, ctx, opened, run, settings

LATER = T0 + timedelta(minutes=11)


def _shade_after_delay(c, room, context, states):
    run(c, room, context, states)
    return run(c, room, context, states, at=LATER)


def _setup(**cover):
    s = settings(covers=[{"entity_id": COVER, "facing": "south", **cover}])
    return Controller(s), s.rooms[0]


def test_limits_keep_the_cover_within_its_range():
    c, room = _setup(min_position=20)
    assert _shade_after_delay(c, room, ctx(), opened()) == [(COVER, "cover.set_cover_position", {"position": 20})]


def test_glare_lowers_the_cover_even_when_it_isnt_hot():
    c, room = _setup(glare=[{"azimuth": [170, 200], "max_elevation": 30, "position": 15}])
    cool = ctx(temp=20.0, outdoor=15.0, elevation=25.0, azimuth=185.0)
    assert _shade_after_delay(c, room, cool, opened()) == [(COVER, "cover.set_cover_position", {"position": 15})]
    assert c.targets[COVER] == "glare"
    # The sun out of the zone: back to where it was.
    out = ctx(temp=20.0, outdoor=15.0, elevation=40.0, azimuth=230.0)
    run(c, room, out, closed(15), at=LATER + timedelta(minutes=1))
    assert run(c, room, out, closed(15), at=LATER + timedelta(minutes=15)) == [
        (COVER, "cover.set_cover_position", {"position": 100})
    ]


def test_winter_opens_for_the_sun_and_closes_at_night():
    c, room = _setup(winter="auto", frost_below=-3)
    cold_sunny = ctx(temp=19.0, outdoor=4.0, elevation=20.0, azimuth=180.0, winter=True)
    assert run(c, room, cold_sunny, closed(30)) == [(COVER, "cover.set_cover_position", {"position": 100})]
    dusk = ctx(temp=19.0, outdoor=2.0, elevation=-2.0, azimuth=240.0, winter=True)
    assert run(c, room, dusk, opened(), at=LATER) == [(COVER, "cover.set_cover_position", {"position": 0})]
    morning = ctx(temp=18.0, outdoor=1.0, elevation=5.0, azimuth=120.0, winter=True)
    assert run(c, room, morning, closed(), at=LATER + timedelta(hours=14)) == [
        (COVER, "cover.set_cover_position", {"position": 100})
    ]
    # Not winter (auto): left as it is.
    c2, room2 = _setup(winter="auto")
    assert run(c2, room2, ctx(temp=19.0, outdoor=4.0, elevation=20.0, azimuth=180.0), closed(30)) == []


def test_winter_hard_cold_closes_out_of_the_sun_not_on_an_open_window():
    c, room = _setup(winter="on", frost_below=-3)
    frost = ctx(temp=19.0, outdoor=-6.0, elevation=15.0, azimuth=90.0)
    assert run(c, room, frost, opened()) == [(COVER, "cover.set_cover_position", {"position": 0})]
    c2, room2 = _setup(winter="on", frost_below=-3)
    frost_open = ctx(temp=19.0, outdoor=-6.0, elevation=15.0, azimuth=90.0, opened=("binary_sensor.w",))
    assert run(c2, room2, frost_open, opened()) == []


def test_preventive_closing_before_the_sun_on_a_hot_day():
    c, room = _setup(preventive=60)  # South facade from 112.5°: closed from 97.5°.
    early = ctx(temp=22.0, outdoor=24.0, elevation=30.0, azimuth=100.0, hot_day=True)
    assert _shade_after_delay(c, room, early, opened()) == [(COVER, "cover.set_cover_position", {"position": 0})]
    c2, room2 = _setup(preventive=60)
    assert _shade_after_delay(c2, room2, ctx(temp=22.0, outdoor=24.0, elevation=30.0, azimuth=100.0), opened()) == []


def _closed_ahead(**cover):
    """A cover closed ahead of the sun on a hot day, still cool outdoors: its controller and room."""
    c, room = _setup(preventive=60, **cover)
    early = ctx(temp=21.0, outdoor=17.0, elevation=30.0, azimuth=100.0, hot_day=True)
    assert _shade_after_delay(c, room, early, opened()) == [(COVER, "cover.set_cover_position", {"position": 0})]
    return c, room


def _held(c, room, context):
    """The commands sent to the closed cover once the delay has passed in this context."""
    run(c, room, context, closed(), at=LATER + timedelta(minutes=60))
    return run(c, room, context, closed(), at=LATER + timedelta(minutes=75))


def test_preventive_closing_holds_once_the_sun_is_on_the_facade():
    # 17 °C outdoors in the morning of a hot day: under close_above and open_below, the cover stays closed all the same.
    c, room = _closed_ahead()
    assert _held(c, room, ctx(temp=21.0, outdoor=17.0, elevation=40.0, azimuth=130.0, hot_day=True)) == []
    # The sun gone from the facade: back to where it was.
    c, room = _closed_ahead()
    gone = ctx(temp=21.0, outdoor=17.0, elevation=40.0, azimuth=260.0, hot_day=True)
    assert _held(c, room, gone) == [(COVER, "cover.set_cover_position", {"position": 100})]


def test_preventive_closing_holds_while_the_sun_is_still_low():
    # On the facade but under min_elevation in the morning: no opening in between. In the evening it opens as before.
    c, room = _closed_ahead(azimuth=[110, 250])
    assert _held(c, room, ctx(temp=21.0, outdoor=17.0, elevation=5.0, azimuth=115.0, hot_day=True)) == []
    c, room = _closed_ahead(azimuth=[110, 250])
    evening = ctx(temp=21.0, outdoor=17.0, elevation=5.0, azimuth=245.0, hot_day=True)
    assert _held(c, room, evening) == [(COVER, "cover.set_cover_position", {"position": 100})]


def test_preventive_closing_still_needs_the_sun_and_the_option():
    # Cloudy: no shade to give, hot day or not.
    c, room = _closed_ahead(solar="sensor.pv", min_solar=1500)
    cloudy = ctx(temp=21.0, outdoor=17.0, elevation=40.0, azimuth=130.0, hot_day=True, values={"sensor.pv": "200"})
    assert _held(c, room, cloudy) == [(COVER, "cover.set_cover_position", {"position": 100})]
    # Without preventive closing, a hot day changes nothing: the thresholds decide.
    c, room = _setup()
    assert _shade_after_delay(c, room, ctx(temp=21.0, outdoor=17.0, azimuth=130.0, hot_day=True), opened()) == []


def test_solar_production_tells_the_sunshine():
    c, room = _setup(solar="sensor.pv", min_solar=1500)
    cloudy = ctx(values={"sensor.pv": "300"})
    assert _shade_after_delay(c, room, cloudy, opened()) == []
    c2, room2 = _setup(solar="sensor.pv", min_solar=1500)
    sunny = ctx(values={"sensor.pv": "2400"})
    assert _shade_after_delay(c2, room2, sunny, opened())


def test_weather_lock_moves_and_holds_the_cover():
    c, room = _setup(lock=["binary_sensor.hail"], lock_position=0, min_position=20)
    locked = ctx(temp=20.0, outdoor=15.0, values={"binary_sensor.hail": "on"})
    assert run(c, room, locked, opened()) == [(COVER, "cover.set_cover_position", {"position": 0})]
    # Held even after a change by hand.
    c.manual_change(COVER, T0)
    assert run(c, room, locked, opened(), at=T0 + timedelta(minutes=5)) == [
        (COVER, "cover.set_cover_position", {"position": 0})
    ]
    # No lock position: a shutter is left where it is.
    c2, room2 = _setup(lock=["sensor.vigilance"])
    assert run(c2, room2, ctx(values={"sensor.vigilance": "orange"}), opened()) == []
    assert run(c2, room2, ctx(values={"sensor.vigilance": "orange"}), opened(), at=LATER) == []


def _local(hour, minute=0, **extra):
    context = ctx(**extra)
    context.local = T0.replace(hour=hour, minute=minute)
    return context


def test_not_before_and_not_after_keep_the_cover_where_it_is():
    """#235: outside its hours it doesn't move; the wind and a weather lock still move it."""
    c, room = _setup(not_before="09:00", not_after="20:00")
    assert _shade_after_delay(c, room, _local(8, 59), opened()) == []
    assert _shade_after_delay(c, room, _local(20), opened()) == []
    assert _shade_after_delay(c, room, _local(9), opened()) == [(COVER, "cover.set_cover_position", {"position": 0})]
    c, room = _setup(not_before="09:00", lock=["binary_sensor.storm"], lock_position=0)
    storm = _local(7)
    storm.values = {"binary_sensor.storm": "on"}
    assert run(c, room, storm, opened()) == [(COVER, "cover.set_cover_position", {"position": 0})]


def test_hours_past_midnight_and_an_end_alone():
    dev = _setup(not_before="07:00", not_after="00:30")[1].covers[0]
    asleep = {h: dev.asleep(time(h), False) for h in (0, 1, 6, 7, 23)}
    assert asleep == {0: False, 1: True, 6: True, 7: False, 23: False}
    dev = _setup(not_after="21:00")[1].covers[0]
    assert dev.asleep(time(21), True) and dev.asleep(time(3), True), "until sunrise, not until midnight"
    assert not dev.asleep(time(8), False) and not dev.asleep(time(18), True)
    dev = _setup()[1].covers[0]
    assert not dev.asleep(time(3), True)


DAY = time(12)
QUIET = time(23)


def _dusk(hour=21, **extra):
    return _local(hour, temp=22.0, outdoor=18.0, elevation=-3.0, azimuth=300.0, **extra)


def _morning(hour=8, **extra):
    return _local(hour, temp=20.0, outdoor=15.0, elevation=8.0, azimuth=80.0, **extra)


def _go(c, room, context, states, hours=0.0, local=DAY):
    return run(c, room, context, states, at=T0 + timedelta(hours=hours), local=local)


TO_OPEN = [(COVER, "cover.set_cover_position", {"position": 100})]
TO_CLOSED = [(COVER, "cover.set_cover_position", {"position": 0})]


def test_close_at_night_closes_at_sunset_and_opens_in_the_morning():
    """#235: some shutters closed at night, the others left open."""
    c, room = _setup(close_at_night=True)
    assert _go(c, room, _dusk(), opened()) == TO_CLOSED
    assert c.targets[COVER] == "night_close"
    assert _go(c, room, _dusk(5), closed(), 8) == []
    assert _go(c, room, _morning(6), closed(), 9, local=time(6)) == [], "not before the end of the quiet night"
    assert _go(c, room, _morning(), closed(), 11) == TO_OPEN
    c, room = _setup()
    assert _go(c, room, _dusk(), opened()) == []


def test_close_at_night_in_the_quiet_night_but_not_on_an_open_window_nor_after_midnight():
    c, room = _setup(close_at_night=True)
    assert _go(c, room, _dusk(22), opened(), local=QUIET) == TO_CLOSED, "the summer sun sets late"
    c, room = _setup(close_at_night=True)
    assert _go(c, room, _dusk(opened=["binary_sensor.w"]), opened()) == []
    assert _go(c, room, _dusk(22), opened(), 1) == TO_CLOSED
    c, room = _setup(close_at_night=True)
    assert _go(c, room, _dusk(6), opened()) == [], "opened by hand before sunrise: left open"
    c, room = _setup(close_at_night=True, not_before="09:00", not_after="21:00")
    assert _go(c, room, _dusk(21), opened()) == []
    assert _go(c, room, _dusk(20), opened(), 1) == TO_CLOSED
    assert _go(c, room, _morning(8), closed(), 13) == []
    assert _go(c, room, _morning(9), closed(), 14) == TO_OPEN


def test_a_shutter_closed_by_hand_is_not_raised_to_its_lowest_position_at_night():
    for direction in ("both", "close", "open"):
        c, room = _setup(close_at_night=True, min_position=20, direction=direction)
        assert _go(c, room, _dusk(), closed()) == [], direction
        assert c.targets[COVER] == "night_close"
    c, room = _setup(close_at_night=True, min_position=20)
    assert _go(c, room, _dusk(), opened()) == [(COVER, "cover.set_cover_position", {"position": 20})]


def test_a_shutter_closed_at_night_then_shading_opens_once_the_sun_has_left():
    c, room = _setup(close_at_night=True)
    assert _go(c, room, _dusk(), opened()) == TO_CLOSED
    sun = _local(9)
    assert _go(c, room, sun, closed(), 12) == []
    assert _go(c, room, sun, closed(), 12.5) == [], "already closed"
    assert c.targets[COVER] == "shade"
    gone = _local(19, temp=22.0, outdoor=20.0, elevation=20.0, azimuth=280.0)
    assert _go(c, room, gone, closed(), 22) == []
    assert _go(c, room, gone, closed(), 22.5) == TO_OPEN


def test_close_only_leaves_the_opening_to_you():
    c, room = _setup(close_at_night=True, direction="close")
    assert _go(c, room, _dusk(), opened()) == TO_CLOSED
    assert _go(c, room, _morning(), closed(), 11) == []
    assert COVER not in c.targets
    c, room = _setup(direction="close")
    assert _shade_after_delay(c, room, ctx(), opened()) == TO_CLOSED
    # A window opened behind it, then the sun gone: neither raises it.
    assert _go(c, room, ctx(opened=["binary_sensor.w"]), closed(), 1) == []
    gone = ctx(temp=20.0, outdoor=15.0, elevation=20.0, azimuth=280.0)
    assert _go(c, room, gone, closed(), 2) == []
    assert _go(c, room, gone, closed(), 3) == []
    assert COVER not in c.targets and COVER not in c.before_boost
    # Nor turning the covers family off.
    c, room = _setup(direction="close")
    _shade_after_delay(c, room, ctx(), opened())
    assert c.rest(LATER, room, "covers", closed()) == []


def test_open_only_opens_in_the_morning_what_was_closed_by_hand():
    c, room = _setup(close_at_night=True, direction="open")
    assert _go(c, room, _dusk(), opened()) == []
    assert COVER not in c.targets
    assert _go(c, room, _dusk(23), closed(), 2, local=QUIET) == []
    assert _go(c, room, _morning(), closed(), 11) == TO_OPEN
    c, room = _setup(direction="open", winter="on")
    assert _shade_after_delay(c, room, ctx(), opened()) == [], "never closed for the sun"
    assert _go(c, room, _dusk(), opened(), 9) == [], "nor for the winter night"


def test_the_direction_still_lets_the_weather_lock_move_it():
    c, room = _setup(direction="open", lock=["binary_sensor.hail"], lock_position=0)
    assert run(c, room, ctx(values={"binary_sensor.hail": "on"}), opened()) == TO_CLOSED


def test_a_shutter_opened_by_hand_before_sunrise_stays_open_after_the_override():
    c, room = _setup(close_at_night=True)
    assert _go(c, room, _dusk(), opened()) == TO_CLOSED
    c.manual_change(COVER, T0 + timedelta(hours=8))
    for minutes in range(0, 121, 1):
        assert _go(c, room, _dusk(5), opened(), 8 + minutes / 60, local=time(5)) == []
    # Opened in the evening: the manual override, then closed for the night.
    c, room = _setup(close_at_night=True)
    _go(c, room, _dusk(), opened())
    c.manual_change(COVER, T0 + timedelta(hours=1))
    assert _go(c, room, _dusk(22), opened(), 1.5) == []
    assert _go(c, room, _dusk(23), opened(), 2.1) == TO_CLOSED


def test_close_only_never_opens_a_shutter_that_tells_no_position():
    c, room = _setup(direction="close")
    simple = {"supports_position": False}
    up = opened(None, **simple)
    down = {COVER: DeviceState(on=False, position=None, cover_state="closed", **simple)}
    assert _shade_after_delay(c, room, ctx(), up) == [(COVER, "cover.close_cover", {})]
    assert _go(c, room, ctx(opened=["binary_sensor.w"]), down, 1) == []
    assert _go(c, room, ctx(opened=["binary_sensor.w"]), down, 2) == []
