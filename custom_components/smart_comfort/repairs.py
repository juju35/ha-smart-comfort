"""Repairs: the entities of the configuration that no longer exist, taken out of it in one click."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import data_entry_flow
from homeassistant.components.repairs import RepairsFlow
from homeassistant.core import HomeAssistant

from . import websocket
from .const import DOMAIN, ISSUE_MISSING_ENTITIES
from .health import without
from .schema import OPTIONS


class MissingEntitiesFlow(RepairsFlow):
    """Remove the entities gone from the options (their device and its settings with them), then reload."""

    def __init__(self, entities: list[str]) -> None:
        self.entities = entities

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> data_entry_flow.FlowResult:
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> data_entry_flow.FlowResult:
        entries = self.hass.config_entries.async_entries(DOMAIN, include_ignore=False)
        if user_input is not None:
            if not entries:
                return self.async_abort(reason="not_loaded")
            entry = entries[0]
            options = without(dict(entry.options), set(self.entities))
            try:
                options = OPTIONS(options)
            except vol.Invalid:
                return self.async_abort(reason="invalid")
            if websocket.check_rooms(options):
                return self.async_abort(reason="invalid")
            # Saved like a change in the panel: the configuration file is written too, then the entry reloads.
            self.hass.config_entries.async_update_entry(entry, options=options)
            return self.async_create_entry(data={})
        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema({}),
            description_placeholders={"entities": "\n".join(f"- `{e}`" for e in self.entities)},
        )


async def async_create_fix_flow(hass: HomeAssistant, issue_id: str, data: dict[str, Any] | None) -> RepairsFlow:
    if issue_id != ISSUE_MISSING_ENTITIES:
        raise ValueError(issue_id)
    return MissingEntitiesFlow(list((data or {}).get("entities") or []))
