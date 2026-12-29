"""Discovery of the rooms from the areas."""

from __future__ import annotations

import pytest
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_comfort.config_flow import _room_from_form
from custom_components.smart_comfort.const import DOMAIN
from custom_components.smart_comfort.discovery import _slug, discover_rooms, merge


class House:
    """Areas, devices and entities of a test house."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.entry = MockConfigEntry(domain="test")
        self.entry.add_to_hass(hass)
        self.areas = ar.async_get(hass)
        self.devices = dr.async_get(hass)
        self.entities = er.async_get(hass)

    def area(self, name: str) -> str:
        return self.areas.async_get_or_create(name).id

    def device(self, name: str, area: str, model: str | None = None) -> str:
        device = self.devices.async_get_or_create(
            config_entry_id=self.entry.entry_id, identifiers={("test", name)}, name=name, model=model
        )
        self.devices.async_update_device(device.id, area_id=area)
        return device.id

    def entity(
        self,
        domain: str,
        object_id: str,
        state: str,
        device: str | None = None,
        area: str | None = None,
        platform: str = "test",
        category: EntityCategory | None = None,
        **attrs,
    ):
        entry = self.entities.async_get_or_create(
            domain,
            platform,
            object_id,
            suggested_object_id=object_id,
            device_id=device,
            config_entry=self.entry,
            entity_category=category,
        )
        if area:
            self.entities.async_update_entity(entry.entity_id, area_id=area)
        self.hass.states.async_set(entry.entity_id, state, attrs)
        return entry.entity_id


def build(hass: HomeAssistant) -> House:
    h = House(hass)
    living, bedroom, garden, hall = h.area("Living room"), h.area("Bedroom"), h.area("Garden"), h.area("Hall")
    # Nothing to follow: no room, no outdoor place.
    h.area("Kitchen")
    h.area("Balcony")
    station = h.device("Weather station", living)
    h.entity("sensor", "living_temperature", "21", station, device_class="temperature", state_class="measurement")
    h.entity("sensor", "living_humidity", "50", station, device_class="humidity")
    h.entity("sensor", "living_co2", "800", station, device_class="carbon_dioxide")
    h.entity("sensor", "living_noise", "40", station, device_class="sound_pressure")
    # An air quality sensor measuring the temperature only: the station wins.
    h.entity("sensor", "aq_temperature", "22", h.device("Air sensor", living), device_class="temperature")
    h.entity("binary_sensor", "living_window", "off", area=living, device_class="window")
    ac = h.device("Air conditioner", living)
    h.entity("climate", "living_ac", "off", ac, hvac_modes=["off", "cool", "heat"], fan_modes=["auto", "low", "silent"])
    h.entity("sensor", "ac_outdoor_temperature", "10", ac, device_class="temperature")
    h.entity("fan", "ac_fan", "off", ac)
    fan = h.device("Tower fan", living)
    h.entity("fan", "living_fan", "off", fan, preset_modes=["Natural Wind", "Straight Wind", "Smart"])
    h.entity("sensor", "fan_temperature", "23", fan, device_class="temperature")
    # Its display brightness, a setting of the device.
    h.entity("number", "living_fan_display_brightness", "100", fan, category=EntityCategory.CONFIG, min=0, max=100)
    h.entity("switch", "living_fan_child_lock", "off", fan, category=EntityCategory.CONFIG)
    purifier = h.device("Air Purifier 4", living, model="zhimi.purifier")
    h.entity("fan", "living_purifier", "on", purifier, preset_modes=["auto"])
    h.entity("select", "living_purifier_mode", "automatic", purifier, options=["automatic", "manual"])
    h.entity("select", "living_purifier_brightness", "bright", purifier, options=["bright", "dim", "off"])
    h.entity("sensor", "purifier_pm25", "4", purifier, device_class="pm25")
    # Bedroom: a heating thermostat (no cooling) and a plain sensor.
    trv = h.device("Thermostat", bedroom)
    h.entity("climate", "bedroom_trv", "heat", trv, hvac_modes=["off", "heat"])
    h.entity("sensor", "trv_temperature", "17", trv, device_class="temperature")
    h.entity("sensor", "bedroom_temperature", "19", area=bedroom, device_class="temperature")
    h.entity("binary_sensor", "bedroom_door", "off", area=bedroom, device_class="door")
    h.entity("binary_sensor", "bedroom_motion", "off", area=bedroom, device_class="motion")
    bedroom_purifier = h.device("Purificateur chambre", bedroom)
    h.entity("fan", "bedroom_purifier", "on", bedroom_purifier, preset_modes=["Auto", "Sleep", "Favorite"])
    # Its indicator light (on/off): the display, not a lamp of the room.
    h.entity("light", "bedroom_purifier_indicator_light", "on", bedroom_purifier, supported_color_modes=["onoff"])
    # Garden: outdoor. Hall: a door only.
    h.entity("sensor", "garden_temperature", "9", area=garden, device_class="temperature")
    h.entity("sensor", "garden_noise", "50", area=garden, device_class="sound_pressure")
    h.entity("sensor", "garden_aqi", "42", area=garden, device_class="aqi")
    h.entity("binary_sensor", "hall_door", "off", area=hall, device_class="door")
    return h


async def test_discover_rooms(hass: HomeAssistant) -> None:
    build(hass)
    found = discover_rooms(hass)
    rooms = found.rooms
    # The garden: an outdoor place, with its sensors.
    assert found.outdoors == [
        {
            "name": "Garden",
            "area": "garden",
            "temperature": ["sensor.garden_temperature"],
            "air_quality": ["sensor.garden_aqi"],
            "noise": ["sensor.garden_noise"],
        }
    ]
    assert found.outdoor == found.outdoor_noise == found.outdoor_air == []
    by_name = {r["name"]: r for r in rooms}
    # The areas with something to follow: not the hall (a door only) nor the empty kitchen.
    assert sorted(by_name) == ["Bedroom", "Living room"]
    living = by_name["Living room"]
    assert living["area"] == "living_room"
    assert living["temperature"] == "sensor.living_temperature"
    assert living["humidity"] == "sensor.living_humidity"
    assert living["co2"] == "sensor.living_co2"
    assert living["noise"] == "sensor.living_noise"
    assert living["openings"] == ["binary_sensor.living_window"]
    # The quietest fan mode for the night.
    assert living["climate"] == {"entity_id": "climate.living_ac", "night_fan_mode": "silent"}
    assert living["fans"] == [
        {
            "entity_id": "fan.living_fan",
            "preset": "Natural Wind",
            "off_preset": "Natural Wind",
            "open_preset": "Straight Wind",
            "display": "number.living_fan_display_brightness",
        }
    ]
    assert living["purifiers"] == [
        {
            "entity_id": "fan.living_purifier",
            "mode_select": "select.living_purifier_mode",
            "open_mode": "manual",
            "closed_mode": "automatic",
            "display": "select.living_purifier_brightness",
        }
    ]
    # The PM2.5 of the purifier is the room's air (its other sensors are not the room's).
    assert living["pm25"] == ["sensor.purifier_pm25"]
    bedroom = by_name["Bedroom"]
    assert bedroom["temperature"] == "sensor.bedroom_temperature"
    assert "pm25" not in bedroom and "air_quality" not in bedroom
    assert "climate" not in bedroom
    assert bedroom["openings"] == ["binary_sensor.bedroom_door"]
    assert bedroom["purifiers"] == [
        {
            "entity_id": "fan.bedroom_purifier",
            "open_preset": "Favorite",
            "closed_preset": "Auto",
            "night_preset": "Sleep",
            "display": "light.bedroom_purifier_indicator_light",
        }
    ]


async def test_discover_annex_type(hass: HomeAssistant) -> None:
    """An area named like an annex (cellar, garage…) is discovered as the annex type; living rooms are not."""
    h = House(hass)
    cellar = h.area("Cave")
    living = h.area("Salon")
    h.entity("sensor", "cellar_temperature", "14", area=cellar, device_class="temperature")
    h.entity("sensor", "cellar_humidity", "72", area=cellar, device_class="humidity")
    h.entity("sensor", "living_temperature", "21", area=living, device_class="temperature")
    found = discover_rooms(hass)
    by_name = {r["name"]: r for r in found.rooms}
    assert by_name["Cave"]["type"] == "annex"
    assert "type" not in by_name["Salon"]
    # Merge fills the type on an existing room that has none, and leaves an explicit one alone.
    options = {"rooms": [{"name": "Cave", "area": by_name["Cave"]["area"], "temperature": "sensor.cellar_temperature"}]}
    merged, report = merge(options, found)
    assert merged["rooms"][0]["type"] == "annex"
    assert "Cave" in report.updated


async def test_annex_not_for_bedroom_or_office(hass: HomeAssistant) -> None:
    """A bedroom under the roof and a Spanish office are lived in, although their names hold annex words."""
    h = House(hass)
    for name in ("Chambre sous les combles", "Oficina", "Grenier"):
        area = h.area(name)
        h.entity("sensor", f"{_slug(name)}_temperature", "19", area=area, device_class="temperature")
    by_name = {r["name"]: r for r in discover_rooms(hass).rooms}
    assert "type" not in by_name["Chambre sous les combles"]
    assert "type" not in by_name["Oficina"]
    assert by_name["Grenier"]["type"] == "annex"


async def test_living_space_choice_survives_discovery(hass: HomeAssistant) -> None:
    """A room set back to living space in the form stays so when discovery runs again."""
    h = House(hass)
    cellar = h.area("Cave")
    h.entity("sensor", "cellar_temperature", "14", area=cellar, device_class="temperature")
    options, _ = merge({}, discover_rooms(hass))
    room = options["rooms"][0]
    assert room["type"] == "annex"
    # A form submitted with the type unchanged leaves it as it was.
    assert "type" not in _room_from_form({"name": "Cave"}, {"name": "Cave"})
    assert _room_from_form({"name": "Cave", "type": "annex"}, room)["type"] == "annex"
    # Set back to living space: stored, so discovery doesn't suggest the annex again.
    options["rooms"][0] = _room_from_form({"name": "Cave", "type": "living_space"}, room)
    assert options["rooms"][0]["type"] == "living_space"
    again, _ = merge(options, discover_rooms(hass))
    assert again["rooms"][0]["type"] == "living_space"


async def test_merge_keeps_what_is_set(hass: HomeAssistant) -> None:
    build(hass)
    found = discover_rooms(hass)
    options = {
        "outdoor_temperature": ["sensor.other", "sensor.garden_temperature"],
        "rooms": [
            {
                "name": "Living Room",
                "temperature": "sensor.aq_temperature",
                "fans": [{"entity_id": "fan.living_fan", "preset": "Smart"}],
            },
            {"name": "Office", "temperature": "sensor.office"},
        ],
    }
    merged, report = merge(options, found)
    assert report.added == ["Bedroom"]
    assert report.updated == ["Living Room"]
    # The garden added as an outdoor place: its sensor leaves the top-level list, the other one stays.
    assert report.outdoors_added == ["Garden"]
    assert report.outdoor == []
    assert merged["outdoor_temperature"] == ["sensor.other"]
    assert merged["outdoors"][0]["temperature"] == ["sensor.garden_temperature"]
    living = merged["rooms"][0]
    assert living["temperature"] == "sensor.aq_temperature"  # kept
    assert living["co2"] == "sensor.living_co2"  # filled in
    # Device already there: its own setting kept, the missing ones filled in.
    assert living["fans"] == [
        {
            "entity_id": "fan.living_fan",
            "preset": "Smart",
            "off_preset": "Natural Wind",
            "open_preset": "Straight Wind",
            "display": "number.living_fan_display_brightness",
        }
    ]
    assert "outdoor_noise" not in merged
    assert living["area"] == "living_room"
    assert merged["rooms"][1] == {"name": "Office", "temperature": "sensor.office"}
    assert merged["rooms"][2]["name"] == "Bedroom"
    # Discovering again changes nothing.
    again, report = merge(merged, found)
    assert again == merged
    assert report.added == report.updated == report.outdoors_added == report.outdoors_updated == []
    # The input isn't modified.
    assert options["rooms"][0] == {
        "name": "Living Room",
        "temperature": "sensor.aq_temperature",
        "fans": [{"entity_id": "fan.living_fan", "preset": "Smart"}],
    }


async def test_discover_command(hass: HomeAssistant, hass_ws_client) -> None:
    build(hass)
    entry = MockConfigEntry(domain=DOMAIN, title="Smart Comfort", data={}, options={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/discover", "options": {}})
    msg = await client.receive_json()
    assert msg["success"], msg
    result = msg["result"]
    assert result["report"] == {
        "added": ["Bedroom", "Living room"],
        "updated": [],
        "outdoors_added": ["Garden"],
        "outdoors_updated": [],
        "outdoor": [],
        "outdoor_noise": [],
        "outdoor_air": [],
    }
    assert result["options"]["outdoors"][0]["name"] == "Garden"
    # Not saved: the options are only saved by smart_comfort/config/save, which accepts them.
    assert entry.options == {}
    await client.send_json_auto_id({"type": f"{DOMAIN}/config/save", "options": result["options"]})
    msg = await client.receive_json()
    assert msg["success"], msg
    await hass.async_block_till_done()
    settings = entry.runtime_data.settings
    assert [r.name for r in settings.rooms] == ["Bedroom", "Living room"]
    assert settings.outdoor == ("sensor.garden_temperature",)
    assert settings.outdoor_air == ("sensor.garden_aqi",)
    assert settings.outdoor_noise == ("sensor.garden_noise",)


async def test_outdoor_places(hass: HomeAssistant) -> None:
    """Outdoor modules of an indoor station (the terrace by their device), a city air quality index."""
    h = House(hass)
    living, terrace = h.area("Séjour"), h.area("Terrasse")
    h.entity("sensor", "station_temperature", "20", h.device("Station", living), device_class="temperature")
    for n in (1, 2):
        module = h.device(f"Station Météo Extérieur {n}", terrace, model="Smart Outdoor Module")
        h.entity("sensor", f"exterieur_{n}_temperature", "9", module, device_class="temperature")
        h.entity("sensor", f"exterieur_{n}_humidity", "81", module, device_class="humidity")
    # In no area: a module named outdoor, the city index (not its forecast nor pollen), other things.
    h.entity("sensor", "balcon_temperature", "8", device_class="temperature")
    atmo = h.device("Atmo France", None)
    h.entity("sensor", "atmo_qualite_globale_rennes", "3", atmo, platform="atmofrance")
    h.entity("sensor", "atmo_qualite_globale_rennes_j_1", "2", atmo, platform="atmofrance")
    h.entity("sensor", "atmo_qualite_globale_pollen_rennes", "1", atmo, platform="atmofrance")
    # The level of each pollutant and pollen, today's and tomorrow's: of the aqi class, not the overall index.
    for sub in (
        "ozone_rennes",
        "ozone_rennes_j_1",
        "pm25_rennes",
        "niveau_bouleau_rennes",
        "niveau_bouleau_rennes_j_1",
    ):
        h.entity("sensor", f"atmo_france_{sub}", "5", atmo, platform="atmofrance", device_class="aqi")
    h.entity("sensor", "air_quality", "0", platform="spook")
    h.entity("sensor", "nas_temperature", "50", device_class="temperature")
    # Machines in the living room: a NAS (its integration), a box (its name), a fridge.
    nas = h.device("UGREEN NAS", living, model="DXP480T Plus")
    h.entity("sensor", "ugreen_nas_cpu_temperature", "52", nas, platform="ugreen", device_class="temperature")
    h.entity("sensor", "freebox_temperature_1", "55", h.device("Freebox v9", living), device_class="temperature")
    h.entity("sensor", "frigo_temperature", "4", h.device("Frigo", living), device_class="temperature")
    h.entity("sensor", "station_humidity", "50", h.device("Station", living), device_class="humidity")
    # The outdoor unit of an air conditioner: inside the house, not the outdoor temperature.
    ac = h.device("Climatiseur", living)
    h.entity("climate", "climatiseur", "off", ac, hvac_modes=["off", "cool"])
    h.entity("sensor", "climatiseur_outdoor_temperature", "10", ac, device_class="temperature")
    hass.states.async_set("weather.home", "sunny", {"temperature": 8})
    found = discover_rooms(hass)
    assert [r["name"] for r in found.rooms] == ["Séjour"]
    # The room's own sensor, never a machine's (NAS, box, fridge), even with nothing else around.
    assert found.rooms[0]["temperature"] == "sensor.station_temperature"
    assert found.outdoors == [
        {
            "name": "Terrasse",
            "area": "terrasse",
            "temperature": ["sensor.exterieur_1_temperature", "sensor.exterieur_2_temperature"],
            # Their humidity too: whether airing dries a damp room.
            "humidity": ["sensor.exterieur_1_humidity", "sensor.exterieur_2_humidity"],
        }
    ]
    assert found.outdoor == ["sensor.balcon_temperature"]
    assert found.outdoor_air == ["sensor.atmo_qualite_globale_rennes"]
    # Set before: the terrace sensor moves to its place, the weather entity stays, the place is completed.
    options = {
        "outdoor_temperature": ["weather.home", "sensor.exterieur_1_temperature"],
        "outdoors": [{"name": "Terrasse", "temperature": ["sensor.exterieur_1_temperature"]}],
    }
    merged, report = merge(options, found)
    assert merged["outdoor_temperature"] == ["weather.home", "sensor.balcon_temperature"]
    assert merged["outdoors"] == [
        {
            "name": "Terrasse",
            "area": "terrasse",
            "temperature": ["sensor.exterieur_1_temperature", "sensor.exterieur_2_temperature"],
            # Their humidity too: whether airing dries a damp room.
            "humidity": ["sensor.exterieur_1_humidity", "sensor.exterieur_2_humidity"],
        }
    ]
    assert merged["outdoor_air_quality"] == ["sensor.atmo_qualite_globale_rennes"]
    assert report.outdoors_updated == ["Terrasse"]
    assert report.outdoor == ["sensor.balcon_temperature"]
    assert report.outdoor_air == ["sensor.atmo_qualite_globale_rennes"]


async def test_outdoor_air_index(hass: HomeAssistant) -> None:
    """The aqi class is enough for the other services, except for a forecast."""
    h = House(hass)
    h.entity("sensor", "city_index", "40", platform="waqi", device_class="aqi")
    h.entity("sensor", "city_index_forecast", "90", platform="waqi", device_class="aqi")
    h.entity("sensor", "other_index", "40", platform="test", device_class="aqi")
    assert discover_rooms(hass).outdoor_air == ["sensor.city_index"]


async def test_outdoor_weather(hass: HomeAssistant) -> None:
    """Without an outdoor temperature sensor, the weather entity: only when nothing is set."""
    h = House(hass)
    h.entity("sensor", "living_temperature", "20", area=h.area("Living room"), device_class="temperature")
    hass.states.async_set("weather.home", "sunny", {"temperature": 8})
    found = discover_rooms(hass)
    assert found.outdoor == ["weather.home"]
    merged, report = merge({}, found)
    assert merged["outdoor_temperature"] == ["weather.home"]
    assert report.outdoor == ["weather.home"]
    for options in (
        {"outdoor_temperature": ["sensor.mine"]},
        {"outdoors": [{"name": "Garden", "temperature": ["sensor.garden"]}]},
    ):
        merged, report = merge(options, found)
        assert "weather.home" not in merged.get("outdoor_temperature", [])
        assert report.outdoor == []


async def test_machines_only(hass: HomeAssistant) -> None:
    """An area with only machine temperatures (NAS, box) is not a room."""
    h = House(hass)
    office = h.area("Bureau")
    nas = h.device("UGREEN NAS", office)
    h.entity("sensor", "ugreen_nas_pool_1_disk_1_temperature", "51", nas, platform="ugreen", device_class="temperature")
    h.entity("sensor", "freebox_temperature_cpu_0", "58", h.device("Freebox", office), device_class="temperature")
    assert discover_rooms(hass).rooms == []


async def test_appliance_sensors_left_out(hass: HomeAssistant) -> None:
    """An appliance's temperature is not the room's: an air fryer by its name, an appliance by its integration or
    its operation state; a humidifier of the same integration still gives its ambient reading."""
    h = House(hass)
    kitchen, office = h.area("Cuisine"), h.area("Bureau")
    h.entity("sensor", "cuisine_humidity", "55", area=kitchen, device_class="humidity")
    fryer = h.device("Dual Blaze TwinFry 10-Litre Air Fryer", kitchen, model="CAF-TF101S")
    h.entity("sensor", "dual_blaze_temperature_actuelle", "200", fryer, platform="vesync", device_class="temperature")
    oven = h.device("Neff", kitchen)
    h.entity("sensor", "neff_temperature", "60", oven, platform="homeconnect_ws", device_class="temperature")
    dishwasher = h.device("Bosch", kitchen)
    h.entity("sensor", "bosch_operation_state", "Run", dishwasher)
    h.entity("sensor", "bosch_temperature", "45", dishwasher, device_class="temperature")
    humidifier = h.device("Levoit OasisMist", office)
    h.entity("humidifier", "oasismist", "on", humidifier, platform="vesync")
    h.entity("sensor", "oasismist_temperature", "20", humidifier, platform="vesync", device_class="temperature")
    rooms = {r["name"]: r for r in discover_rooms(hass).rooms}
    assert rooms["Cuisine"]["humidity"] == "sensor.cuisine_humidity"
    assert "temperature" not in rooms["Cuisine"]
    assert rooms["Bureau"]["temperature"] == "sensor.oasismist_temperature"


async def test_dehumidifier_ambient_and_blower(hass: HomeAssistant) -> None:
    """A (de)humidifier's own air sensors are the room's when it is the only sensor, and its fan is not a room fan."""
    h = House(hass)
    workshop = h.area("Atelier")
    dehum = h.device("WDH-930EEW", workshop)
    h.entity("humidifier", "wdh_930eew", "on", dehum, device_class="dehumidifier")
    h.entity("fan", "wdh_930eew", "on", dehum)
    h.entity("sensor", "wdh_930eew_temperature", "17", dehum, device_class="temperature")
    h.entity("sensor", "wdh_930eew_humidite", "78", dehum, device_class="humidity")
    rooms = {r["name"]: r for r in discover_rooms(hass).rooms}
    workshop_room = rooms["Atelier"]
    assert workshop_room["temperature"] == "sensor.wdh_930eew_temperature"
    assert workshop_room["humidity"] == "sensor.wdh_930eew_humidite"
    # Its fan is the dehumidifier's own blower, not a comfort fan.
    assert "fans" not in workshop_room


async def test_ambient_fallback_yields_to_standalone(hass: HomeAssistant) -> None:
    """A standalone sensor still wins over a (de)humidifier's ambient reading, and internal readings are left out."""
    h = House(hass)
    room = h.area("Bureau")
    h.entity("sensor", "bureau_temperature", "21", area=room, device_class="temperature")
    hum = h.device("Humidifier", room)
    h.entity("humidifier", "humidifier", "on", hum)
    h.entity("sensor", "humidifier_temperature", "25", hum, device_class="temperature")
    h.entity("sensor", "humidifier_humidity", "40", hum, device_class="humidity")
    h.entity("sensor", "humidifier_water_temperature", "30", hum, device_class="temperature")
    bureau = {r["name"]: r for r in discover_rooms(hass).rooms}["Bureau"]
    # The standalone sensor wins for temperature; the humidifier fills the missing humidity.
    assert bureau["temperature"] == "sensor.bureau_temperature"
    assert bureau["humidity"] == "sensor.humidifier_humidity"


