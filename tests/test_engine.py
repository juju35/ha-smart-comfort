"""Alert engine: episodes, digests, gates, reminders, escalation, snoozes. No Home Assistant needed."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from custom_components.smart_comfort.config import (
    build_settings,
    concentration,
    in_window,
    parse_time,
    slugify,
)
from custom_components.smart_comfort.engine import (
    REASON_NEW,
    REASON_ONGOING,
    REASON_REMINDER,
    REASON_WORSE,
    Clear,
    Digest,
    Engine,
    Episode,
    Gates,
    Item,
    RoomReading,
)
from custom_components.smart_comfort.message import render

T0 = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)
OPEN = Gates()


def settings(**extra):
    options = {
        "digest_window": 5,
        "rooms": [
            {"name": "Séjour", "temperature": "sensor.t1", "openings": ["binary_sensor.w1"]},
            {"name": "Chambre Léa", "temperature": "sensor.t2", "co2": "sensor.c2"},
        ],
        **extra,
    }
    return build_settings(options)


def run(engine, minutes, readings, outdoor=27.0, gates=OPEN, handled=frozenset()):
    """Evaluate once at T0 + minutes and step; returns (now, result)."""
    now = T0 + timedelta(minutes=minutes)
    engine.evaluate(now, readings, outdoor)
    result = engine.step(now, gates, set(handled))
    if isinstance(result, Digest):
        engine.sent(result, now)  # What the manager does once a notifier got it.
    return now, result


def hot(temp=28.0, **kw):
    return {"sejour": RoomReading(temperature=temp, has_openings=True, open=[]), **kw}


def test_slug_and_times():
    assert slugify("Chambre Léa") == "chambre_lea"
    assert parse_time("22:00") == parse_time("22:00:00")
    assert in_window(parse_time("23:30"), parse_time("22:00"), parse_time("08:00"))
    assert in_window(parse_time("07:59"), parse_time("22:00"), parse_time("08:00"))
    assert not in_window(parse_time("08:00"), parse_time("22:00"), parse_time("08:00"))
    assert in_window(parse_time("12:00"), None, None)


def test_delay_then_one_notification_only():
    e = Engine(settings())
    # Pending during the delay (15 min by default), then the digest window (5 min).
    assert run(e, 0, hot())[1] is None
    assert run(e, 14, hot())[1] is None
    assert run(e, 15, hot())[1] is None  # active, batch starts
    _, result = run(e, 20, hot())
    assert isinstance(result, Digest)
    assert [(i.episode.kind, i.reason) for i in result.items] == [("too_hot", REASON_NEW)]
    # Still hot for hours: nothing more (no reminder by default, no worsening).
    for minute in range(21, 400, 7):
        assert run(e, minute, hot(28.4))[1] is None


def test_hysteresis_and_clear():
    e = Engine(settings())
    for m in (0, 15, 20):
        run(e, m, hot())
    # 26.8 > 27 - 0.5: still a problem.
    assert run(e, 30, hot(26.8))[1] is None
    assert "sejour|too_hot" in e.episodes
    _, result = run(e, 31, hot(26.4))
    assert isinstance(result, Clear)
    assert not e.episodes
    # Back above the threshold: a new episode, delay again.
    assert run(e, 32, hot(27.2))[1] is None
    assert not e.episodes["sejour|too_hot"].active


def test_pending_flapping_is_absorbed():
    e = Engine(settings())
    run(e, 0, hot(27.2))
    run(e, 5, hot(26.8))  # within hysteresis: still pending, delay keeps counting
    run(e, 15, hot(27.1))
    assert e.episodes["sejour|too_hot"].active


def test_unknown_reading_keeps_episode():
    e = Engine(settings())
    for m in (0, 15, 20):
        run(e, m, hot())
    run(e, 30, {"sejour": RoomReading(temperature=None, has_openings=True, open=None)})
    assert e.episodes["sejour|too_hot"].active


def test_digest_groups_rooms():
    e = Engine(settings())
    readings = {
        "sejour": RoomReading(temperature=28.0, has_openings=True, open=[]),
        "chambre_lea": RoomReading(temperature=21.0, co2=1500),
    }
    run(e, 0, readings)
    run(e, 15, readings)
    _, result = run(e, 20, readings)
    assert isinstance(result, Digest)
    assert sorted(i.episode.kind for i in result.items) == ["co2_high", "too_hot"]
    title, message, _ = render(result, {"decimal": ","}, T0 + timedelta(minutes=20))
    assert "2" in title
    assert "Séjour: 28,0 °C" in message
    assert "Chambre Léa: CO₂ 1500 ppm" in message


def test_new_problem_resends_full_list():
    e = Engine(settings())
    for m in (0, 15, 20):
        run(e, m, hot())
    readings = {**hot(), "chambre_lea": RoomReading(temperature=21.0, co2=1500)}
    run(e, 30, readings)
    run(e, 40, readings)
    _, result = run(e, 45, readings)
    reasons = {i.episode.kind: i.reason for i in result.items}
    assert reasons == {"too_hot": REASON_ONGOING, "co2_high": REASON_NEW}
    assert result.severity == "info"


def test_escalation():
    e = Engine(settings())
    for m in (0, 15, 20):
        run(e, m, hot(28.0))
    assert run(e, 30, hot(28.9))[1] is None
    run(e, 31, hot(29.0))  # +1 °C: due, waits the digest window
    _, result = run(e, 36, hot(29.0))
    assert result.items[0].reason == REASON_WORSE


def test_reminder():
    e = Engine(settings(reminder=120))
    for m in (0, 15, 20):
        run(e, m, hot())
    assert run(e, 130, hot())[1] is None
    run(e, 140, hot())
    _, result = run(e, 145, hot())
    assert result.items[0].reason == REASON_REMINDER
    assert "for 2 h 25" in render(result, {}, T0 + timedelta(minutes=145))[1]


def test_quiet_hours_hold_until_released():
    e = Engine(settings())
    held = Gates(hold=True)
    for m in (0, 15, 20, 60):
        assert run(e, m, hot(), gates=held)[1] is None
    run(e, 61, hot())
    _, result = run(e, 66, hot())
    assert isinstance(result, Digest)


def test_critical_bypasses_hold_and_window():
    e = Engine(settings(alerts={"too_hot": {"severity": "critical", "delay": 0}}))
    _, result = run(e, 0, hot(), gates=Gates(hold=True))
    assert isinstance(result, Digest)
    assert result.severity == "critical"


def test_startup_and_disabled_send_nothing():
    e = Engine(settings())
    for m in (0, 15, 20, 30):
        assert run(e, m, hot(), gates=Gates(starting=True))[1] is None
    for m in (31, 40):
        assert run(e, m, hot(), gates=Gates(enabled=False))[1] is None


def test_snooze_and_ack():
    e = Engine(settings(reminder=60))
    for m in (0, 15, 20):
        run(e, m, hot())
    assert e.acknowledge(rooms=["sejour"]) == 1
    assert run(e, 200, hot())[1] is None  # acknowledged: no reminder
    e2 = Engine(settings())
    e2.snooze(T0, 120)
    for m in (0, 15, 20, 60):
        assert run(e2, m, hot())[1] is None
    run(e2, 121, hot())
    _, result = run(e2, 126, hot())
    assert isinstance(result, Digest)


def test_handled_suppresses_too_hot():
    e = Engine(settings())
    for m in (0, 15, 20, 30):
        assert run(e, m, hot(), handled={"sejour"})[1] is None


def test_ventilate_and_close_windows():
    e = Engine(settings())
    closed = {"sejour": RoomReading(temperature=26.0, has_openings=True, open=[])}
    for m in (0, 15, 20):
        result = run(e, m, closed, outdoor=22.0)[1]
    assert [i.episode.kind for i in result.items] == ["ventilate"]
    # Opened: the ventilate problem is over.
    opened = {"sejour": RoomReading(temperature=26.0, has_openings=True, open=["binary_sensor.w1"])}
    run(e, 21, opened, outdoor=22.0)
    assert "sejour|ventilate" not in e.episodes
    # Hot outside with the window open: close it.
    e = Engine(settings())
    for m in (0, 5, 10):
        result = run(e, m, opened, outdoor=30.0)[1]
    assert [i.episode.kind for i in result.items] == ["close_windows"]
    assert "close binary_sensor.w1" in render(result, {}, T0)[1]


def test_window_open_cold_disabled_by_default_and_enabled():
    opened = {"sejour": RoomReading(temperature=20.0, has_openings=True, open=["binary_sensor.w1"])}
    e = Engine(settings())
    for m in (0, 30, 40):
        assert run(e, m, opened, outdoor=5.0)[1] is None
    e = Engine(settings(alerts={"window_open_cold": {"enabled": True, "delay": 0}}))
    run(e, 0, opened, outdoor=5.0)
    assert isinstance(run(e, 5, opened, outdoor=5.0)[1], Digest)


def test_window_open_cold_held_while_the_room_airs_out():
    e = Engine(
        build_settings(
            {
                "rooms": [
                    {
                        "name": "Séjour",
                        "temperature": "sensor.t1",
                        "co2": "sensor.c1",
                        "humidity": "sensor.h1",
                        "openings": ["binary_sensor.w1"],
                    }
                ],
                "alerts": {"window_open_cold": {"enabled": True, "delay": 10}},
            }
        )
    )

    def reading(co2=600.0, humidity=50.0):
        return {
            "sejour": RoomReading(
                temperature=20.0, co2=co2, humidity=humidity, has_openings=True, open=["binary_sensor.w1"]
            )
        }

    # CO₂ high (pending or active): the open window is no alert.
    for m in (0, 10, 20):
        run(e, m, reading(co2=1500.0), outdoor=5.0)
        assert "sejour|window_open_cold" not in e.episodes
    # CO₂ still above threshold − hysteresis: still held.
    run(e, 25, reading(co2=1100.0), outdoor=5.0)
    assert "sejour|window_open_cold" not in e.episodes
    # CO₂ back to normal: the delay starts from there.
    run(e, 30, reading(), outdoor=5.0)
    assert not e.alerting("sejour", "window_open_cold")
    run(e, 40, reading(), outdoor=5.0)
    assert e.alerting("sejour", "window_open_cold")
    # Humidity high: an active window alert ends.
    run(e, 45, reading(humidity=80.0), outdoor=5.0)
    assert "sejour|window_open_cold" not in e.episodes
    # Too cold is no reason to keep the window open.
    run(e, 50, reading(), outdoor=5.0)
    e.evaluate(
        T0 + timedelta(minutes=80),
        {
            "sejour": RoomReading(
                temperature=15.0, co2=600.0, humidity=50.0, has_openings=True, open=["binary_sensor.w1"]
            )
        },
        5.0,
    )
    assert e.alerting("sejour", "window_open_cold")


def test_room_override_and_disabled_kind():
    s = build_settings(
        {
            "alerts": {"co2_high": {"enabled": False}},
            "rooms": [{"name": "Bureau", "temperature": "sensor.t", "alerts": {"too_hot": {"threshold": 25}}}],
        }
    )
    room = s.rooms[0]
    assert room.alerts["too_hot"].threshold == 25
    assert room.alerts["too_cold"].threshold == 17
    assert not room.alerts["co2_high"].enabled


def test_annex_room_type():
    """An annex room gets the annex alert defaults; a living space keeps the standard ones."""
    s = build_settings(
        {
            "rooms": [
                {"name": "Cave", "type": "annex", "temperature": "sensor.t", "humidity": "sensor.h"},
                {"name": "Salon", "temperature": "sensor.t2"},
            ]
        }
    )
    cave, salon = s.rooms
    assert cave.is_annex and cave.type == "annex"
    assert not salon.is_annex
    # Frost and mould only; comfort alerts off.
    assert cave.alerts["too_cold"].threshold == 5
    assert not cave.alerts["too_hot"].enabled
    assert cave.alerts["humidity_high"].threshold == 80
    assert not cave.alerts["co2_high"].enabled
    assert not cave.alerts["ventilate"].enabled
    assert cave.alerts["polluted_air"].enabled
    # The living space is unchanged.
    assert salon.alerts["too_cold"].threshold == 17
    assert salon.alerts["too_hot"].enabled


def test_annex_defaults_and_room_override():
    """annex_alerts tunes every annex at once; a room's own alerts still win over its type."""
    s = build_settings(
        {
            "annex_alerts": {"too_cold": {"threshold": 3}},
            "rooms": [
                {"name": "Garage", "type": "annex", "temperature": "sensor.t"},
                {
                    "name": "Atelier",
                    "type": "annex",
                    "temperature": "sensor.t2",
                    "alerts": {"too_hot": {"enabled": True, "threshold": 30}},
                },
            ],
        }
    )
    garage, atelier = s.rooms
    assert garage.alerts["too_cold"].threshold == 3
    assert atelier.alerts["too_cold"].threshold == 3
    assert atelier.alerts["too_hot"].enabled and atelier.alerts["too_hot"].threshold == 30


