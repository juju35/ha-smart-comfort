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