async def test_purifier_that_humidifies(hass: HomeAssistant) -> None:
    """A purifier that also humidifies (fan, humidifier and air sensors on one device) is still a purifier."""
    h = House(hass)
    room = h.area("Salon")
    dev = h.device("Dyson Purifier Humidify+Cool", room)
    h.entity("fan", "dyson_ph", "on", dev)
    h.entity("humidifier", "dyson_ph", "on", dev, device_class="humidifier")
    h.entity("sensor", "dyson_ph_pm2_5", "8", dev, device_class="pm25")
    salon = {r["name"]: r for r in discover_rooms(hass).rooms}["Salon"]
    assert [p["entity_id"] if isinstance(p, dict) else p for p in salon["purifiers"]] == ["fan.dyson_ph"]
    assert "fans" not in salon


async def test_ambient_internal_readings_in_french(hass: HomeAssistant) -> None:
    """Internal readings named in French (water, outlet) are left out; "eau" in "bureau" is not water."""
    h = House(hass)
    room = h.area("Bureau")
    hum = h.device("Humidificateur", room)
    h.entity("humidifier", "humidificateur", "on", hum)
    h.entity("sensor", "humidificateur_temperature_de_l_eau", "30", hum, device_class="temperature")
    h.entity("sensor", "humidificateur_temperature_de_sortie", "28", hum, device_class="temperature")
    h.entity("sensor", "bureau_humidificateur_humidite", "45", hum, device_class="humidity")
    bureau = {r["name"]: r for r in discover_rooms(hass).rooms}["Bureau"]
    assert "temperature" not in bureau
    assert bureau["humidity"] == "sensor.bureau_humidificateur_humidite"