def test_unknown_room_type_falls_back_to_living_space():
    s = build_settings({"rooms": [{"name": "X", "type": "bogus", "temperature": "sensor.t"}]})
    assert s.rooms[0].type == "living_space"
    assert s.rooms[0].alerts["too_cold"].threshold == 17


def test_persistence_roundtrip():
    e = Engine(settings())
    for m in (0, 15, 20):
        run(e, m, hot())
    e.snooze(T0, 30, rooms=["chambre_lea"])
    data = e.as_dict()
    restored = Engine(settings())
    restored.restore(data)
    assert restored.episodes["sejour|too_hot"].notified_at == e.episodes["sejour|too_hot"].notified_at
    assert "chambre_lea" in restored.snoozes
    # No notification again after the restore.
    assert run(restored, 25, hot())[1] is None


def test_removed_room_drops_episodes():
    e = Engine(settings())
    for m in (0, 15):
        run(e, m, hot())
    e.update_settings(build_settings({"rooms": [{"name": "Chambre Léa"}]}))
    assert not e.episodes


def test_snoozed_problem_notified_again_when_snooze_ends():
    e = Engine(settings())
    for m in (0, 15, 20):
        run(e, m, hot())
    e.snooze(T0 + timedelta(minutes=40), 60, keys=["sejour|too_hot"])
    # Hidden by the snooze: the notification is cleared.
    assert isinstance(run(e, 41, hot())[1], Clear)
    assert run(e, 99, hot())[1] is None
    # Snooze over, still too hot: notified again after the digest window.
    run(e, 100, hot())
    _, result = run(e, 105, hot())
    assert isinstance(result, Digest)
    assert result.items[0].reason == REASON_REMINDER
    # Once only.
    assert run(e, 200, hot())[1] is None


