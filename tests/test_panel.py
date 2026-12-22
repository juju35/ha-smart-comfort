"""Configuration panel: WebSocket commands and sidebar registration."""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_comfort.const import DOMAIN, PANEL_URL

OPTIONS = {
    "notify": ["notify.phone"],
    "startup_grace": 0,
    "rooms": [{"name": "Living room", "temperature": "sensor.t"}],
}


async def _setup(hass: HomeAssistant, data: dict | None = None) -> MockConfigEntry:
    hass.states.async_set("sensor.t", "21")
    entry = MockConfigEntry(domain=DOMAIN, title="Smart Comfort", data=data or {}, options=OPTIONS)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_get_config(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass, {"yaml_hash": "x"})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/config"})
    msg = await client.receive_json()
    assert msg["success"]
    result = msg["result"]
    assert result["loaded"] is True
    assert result["yaml"] is True
    assert result["options"]["rooms"][0]["name"] == "Living room"
    assert result["defaults"]["alerts"]["too_hot"]["threshold"] == 27.0
    assert "climate" in result["defaults"]["control"]
    assert result["kinds"][0] == "too_hot"


async def test_save_config(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass, {"yaml_hash": "x"})
    client = await hass_ws_client(hass)
    options = {
        **OPTIONS,
        "quiet_start": "22:30",
        "rooms": [
            {"name": "Living room", "temperature": "sensor.t", "fans": [{"entity_id": "fan.f", "preset": "Natural"}]},
            {"name": "Bedroom"},
        ],
    }
    await client.send_json_auto_id({"type": f"{DOMAIN}/config/save", "options": options})
    msg = await client.receive_json()
    assert msg["success"], msg
    await hass.async_block_till_done()
    assert entry.options["quiet_start"] == "22:30:00"
    assert [r["name"] for r in entry.options["rooms"]] == ["Living room", "Bedroom"]
    # Saved from the panel: the YAML hash is kept, so an unchanged YAML doesn't override it.
    assert entry.data["yaml_hash"] == "x"
    assert [r.name for r in entry.runtime_data.settings.rooms] == ["Living room", "Bedroom"]


async def test_save_rejects_invalid(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/config/save", "options": {"rooms": [{"name": "A"}, {"name": "a"}]}}
    )
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "invalid_format"
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/config/save", "options": {"alerts": {"too_hot": {"severity": "loud"}}}}
    )
    msg = await client.receive_json()
    assert not msg["success"]
    assert entry.options == OPTIONS


