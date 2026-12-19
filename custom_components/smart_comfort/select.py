"""Household mode: auto (from the presence and vacation entities), home, away, vacation or guests."""

from __future__ import annotations

from typing import Any, ClassVar

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SmartComfortConfigEntry
from .const import HOUSEHOLD_MODES
from .entity import SmartComfortEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SmartComfortConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([HouseholdModeSelect(entry.runtime_data, entry.entry_id, "household_mode")])


class HouseholdModeSelect(SmartComfortEntity, SelectEntity):
    """The household mode chosen; the one in force (auto resolved) is an attribute."""

    _attr_options: ClassVar[list[str]] = list(HOUSEHOLD_MODES)
    _attr_icon = "mdi:home-account"

    @property
    def current_option(self) -> str:
        return self.manager.household_mode

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"in_force": self.manager.mode()}

    async def async_select_option(self, option: str) -> None:
        self.manager.set_household_mode(option)