def test_unsnooze_notifies_again():
    e = Engine(settings())
    for m in (0, 15, 20):
        run(e, m, hot())
    e.snooze(T0 + timedelta(minutes=30), 240)
    run(e, 31, hot())
    e.unsnooze(T0 + timedelta(minutes=50))
    run(e, 50, hot())
    _, result = run(e, 55, hot())
    assert isinstance(result, Digest)


def test_removed_sensor_ends_its_episodes():
    e = Engine(settings())
    readings = {"chambre_lea": RoomReading(temperature=21.0, co2=1500)}
    for m in (0, 10, 15):
        run(e, m, readings)
    assert e.episodes["chambre_lea|co2_high"].active
    # The CO₂ sensor removed from the room in the options.
    e.update_settings(
        build_settings(
            {
                "rooms": [
                    {"name": "Séjour", "temperature": "sensor.t1"},
                    {"name": "Chambre Léa", "temperature": "sensor.t2"},
                ]
            }
        )
    )
    assert "chambre_lea|co2_high" not in e.episodes
    # The entity deleted: unknown for good, the episode ends instead of holding.
    e = Engine(settings())
    for m in (0, 10, 15):
        run(e, m, readings)
    run(e, 16, {"chambre_lea": RoomReading(temperature=21.0, missing=frozenset({"co2"}))})
    assert "chambre_lea|co2_high" not in e.episodes


def test_removed_outdoor_entity_ends_its_episodes():
    e = Engine(settings(outdoor_temperature=["sensor.out"], alerts={"window_open_cold": {"enabled": True, "delay": 0}}))
    opened = {"sejour": RoomReading(temperature=20.0, has_openings=True, open=["binary_sensor.w1"])}
    run(e, 0, opened, outdoor=8.0)
    assert "sejour|window_open_cold" in e.episodes
    # Outdoor sensor unavailable: unknown, the episode holds.
    run(e, 5, opened, outdoor=None)
    assert "sejour|window_open_cold" in e.episodes
    # Outdoor sensor deleted: the episode ends instead of holding for ever.
    gone = {
        "sejour": RoomReading(
            temperature=20.0, has_openings=True, open=["binary_sensor.w1"], missing=frozenset({"outdoor"})
        )
    }
    run(e, 10, gone, outdoor=None)
    assert "sejour|window_open_cold" not in e.episodes
    # A missing outdoor sensor doesn't end the problems that don't need it.
    e = Engine(settings())
    for m in (0, 15):
        run(e, m, hot())
    run(
        e,
        20,
        {"sejour": RoomReading(temperature=28.0, has_openings=True, open=[], missing=frozenset({"outdoor"}))},
        outdoor=None,
    )
    assert "sejour|too_hot" in e.episodes


