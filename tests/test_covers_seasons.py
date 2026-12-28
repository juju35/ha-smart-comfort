"""Covers: limits, glare zones, winter mode, preventive closing, solar production and the weather lock."""

from __future__ import annotations

from datetime import time, timedelta

from custom_components.smart_comfort.control import Controller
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