async def test_discover_lights(hass: HomeAssistant) -> None:
    """Dimmable lamps only: not a device's indicator, a camera's floodlight, an on/off light; night lights flagged."""
    h = House(hass)
    living, hallway = h.area("Séjour"), h.area("Couloir")
    dim = {"supported_color_modes": ["brightness"]}
    h.entity("light", "salon", "off", area=living, **dim)
    h.entity("light", "aqara_night_light", "off", area=living, supported_color_modes=["color_temp"])
    h.entity("light", "spot", "off", area=living, supported_color_modes=["onoff"])
    purifier = h.device("Purificateur", living)
    h.entity("fan", "purificateur", "on", purifier)
    h.entity("light", "purificateur_indicator_light", "on", purifier, **dim)
    camera = h.device("Caméra Séjour", living)
    h.entity("camera", "camera_sejour", "idle", camera)
    h.entity("light", "camera_sejour_floodlight", "off", camera, **dim)
    # A light group stands for its members.
    h.entity("light", "couloir_group", "off", area=hallway, entity_id=["light.couloir_1", "light.couloir_2"], **dim)
    h.entity("light", "couloir_1", "off", area=hallway, **dim)
    h.entity("light", "couloir_2", "off", area=hallway, **dim)
    rooms = {r["name"]: r for r in discover_rooms(hass).rooms}
    # A room with lights only is worth following now.
    assert rooms["Couloir"] == {"name": "Couloir", "area": "couloir", "lights": ["light.couloir_group"]}
    assert rooms["Séjour"]["lights"] == [{"entity_id": "light.aqara_night_light", "night_only": True}, "light.salon"]
    # Discovering again completes the room without doubling its lights.
    merged, report = merge(
        {"rooms": [{"name": "Séjour", "area": "sejour", "lights": ["light.salon"]}]}, discover_rooms(hass)
    )
    assert merged["rooms"][0]["lights"] == ["light.salon", {"entity_id": "light.aqara_night_light", "night_only": True}]
    assert report.updated == ["Séjour"]