def test_window_open_cold_worsens_when_colder():
    e = Engine(settings(alerts={"window_open_cold": {"enabled": True, "delay": 0, "escalation": 2}}))
    opened = {"sejour": RoomReading(temperature=20.0, has_openings=True, open=["binary_sensor.w1"])}
    run(e, 0, opened, outdoor=8.0)
    assert isinstance(run(e, 5, opened, outdoor=8.0)[1], Digest)
    # Warmer outside: not worse.
    run(e, 10, opened, outdoor=11.0)
    assert run(e, 20, opened, outdoor=11.0)[1] is None
    # Colder: worse.
    run(e, 21, opened, outdoor=5.0)
    _, result = run(e, 26, opened, outdoor=5.0)
    assert result.items[0].reason == REASON_WORSE


def test_equal_window_bounds_mean_always():
    assert in_window(parse_time("03:00"), parse_time("09:00"), parse_time("09:00"))


def test_last_keys_persisted():
    e = Engine(settings())
    for m in (0, 15, 20):
        run(e, m, hot())
    restored = Engine(settings())
    restored.restore(e.as_dict())
    assert restored.last_keys == ["sejour|too_hot"]


def test_digest_not_marked_until_sent():
    e = Engine(settings())
    for m in (0, 15):
        run(e, m, hot())
    now = T0 + timedelta(minutes=20)
    e.evaluate(now, hot(), 27.0)
    assert isinstance(e.step(now, OPEN, set()), Digest)
    # Not sent (every notifier failed): due again at the next evaluation.
    assert e.episodes["sejour|too_hot"].notified_at is None
    assert isinstance(run(e, 21, hot())[1], Digest)


def test_noise_alerts_and_noisy_outside():
    s = build_settings(
        {
            "outdoor_noise": ["sensor.street"],
            "alerts": {"noise_high": {"delay": 0}, "noisy_outside": {"delay": 0}, "ventilate": {"delay": 0}},
            "rooms": [
                {"name": "Bureau", "temperature": "sensor.t", "noise": "sensor.n", "openings": ["binary_sensor.w"]}
            ],
        }
    )
    e = Engine(s)
    quiet_closed = {"bureau": RoomReading(temperature=21, noise=45, has_openings=True, open=[], outdoor_noise=50)}
    run(e, 0, quiet_closed)
    assert not e.episodes
    # Loud room.
    loud = {"bureau": RoomReading(temperature=21, noise=70, has_openings=True, open=[], outdoor_noise=50)}
    run(e, 1, loud)
    assert e.episodes["bureau|noise_high"].active
    # Hysteresis: 57 dB is still a problem (60 - 5), 54 dB is over.
    run(e, 2, {"bureau": RoomReading(temperature=21, noise=57, has_openings=True, open=[], outdoor_noise=50)})
    assert "bureau|noise_high" in e.episodes
    run(e, 3, quiet_closed)
    assert "bureau|noise_high" not in e.episodes
    # Window open in the street noise: close it.
    open_loud = {
        "bureau": RoomReading(temperature=21, noise=50, has_openings=True, open=["binary_sensor.w"], outdoor_noise=72)
    }
    run(e, 4, open_loud)
    ep = e.episodes["bureau|noisy_outside"]
    assert ep.value == 72 and ep.details["openings"] == ["binary_sensor.w"]
    _title, message, _ = render(Digest([Item(ep, "Bureau", "info", "new")], "info"), {}, T0)
    assert message == "72 dB outside — close binary_sensor.w"


def test_no_ventilate_suggestion_when_noisy_outside():
    s = build_settings(
        {
            "outdoor_noise": ["sensor.street"],
            "alerts": {"ventilate": {"delay": 0}},
            "rooms": [{"name": "Bureau", "temperature": "sensor.t", "openings": ["binary_sensor.w"]}],
        }
    )
    e = Engine(s)
    warm = {"temperature": 27, "has_openings": True, "open": []}
    run(e, 0, {"bureau": RoomReading(**warm, outdoor_noise=70)}, outdoor=20)
    assert "bureau|ventilate" not in e.episodes
    run(e, 1, {"bureau": RoomReading(**warm, outdoor_noise=50)}, outdoor=20)
    assert "bureau|ventilate" in e.episodes
    # Unknown noise: no objection.
    run(e, 2, {"bureau": RoomReading(**warm, outdoor_noise=None)}, outdoor=20)
    assert "bureau|ventilate" in e.episodes
    # Noisy again: the suggestion is withdrawn.
    run(e, 3, {"bureau": RoomReading(**warm, outdoor_noise=70)}, outdoor=20)
    assert "bureau|ventilate" not in e.episodes


def test_bad_air_outside():
    s = build_settings(
        {
            "outdoors": [{"name": "Terrasse", "air_quality": ["sensor.atmo"]}],
            "alerts": {"bad_air_outside": {"delay": 0}, "ventilate": {"delay": 0}},
            "rooms": [{"name": "Bureau", "temperature": "sensor.t", "openings": ["binary_sensor.w"]}],
        }
    )
    assert s.outdoor_air == ("sensor.atmo",)
    e = Engine(s)

    def opened(air: float) -> dict[str, RoomReading]:
        return {"bureau": RoomReading(temperature=21, has_openings=True, open=["binary_sensor.w"], outdoor_air=air)}

    run(e, 0, opened(3), outdoor=15)
    assert not e.episodes
    # Poor air outside (4) with a window open: close it.
    run(e, 1, opened(4), outdoor=15)
    ep = e.episodes["bureau|bad_air_outside"]
    assert ep.value == 4 and ep.details["openings"] == ["binary_sensor.w"]
    _title, message, _ = render(Digest([Item(ep, "Bureau", "info", "new")], "info"), {}, T0)
    assert message == "outdoor air quality 4/6 — close binary_sensor.w"
    # Closed: over.
    run(e, 2, {"bureau": RoomReading(temperature=21, has_openings=True, open=[], outdoor_air=4)}, outdoor=15)
    assert "bureau|bad_air_outside" not in e.episodes
    # No suggestion to air the room while the outdoor air is poor.
    warm = {"temperature": 27, "has_openings": True, "open": []}
    run(e, 3, {"bureau": RoomReading(**warm, outdoor_air=4)}, outdoor=20)
    assert "bureau|ventilate" not in e.episodes
    run(e, 4, {"bureau": RoomReading(**warm, outdoor_air=2)}, outdoor=20)
    assert "bureau|ventilate" in e.episodes