async def test_header_any_user(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    """The dashboards' top bar setting: off by default, saved from the panel, readable by a non-admin."""
    await _setup(hass)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": f"{DOMAIN}/header"})
    msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"] == {"hide_header": "off"}
    admin = await hass_ws_client(hass)
    await admin.send_json_auto_id(
        {"type": f"{DOMAIN}/config/save", "options": {**OPTIONS, "hide_header": "non_admins"}}
    )
    assert (await admin.receive_json())["success"]
    await hass.async_block_till_done()
    await client.send_json_auto_id({"type": f"{DOMAIN}/header"})
    assert (await client.receive_json())["result"] == {"hide_header": "non_admins"}
    await admin.send_json_auto_id({"type": f"{DOMAIN}/config/save", "options": {**OPTIONS, "hide_header": "kiosk"}})
    assert not (await admin.receive_json())["success"]
    await admin.send_json_auto_id({"type": f"{DOMAIN}/config/save", "options": {**OPTIONS, "phone_header": "tall"}})
    assert (await admin.receive_json())["result"]["options"]["phone_header"] == "tall"
    await admin.send_json_auto_id({"type": f"{DOMAIN}/config/save", "options": {**OPTIONS, "phone_header": "huge"}})
    assert not (await admin.receive_json())["success"]


async def test_subscribe_follows_reloads(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    msg = await client.receive_json()
    assert msg["success"]
    msg = await client.receive_json()
    status = msg["event"]["status"]
    assert status["rooms"][0]["name"] == "Living room"
    assert status["rooms"][0]["temperature"] == 21.0
    assert status["notifications_enabled"] is True
    # A reload (options saved) keeps the subscription alive.
    hass.config_entries.async_update_entry(entry, options={**OPTIONS, "rooms": [{"name": "Office"}]})
    await hass.async_block_till_done()
    # The setup sends the new status at once, not at the next evaluation. Before it, the unload may send
    # none (no loaded entry) or, on older Home Assistant versions, the status of the entry being unloaded.
    for _ in range(3):
        msg = await client.receive_json()
        status = msg["event"]["status"]
        if status is not None and [r["name"] for r in status["rooms"]] == ["Office"]:
            break
    else:
        raise AssertionError("no status with the new rooms")


async def test_not_admin(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": f"{DOMAIN}/config"})
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "unauthorized"


async def test_panel_registered(hass: HomeAssistant) -> None:
    # The frontend itself isn't needed (its package may not be installed): only its panel registry.
    hass.config.components.add("frontend")
    # The calendar platform depends on http: marked loaded, so that its setup keeps this stand-in.
    hass.config.components.add("http")
    hass.http = Mock(async_register_static_paths=AsyncMock())
    hass.data["frontend_extra_module_url"] = extra = Mock()
    await _setup(hass)
    # The sidebar icon set, badge and top bar option on every page, then the activity card and the mini card on every
    # dashboard (once each, across reloads).
    added = [c.args[0].split("?")[0] for c in extra.add.call_args_list]
    assert added == [
        "/smart_comfort_static/smart-comfort-icons.js",
        "/smart_comfort_static/smart-comfort-badge.js",
        "/smart_comfort_static/smart-comfort-header.js",
        "/smart_comfort_static/smart-comfort-activity-card.js",
        "/smart_comfort_static/smart-comfort-mini-card.js",
    ]
    assert all("?v=" in c.args[0] for c in extra.add.call_args_list)
    paths = hass.http.async_register_static_paths.call_args.args[0]
    assert paths[0].url_path == "/smart_comfort_static"
    # Cache headers on: every URL served from there carries ?v=<version>.
    assert paths[0].cache_headers is True
    panels = hass.data["frontend_panels"]
    assert PANEL_URL in panels
    panel = panels[PANEL_URL]
    assert panel.require_admin
    assert panel.config["_panel_custom"]["name"] == "smart-comfort-panel"
    assert panel.config["_panel_custom"]["module_url"].startswith("/smart_comfort_static/smart-comfort-panel.js?v=")
    # Reloading the entry keeps the panel (an open panel must not vanish when its options are saved).
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert PANEL_URL in hass.data["frontend_panels"]
    assert hass.http.async_register_static_paths.call_count == 1
    assert extra.add.call_count == 5
    # Removing the integration removes the panel.
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert PANEL_URL not in hass.data["frontend_panels"]


class _Resources:
    """The dashboard resources collection, as far as the card uses it."""

    def __init__(self, items: list[dict] | None = None) -> None:
        self.items = list(items or [])

    async def async_get_info(self) -> dict:
        return {}

    def async_items(self) -> list[dict]:
        return self.items

    async def async_create_item(self, data: dict) -> None:
        self.items.append({"id": str(len(self.items) + 1), **data})

    async def async_update_item(self, item_id: str, data: dict) -> None:
        next(i for i in self.items if i["id"] == item_id).update(data)

    async def async_delete_item(self, item_id: str) -> None:
        self.items = [i for i in self.items if i["id"] != item_id]


async def test_card_dashboard_resource(hass: HomeAssistant) -> None:
    """Resources in the UI: the card is a dashboard resource (one, current version), not an extra module."""
    from types import SimpleNamespace

    hass.config.components.add("frontend")
    # The calendar platform depends on http: marked loaded, so that its setup keeps this stand-in.
    hass.config.components.add("http")
    hass.http = Mock(async_register_static_paths=AsyncMock())
    hass.data["frontend_extra_module_url"] = extra = Mock()
    card = "/smart_comfort_static/smart-comfort-activity-card.js"
    mini = "/smart_comfort_static/smart-comfort-mini-card.js"
    other = {"id": "x", "url": "/local/other-card.js", "res_type": "module"}
    resources = _Resources(
        [{"id": "a", "url": f"{card}?v=0", "res_type": "module"}, {"id": "b", "url": card, "res_type": "module"}, other]
    )
    hass.data["lovelace"] = SimpleNamespace(resource_mode="storage", resources=resources)
    entry = await _setup(hass)
    urls = [i["url"] for i in resources.items]
    assert len(urls) == 3
    assert urls[0].startswith(f"{card}?v=") and urls[0] != f"{card}?v=0"
    assert urls[1] == other["url"]
    assert urls[2].startswith(f"{mini}?v=")
    # The cards are dashboard resources here, but the sidebar icon set and badge are always extra modules (every page).
    badge_added = [c.args[0].split("?")[0] for c in extra.add.call_args_list]
    assert badge_added == [
        "/smart_comfort_static/smart-comfort-icons.js",
        "/smart_comfort_static/smart-comfort-badge.js",
        "/smart_comfort_static/smart-comfort-header.js",
    ]
    # Removing the integration drops its resources, not the others.
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert resources.items == [other]


async def test_status_outdoors(hass: HomeAssistant) -> None:
    """Each outdoor place in the status: its values and its sensors."""
    from homeassistant.util import dt as dt_util

    from custom_components.smart_comfort.status import status

    hass.states.async_set("sensor.ext1", "16.5", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.ext2", "16.8", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.atmo", "2")
    entry = await _setup(hass)
    hass.config_entries.async_update_entry(
        entry,
        options={
            **OPTIONS,
            "outdoor_air_quality": ["sensor.atmo"],
            "outdoors": [{"name": "Terrasse", "temperature": ["sensor.ext1", "sensor.ext2"]}],
        },
    )
    await hass.async_block_till_done()
    result = status(entry.runtime_data, dt_util.utcnow())
    assert result["outdoor_temperature"] == 16.5
    assert result["outdoors"] == [
        {
            "name": "Terrasse",
            "temperature": 16.5,
            "air_quality": None,
            "noise": None,
            "sensors": ["sensor.ext1", "sensor.ext2"],
        }
    ]
