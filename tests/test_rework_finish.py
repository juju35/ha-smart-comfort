"""Today's expensive hours and the covers' outdoor sensors in the panel's status. No Home Assistant needed."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from homeassistant.util import dt as dt_util

from custom_components.smart_comfort.config import build_settings
from custom_components.smart_comfort.manager import SmartComfort
from custom_components.smart_comfort.status import outdoor_sensors


def test_expensive_spans_open_close_and_restart_each_day():
    dt_util.set_default_time_zone(UTC)
    state = {"on": False}
    m = SimpleNamespace(expensive=lambda: state["on"], expensive_spans=[], _expensive_day=None)
    track = SmartComfort._track_expensive
    track(m, datetime(2026, 12, 18, 6, 0, tzinfo=UTC))
    assert m.expensive_spans == []
    state["on"] = True
    track(m, datetime(2026, 12, 18, 6, 30, tzinfo=UTC))
    track(m, datetime(2026, 12, 18, 7, 0, tzinfo=UTC))
    assert m.expensive_spans == [["06:30", None]]
    state["on"] = False
    track(m, datetime(2026, 12, 18, 22, 0, tzinfo=UTC))
    assert m.expensive_spans == [["06:30", "22:00"]]
    state["on"] = True
    track(m, datetime(2026, 12, 18, 23, 0, tzinfo=UTC))
    # Still expensive at midnight: today's span starts at 00:00.
    track(m, datetime(2026, 12, 19, 0, 1, tzinfo=UTC))
    assert m.expensive_spans == [["00:00", None]]


def test_outdoor_sensors_once_each_with_their_threshold():
    settings = build_settings(
        {
            "rooms": [
                {
                    "name": "Living Room",
                    "temperature": "sensor.lr_t",
                    "covers": [
                        {
                            "entity_id": "cover.a",
                            "illuminance": "sensor.lux",
                            "min_illuminance": 15000,
                            "wind": "sensor.wind",
                        },
                        {"entity_id": "cover.b", "illuminance": "sensor.lux", "solar": "sensor.pv"},
                    ],
                }
            ]
        }
    )
    states = {"sensor.lux": SimpleNamespace(state="32000"), "sensor.wind": SimpleNamespace(state="unknown")}
    m = SimpleNamespace(settings=settings, hass=SimpleNamespace(states=SimpleNamespace(get=states.get)))
    out = outdoor_sensors(m)
    assert out["illuminance"] == [{"entity_id": "sensor.lux", "value": 32000.0, "threshold": 15000.0}]
    assert out["wind"][0]["value"] is None
    assert out["solar"][0]["entity_id"] == "sensor.pv"


def test_spans_from_the_tariff_history_and_yesterday_as_the_rest_of_today():
    from datetime import timedelta

    from custom_components.smart_comfort.history import ahead, spans

    dt_util.set_default_time_zone(UTC)
    day = datetime(2026, 12, 18, tzinfo=UTC)
    at = lambda h, m=0: day + timedelta(hours=h, minutes=m)  # noqa: E731
    # Expensive from before midnight to 01:00, 06:00-08:00, then from 17:00 into the night.
    changes = [(day - timedelta(hours=2), True), (at(1), False), (at(6), True), (at(8), False), (at(17), True)]
    yesterday = spans(changes, day, day + timedelta(days=1))
    assert yesterday == [["00:00", "01:00"], ["06:00", "08:00"], ["17:00", None]]
    # Today up to 07:00: still in the morning span.
    assert spans([(day, False), (at(6), True)], day, at(7)) == [["06:00", None]]
    assert ahead(yesterday, "07:00") == [["07:00", "08:00"], ["17:00", "24:00"]]
    assert ahead(yesterday, "23:00") == [["23:00", "24:00"]]


def test_vacation_days_from_calendar_events_and_the_mode_of_each_day():
    from datetime import date, timedelta

    from custom_components.smart_comfort.history import vacation_days

    dt_util.set_default_time_zone(UTC)
    days = [date(2026, 12, 19) + timedelta(days=i) for i in range(5)]
    events = [
        {"start": "2026-12-21", "end": "2026-12-23"},  # all-day: the 21st and 22nd
        {"start": "2026-12-23T18:00:00+00:00", "end": "2026-12-23T20:00:00+00:00"},
        {"start": None, "end": "2026-12-20"},
    ]
    assert vacation_days(events, days) == {"2026-12-21", "2026-12-22", "2026-12-23"}
    m = SimpleNamespace(household_mode="auto", vacation_days={"2026-12-21"}, mode=lambda: "home")
    assert SmartComfort.day_mode(m, "2026-12-19", True) == "home"
    assert SmartComfort.day_mode(m, "2026-12-21", False) == "vacation"
    assert SmartComfort.day_mode(m, "2026-12-20", False) is None
    m.household_mode = "guests"
    assert SmartComfort.day_mode(m, "2026-12-21", False) == "guests"


def test_tempo_yesterday_blue_today_red_and_tomorrow_after_the_6am_change():
    from datetime import timedelta

    from custom_components.smart_comfort.config import slugify
    from custom_components.smart_comfort.history import ahead, predict, restate, spans, tomorrow_expensive

    dt_util.set_default_time_zone(UTC)
    expensive = lambda v: slugify(v) in ("hp_rouge", "rouge_hp")  # noqa: E731 - only red peak hours are dear
    assert restate("HP Rouge", "hc", 0) == "hc_bleu"
    assert restate("tempo_red_peak", "hc", 1) == "tempo_white_off_peak"
    today = datetime(2026, 12, 19, tzinfo=UTC)
    yday = today - timedelta(days=1)
    at = lambda h: yday + timedelta(hours=h)  # noqa: E731
    # Yesterday: white until 06:00, then a blue day: off-peak to 06:00, peak 06:00-22:00, off-peak after.
    yesterday = [(yday, "HC Blanc"), (at(6), "HP Bleu"), (at(22), "HC Bleu")]
    # Now 10:00 on a red day: yesterday's peak hours are today's dear ones.
    moved = predict(yesterday, yday, today + timedelta(hours=10), "HP Rouge", None, expensive)
    assert ahead(spans(moved, today, today + timedelta(days=1)), "10:00") == [["10:00", "22:00"]]
    # Now 03:00, still yesterday's blue Tempo day, tomorrow (from 06:00) red: dear from 06:00 to 22:00.
    moved = predict(yesterday, yday, today + timedelta(hours=3), "HC Bleu", "Rouge", expensive)
    assert ahead(spans(moved, today, today + timedelta(days=1)), "03:00") == [["06:00", "22:00"]]
    # Without tomorrow's colour after the change: yesterday's own states (blue: nothing dear).
    moved = predict(yesterday, yday, today + timedelta(hours=3), "HC Bleu", None, expensive)
    assert ahead(spans(moved, today, today + timedelta(days=1)), "03:00") == []
    assert tomorrow_expensive("HC Bleu", "Rouge", expensive) is True
    assert tomorrow_expensive("HC Bleu", "Blanc", expensive) is False
    assert tomorrow_expensive("HC Bleu", "unknown", expensive) is None
    assert tomorrow_expensive("on", "rouge", lambda v: slugify(v) == "rouge") is True