def test_outdoor_places_settings():
    s = build_settings(
        {
            "outdoor_temperature": ["weather.home", "sensor.a"],
            "outdoor_noise": "sensor.street",
            "outdoors": [
                {"name": "Terrasse", "temperature": ["sensor.a", "sensor.b"], "noise": ["sensor.garden_noise"]},
                {"name": "Jardin", "air_quality": "sensor.aqi"},
            ],
        }
    )
    assert s.outdoor == ("weather.home", "sensor.a", "sensor.b")
    assert s.outdoor_noise == ("sensor.street", "sensor.garden_noise")
    assert s.outdoor_air == ("sensor.aqi",)
    assert [o.name for o in s.outdoors] == ["Terrasse", "Jardin"]


def test_failed_clear_backoff_then_given_up_and_no_digest_held_back():
    e = Engine(settings())
    for m in (0, 15, 20):
        run(e, m, hot())
    now, result = run(e, 31, hot(26.4))
    assert isinstance(result, Clear)
    # Tried again after 1, 2, 4, 8, 16, 32 minutes, then given up.
    for delay in (1, 2, 4, 8, 16, 32):
        assert e.clear_failed(now)
        assert e.shown
        assert e.step(now + timedelta(minutes=delay) - timedelta(seconds=1), OPEN, set()) is None
        now += timedelta(minutes=delay)
        assert isinstance(e.step(now, OPEN, set()), Clear)
    assert not e.clear_failed(now)
    assert e.clear_after is None and e.clear_failures == 0
    assert e.step(now + timedelta(hours=2), OPEN, set()) is None


def test_clear_waiting_for_its_retry_does_not_hold_a_new_digest():
    e = Engine(settings())
    for m in (0, 15, 20):
        run(e, m, hot())
    now, result = run(e, 31, hot(26.4))
    assert isinstance(result, Clear)
    for _ in range(6):
        assert e.clear_failed(now)  # Next try in 32 minutes.
    # A new problem while the clear waits: its digest goes out (it replaces the notification).
    rooms = {**hot(21.0), "chambre_lea": RoomReading(temperature=28.0)}
    results = [run(e, 32 + m, rooms)[1] for m in range(25)]
    assert any(isinstance(r, Digest) for r in results)
    assert not any(isinstance(r, Clear) for r in results)
    assert e.clear_after is None and e.clear_failures == 0


def polluted_settings(**alert):
    return build_settings(
        {
            "alerts": {"polluted_air": alert},
            "rooms": [
                {
                    "name": "Séjour",
                    "pm25": ["sensor.purifier_pm25", "sensor.monitor_pm25"],
                    "pm10": "sensor.purifier_pm10",
                    "air_quality": ["sensor.purifier_air_quality"],
                }
            ],
        }
    )


def test_polluted_air_defaults_thresholds_and_hysteresis():
    s = polluted_settings()
    room = s.rooms[0]
    assert room.pm25 == ("sensor.purifier_pm25", "sensor.monitor_pm25")
    assert room.pm10 == ("sensor.purifier_pm10",)
    assert "sensor.purifier_air_quality" in room.sensors
    a = room.alerts["polluted_air"]
    assert (a.threshold, a.hysteresis, a.pm10_threshold, a.pm10_hysteresis) == (25, 10, 50, 20)
    assert (a.aqi_threshold, a.aqi_hysteresis, a.delay, a.severity) == (3, 1, 10, "warning")
    e = Engine(s)

    def air(pm25=None, pm10=None, aqi=None):
        return {"sejour": RoomReading(pm25=pm25, pm10=pm10, aqi=aqi)}

    run(e, 0, air(pm25=20, pm10=30, aqi=2))
    assert not e.episodes
    # 47 µg/m³ of PM2.5 (the living room with its purifier in manual): pending, active after 10 minutes.
    run(e, 1, air(pm25=47, pm10=30))
    ep = e.episodes["sejour|polluted_air"]
    assert not ep.active and ep.value == 47 and ep.details["metric"] == "pm25"
    _, result = run(e, 11, air(pm25=47, pm10=30))
    assert ep.active
    _, result = run(e, 16, air(pm25=47, pm10=30))
    assert isinstance(result, Digest)
    _title, message, icon = render(result, {}, T0)
    assert message == "PM2.5 47 µg/m³, above 25 µg/m³" and icon == "🌫️"
    # Hysteresis: still polluted above 15 µg/m³, clean below.
    run(e, 20, air(pm25=18))
    assert "sejour|polluted_air" in e.episodes
    run(e, 21, air(pm25=14))
    assert "sejour|polluted_air" not in e.episodes
    # PM10 alone, then the air quality index alone (level 4 of 6; HomeKit "inferior").
    run(e, 22, air(pm25=10, pm10=60))
    assert e.episodes["sejour|polluted_air"].details["metric"] == "pm10"
    run(e, 23, air(pm25=10, pm10=25))
    assert not e.episodes
    run(e, 24, air(aqi=4))
    ep = e.episodes["sejour|polluted_air"]
    assert ep.details["metric"] == "aqi"
    assert render(Digest([Item(ep, "Séjour", "warning", "new")], "warning"), {}, T0)[1] == "air quality 4/6, above 3/6"
    # Level 3 holds (hysteresis of one level), 2 is clean; no reading at all: unknown, the episode holds.
    run(e, 25, air(aqi=3))
    assert e.episodes
    run(e, 26, air())
    assert e.episodes
    run(e, 27, air(aqi=2))
    assert not e.episodes