async def test_discover_bedroom_lights(hass: HomeAssistant) -> None:
    """A bedroom gets a quiet morning for its lights, and no nap (set by hand)."""
    h = House(hass)
    h.entity("light", "chambre_lea", "off", area=h.area("Chambre Léa"), supported_color_modes=["brightness"])
    room = discover_rooms(hass).rooms[0]
    assert room["lighting"] == {"quiet_morning": True}
    assert "naps" not in room
    # Already set to no quiet morning: kept.
    options = {"rooms": [{"name": "Chambre Léa", "area": "chambre_lea", "lighting": {"quiet_morning": False}}]}
    merged, _ = merge(options, discover_rooms(hass))
    assert merged["rooms"][0]["lighting"] == {"quiet_morning": False}


# Detection words of the other languages: (outdoor, bedroom, air quality, night light, display, machine).
LANGUAGE_WORDS = {
    "it": ("Giardino", "Camera da letto", "Qualità dell'aria", "Luce notturna", "Schermo", "Frigorifero"),
    "nl": ("Tuin", "Slaapkamer", "Luchtkwaliteit", "Nachtlampje", "Scherm", "Koelkast"),
    "pt": ("Jardim", "Quarto", "Qualidade do ar", "Luz de presença", "Ecrã", "Frigorífico"),
    "pl": ("Ogród", "Sypialnia", "Jakość powietrza", "Lampka nocna", "Wyświetlacz", "Lodówka"),
    "sr-Latn": ("Bašta", "Spavaća soba", "Kvalitet vazduha", "Noćno svetlo", "Ekran", "Frižider"),
    "sr": ("Башта", "Спаваћа соба", "Квалитет ваздуха", "Ноћно светло", "Екран", "Фрижидер"),
}


