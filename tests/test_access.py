"""Who may read the configuration and hold the devices."""

from __future__ import annotations

import pytest
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import Unauthorized

from custom_components.smart_comfort.const import DOMAIN

from .test_holds_health import _setup, _states


async def _call(hass: HomeAssistant, action: str, data: dict, context: Context) -> dict:
    return await hass.services.async_call(DOMAIN, action, data, blocking=True, context=context, return_response=True)


async def test_configuration_is_for_administrators(hass: HomeAssistant, hass_read_only_user, hass_admin_user) -> None:
    _states(hass)
    await _setup(hass)
    for action in ("get_config", "reload"):
        with pytest.raises(Unauthorized):
            await _call(hass, action, {}, Context(user_id=hass_read_only_user.id))
    assert (await _call(hass, "get_config", {}, Context(user_id=hass_admin_user.id)))["options"]
    # An automation runs without a user.
    assert (await _call(hass, "get_config", {}, Context()))["options"]


async def test_holds_need_the_control_of_the_devices(hass: HomeAssistant, hass_read_only_user) -> None:
    _states(hass)
    await _setup(hass)
    context = Context(user_id=hass_read_only_user.id)
    for action in ("pause_control", "boost", "resume_control"):
        with pytest.raises(Unauthorized):
            await _call(hass, action, {"rooms": ["Séjour"]}, context)
    hass_read_only_user.mock_policy({"entities": {"entity_ids": {"fan.sejour": True}}})
    assert await _call(hass, "pause_control", {"rooms": ["Séjour"]}, context) == {"devices": ["fan.sejour"]}
    assert await _call(hass, "resume_control", {}, context) == {"devices": ["fan.sejour"]}
