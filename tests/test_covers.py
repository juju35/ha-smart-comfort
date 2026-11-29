"""Covers: solar protection decisions (sun, thresholds, openings, holds, wind, restore). No Home Assistant needed."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta

from custom_components.smart_comfort.config import build_settings, cover_azimuth
from custom_components.smart_comfort.control import Controller, DeviceState, RoomContext

T0 = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)
NOON = time(12, 0)
NIGHT = time(23, 0)
COVER = "cover.s"


def settings(covers=None, control=None, **room):
    return build_settings(
        {
            "control": control or {},
            "rooms": [
                {
                    "name": "Chambre",
                    "temperature": "sensor.t",
                    "openings": ["binary_sensor.w"],
                    "covers": covers if covers is not None else [{"entity_id": COVER, "facing": "south"}],
                    **room,
                }
            ],
        }
    )


def ctx(temp=24.0, outdoor=30.0, elevation=50.0, azimuth=180.0, opened=(), **extra):
    return RoomContext(
        temperature=temp,
        any_open=bool(opened),
        closed_since=None if opened else T0 - timedelta(hours=1),
        open_since=T0 - timedelta(hours=1) if opened else None,
        has_openings=True,
        outdoor=outdoor,
        local=T0,
        sun_elevation=elevation,
        sun_azimuth=azimuth,
        open_entities=frozenset(opened),
        **extra,
    )


def opened(position=100, **extra):
    return {COVER: DeviceState(on=True, position=position, cover_state="open", **extra)}


def closed(position=0, **extra):
    return {
        COVER: DeviceState(on=position > 0, position=position, cover_state="open" if position else "closed", **extra)
    }


def calls(cmds):
    return [(c.entity_id, f"{c.domain}.{c.service}", c.data) for c in cmds]


def run(c, room, context, states, at=T0, local=NOON):
    return calls(c.evaluate(at, local, room, context, states))


def shade(c, room, states=None, context=None):
    """Past the delay: the first evaluation starts it, the one 10 minutes later acts."""
    context = context or ctx()
    run(c, room, context, states or opened())
    return run(c, room, context, states or opened(), at=T0 + timedelta(minutes=10))


def test_facing_and_azimuth():
    assert cover_azimuth("south", None) == (112.5, 247.5)
    assert cover_azimuth("north", None) == (292.5, 67.5)
    assert cover_azimuth("south", [135, 225]) == (135.0, 225.0)
    assert cover_azimuth(None, None) is None
    north = settings(covers=[{"entity_id": COVER, "facing": "north"}]).rooms[0].covers[0]
    assert north.faces(10) and north.faces(350) and not north.faces(180)


def test_closes_after_the_delay_and_reopens_to_its_position_before():
    s = settings()
    c, room = Controller(s), s.rooms[0]
    assert run(c, room, ctx(), opened(80)) == []  # The delay starts.
    assert shade(c, room, opened(80)) == [(COVER, "cover.set_cover_position", {"position": 0})]
    assert c.handled(room, closed())  # Too hot: kept from warming.
    # Still warm enough (hysteresis): stays closed.
    later = T0 + timedelta(minutes=30)
    assert run(c, room, ctx(outdoor=23.5), closed(), at=later) == []
    # Below open_below for the delay: back to 80 %, not fully open.
    assert run(c, room, ctx(outdoor=22.0), closed(), at=later + timedelta(minutes=1)) == []
    assert run(c, room, ctx(outdoor=22.0), closed(), at=later + timedelta(minutes=11)) == [
        (COVER, "cover.set_cover_position", {"position": 80})
    ]
    assert COVER not in c.before_boost


def test_only_in_the_sun_of_its_facade():
    s = settings()
    c, room = Controller(s), s.rooms[0]
    assert shade(c, room, context=ctx(azimuth=300.0)) == []  # The sun on the west.
    assert shade(c, room, context=ctx(elevation=5.0)) == []  # Too low.


def test_room_threshold_or_outdoor_one():
    s = settings(covers=[{"entity_id": COVER, "room_above": 26}])
    c, room = Controller(s), s.rooms[0]
    assert shade(c, room, context=ctx(outdoor=20.0, temp=25.0)) == []
    c = Controller(s)
    assert shade(c, room, context=ctx(outdoor=20.0, temp=26.5)) == [
        (COVER, "cover.set_cover_position", {"position": 0})
    ]


def test_partial_with_an_opening_open_behind():
    s = settings()
    c, room = Controller(s), s.rooms[0]
    assert shade(c, room, context=ctx(opened=("binary_sensor.w",))) == [
        (COVER, "cover.set_cover_position", {"position": 50})
    ]
    s = settings(covers=[{"entity_id": COVER, "open_position": None}])
    c, room = Controller(s), s.rooms[0]
    assert shade(c, room, context=ctx(opened=("binary_sensor.w",))) == []


def test_held_at_night_during_a_nap_and_while_someone_is_in():
    s = settings(covers=[{"entity_id": COVER, "presence": "binary_sensor.p"}])
    c, room = Controller(s), s.rooms[0]
    run(c, room, ctx(), opened(), local=NIGHT)
    assert run(c, room, ctx(), opened(), at=T0 + timedelta(minutes=10), local=NIGHT) == []
    c = Controller(s)
    present = ctx(values={"binary_sensor.p": "on"})
    assert shade(c, room, context=present) == []
    s = settings(naps=[{"start": "11:00", "end": "13:00"}])
    c, room = Controller(s), s.rooms[0]
    assert shade(c, room) == []


def test_illuminance_sensor():
    s = settings(covers=[{"entity_id": COVER, "illuminance": "sensor.lux"}])
    c, room = Controller(s), s.rooms[0]
    assert shade(c, room, context=ctx(values={"sensor.lux": "8000"})) == []
    c = Controller(s)
    assert shade(c, room, context=ctx(values={"sensor.lux": "60000"})) != []


def test_awning_deployed_then_retracted_for_the_wind_even_after_a_manual_change():
    s = settings(covers=[{"entity_id": COVER, "wind": "sensor.wind"}])
    c, room = Controller(s), s.rooms[0]
    awning = {COVER: DeviceState(on=False, position=0, cover_state="closed", device_class="awning")}
    calm = ctx(values={"sensor.wind": "10"})
    assert shade(c, room, awning, calm) == [(COVER, "cover.set_cover_position", {"position": 100})]
    c.manual_change(COVER, T0 + timedelta(minutes=11))
    windy = ctx(values={"sensor.wind": "55"})
    out = {COVER: DeviceState(on=True, position=100, cover_state="open", device_class="awning")}
    assert run(c, room, windy, out, at=T0 + timedelta(minutes=12)) == [
        (COVER, "cover.set_cover_position", {"position": 0})
    ]


def test_without_a_position_open_or_close():
    s = settings()
    c, room = Controller(s), s.rooms[0]
    assert shade(c, room, opened(None, supports_position=False)) == [(COVER, "cover.close_cover", {})]


def test_never_reopens_a_cover_it_did_not_close():
    s = settings()
    c, room = Controller(s), s.rooms[0]
    assert shade(c, room, closed(), ctx(outdoor=15.0)) == []


def test_family_off_restores_the_covers_it_closed():
    s = settings()
    c, room = Controller(s), s.rooms[0]
    shade(c, room, opened(60))
    assert calls(c.rest(T0, room, "covers", closed())) == [(COVER, "cover.set_cover_position", {"position": 60})]


def test_air_conditioner_and_fans_wait_for_the_covers():
    s = settings(
        climate="climate.ac",
        fans=["fan.f"],
        control={"climate": {"min_outdoor": None}},
    )
    c, room = Controller(s), s.rooms[0]
    states = {
        **opened(),
        "climate.ac": DeviceState(on=False, hvac_mode="off"),
        "fan.f": DeviceState(on=False),
    }
    hot = ctx(temp=28.0)
    assert [e for e, *_ in run(c, room, hot, states)] == []  # The covers about to close: both wait.
    assert [e for e, *_ in run(c, room, hot, states, at=T0 + timedelta(minutes=10))] == [COVER]
    states[COVER] = closed()[COVER]
    assert [e for e, *_ in run(c, room, hot, states, at=T0 + timedelta(minutes=20))] == []
    done = {e for e, *_ in run(c, room, hot, states, at=T0 + timedelta(minutes=26))}
    assert done == {"climate.ac", "fan.f"}
    # Without waiting.
    s = settings(climate="climate.ac", control={"climate": {"min_outdoor": None, "wait_covers": 0}})
    c, room = Controller(s), s.rooms[0]
    assert "climate.ac" in {e for e, *_ in run(c, room, hot, states)}


def test_failed_or_unsent_restore_is_tried_again():
    s = settings()
    c, room = Controller(s), s.rooms[0]
    shade(c, room, opened(80))
    cool = ctx(outdoor=20.0)
    t = T0 + timedelta(minutes=30)
    run(c, room, cool, closed(), at=t)
    cmds = c.evaluate(t + timedelta(minutes=10), NOON, room, cool, closed())
    assert calls(cmds) == [(COVER, "cover.set_cover_position", {"position": 80})]
    for cmd in cmds:
        c.command_failed(cmd, t + timedelta(minutes=10))
    assert run(c, room, cool, closed(), at=t + timedelta(minutes=12)) == []  # The retry delay.
    assert run(c, room, cool, closed(), at=t + timedelta(minutes=20)) == [
        (COVER, "cover.set_cover_position", {"position": 80})
    ]
    # Not sent (the cover unavailable): sent once it is back.
    c2 = Controller(s)
    shade(c2, room, opened(80))
    run(c2, room, cool, closed(), at=t)
    for cmd in c2.evaluate(t + timedelta(minutes=10), NOON, room, cool, closed()):
        c2.command_skipped(cmd)
    assert run(c2, room, cool, closed(), at=t + timedelta(minutes=11)) == [
        (COVER, "cover.set_cover_position", {"position": 80})
    ]


def test_pending_restore_dropped_by_a_manual_change():
    s = settings()
    c, room = Controller(s), s.rooms[0]
    shade(c, room, opened(80))
    cool = ctx(outdoor=20.0)
    t = T0 + timedelta(minutes=30)
    run(c, room, cool, closed(), at=t)
    for cmd in c.evaluate(t + timedelta(minutes=10), NOON, room, cool, closed()):
        c.command_skipped(cmd)
    c.manual_change(COVER, t + timedelta(minutes=11))
    assert COVER not in c.before_boost


def test_partly_closed_or_deployed_counts_as_handled_up_to_the_escalation():
    s = settings(covers=[{"entity_id": COVER, "position": 20}])
    c, room = Controller(s), s.rooms[0]
    shade(c, room)
    at_20 = {COVER: DeviceState(on=True, position=20, cover_state="open")}
    assert c.handled(room, at_20, 27.5)
    # Too hot from 27 °C, escalation 1 °C: a room still warming behind its covers is notified.
    assert not c.handled(room, at_20, 28.0)
    assert not c.handled(room, opened(100), 25.0)  # Raised by hand.
    s = settings(covers=[{"entity_id": COVER}])
    c, room = Controller(s), s.rooms[0]
    awning = {COVER: DeviceState(on=False, position=0, cover_state="closed", device_class="awning")}
    shade(c, room, awning)
    assert c.handled(room, {COVER: DeviceState(on=True, position=100, cover_state="open", device_class="awning")})


def test_never_opens_a_cover_more_than_it_was():
    s = settings(covers=[{"entity_id": COVER, "position": 20}])
    c, room = Controller(s), s.rooms[0]
    assert shade(c, room, closed(0)) == []  # Closed by hand: stays closed.
    s = settings()
    c, room = Controller(s), s.rooms[0]
    window = ctx(opened=("binary_sensor.w",))
    no_position = {COVER: DeviceState(on=False, cover_state="closed", supports_position=False)}
    assert shade(c, room, no_position, window) == []  # Not opened for a window open behind it.
    c = Controller(s)
    assert shade(c, room, opened(30), window) == []  # Already lower than 50 %: left at 30 %.
    c = Controller(s)
    assert shade(c, room, opened(80), window) == [(COVER, "cover.set_cover_position", {"position": 50})]


def test_awning_deployed_again_in_the_wind_is_retracted_again():
    s = settings(covers=[{"entity_id": COVER, "wind": "sensor.wind"}])
    c, room = Controller(s), s.rooms[0]
    retracted = {COVER: DeviceState(on=False, position=0, cover_state="closed", device_class="awning")}
    out = {COVER: DeviceState(on=True, position=100, cover_state="open", device_class="awning")}
    windy = ctx(values={"sensor.wind": "55"})
    assert run(c, room, windy, out) == [(COVER, "cover.set_cover_position", {"position": 0})]
    assert run(c, room, windy, retracted, at=T0 + timedelta(minutes=1)) == []
    c.manual_change(COVER, T0 + timedelta(minutes=2))
    assert run(c, room, windy, out, at=T0 + timedelta(minutes=3)) == [
        (COVER, "cover.set_cover_position", {"position": 0})
    ]
