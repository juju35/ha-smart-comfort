"""Messages in Home Assistant's unit (#213): °F when it uses it, the options staying in °C."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

from custom_components.smart_comfort import briefing, message, reasons
from custom_components.smart_comfort.briefing import Day, render_briefing
from custom_components.smart_comfort.message import problem_text
from custom_components.smart_comfort.reasons import render_reason
from custom_components.smart_comfort.units import UNIT_KEY, fill

from .test_init import _setup

F = {UNIT_KEY: "°F"}
TRANSLATIONS = Path(__file__).parent.parent / "custom_components/smart_comfort/translations"


def test_messages_in_fahrenheit():
    assert problem_text(F, "too_hot", 27.4, {"threshold": 26}) == "81.3 °F, above 78.8 °F"
    assert problem_text({}, "too_hot", 27.4, {"threshold": 26}) == "27.4 °C, above 26.0 °C"
    # Above the dew point: a difference
    assert "2.7 °F above" in problem_text(F, "condensation_risk", 1.5, {})
    # No reading: nothing to convert
    assert problem_text(F, "too_hot", None, {"threshold": 26}) == "? °F, above 78.8 °F"
    assert problem_text({**F, "decimal": ","}, "too_cold", 15.5, {"threshold": 16}) == "59,9 °F, below 60,8 °F"
    assert render_reason(F, "heat_eco", {"setpoint": "17"}) == "Eco, 62.6 °F"


def test_briefing_in_fahrenheit():
    title, text = render_briefing(Day(kind="hot", high=30.0, low=18.0, tomorrow_high=25.0, change=4.0, actions=[]), F)
    assert title == "Hot day · 86 °F"
    assert text == "7.2 °F warmer than yesterday · low 64.4 °F · tomorrow 77 °F"


@pytest.mark.parametrize("path", sorted(TRANSLATIONS.glob("*.json")), ids=lambda p: p.stem)
def test_no_text_keeps_celsius(path: Path):
    common = json.loads(path.read_text(encoding="utf-8")).get("common", {})
    names = {name for table in (message, briefing, reasons) for name in table.FALLBACK}
    shown = {key: text for key, text in common.items() if key in names and "°C" in text}
    assert shown
    for key, text in shown.items():
        assert "°C" not in fill(F, key, text, dict.fromkeys(re.findall(r"{(\w+)}", text), "1.5")), key


async def test_the_unit_is_home_assistants(hass: HomeAssistant):
    hass.config.units = US_CUSTOMARY_SYSTEM
    entry = await _setup(hass)
    assert entry.runtime_data.texts[UNIT_KEY] == "°F"