def test_polluted_air_handled_by_a_purifier_and_overrides():
    s = polluted_settings(delay=0, threshold=35)
    e = Engine(s)
    _, result = run(e, 0, {"sejour": RoomReading(pm25=40)}, handled={"sejour|polluted_air"})
    assert result is None and e.episodes["sejour|polluted_air"].active
    # Not handled by the AC/fan of the room (that one is for too hot).
    run(e, 10, {"sejour": RoomReading(pm25=40)}, handled={"sejour"})
    _, result = run(e, 15, {"sejour": RoomReading(pm25=40)}, handled={"sejour"})
    assert isinstance(result, Digest)
    # The global threshold (35) with its hysteresis: 30 is still polluted.
    run(e, 16, {"sejour": RoomReading(pm25=30)})
    assert e.episodes
    # A room's own threshold.
    options = {"name": "Bureau", "pm25": "sensor.p", "alerts": {"polluted_air": {"threshold": 60}}}
    room = build_settings({"rooms": [options]}).rooms[0]
    assert room.alerts["polluted_air"].threshold == 60
    assert room.alerts["polluted_air"].pm10_threshold == 50
    # A room without any air sensor: its polluted air episodes go away.
    e.update_settings(settings())
    assert not e.episodes


def test_concentration_from_the_sensor_unit():
    """TVOC and formaldehyde readings are read in µg/m³, whatever the unit of their sensor."""
    assert concentration("hcho", 100, "ppb") == 123
    assert concentration("tvoc", 100, "ppb") == 376
    assert concentration("hcho", 1, "ppm") == 1230
    assert concentration("tvoc", 1, "ppm") == 3760
    assert concentration("tvoc", 1.2, "mg/m³") == 1200
    assert concentration("tvoc", 1.2, "mg/m3") == 1200
    assert concentration("hcho", 80, "µg/m³") == 80
    assert concentration("hcho", 80, "ug/m³") == 80
    assert concentration("hcho", 80, " μg/m³ ") == 80
    # A unit not recognised (or none at all): the value is compared as it is.
    assert concentration("tvoc", 900, "index") == 900
    assert concentration("tvoc", 900, None) == 900
    assert concentration("tvoc", None, "ppb") is None


def test_voc_and_formaldehyde_defaults_and_overrides():
    s = build_settings(
        {
            "rooms": [
                {"name": "Séjour", "tvoc": "sensor.tvoc", "hcho": "sensor.hcho"},
                {"name": "Cave", "type": "annex", "tvoc": "sensor.voc2"},
                {
                    "name": "Bureau",
                    "hcho": "sensor.hcho3",
                    "alerts": {"hcho_high": {"threshold": 60}},
                },
            ]
        }
    )
    salon, cave, bureau = s.rooms
    assert (salon.tvoc, salon.hcho) == ("sensor.tvoc", "sensor.hcho")
    # Their sensors are followed like the temperature ones: a change re-evaluates the room.
    assert "sensor.tvoc" in salon.sensors and "sensor.hcho" in salon.sensors
    tvoc, hcho = salon.alerts["tvoc_high"], salon.alerts["hcho_high"]
    assert (tvoc.enabled, tvoc.threshold, tvoc.hysteresis, tvoc.delay, tvoc.severity) == (
        True,
        1000,
        150,
        10,
        "warning",
    )
    assert (hcho.enabled, hcho.threshold, hcho.hysteresis, hcho.delay, hcho.severity) == (True, 100, 20, 10, "warning")
    # An annex is not alerted on the air of the room unless asked to.
    assert not cave.alerts["tvoc_high"].enabled and not cave.alerts["hcho_high"].enabled
    # A room's own threshold, the other defaults kept.
    assert bureau.alerts["hcho_high"].threshold == 60
    assert bureau.alerts["hcho_high"].hysteresis == 20
    assert bureau.alerts["tvoc_high"].threshold == 1000


def test_voc_and_formaldehyde_alerts():
    e = Engine(settings())
    readings = {"chambre_lea": RoomReading(temperature=21.0, tvoc=1200, hcho=150)}
    for m in (0, 5, 10):
        assert run(e, m, readings)[1] is None
    _, result = run(e, 15, readings)
    assert isinstance(result, Digest)
    assert sorted(i.episode.kind for i in result.items) == ["hcho_high", "tvoc_high"]
    title, message, icon = render(result, {"decimal": ","}, T0)
    assert "2" in title
    assert "Chambre Léa: volatile organic compounds 1200 µg/m³, above 1000 µg/m³ — air the room" in message
    assert "Chambre Léa: formaldehyde 150 µg/m³, above 100 µg/m³ — air the room" in message
    assert icon in ("🧪", "⚗️")
    # Hysteresis: 800 is clear of 1000 - 150, 900 is not.
    run(e, 25, {"chambre_lea": RoomReading(temperature=21.0, tvoc=900, hcho=150)})
    assert "chambre_lea|tvoc_high" in e.episodes
    run(e, 26, {"chambre_lea": RoomReading(temperature=21.0, tvoc=800, hcho=150)})
    assert "chambre_lea|tvoc_high" not in e.episodes
    # No reading at all: unknown, the episode holds.
    run(e, 30, {"chambre_lea": RoomReading(temperature=21.0)})
    assert "chambre_lea|hcho_high" in e.episodes


def _seasonal_rooms(**seasonal):
    return {
        "seasonal": {"enabled": True, **seasonal},
        "rooms": [
            {"name": "Salon", "temperature": "sensor.t1"},
            {"name": "Chambre", "type": "bedroom", "temperature": "sensor.t2"},
            {"name": "Salle de bain", "type": "bathroom", "temperature": "sensor.t3"},
            {"name": "Garage", "type": "annex", "temperature": "sensor.t4"},
            {"name": "Bureau", "temperature": "sensor.t5", "alerts": {"too_cold": {"threshold": 20}}},
        ],
    }


