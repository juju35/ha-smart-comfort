"""Binary sensor: the home's heat demand (a heater of a room really heats)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SmartComfortConfigEntry
from .entity import SmartComfortEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SmartComfortConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([HeatDemandSensor(entry.runtime_data, entry.entry_id, "heat_demand")])


class HeatDemandSensor(SmartComfortEntity, BinarySensorEntity):
    """On while a heater of a room really heats (hvac_action heating, or below its setpoint for one that doesn't
    report it): what drives a central valve, a boiler or a circulator. The rooms calling for heat in the attributes."""

    _attr_device_class = BinarySensorDeviceClass.HEAT

    @property
    def is_on(self) -> bool:
        return bool(self.manager.heat_demand)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        central = self.manager.settings.central
        return {"rooms": list(self.manager.heat_demand), "central_heating": central.entity_id if central else None}