@pytest.mark.parametrize("language", list(LANGUAGE_WORDS))
async def test_discover_words_by_language(hass: HomeAssistant, language: str) -> None:
    """Outdoor areas, bedrooms, air quality, night lights, displays and machines named in each language."""
    outdoor, bedroom, air, night, display, machine = LANGUAGE_WORDS[language]
    h = House(hass)
    garden, room, kitchen = h.area(outdoor), h.area(bedroom), h.area("K")
    h.entity("sensor", "t_out", "9", area=garden, device_class="temperature")
    h.entity("sensor", "aq_out", "2", area=garden, friendly_name=air)
    h.entity("sensor", "t_room", "20", area=room, device_class="temperature")
    dim = {"supported_color_modes": ["brightness"]}
    h.entity("light", "lamp", "off", area=room, **dim)
    h.entity("light", "small_lamp", "off", area=room, friendly_name=night, **dim)
    purifier = h.device("P", room)
    h.entity("fan", "p", "on", purifier)
    h.entity("light", "p_led", "on", purifier, friendly_name=display, supported_color_modes=["onoff"])
    # A machine's temperature only: not a room.
    h.entity("sensor", "m_t", "4", h.device(machine, kitchen), device_class="temperature")
    found = discover_rooms(hass)
    assert [p["name"] for p in found.outdoors] == [outdoor]
    assert found.outdoors[0]["air_quality"] == ["sensor.aq_out"]
    assert [r["name"] for r in found.rooms] == [bedroom]
    found_room = found.rooms[0]
    assert found_room["temperature"] == "sensor.t_room"
    assert found_room["lighting"] == {"quiet_morning": True}
    assert found_room["lights"] == ["light.lamp", {"entity_id": "light.small_lamp", "night_only": True}]
    assert found_room["fans"] == [{"entity_id": "fan.p", "display": "light.p_led"}]