def test_seasonal_targets_off_by_default():
    """Off by default: bedrooms and bathrooms are living spaces with the standard defaults."""
    s = build_settings({"rooms": [{"name": "Chambre", "type": "bedroom", "temperature": "sensor.t"}]})
    (room,) = s.rooms
    assert room.type == "bedroom" and not room.is_annex
    assert room.alerts["too_cold"].threshold == 17 and room.alerts["too_hot"].threshold == 27
    assert s.season is None and s.heating_season is None


def test_seasonal_targets_heating_season():
    """In the heating season: too cold below the heating target of each room type; a room's own threshold wins."""
    from datetime import date

    s = build_settings(_seasonal_rooms(), today=date(2026, 12, 12))
    salon, chambre, sdb, garage, bureau = s.rooms
    assert s.season == "heating" and s.heating_season == ("10-15", "04-15")
    assert (salon.alerts["too_cold"].threshold, salon.alerts["too_hot"].threshold) == (19, 26)
    assert (chambre.alerts["too_cold"].threshold, chambre.alerts["too_hot"].threshold) == (16, 26)
    assert (sdb.alerts["too_cold"].threshold, sdb.alerts["too_hot"].threshold) == (22, 27)
    # The annex: frost at 5 °C, too hot still off.
    assert garage.alerts["too_cold"].threshold == 5 and not garage.alerts["too_hot"].enabled
    assert bureau.alerts["too_cold"].threshold == 20


def test_seasonal_targets_mid_season_and_bounds():
    """Out of the heating season: the mid-season targets; an empty target keeps the alert's threshold."""
    from datetime import date

    from custom_components.smart_comfort.config import season_of

    s = build_settings(_seasonal_rooms(), today=date(2026, 7, 1))
    salon, chambre, sdb, garage, _bureau = s.rooms
    assert s.season == "mid_season"
    cold = [r.alerts["too_cold"].threshold for r in (salon, chambre, sdb)]
    assert cold == [18, 16, 20]
    assert garage.alerts["too_cold"].threshold == 5  # the annex default (no mid-season target)
    # Both bounds included, across the new year; or within one year.
    assert season_of(date(2026, 10, 15), "10-15", "04-15") == "heating"
    assert season_of(date(2026, 4, 15), "10-15", "04-15") == "heating"
    assert season_of(date(2026, 4, 16), "10-15", "04-15") == "mid_season"
    assert season_of(date(2026, 2, 1), "01-01", "03-31") == "heating"
    # Targets and dates tuned in the options.
    s = build_settings(
        _seasonal_rooms(heating_from="11-01", targets={"bedroom": {"heating": 17}}), today=date(2026, 10, 20)
    )
    assert s.season == "mid_season"
    s = build_settings(_seasonal_rooms(targets={"bedroom": {"heating": 17}}), today=date(2026, 12, 1))
    assert s.rooms[1].alerts["too_cold"].threshold == 17


def test_critical_reminders_escalate_until_acknowledged():
    """A critical alert is reminded 15, 30 then every 60 minutes until acknowledged."""
    e = Engine(settings(alerts={"too_hot": {"severity": "critical", "delay": 0}}))
    assert isinstance(run(e, 0, hot())[1], Digest)
    assert run(e, 14, hot())[1] is None
    _, result = run(e, 15, hot())
    assert result.items[0].reason == REASON_REMINDER
    assert run(e, 44, hot())[1] is None
    assert isinstance(run(e, 45, hot())[1], Digest)
    assert run(e, 104, hot())[1] is None
    assert isinstance(run(e, 105, hot())[1], Digest)
    assert isinstance(run(e, 165, hot())[1], Digest)  # The last one repeats.
    assert e.episodes["sejour|too_hot"].reminders == 4
    e.acknowledge(rooms=["sejour"])
    assert all(run(e, m, hot())[1] is None for m in range(166, 400, 10))


def test_critical_reminders_off_falls_back_to_the_reminder():
    e = Engine(settings(critical_reminders=[], alerts={"too_hot": {"severity": "critical", "delay": 0}}))
    run(e, 0, hot())
    assert all(run(e, m, hot())[1] is None for m in range(1, 300, 10))


def test_flood_guard_goes_quiet_then_sends_one_summary():
    """A room whose alert keeps coming back: past the limit its new alerts stay quiet, one summary once it settles."""
    from custom_components.smart_comfort.engine import Summary

    e = Engine(
        settings(flood_guard_count=2, flood_guard_minutes=30, alerts={"co2_high": {"severity": "critical", "delay": 0}})
    )

    def co2(value):
        return {"chambre_lea": RoomReading(temperature=21.0, co2=value)}

    sent = []
    for minute in range(0, 14, 2):
        _, result = run(e, minute, co2(1500 if minute % 4 == 0 else 500))
        if isinstance(result, Digest):
            sent.append(minute)
    assert sent == [0, 4], "the third start makes the room quiet"
    assert e.flooding("chambre_lea")
    summaries = []
    for minute in range(14, 60):
        _, result = run(e, minute, co2(500))
        if isinstance(result, Summary):
            summaries.append((minute, result))
    assert [m for m, _ in summaries] == [38]
    summary = summaries[0][1]
    assert (summary.room_name, summary.count, summary.kinds) == ("Chambre Léa", 4, ["co2_high"])
    from custom_components.smart_comfort.message import render_summary

    title, message = render_summary(summary, {})
    assert title == "Chambre Léa: 4 alerts in 38 min"  # From the first alert of the window to the summary.
    assert message.startswith("🌬️")


