"""Temperatures in the texts: Smart Comfort works in °C, its messages are in Home Assistant's unit. Pure Python."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Final

# Among the texts (common.*): the unit they are shown in, "°F" or °C otherwise.
UNIT_KEY: Final = "_temperature_unit"
FAHRENHEIT: Final = "°F"
# Texts whose value is a difference of temperatures, not a temperature.
DIFFERENCES: Final = frozenset(
    {"brief_change_up", "brief_change_down", "brief_precool", "brief_tariff", "line_condensation_risk"}
)
_PLACEHOLDER = re.compile(r"\{(\w+)\}(\s?)°C")
_NUMBER = re.compile(r"-?\d+(?:[.,]\d+)?")


def fill(texts: Mapping[str, str], key: str, template: str, values: Mapping[str, object]) -> str:
    """The template with its values; those written before °C in °F when Home Assistant uses it."""
    if texts.get(UNIT_KEY) != FAHRENHEIT:
        return template.format(**values)

    def convert(match: re.Match[str]) -> str:
        text = str(values[match[1]])
        if _NUMBER.fullmatch(text):
            degrees = float(text.replace(",", ".")) * 1.8 + (0 if key in DIFFERENCES else 32)
            text = f"{degrees:.1f}".removesuffix(".0").replace(".", texts.get("decimal") or ".")
        return f"{text}{match[2]}{FAHRENHEIT}"

    return _PLACEHOLDER.sub(convert, template).format(**values)