@pytest.mark.parametrize(
    "name",
    [
        "Terrazza",
        "Esterno",
        "Terras",
        "Buiten",
        "Terraço",
        "Varanda",
        "Quintal",
        "Taras",
        "Na zewnątrz",
        "Terasa",
        "Dvorište",
        "Napolju",
        "Двориште",
        "Тераса",
        "Achtertuin",
        "Voortuin",
        "Außen",
        "Außenbereich",
    ],
)
async def test_outdoor_area_names(hass: HomeAssistant, name: str) -> None:
    h = House(hass)
    h.entity("sensor", "t", "9", area=h.area(name), device_class="temperature")
    found = discover_rooms(hass)
    assert [p["name"] for p in found.outdoors] == [name]
    assert found.rooms == []


@pytest.mark.parametrize(
    "name",
    ["Temperatura esterna", "Buitentemperatuur", "Temperatura zewnętrzna", "Spoljna temperatura", "Außentemperatur"],
)
async def test_outdoor_sensor_names(hass: HomeAssistant, name: str) -> None:
    """An outdoor module in no area, named in another language."""
    h = House(hass)
    h.entity("sensor", "module_t", "9", device_class="temperature", friendly_name=name)
    assert discover_rooms(hass).outdoor == ["sensor.module_t"]


async def test_italian_camera_is_a_bedroom(hass: HomeAssistant) -> None:
    """In Italian a "camera" is a bedroom: its thermometer is the room's, not a machine's."""
    h = House(hass)
    room = h.area("Camera da letto")
    h.entity(
        "sensor", "termometro_camera_temperatura", "19", h.device("Termometro Camera", room), device_class="temperature"
    )
    found = discover_rooms(hass)
    assert [r["name"] for r in found.rooms] == ["Camera da letto"]
    assert found.rooms[0]["temperature"] == "sensor.termometro_camera_temperatura"
    h2 = House(hass)
    other = h2.area("Camera")
    h2.entity("sensor", "camera_temperatura", "19", area=other, device_class="temperature")
    assert "sensor.camera_temperatura" in [r.get("temperature") for r in discover_rooms(hass).rooms]


async def test_camera_device_sensors_are_not_the_room(hass: HomeAssistant) -> None:
    """A camera's own temperature (its device has a camera entity) or a Frigate one is still not a room sensor."""
    h = House(hass)
    living = h.area("Living room")
    cam = h.device("Front door camera", living)
    h.entity("camera", "front", "idle", cam)
    h.entity("sensor", "front_temperature", "45", cam, device_class="temperature")
    h.entity(
        "sensor", "coral_temperature", "50", h.device("Coral", living), platform="frigate", device_class="temperature"
    )
    assert discover_rooms(hass).rooms == []


@pytest.mark.parametrize(
    ("name", "outdoor", "bedroom"),
    [
        ("Sebastian", False, False),
        ("Quarto de banho", False, False),
        ("Camera", False, True),
        ("Camera di Marco", False, True),
        ("Camera dei bambini", False, True),
        ("Telecamera", False, False),
    ],
)
async def test_word_collisions(hass: HomeAssistant, name: str, outdoor: bool, bedroom: bool) -> None:
    """Short words match at the start of a word only ("Sebastian" is not a "bašta"); a bathroom is not a bedroom."""
    h = House(hass)
    area = h.area(name)
    h.entity("sensor", "t", "20", area=area, device_class="temperature")
    h.entity("light", "l", "off", area=area, supported_color_modes=["brightness"])
    found = discover_rooms(hass)
    assert bool(found.outdoors) is outdoor
    assert [r["name"] for r in found.rooms] == [name]
    assert ("lighting" in found.rooms[0]) is bedroom


@pytest.mark.parametrize(
    ("text", "slug"), [("Außen", "aussen"), ("Außentemperatur", "aussentemperatur"), ("Спаваћа соба", "spavaca_soba")]
)
def test_slug_transliterates(text: str, slug: str) -> None:
    """A German ß is "ss" (not dropped: "Außen" is not "auen"), Serbian Cyrillic is written in Latin."""
    assert _slug(text) == slug