def test_household_alert_stands_for_the_living_spaces():
    """Three living spaces too hot at once: one household alert (the annex has no such alert)."""
    rooms = [
        {"name": "Séjour", "temperature": "sensor.t1"},
        {"name": "Bureau", "temperature": "sensor.t2"},
        {"name": "Chambre", "temperature": "sensor.t3", "type": "bedroom"},
        {"name": "Garage", "temperature": "sensor.t4", "type": "annex"},
    ]
    e = Engine(build_settings({"rooms": rooms, "alerts": {"too_hot": {"delay": 0}}}))
    readings = {
        "sejour": RoomReading(temperature=28.4),
        "bureau": RoomReading(temperature=27.6),
        "chambre": RoomReading(temperature=29.1),
        "garage": RoomReading(temperature=31.0),
    }
    run(e, 0, readings)
    _, result = run(e, 5, readings)
    assert isinstance(result, Digest)
    household = [i for i in result.items if i.household]
    assert len(household) == 1
    assert household[0].rooms == ["Chambre", "Séjour", "Bureau"], "worst first"
    assert sorted(result.keys) == sorted(f"{r}|too_hot" for r in ("sejour", "bureau", "chambre"))
    title, message, _ = render(result, {}, T0 + timedelta(minutes=5))
    assert title.endswith("Heat wave at home")
    assert message == "Chambre 29.1 °C, Séjour 28.4 °C, Bureau 27.6 °C"
    # Every episode it stands for is notified: nothing due again.
    assert run(e, 20, readings)[1] is None
    # Below the minimum: the rooms' own alerts.
    e2 = Engine(build_settings({"rooms": rooms, "household_min_rooms": 4, "alerts": {"too_hot": {"delay": 0}}}))
    run(e2, 0, readings)
    _, result = run(e2, 5, readings)
    assert not any(i.household for i in result.items)


def test_guests_tighten_the_comfort_thresholds():
    e = Engine(settings(alerts={"too_hot": {"delay": 0}}))
    run(e, 0, hot(26.4))
    assert "sejour|too_hot" not in e.episodes
    e.guests = True
    run(e, 1, hot(26.4))
    assert e.episodes["sejour|too_hot"].active, "27 °C less the 1 °C guest margin"


def _flooded():
    """Chambre Léa made restless by its CO₂ (critical, flapping), Séjour calm."""
    e = Engine(
        settings(
            flood_guard_count=2,
            flood_guard_minutes=30,
            alerts={"co2_high": {"severity": "critical", "delay": 0}, "too_hot": {"delay": 0}},
        )
    )
    for minute in range(0, 14, 2):
        run(e, minute, {"chambre_lea": RoomReading(temperature=21.0, co2=1500 if minute % 4 == 0 else 500)})
    assert e.flooding("chambre_lea")
    return e


def test_flood_guard_holds_its_alerts_out_of_other_rooms_digests():
    e = _flooded()
    readings = {
        "chambre_lea": RoomReading(temperature=21.0, co2=1500),
        "sejour": RoomReading(temperature=28.0, has_openings=True, open=[]),
    }
    digests = [r for m in range(14, 30) if isinstance(r := run(e, m, readings)[1], Digest)]
    assert digests, "Séjour's alert goes out"
    assert all(i.room_name == "Séjour" for d in digests for i in d.items)
    assert e.episodes["chambre_lea|co2_high"].notified_at is None, "told in the summary only"


def test_flood_guard_lets_another_kind_through():
    e = _flooded()
    readings = {"chambre_lea": RoomReading(temperature=21.0, co2=500, humidity=85.0)}
    e.settings.room("chambre_lea").alerts["humidity_high"] = replace(
        e.settings.room("chambre_lea").alerts["humidity_high"], delay=0, severity="critical"
    )
    results = [run(e, m, readings)[1] for m in range(14, 20)]
    sent = [i.episode.kind for r in results if isinstance(r, Digest) for i in r.items]
    assert "humidity_high" in sent


def test_a_digest_does_not_push_back_a_critical_reminder():
    e = Engine(settings(alerts={"too_hot": {"severity": "critical", "delay": 0}, "co2_high": {"delay": 0}}))
    run(e, 0, hot())
    # Another alert at 5 min, sent at 10: the critical one is in that digest as ongoing.
    readings = {**hot(), "chambre_lea": RoomReading(temperature=21.0, co2=1500)}
    results = {m: run(e, m, readings)[1] for m in range(5, 17)}
    assert isinstance(results[10], Digest) and all(i.reason != REASON_REMINDER for i in results[10].items)
    reminded = [
        m for m, r in results.items() if isinstance(r, Digest) and any(i.reason == REASON_REMINDER for i in r.items)
    ]
    assert reminded == [15], "still reminded 15 minutes after its notification"


def test_household_alert_counts_reminders_of_its_reminded_rooms_only():
    e = Engine(settings())
    a = Episode("sejour", "too_hot", T0, 28.0, active=True)
    b = Episode("chambre_lea", "too_hot", T0, 28.0, active=True)
    a.notified_at = b.notified_at = T0
    item = Item(
        a,
        "Séjour",
        "warning",
        REASON_REMINDER,
        [a, b],
        ["Séjour", "Chambre Léa"],
        {a.key: REASON_REMINDER, b.key: REASON_ONGOING},
    )
    e.sent(Digest([item], "warning"), T0 + timedelta(minutes=30))
    assert (a.reminders, b.reminders) == (1, 0)


def test_the_limits_of_a_room_are_those_of_its_alerts():
    from custom_components.smart_comfort.status import room_limits

    alerts = {"co2_high": {"threshold": 1500}, "noise_high": {"enabled": False}}
    room = {"name": "Séjour", "alerts": {"co2_high": {"threshold": 1200}, "humidity_high": {"escalation": 0}}}
    found = room_limits(build_settings({"alerts": alerts, "rooms": [room]}).rooms[0])
    assert found["temperature"] == [17, 27]
    assert found["co2"] == [1200, 1600]
    assert found["pm25"] == [25, 50]
    assert found["pm10"] == [50, 75]
    assert found["humidity"] == [70, None]
    assert found["noise"] == [None, None]
