"""Why a device is in its state, and the learned suggestions. No Home Assistant needed."""

from __future__ import annotations

import copy
from datetime import UTC, datetime, timedelta

from custom_components.smart_comfort.config import build_settings
from custom_components.smart_comfort.reasons import reason, render_reason
from custom_components.smart_comfort.suggestions import apply, suggest

NOW = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)


def test_reason_from_the_target_and_what_holds_it():
    assert reason(None) is None
    assert reason("cool") == ("cooling", {})
    assert reason("heat:eco:17") == ("heat_eco", {"setpoint": "17"})
    assert reason("off") == ("idle", {})
    until = NOW + timedelta(minutes=30)
    assert reason("cool", manual=until) == ("manual", {"until": until})
    assert reason("cool", paused=until)[0] == "paused"
    assert reason("cool", unresponsive=True) == ("unresponsive", {})
    assert render_reason({}, "heat_eco", {"setpoint": "17"}) == "Eco, 17 °C"
    assert render_reason({}, "manual", {"until": until}) == "Changed by hand: left alone until 12:30"
    assert render_reason({"reason_cooling": "Refroidit {broken"}, "cooling", {}) == "Cooling: the room is too warm"


OPTIONS = {
    "rooms": [
        {"name": "Bureau", "temperature": "sensor.t", "climate": "climate.ac", "fans": [{"entity_id": "fan.f"}]},
        {"name": "Salon", "temperature": "sensor.t2"},
    ]
}


def _history(room, kind, times, acknowledged=False):
    return [
        {
            "room": room,
            "kind": kind,
            "end": (NOW - timedelta(days=d)).isoformat(),
            "notified": True,
            "acknowledged": acknowledged,
        }
        for d in range(times)
    ]


def test_ignored_alerts_and_hand_changes_make_suggestions():
    s = build_settings(OPTIONS)
    history = (
        _history("bureau", "too_hot", 6) + _history("salon", "ventilate", 5) + _history("salon", "co2_high", 9, True)
    )
    manual = {"climate.ac": [(NOW - timedelta(days=d)).isoformat() for d in range(5)], "fan.f": [NOW.isoformat()]}
    found = {g["id"]: g for g in suggest(s, history, manual, {}, NOW)}
    assert set(found) == {
        "alert_threshold:bureau:too_hot",
        "alert_off:salon:ventilate",
        "start_later:bureau:climate.ac",
    }
    assert found["alert_threshold:bureau:too_hot"]["value"] == 28.0  # 27 + its escalation step.
    assert found["start_later:bureau:climate.ac"]["value"] == 24.0
    # Too old, or dismissed: none.
    assert suggest(s, history, manual, {}, NOW + timedelta(days=20)) == []
    dismissed = {i: NOW + timedelta(days=30) for i in found}
    assert suggest(s, history, manual, dismissed, NOW) == []


def test_apply_changes_the_options():
    s = build_settings(OPTIONS)
    options = copy.deepcopy(OPTIONS)
    apply(options, s, {"type": "alert_threshold", "room": "bureau", "kind": "too_hot", "value": 28.0})
    apply(options, s, {"type": "alert_off", "room": "salon", "kind": "ventilate"})
    apply(
        options,
        s,
        {"type": "start_later", "room": "bureau", "entity_id": "climate.ac", "key": "cool_above", "value": 24.0},
    )
    apply(options, s, {"type": "start_later", "room": "bureau", "entity_id": "fan.f", "key": "on_above", "value": 24.0})
    bureau, salon = options["rooms"]
    assert bureau["alerts"] == {"too_hot": {"threshold": 28.0}}
    assert salon["alerts"] == {"ventilate": {"enabled": False}}
    assert bureau["climate"] == {"entity_id": "climate.ac", "cool_above": 24.0}
    assert bureau["fans"] == [{"entity_id": "fan.f", "on_above": 24.0}]


def test_episodes_from_before_4_0_make_no_suggestion():
    settings = build_settings(OPTIONS)
    old = [{k: v for k, v in h.items() if k != "acknowledged"} for h in _history("sejour", "too_hot", 7)]
    assert suggest(settings, old, {}, {}, NOW) == []