async def test_discover_indoor_air(hass: HomeAssistant) -> None:
    """The air sensors of the purifiers go to their room: PM2.5, PM10, a HomeKit air quality index."""
    h = House(hass)
    living, office = h.area("Living room"), h.area("Office")
    homekit = h.device("Smartmi Air Purifier", living)
    h.entity("fan", "smartmi_purifier", "on", homekit, preset_modes=["Auto", "Manual"])
    h.entity("sensor", "smartmi_pm2_5_density", "47", homekit, platform="homekit_controller", device_class="pm25")
    h.entity("sensor", "smartmi_pm10_density", "60", homekit, platform="homekit_controller", device_class="pm10")
    h.entity("sensor", "smartmi_air_quality", "3", homekit, platform="homekit_controller", device_class="aqi")
    h.entity("sensor", "smartmi_temperature", "22", homekit, device_class="temperature")
    # Xiaomi Home: a purifier with its PM2.5 only, in a room with nothing else.
    zhimi = h.device("Xiaomi Air Purifier 4", office, model="zhimi.airp.mb5")
    h.entity("fan", "zhimi_purifier", "on", zhimi)
    h.entity("sensor", "zhimi_pm25", "8", zhimi, platform="xiaomi_home", device_class="pm25")
    # An outdoor one in the room's area is not the room's.
    h.entity("sensor", "outdoor_pm25", "30", area=living, device_class="pm25")
    rooms = {r["name"]: r for r in discover_rooms(hass).rooms}
    assert rooms["Living room"]["pm25"] == ["sensor.smartmi_pm2_5_density"]
    assert rooms["Living room"]["pm10"] == ["sensor.smartmi_pm10_density"]
    assert rooms["Living room"]["air_quality"] == ["sensor.smartmi_air_quality"]
    # No standalone sensor: the purifier's own temperature is the room's (its ambient reading).
    assert rooms["Living room"]["temperature"] == "sensor.smartmi_temperature"
    assert rooms["Living room"]["purifiers"] == [
        {"entity_id": "fan.smartmi_purifier", "open_preset": "Manual", "closed_preset": "Auto"}
    ]
    assert rooms["Office"]["pm25"] == ["sensor.zhimi_pm25"]
    # Merged into a room that has its own: kept, the others added.
    found = discover_rooms(hass)
    merged, report = merge({"rooms": [{"name": "Living room", "pm25": ["sensor.mine"]}]}, found)
    assert merged["rooms"][0]["pm25"] == ["sensor.mine", "sensor.smartmi_pm2_5_density"]
    assert merged["rooms"][0]["air_quality"] == ["sensor.smartmi_air_quality"]
    assert report.updated == ["Living room"]


@pytest.mark.skipif(
    not hasattr(dr.DeviceRegistry, "async_get_or_create_child"), reason="no sub-devices in this Home Assistant version"
)
async def test_sub_device(hass: HomeAssistant, caplog: pytest.LogCaptureFixture) -> None:
    """A sensor of a sub-device is found, its parent's model read without the ChildDeviceEntry.model warning."""
    h = House(hass)
    living = h.area("Living room")
    hub = h.device("Weather hub", living, model="Smart Home Weather station")
    sensor = h.devices.async_get_or_create_child(
        config_entry_id=h.entry.entry_id,
        identifiers={("test", "living_sensor")},
        name="Living sensor",
        parent_device_id=hub,
    )
    h.devices.async_update_child_device(sensor.id, area_id=living)
    h.entity(
        "sensor", "living_sensor_temperature", "21", sensor.id, device_class="temperature", state_class="measurement"
    )
    found = discover_rooms(hass)
    assert [r["name"] for r in found.rooms] == ["Living room"]
    assert found.rooms[0]["temperature"] == "sensor.living_sensor_temperature"
    assert "ChildDeviceEntry" not in caplog.text


async def test_appliances_left_out(hass: HomeAssistant) -> None:
    """Appliance doors, lights and fans are not the room's openings, lamps and fans (issue #68)."""
    h = House(hass)
    kitchen = h.area("Kitchen")
    h.entity("sensor", "kitchen_temperature", "21", area=kitchen, device_class="temperature", state_class="measurement")
    # A real window and a real ceiling lamp of the room: kept.
    h.entity("binary_sensor", "kitchen_window", "off", area=kitchen, device_class="window")
    h.entity("light", "kitchen_ceiling", "on", area=kitchen, supported_color_modes=["brightness"])
    # A real comfort fan: kept.
    h.entity("fan", "kitchen_fan", "on", h.device("Tower fan", kitchen))
    # Home Connect fridge (by platform): its door and interior light are left out.
    fridge = h.device("Fridge", kitchen)
    h.entity("binary_sensor", "fridge_door", "off", fridge, device_class="door", platform="home_connect")
    h.entity(
        "light", "fridge_interior_light", "on", fridge, platform="home_connect", supported_color_modes=["brightness"]
    )
    # A dishwasher caught by its program / operation-state entity, with a neutral device name (platform-independent).
    dishwasher = h.device("Bosch", kitchen)
    h.entity("binary_sensor", "bosch_door", "off", dishwasher, device_class="door")
    h.entity("sensor", "bosch_operation_state", "Run", dishwasher)
    # A range hood (by name): its extractor and light are left out.
    hood = h.device("Hotte", kitchen)
    h.entity("fan", "hotte_extractor", "off", hood)
    h.entity("light", "hotte_light", "on", hood, supported_color_modes=["brightness"])

    room = {r["name"]: r for r in discover_rooms(hass).rooms}["Kitchen"]
    assert room["openings"] == ["binary_sensor.kitchen_window"]
    light_ids = [x if isinstance(x, str) else x["entity_id"] for x in room.get("lights", [])]
    assert light_ids == ["light.kitchen_ceiling"]
    fan_ids = [x if isinstance(x, str) else x["entity_id"] for x in room.get("fans", [])]
    assert fan_ids == ["fan.kitchen_fan"]


async def test_dehumidifiers_and_heaters(hass: HomeAssistant) -> None:
    """A dehumidifier with its tank sensor, a pilot wire radiator with its presets, a stove with its pellets."""
    h = House(hass)
    cellar = h.area("Cave")
    dry = h.device("Déshumidificateur", cellar)
    h.entity(
        "humidifier", "deshumidificateur", "off", dry, device_class="dehumidifier", available_modes=["auto", "sleep"]
    )
    h.entity("binary_sensor", "deshumidificateur_tank_full", "off", dry, device_class="problem")
    h.entity("humidifier", "humidificateur", "off", h.device("Humidificateur", cellar), device_class="humidifier")
    radiator = h.device("Radiateur", cellar)
    h.entity(
        "climate", "radiateur", "heat", radiator, hvac_modes=["off", "heat"], preset_modes=["comfort", "eco", "frost"]
    )
    stove = h.device("Poêle", cellar)
    h.entity("climate", "poele", "off", stove, hvac_modes=["off", "heat"], temperature=20)
    h.entity("sensor", "poele_pellet_level", "60", stove, unit_of_measurement="%")
    h.entity("climate", "clim", "off", h.device("Clim", cellar), hvac_modes=["off", "cool", "heat"])
    found = discover_rooms(hass)
    room = found.rooms[0]
    assert room["dehumidifiers"] == [
        {
            "entity_id": "humidifier.deshumidificateur",
            "tank": "binary_sensor.deshumidificateur_tank_full",
            "night_mode": "sleep",
        }
    ]
    assert room["heating"] == [
        {"entity_id": "climate.poele", "stove": True, "pellets": "sensor.poele_pellet_level"},
        {"entity_id": "climate.radiateur", "comfort_preset": "comfort", "eco_preset": "eco", "frost_preset": "frost"},
    ]
    assert room["climate"] == "climate.clim"


async def test_covers(hass: HomeAssistant) -> None:
    """Shutters, blinds and awnings (garage doors and gates left out): the outdoor illuminance sensor on each, the wind
    one on the awnings, the presence one in a bedroom."""
    h = House(hass)
    bedroom, terrace, garage = h.area("Bedroom"), h.area("Terrace"), h.area("Garage")
    h.entity("sensor", "terrace_illuminance", "50000", area=terrace, device_class="illuminance")
    h.entity("sensor", "terrace_wind", "12", area=terrace, device_class="wind_speed")
    h.entity("cover", "bedroom_shutter", "open", area=bedroom, device_class="shutter")
    h.entity("cover", "bedroom_awning", "closed", area=bedroom, device_class="awning")
    h.entity("cover", "bedroom_damper", "open", area=bedroom, device_class="damper")
    h.entity("binary_sensor", "bedroom_occupancy", "off", area=bedroom, device_class="occupancy")
    h.entity("cover", "garage_door", "closed", area=garage, device_class="garage")
    found = discover_rooms(hass)
    assert [r["name"] for r in found.rooms] == ["Bedroom"]
    lux, presence = "sensor.terrace_illuminance", "binary_sensor.bedroom_occupancy"
    assert found.rooms[0]["covers"] == [
        {"entity_id": "cover.bedroom_awning", "illuminance": lux, "wind": "sensor.terrace_wind", "presence": presence},
        {"entity_id": "cover.bedroom_shutter", "illuminance": lux, "presence": presence},
    ]


async def test_covers_of_an_outdoor_area(hass: HomeAssistant) -> None:
    """An awning on a terrace: the outdoor place, and an annex room for the awning."""
    h = House(hass)
    terrace = h.area("Terrace")
    h.entity("sensor", "terrace_temperature", "25", area=terrace, device_class="temperature")
    h.entity("cover", "terrace_awning", "closed", area=terrace, device_class="awning")
    found = discover_rooms(hass)
    assert [p["name"] for p in found.outdoors] == ["Terrace"]
    assert found.rooms == [
        {"name": "Terrace", "area": terrace, "type": "annex", "covers": ["cover.terrace_awning"]},
    ]


async def test_voc_and_formaldehyde_sensors(hass: HomeAssistant) -> None:
    """A TVOC sensor (by device class) and a formaldehyde one (by name) are followed; the outdoor ones left out."""
    h = House(hass)
    study, attic, balcony = h.area("Study"), h.area("Attic"), h.area("Balcony")
    monitor = h.device("Air monitor", study)
    h.entity(
        "sensor",
        "study_tvoc",
        "120",
        monitor,
        device_class="volatile_organic_compounds",
        state_class="measurement",
        unit_of_measurement="ppb",
    )
    h.entity("sensor", "study_formaldehyde", "30", monitor)
    # An air quality monitor publishing an index only: still a TVOC sensor of its room.
    index = h.device("Air quality index", attic)
    h.entity(
        "sensor",
        "attic_voc_index",
        "3",
        index,
        device_class="volatile_organic_compounds_parts",
        state_class="measurement",
    )
    # Balcony: an outdoor place, its formaldehyde sensor says nothing about the air of a room.
    h.entity("sensor", "balcony_temperature", "9", area=balcony, device_class="temperature")
    h.entity("sensor", "balcony_formaldehyde", "5", area=balcony)
    found = discover_rooms(hass)
    rooms = {r["name"]: r for r in found.rooms}
    assert rooms["Study"]["tvoc"] == "sensor.study_tvoc"
    assert rooms["Study"]["hcho"] == "sensor.study_formaldehyde"
    assert rooms["Attic"]["tvoc"] == "sensor.attic_voc_index"
    assert [p["name"] for p in found.outdoors] == ["Balcony"]
    assert "hcho" not in found.outdoors[0]
