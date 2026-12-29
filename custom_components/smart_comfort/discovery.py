"""Discovery: rooms from the Home Assistant areas, with their sensors and devices.

Every area that is not outdoors and has something to follow (a comfort sensor, an air conditioner, a fan, a
purifier, a shutter or blind, or a dimmable light) becomes a room, with what it has: sensors, openings, devices,
lights (not the indicators of devices nor the floodlights of cameras; night lights set at night only). The others
(a hallway with only its door, a room with nothing) are left out, and so are the outdoor areas without a sensor.
Sensors and openings that belong to an air conditioner, fan or purifier are left out (internal
temperatures, filter states…), except the air sensors (PM2.5, PM10, air quality index), which measure the
room's air; the heating thermostats (a climate without cooling) are left out too.
The outdoor areas become outdoor places, with their temperature, air quality and noise sensors. Outdoor
sensors in no area (a module named outdoor, a city air quality index like Atmo France) go to the top-level
outdoor options; without any outdoor temperature, the weather entity gives it.
Devices get their night settings when they have a quiet preset or fan mode (sleep, silent…).

The result is merged into the options without replacing what is already set: missing sensors are
filled in, missing devices added, devices already there get the settings they don't have yet, rooms
of new areas appended. Nothing is saved here.
"""

from __future__ import annotations

import copy
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from . import const as k
from .config import slugify
from .displays import off_option

# Detection words are in slug form (ASCII, Serbian Cyrillic written in Latin) and found anywhere in the
# slug of a name, except the ones starting with "_": at the start of a word only ("_basta" is not in
# "sebastian"). en, fr, de, es, it, nl, pt, pl, sr.
# Words of outdoor areas and sensors.
OUTDOOR_WORDS = (
    "exterieur",
    "exterior",
    "outdoor",
    "outside",
    "dehors",
    "terrasse",
    "terrace",
    "terraza",
    "jardin",
    "garden",
    "garten",
    "balcon",
    "balcony",
    "balkon",
    "patio",
    "yard",
    "piscine",
    "pool",
    "aussen",
    "giardin",
    "terrazz",
    "_estern",
    "_tuin",
    "achtertuin",
    "voortuin",
    "zijtuin",
    "daktuin",
    "terras",
    "buiten",
    "jardim",
    "terraco",
    "varanda",
    "quintal",
    "ogrod",
    "_taras",
    "zewnatrz",
    "zewnetrz",
    "_basta",
    "terasa",
    "dvorist",
    "napolj",
    "spolj",
)
# Words of annex areas (cellar, garage, workshop, laundry, attic, boiler room…): discovery suggests the annex type
# for them, as it suggests the outdoor type from OUTDOOR_WORDS. Slug form (accents removed, lowercased); kept clear of
# the living-room names so a study or a bedroom is never taken for an annex.
ANNEX_WORDS = (
    # French.
    "cave",
    "cellier",
    "garage",
    "atelier",
    "buanderie",
    "grenier",
    "comble",
    "chaufferie",
    "debarras",
    "sous_sol",
    "remise",
    # English.
    "cellar",
    "basement",
    "workshop",
    "laundry",
    "attic",
    "boiler",
    "utility",
    "shed",
    # German.
    "keller",
    "werkstatt",
    "waschkuche",
    "dachboden",
    "heizraum",
    "abstellraum",
    "speicher",
    "hauswirtschaft",
    # Spanish.
    "sotano",
    "taller",
    "lavadero",
    "desvan",
    "trastero",
    "bodega",
    "caldera",
    # Italian.
    "cantina",
    "officina",
    "lavanderia",
    "soffitta",
    "sottotetto",
    "ripostiglio",
    "caldaia",
    # Dutch.
    "kelder",
    "werkplaats",
    "washok",
    "zolder",
    "berging",
    "bijkeuken",
    "stookruimte",
    # Portuguese.
    "adega",
    "garagem",
    "lavandaria",
    "sotao",
    "arrecadacao",
    # Polish.
    "piwnica",
    "garaz",
    "warsztat",
    "pralnia",
    "poddasze",
    "kotlownia",
)
# Air quality index sensors (an index, not a pollutant), and what is not the current outdoor air.
AIR_WORDS = (
    "air_quality",
    "qualite_de_l_air",
    "qualite_air",
    "qualite_globale",
    "luftqualitat",
    "calidad_del_aire",
    "qualita_dell_aria",
    "qualita_aria",
    "luchtkwaliteit",
    "qualidade_do_ar",
    "qualidade_ar",
    "jakosc_powietrza",
    "kvalitet_vazduha",
    "aqi",
)
NOT_AIR_WORDS = ("pollen", "j_1", "tomorrow", "demain", "forecast")
# Air quality services whose sensors of the aqi class are levels of one pollutant or pollen, not the overall index.
SUB_INDEX_PLATFORMS = ("atmofrance",)
PURIFIER_WORDS = ("purif", "luftreinig", "air_clean")
NATURAL_WORDS = ("natur",)
DIRECT_WORDS = ("direct", "straight", "standard", "normal")
AUTO_WORDS = ("auto",)
MANUAL_WORDS = ("manual", "manuel", "favorite", "favori", "manuell")
# Quiet presets and fan modes, for the night (most silent first).
QUIET_WORDS = ("sleep", "silent", "quiet", "night", "nuit", "nacht", "noche", "schlaf", "sommeil", "leise")
LOW_WORDS = ("low", "bas", "faible", "niedrig", "bajo", "min")
# Domains of the devices whose own sensors are not room sensors.
# What makes a room worth following: a comfort sensor or a device (openings alone are not enough).
TRACKED = (
    k.CONF_TEMPERATURE,
    k.CONF_CO2,
    k.CONF_TVOC,
    k.CONF_HCHO,
    k.CONF_HUMIDITY,
    k.CONF_NOISE,
    k.CONF_PM25,
    k.CONF_PM10,
    k.CONF_AIR_QUALITY,
    k.CONF_CLIMATE,
    k.CONF_FANS,
    k.CONF_PURIFIERS,
    k.CONF_DEHUMIDIFIERS,
    k.CONF_HEATING,
    k.CONF_COVERS,
    k.CONF_LIGHTS,
)
# Presence of someone in a bedroom (its covers don't move then).
PRESENCE_CLASSES = ("occupancy", "presence")
# A dehumidifier's water tank sensor, a stove and its pellet level (several languages, accents removed).
TANK_WORDS = ("tank", "bucket", "reservoir", "_bac", "wassertank", "deposito", "serbatoio", "full", "plein", "voll")
DEHUMIDIFIER_WORDS = ("dehumid", "deshumid", "entfeucht", "deumid", "ontvocht", "osusz", "odvlh", "avfukt", "affugt")
STOVE_WORDS = ("stove", "poele", "pellet", "granul", "insert", "ofen", "estufa", "stufa", "kachel", "kamin", "piec")
PELLET_WORDS = ("pellet", "granul", "fuel", "combustible", "brennstoff", "hopper", "tremie")
# Formaldehyde sensors, which Home Assistant has no device class for: found by name (accents removed).
HCHO_WORDS = ("formaldehyde", "formaldehyd", "formaldehido", "hcho", "ch2o", "methanal")
# Indoor air sensors of a room by device class (every one found: the worst counts), a purifier's too.
INDOOR_AIR = ((k.CONF_PM25, "pm25"), (k.CONF_PM10, "pm10"))
# Indicator lights and displays of the devices (slug form).
DISPLAY_WORDS = (
    "indicator",
    "voyant",
    "display",
    "ecran",
    "screen",
    "brightness",
    "luminosite",
    "helligkeit",
    "anzeige",
    "pantalla",
    "brillo",
    "scherm",
    "luminosita",
    "helderheid",
    "_ecra",
    "brilho",
    "wyswietlacz",
    "jasnosc",
    "ekran",
    "indikator",
    "wskaznik",
)
# Bedrooms: a quiet morning for their lights.
BEDROOM_WORDS = (
    "chambre",
    "bedroom",
    "schlafzimmer",
    "kinderzimmer",
    "dormitorio",
    "habitacion",
    "nursery",
    "camera_da_letto",
    "camera_matrimoniale",
    "camera_ospiti",
    "camera_degli_ospiti",
    "cameretta",
    "_camera_di_",
    "_camera_dei_",
    "_camera_del_",
    "_camera_della_",
    "_camera_degli_",
    "_camera_bambin",
    "_camera_figli",
    "slaapkamer",
    "kinderkamer",
    "_quarto",
    "sypialni",
    "pokoj_dzieci",
    "spavac",
    "spavaonic",
    "decja_soba",
)
# Not a bedroom: a "quarto de banho" is a bathroom.
NOT_BEDROOM_WORDS = ("banho",)
# Night lights: only set in the night hours.
NIGHT_LIGHT_WORDS = (
    "veilleuse",
    "night_light",
    "nightlight",
    "nachtlicht",
    "luz_nocturna",
    "luz_de_noche",
    "luce_notturna",
    "nachtlamp",
    "luz_de_presenca",
    "luz_noturna",
    "lampka_nocna",
    "nocna_lampka",
    "nocno_svetlo",
    "nocna_lampa",
)
# Lights that are not lamps: the indicator of a device, the floodlight of a camera.
NOT_LAMP_WORDS = (
    "indicator",
    "voyant",
    "floodlight",
    "projecteur",
    "status_light",
    "led_indicator",
    "indikator",
    "wskaznik",
)
# Integrations of machines whose temperatures are not the room's (NAS, boxes, servers, UPS, printers…).
EQUIPMENT_PLATFORMS = frozenset(
    {
        "ugreen",
        "synology_dsm",
        "qnap",
        "qnap_qsw",
        "truenas",
        "unraid",
        "freebox",
        "livebox",
        "bbox",
        "sfr_box",
        "fritz",
        "fritzbox_callmonitor",
        "netgear",
        "unifi",
        "tplink_omada",
        "systemmonitor",
        "glances",
        "proxmoxve",
        "hddtemp",
        "nut",
        "apcupsd",
        "octoprint",
        "ipp",
        "hpprinter",
        "brother",
        "snmp",
        "esxi_stats",
        "frigate",
    }
)
# Words (whole words of the entity id or name) of machine and appliance temperatures.
EQUIPMENT_WORDS = frozenset(
    {
        "cpu",
        "gpu",
        "soc",
        "chipset",
        "motherboard",
        "processor",
        "processeur",
        "disk",
        "disque",
        "hdd",
        "ssd",
        "nvme",
        "nas",
        "server",
        "serveur",
        "router",
        "routeur",
        "freebox",
        "livebox",
        "bbox",
        "modem",
        "switch",
        "printer",
        "imprimante",
        "ups",
        "onduleur",
        "inverter",
        "battery",
        "batterie",
        "coil",
        "pipe",
        "discharge",
        "compressor",
        "compresseur",
        "boiler",
        "chaudiere",
        "fridge",
        "refrigerator",
        "refrigerateur",
        "frigo",
        "freezer",
        "congelateur",
        "oven",
        "four",
        # Countertop appliances: an air fryer, a kettle or a coffee machine reads its own heat, not the room's.
        "fryer",
        "airfryer",
        "friteuse",
        "kettle",
        "bouilloire",
        "coffee",
        "cafetiere",
        "multicooker",
        "sousvide",
        "fritteuse",
        "wasserkocher",
        "kaffeemaschine",
        "freidora",
        "hervidor",
        "cafetera",
        "friggitrice",
        "bollitore",
        "waterkoker",
        "fritadeira",
        "chaleira",
        "frytkownica",
        "czajnik",
        "aquarium",
        "probe",
        "nvr",
        # it, nl, pt, pl, sr. Not "camera" (an Italian bedroom): a camera is told by its device.
        "stampante",
        "frigorifero",
        "congelatore",
        "forno",
        "caldaia",
        "batteria",
        "compressore",
        "koelkast",
        "vriezer",
        "diepvries",
        "omvormer",
        "accu",
        "impressora",
        "frigorifico",
        "congelador",
        "caldeira",
        "bateria",
        "drukarka",
        "lodowka",
        "zamrazarka",
        "piekarnik",
        "kociol",
        "falownik",
        "akumulator",
        "stampac",
        "frizider",
        "zamrzivac",
        "rerna",
        "bojler",
        "kotao",
        "baterija",
    }
)
# Domains of the devices whose own sensors are not the room's (a camera's temperature is the camera's).
BUSY_DOMAINS = {"climate", "fan", "humidifier", "water_heater", "vacuum", "camera"}
OPENING_CLASSES = {"window", "door", "opening"}
# An air device's internal readings (its coil, its tank…), not the room's air: left out of the ambient fallback.
# Stems in the supported languages (the names follow Home Assistant's language); "_eau" at a word start only, so
# that "bureau" doesn't match.
NOT_AMBIENT_WORDS = (
    "intern",  # internal, interne
    "coil",
    "serpentin",
    "outlet",
    "inlet",
    "sortie",
    "water",
    "wasser",
    "_eau",
    "agua",
    "acqua",
    "tank",
    "reservoir",
    "evapor",  # evaporator, évaporateur, evaporador
    "verdampf",
    "condens",  # condenser, condenseur
    "kondens",
)

# Integrations of kitchen and laundry appliances: their doors, lights and fans (a hood's extractor) are the
# appliance's, not the room's openings, lamps and fans.
APPLIANCE_PLATFORMS = frozenset(
    {
        "home_connect",
        "homeconnect_local",
        "homeconnect_ws",
        "miele",
        "smartthinq_sensors",
        "lg_thinq",
        "samsungce",
    }
)
# Whole words (of the entity id, the device name or its model) of an appliance.
APPLIANCE_WORDS = frozenset(
    {
        # en
        "fridge",
        "refrigerator",
        "freezer",
        "dishwasher",
        "oven",
        "hood",
        "range",
        "rangehood",
        "cooktop",
        "stove",
        "washer",
        "washing",
        "dryer",
        "microwave",
        "cooker",
        "fryer",
        "airfryer",
        # fr
        "refrigerateur",
        "frigo",
        "congelateur",
        "vaisselle",
        "lave",
        "four",
        "hotte",
        "linge",
        "seche",
        "cuisiniere",
        "friteuse",
        # de
        "kuhlschrank",
        "gefrierschrank",
        "gefrier",
        "geschirrspuler",
        "geschirr",
        "backofen",
        "dunstabzug",
        "dunstabzugshaube",
        "waschmaschine",
        "wasche",
        "trockner",
        "herd",
        "kochfeld",
        # es
        "nevera",
        "frigorifico",
        "congelador",
        "lavavajillas",
        "horno",
        "campana",
        "lavadora",
        "secadora",
        "vitroceramica",
        # it
        "frigorifero",
        "congelatore",
        "lavastoviglie",
        "forno",
        "cappa",
        "lavatrice",
        "asciugatrice",
        # nl
        "koelkast",
        "vriezer",
        "diepvries",
        "vaatwasser",
        "afzuigkap",
        "wasmachine",
        "droger",
        "kookplaat",
        "fornuis",
        # pt
        "exaustor",
        "maquina",
        "loica",
    }
)
# Substrings of the program / operation-state entity an appliance exposes: a device with one is an appliance,
# whatever its integration (platform-independent signal, as the issue suggests).
PROGRAM_WORDS = ("program", "operation_state", "programme")


# Serbian Cyrillic in Latin (đ has no ASCII decomposition: written dj), and the German ß written ss.
CYRILLIC = str.maketrans(
    {
        **dict(zip("абвгдежзијклмнопрстћуфхцчш", "abvgdežzijklmnoprstćufhcčš", strict=True)),
        "ђ": "dj",
        "љ": "lj",
        "њ": "nj",
        "џ": "dž",
        "đ": "dj",
        "ß": "ss",
    }
)


def _device_model(devices: dr.DeviceRegistry, device: dr.DeviceEntry | dr.ChildDeviceEntry) -> str | None:
    """The model of a device; a sub-device has none, its parent's stands for it."""
    if isinstance(device, dr.DeviceEntry):
        return device.model
    parent = devices.async_get(device.parent_device_id)
    return parent.model if isinstance(parent, dr.DeviceEntry) else None


def _slug(text: str) -> str:
    """The slug of a name, Serbian Cyrillic included ("Спаваћа соба" -> "spavaca_soba")."""
    ascii_text = unicodedata.normalize("NFKD", text.lower().translate(CYRILLIC)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", ascii_text).strip("_")


def _equipment(e: _Entity) -> bool:
    """A sensor of a machine (NAS, box, server, printer, fridge…), not of the air around it."""
    if e.platform in EQUIPMENT_PLATFORMS:
        return True
    tokens = set(_slug(f"{e.entity_id} {e.name}").split("_"))
    return bool(tokens & EQUIPMENT_WORDS)


def _is_appliance_entity(e: _Entity) -> bool:
    """This entity itself names an appliance (its id, device name or model), or comes from an appliance integration."""
    if e.platform in APPLIANCE_PLATFORMS:
        return True
    tokens = set(_slug(f"{e.entity_id} {e.name}").split("_"))
    return bool(tokens & APPLIANCE_WORDS)


def _appliance(e: _Entity, by_device: dict[str, list[_Entity]]) -> bool:
    """An appliance's own door, light or fan: an appliance integration, an appliance name, or a device that
    also exposes a program / operation-state entity (so Home Connect, Miele, LG… are caught by platform and
    anything with a program is caught whatever its integration)."""
    if _is_appliance_entity(e):
        return True
    for sibling in by_device.get(e.device_id or "", []):
        if _is_appliance_entity(sibling):
            return True
        if _has(sibling.entity_id, PROGRAM_WORDS) or _has(sibling.name, PROGRAM_WORDS):
            return True
    return False


def _has(text: str, words: tuple[str, ...]) -> bool:
    slug = "_" + _slug(text)
    return any(w in slug for w in words)


def _bedroom(area: _Area) -> bool:
    text = f"{area.name} {area.area_id}"
    # An area named just "Camera" is an Italian bedroom (a camera is told by its device, never by an area).
    if _slug(area.name) == "camera":
        return True
    return _has(text, BEDROOM_WORDS) and not _has(text, NOT_BEDROOM_WORDS)


def _pick(values: list[str], words: tuple[str, ...]) -> str | None:
    return next((v for v in values if _has(v, words)), None)


@dataclass
class _Entity:
    entity_id: str
    domain: str
    name: str
    device_id: str | None
    device_class: str | None
    attributes: dict[str, Any]
    platform: str = ""


@dataclass
class _Area:
    area_id: str
    name: str
    entities: list[_Entity] = field(default_factory=list)


@dataclass
class Found:
    """What the discovery found: rooms, outdoor places, and outdoor sensors in no area."""

    rooms: list[dict[str, Any]] = field(default_factory=list)
    outdoors: list[dict[str, Any]] = field(default_factory=list)
    outdoor: list[str] = field(default_factory=list)
    outdoor_noise: list[str] = field(default_factory=list)
    outdoor_air: list[str] = field(default_factory=list)


@dataclass
class Report:
    added: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    outdoors_added: list[str] = field(default_factory=list)
    outdoors_updated: list[str] = field(default_factory=list)
    # Outdoor sensors in no area added to the top-level options.
    outdoor: list[str] = field(default_factory=list)
    outdoor_noise: list[str] = field(default_factory=list)
    outdoor_air: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, list[str]]:
        return {
            "added": self.added,
            "updated": self.updated,
            "outdoors_added": self.outdoors_added,
            "outdoors_updated": self.outdoors_updated,
            "outdoor": self.outdoor,
            "outdoor_noise": self.outdoor_noise,
            "outdoor_air": self.outdoor_air,
        }


def _collect(
    hass: HomeAssistant,
) -> tuple[list[_Area], list[_Entity], dict[str, set[str]], dict[str, list[_Entity]]]:
    """Areas with their entities, the entities in no area, the domains and the entities of each device."""
    areas = {a.id: _Area(a.id, a.name) for a in ar.async_get(hass).async_list_areas()}
    devices = dr.async_get(hass)
    device_domains: dict[str, set[str]] = {}
    by_device: dict[str, list[_Entity]] = {}
    unassigned: list[_Entity] = []
    for entry in er.async_get(hass).entities.values():
        if entry.disabled_by or entry.hidden_by:
            continue
        # Settings of a device (its display…): only among its entities, not in the room.
        setting = entry.entity_category is not None
        if setting and not (entry.device_id and entry.domain in k.DISPLAY_DOMAINS):
            continue
        device = devices.async_get(entry.device_id) if entry.device_id else None
        state = hass.states.get(entry.entity_id)
        attributes = dict(state.attributes) if state else {}
        name = (state.name if state else None) or entry.name or entry.original_name or entry.entity_id
        if device is not None:
            name = f"{name} {device.name_by_user or device.name or ''} {_device_model(devices, device) or ''}"
        ent = _Entity(
            entry.entity_id,
            entry.domain,
            name,
            entry.device_id,
            attributes.get("device_class") or entry.device_class or entry.original_device_class,
            attributes,
            entry.platform,
        )
        if entry.device_id:
            by_device.setdefault(entry.device_id, []).append(ent)
            if setting:
                continue
            device_domains.setdefault(entry.device_id, set()).add(entry.domain)
        area_id = entry.area_id or (device.area_id if device else None)
        if area_id in areas:
            areas[area_id].entities.append(ent)
        elif area_id is None:
            unassigned.append(ent)
    return list(areas.values()), unassigned, device_domains, by_device


def _best(candidates: list[_Entity], by_device: dict[str, list[_Entity]]) -> str | None:
    """The sensor of a room: from a device that also measures other things (a weather station…)."""

    def score(e: _Entity) -> tuple[int, int, str]:
        siblings = {s.device_class for s in by_device.get(e.device_id or "", [])}
        related = len(siblings & {"temperature", "humidity", "carbon_dioxide", "volatile_organic_compounds"})
        return (related, 1 if e.attributes.get("state_class") == "measurement" else 0, e.entity_id)

    if not candidates:
        return None
    best = max(candidates, key=score)
    return best.entity_id


def _ambient(
    area: _Area, device_class: str, device_domains: dict[str, set[str]], by_device: dict[str, list[_Entity]]
) -> str | None:
    """Fallback room sensor from a (de)humidifier or purifier (then, last, an air conditioner) when the area has
    no standalone one: these do measure the room's air. Their internal readings (coil, tank…) are left out."""

    def rank(e: _Entity) -> int | None:
        domains = device_domains.get(e.device_id or "", set())
        if "humidifier" in domains:
            return 0
        if "fan" in domains and _is_purifier(e, by_device):
            return 1
        if "climate" in domains:
            return 2
        return None

    candidates = []
    for e in area.entities:
        if e.domain != "sensor" or e.device_class != device_class or _equipment(e):
            continue
        if _has(e.name, OUTDOOR_WORDS) or _has(e.entity_id, OUTDOOR_WORDS):
            continue
        if _has(e.name, NOT_AMBIENT_WORDS) or _has(e.entity_id, NOT_AMBIENT_WORDS):
            continue
        if (priority := rank(e)) is not None:
            candidates.append((priority, e.entity_id))
    return min(candidates)[1] if candidates else None


def _display(entity: _Entity, by_device: dict[str, list[_Entity]], used: set[str]) -> str | None:
    """The indicator light or display of a device: an on/off light, a switch, a brightness or a select."""
    for sibling in sorted(by_device.get(entity.device_id or "", []), key=lambda e: e.entity_id):
        if sibling.domain not in k.DISPLAY_DOMAINS or sibling.entity_id in used:
            continue
        if not (_has(sibling.entity_id, DISPLAY_WORDS) or _has(sibling.name, DISPLAY_WORDS)):
            continue
        attributes = sibling.attributes
        if sibling.domain == "light" and set(attributes.get("supported_color_modes") or ["onoff"]) != {"onoff"}:
            continue
        if sibling.domain == "select" and off_option(list(attributes.get("options") or [])) is None:
            continue
        return sibling.entity_id
    return None


def _with_display(
    item: str | dict[str, Any], entity: _Entity, by_device: dict[str, list[_Entity]]
) -> str | dict[str, Any]:
    used = {item.get(k.CONF_MODE_SELECT)} if isinstance(item, dict) else set()
    if (display := _display(entity, by_device, {u for u in used if u})) is None:
        return item
    found = item if isinstance(item, dict) else {k.CONF_ENTITY_ID: item}
    return {**found, k.CONF_DISPLAY: display}


def _fan(entity: _Entity) -> str | dict[str, Any]:
    presets = list(entity.attributes.get("preset_modes") or [])
    item: dict[str, Any] = {k.CONF_ENTITY_ID: entity.entity_id}
    if natural := _pick(presets, NATURAL_WORDS):
        item[k.CONF_PRESET] = natural
        item[k.CONF_OFF_PRESET] = natural
    if direct := _pick(presets, DIRECT_WORDS):
        item[k.CONF_OPEN_PRESET] = direct
    if quiet := _pick(presets, QUIET_WORDS):
        item[k.CONF_NIGHT_PRESET] = quiet
    return item if len(item) > 1 else entity.entity_id


def _purifier(entity: _Entity, by_device: dict[str, list[_Entity]]) -> str | dict[str, Any]:
    item: dict[str, Any] = {k.CONF_ENTITY_ID: entity.entity_id}
    for sibling in by_device.get(entity.device_id or "", []):
        if sibling.domain != "select":
            continue
        options = list(sibling.attributes.get("options") or [])
        auto, manual = _pick(options, AUTO_WORDS), _pick(options, MANUAL_WORDS)
        if auto and manual:
            item.update({k.CONF_MODE_SELECT: sibling.entity_id, k.CONF_OPEN_MODE: manual, k.CONF_CLOSED_MODE: auto})
            break
    else:
        presets = list(entity.attributes.get("preset_modes") or [])
        if (auto := _pick(presets, AUTO_WORDS)) and (manual := _pick(presets, MANUAL_WORDS)):
            item.update({k.CONF_OPEN_PRESET: manual, k.CONF_CLOSED_PRESET: auto})
    if quiet := _pick(list(entity.attributes.get("preset_modes") or []), QUIET_WORDS):
        item[k.CONF_NIGHT_PRESET] = quiet
    return item if len(item) > 1 else entity.entity_id


def _climate(entity: _Entity) -> str | dict[str, Any]:
    """An air conditioner, with its quietest fan mode for the night."""
    modes = list(entity.attributes.get("fan_modes") or [])
    quiet = _pick(modes, QUIET_WORDS) or _pick(modes, LOW_WORDS)
    return {k.CONF_ENTITY_ID: entity.entity_id, k.CONF_NIGHT_FAN_MODE: quiet} if quiet else entity.entity_id


def _is_dehumidifier(entity: _Entity) -> bool:
    """A humidifier entity that dries: its device class, else its name."""
    if (entity.device_class or entity.attributes.get("device_class")) == "dehumidifier":
        return True
    return _has(entity.name, DEHUMIDIFIER_WORDS) or _has(entity.entity_id, DEHUMIDIFIER_WORDS)


def _dehumidifier(entity: _Entity, by_device: dict[str, list[_Entity]]) -> str | dict[str, Any]:
    """A dehumidifier, with its water tank sensor and its quietest mode for the night."""
    item: dict[str, Any] = {k.CONF_ENTITY_ID: entity.entity_id}
    for sibling in sorted(by_device.get(entity.device_id or "", []), key=lambda e: e.entity_id):
        if sibling.domain == "binary_sensor" and (
            _has(sibling.entity_id, TANK_WORDS) or _has(sibling.name, TANK_WORDS)
        ):
            item[k.CONF_TANK] = sibling.entity_id
            break
    modes = list(entity.attributes.get("available_modes") or [])
    if quiet := _pick(modes, QUIET_WORDS):
        item[k.CONF_NIGHT_MODE] = quiet
    return _with_display(item if len(item) > 1 else entity.entity_id, entity, by_device)


def _heater(entity: _Entity, by_device: dict[str, list[_Entity]]) -> str | dict[str, Any]:
    """A heater: a pellet stove (with its pellet level), or a radiator with the presets of its modes."""
    item: dict[str, Any] = {k.CONF_ENTITY_ID: entity.entity_id}
    presets = list(entity.attributes.get("preset_modes") or [])
    device_names = " ".join(e.name for e in by_device.get(entity.device_id or "", []))
    if _has(entity.name, STOVE_WORDS) or _has(entity.entity_id, STOVE_WORDS) or _has(device_names, STOVE_WORDS):
        item[k.CONF_STOVE] = True
        for sibling in sorted(by_device.get(entity.device_id or "", []), key=lambda e: e.entity_id):
            if (
                sibling.domain == "sensor"
                and sibling.attributes.get("unit_of_measurement") == "%"
                and (_has(sibling.entity_id, PELLET_WORDS) or _has(sibling.name, PELLET_WORDS))
            ):
                item[k.CONF_PELLETS] = sibling.entity_id
                break
    elif "heat" not in (entity.attributes.get("hvac_modes") or []) or not entity.attributes.get("temperature"):
        # No setpoint (pilot wire): its presets stand for the modes.
        for key, words in (
            (k.CONF_COMFORT_PRESET, ("comfort", "confort", "komfort")),
            (k.CONF_ECO_PRESET, ("eco",)),
            (k.CONF_FROST_PRESET, ("frost", "hors_gel", "antigel", "frostschutz")),
        ):
            if found := _pick(presets, words):
                item[key] = found
    return _with_display(item if len(item) > 1 else entity.entity_id, entity, by_device)


def _is_purifier(entity: _Entity, by_device: dict[str, list[_Entity]]) -> bool:
    if _has(entity.name, PURIFIER_WORDS) or _has(entity.entity_id, PURIFIER_WORDS):
        return True
    siblings = by_device.get(entity.device_id or "", [])
    return any(s.device_class in ("pm25", "aqi", "pm10") for s in siblings)


def _is_lamp(e: _Entity, device_domains: dict[str, set[str]]) -> bool:
    """A dimmable lamp: not on/off only, not a device's indicator or a camera's floodlight."""
    if "camera" in device_domains.get(e.device_id or "", set()) or e.platform in EQUIPMENT_PLATFORMS:
        return False
    if _has(e.entity_id, NOT_LAMP_WORDS) or _has(e.name, NOT_LAMP_WORDS):
        return False
    modes = set(e.attributes.get("supported_color_modes") or [])
    return bool(modes - {"onoff"})


def _light(e: _Entity) -> str | dict[str, Any]:
    if _has(e.entity_id, NIGHT_LIGHT_WORDS) or _has(e.name, NIGHT_LIGHT_WORDS):
        return {k.CONF_ENTITY_ID: e.entity_id, k.CONF_NIGHT_ONLY: True}
    return e.entity_id


def _is_air(e: _Entity, outdoor: bool = False) -> bool:
    """An air quality index sensor (in no area: a city one, like Atmo France, not a forecast nor pollen)."""
    if outdoor:
        # In no area: only the integrations of outdoor air quality (a city index), not any "air quality".
        if e.platform not in k.AIR_PLATFORMS or _has(e.entity_id, NOT_AIR_WORDS) or _has(e.name, NOT_AIR_WORDS):
            return False
        # Atmo France gives the aqi class to the level of each pollutant and pollen: only its overall index, by name.
        if e.device_class == "aqi" and e.platform not in SUB_INDEX_PLATFORMS:
            return True
    elif e.device_class == "aqi":
        return True
    if not _has(e.name, AIR_WORDS) and not _has(e.entity_id, AIR_WORDS):
        return False
    return not _has(e.entity_id, NOT_AIR_WORDS)


def _cover_class(e: _Entity) -> str | None:
    return e.device_class or e.attributes.get("device_class")


def _outdoor_sensor(areas: list[_Area], unassigned: list[_Entity], device_class: str) -> str | None:
    """The first outdoor sensor of that class: in an outdoor area, else in no area and named outdoor."""
    for area in sorted(areas, key=lambda a: a.name.casefold()):
        outdoor = _has(area.name, OUTDOOR_WORDS) or _has(area.area_id, OUTDOOR_WORDS)
        found = sorted(e.entity_id for e in area.entities if e.domain == "sensor" and e.device_class == device_class)
        if outdoor and found:
            return found[0]
    named = [
        e.entity_id
        for e in unassigned
        if e.domain == "sensor"
        and e.device_class == device_class
        and (_has(e.name, OUTDOOR_WORDS) or _has(e.entity_id, OUTDOOR_WORDS))
    ]
    return min(named, default=None)


def _covers(area: _Area, illuminance: str | None, wind: str | None) -> list[str | dict[str, Any]]:
    """Shutters, blinds, curtains and awnings (garage doors, gates and doors left out): with the outdoor illuminance
    sensor, the wind one for an awning, the presence one in a bedroom."""
    presence = None
    if _bedroom(area):
        presence = min(
            (e.entity_id for e in area.entities if e.domain == "binary_sensor" and e.device_class in PRESENCE_CLASSES),
            default=None,
        )
    out: list[str | dict[str, Any]] = []
    for e in sorted(area.entities, key=lambda e: e.entity_id):
        if e.domain != "cover" or (cls := _cover_class(e)) not in k.COVER_CLASSES:
            continue
        item: dict[str, Any] = {k.CONF_ENTITY_ID: e.entity_id}
        if illuminance:
            item[k.CONF_ILLUMINANCE] = illuminance
        if wind and cls == "awning":
            item[k.CONF_WIND] = wind
        if presence:
            item[k.CONF_PRESENCE] = presence
        out.append(item if len(item) > 1 else e.entity_id)
    return out


def discover_rooms(hass: HomeAssistant) -> Found:
    """Rooms and outdoor places found in the areas, and the outdoor sensors in no area."""
    areas, unassigned, device_domains, by_device = _collect(hass)

    def busy(e: _Entity) -> bool:
        return bool(e.device_id) and bool(device_domains.get(e.device_id, set()) & BUSY_DOMAINS)

    outdoor_lux = _outdoor_sensor(areas, unassigned, "illuminance")
    outdoor_wind = _outdoor_sensor(areas, unassigned, "wind_speed")

    found = Found()
    rooms = found.rooms
    # Sensors in no area: an outdoor module named so, a city air quality index.
    for e in sorted(unassigned, key=lambda e: e.entity_id):
        if e.domain != "sensor" or busy(e) or _equipment(e):
            continue
        if _is_air(e, outdoor=True):
            found.outdoor_air.append(e.entity_id)
        elif _has(e.name, OUTDOOR_WORDS) or _has(e.entity_id, OUTDOOR_WORDS):
            if e.device_class == "temperature":
                found.outdoor.append(e.entity_id)
            elif e.device_class == "sound_pressure":
                found.outdoor_noise.append(e.entity_id)
    for area in sorted(areas, key=lambda a: a.name.casefold()):
        # An appliance's sensors (an oven's cavity, an air fryer's basket…) read the appliance, not the room's air.
        sensors = [
            e
            for e in area.entities
            if e.domain == "sensor" and not busy(e) and not _equipment(e) and not _appliance(e, by_device)
        ]
        temps = [e for e in sensors if e.device_class == "temperature"]
        if _has(area.name, OUTDOOR_WORDS) or _has(area.area_id, OUTDOOR_WORDS):
            place: dict[str, Any] = {k.CONF_NAME: area.name, k.CONF_AREA: area.area_id}
            for key, items in (
                (k.CONF_TEMPERATURE, temps),
                (k.CONF_AIR_QUALITY, [e for e in sensors if _is_air(e)]),
                (k.CONF_NOISE, [e for e in sensors if e.device_class == "sound_pressure"]),
                (k.CONF_HUMIDITY, [e for e in sensors if e.device_class == "humidity"]),
            ):
                if items:
                    place[key] = sorted(e.entity_id for e in items)
            if len(place) > 2:  # Not without a sensor.
                found.outdoors.append(place)
            if covers := _covers(area, outdoor_lux, outdoor_wind):
                # The awning or pergola blinds of a terrace: a room of their own (an annex: no comfort score, no
                # comfort alert), since an outdoor place drives no device.
                rooms.append(
                    {
                        k.CONF_NAME: area.name,
                        k.CONF_AREA: area.area_id,
                        k.CONF_TYPE: k.ROOM_TYPE_ANNEX,
                        k.CONF_COVERS: covers,
                    }
                )
            continue
        indoor = [e for e in temps if not _has(e.name, OUTDOOR_WORDS) and not _has(e.entity_id, OUTDOOR_WORDS)]
        room: dict[str, Any] = {k.CONF_NAME: area.name, k.CONF_AREA: area.area_id}
        for key, device_class, pool in (
            (k.CONF_TEMPERATURE, "temperature", indoor),
            (k.CONF_CO2, "carbon_dioxide", sensors),
            (k.CONF_HUMIDITY, "humidity", sensors),
            (k.CONF_NOISE, "sound_pressure", sensors),
        ):
            candidates = [e for e in pool if e.device_class == device_class and not _has(e.name, OUTDOOR_WORDS)]
            best = _best(candidates, by_device)
            # No standalone sensor: fall back to a (de)humidifier's or purifier's ambient reading.
            if best is None and device_class in ("temperature", "humidity"):
                best = _ambient(area, device_class, device_domains, by_device)
            if best is not None:
                room[key] = best
        # VOC and formaldehyde: a device class for the VOC sensors, none for the formaldehyde (found by name).
        for key, classes, words in (
            (k.CONF_TVOC, ("volatile_organic_compounds", "volatile_organic_compounds_parts"), None),
            (k.CONF_HCHO, (), HCHO_WORDS),
        ):
            candidates = [
                e
                for e in sensors
                if not _has(e.name, OUTDOOR_WORDS)
                and not _has(e.entity_id, OUTDOOR_WORDS)
                and (e.device_class in classes or (words is not None and _has(f"{e.name} {e.entity_id}", words)))
            ]
            if best := _best(candidates, by_device):
                room[key] = best
        # The air sensors of the purifiers (and air conditioners) are the room's air: kept, unlike their others.
        air = [
            e
            for e in area.entities
            if e.domain == "sensor"
            and not _equipment(e)
            and not _has(e.name, OUTDOOR_WORDS)
            and not _has(e.entity_id, OUTDOOR_WORDS)
        ]
        for key, device_class in INDOOR_AIR:
            if found_air := sorted(e.entity_id for e in air if e.device_class == device_class):
                room[key] = found_air
        if found_index := sorted(e.entity_id for e in air if e.device_class not in ("pm25", "pm10") and _is_air(e)):
            room[k.CONF_AIR_QUALITY] = found_index
        openings = sorted(
            e.entity_id
            for e in area.entities
            if e.domain == "binary_sensor"
            and e.device_class in OPENING_CLASSES
            and not busy(e)
            and not _appliance(e, by_device)
        )
        if openings:
            room[k.CONF_OPENINGS] = openings
        # Not a bedroom: a bedroom under the roof ("Chambre sous les combles") is lived in.
        if (_has(area.name, ANNEX_WORDS) or _has(area.area_id, ANNEX_WORDS)) and not _bedroom(area):
            room[k.CONF_TYPE] = k.ROOM_TYPE_ANNEX
        coolers = [
            e for e in area.entities if e.domain == "climate" and "cool" in (e.attributes.get("hvac_modes") or [])
        ]
        if coolers:
            found_coolers = [
                _with_display(_climate(e), e, by_device) for e in sorted(coolers, key=lambda e: e.entity_id)
            ]
            room[k.CONF_CLIMATE] = found_coolers[0] if len(found_coolers) == 1 else found_coolers
        fans, purifiers = [], []
        for e in sorted((e for e in area.entities if e.domain == "fan"), key=lambda e: e.entity_id):
            if "climate" in device_domains.get(e.device_id or "", set()):
                continue  # The fan of an air conditioner.
            if "humidifier" in device_domains.get(e.device_id or "", set()) and not _is_purifier(e, by_device):
                continue  # The blower of a (de)humidifier, not a comfort fan (a purifier that humidifies stays).
            if _appliance(e, by_device):
                continue  # The extractor of a range hood, not a comfort fan.
            if _is_purifier(e, by_device):
                purifiers.append(_with_display(_purifier(e, by_device), e, by_device))
            else:
                fans.append(_with_display(_fan(e), e, by_device))
        dehumidifiers = [
            _dehumidifier(e, by_device)
            for e in sorted(area.entities, key=lambda e: e.entity_id)
            if e.domain == "humidifier" and _is_dehumidifier(e)
        ]
        if dehumidifiers:
            room[k.CONF_DEHUMIDIFIERS] = dehumidifiers
        # Heaters: climate entities that heat but don't cool (thermostats, pilot wire radiators, stoves).
        heaters = [
            _heater(e, by_device)
            for e in sorted(area.entities, key=lambda e: e.entity_id)
            if e.domain == "climate"
            and "cool" not in (modes := e.attributes.get("hvac_modes") or [])
            and ("heat" in modes or e.attributes.get("preset_modes"))
        ]
        if heaters:
            room[k.CONF_HEATING] = heaters
        if fans:
            room[k.CONF_FANS] = fans
        if purifiers:
            room[k.CONF_PURIFIERS] = purifiers
        if covers := _covers(area, outdoor_lux, outdoor_wind):
            room[k.CONF_COVERS] = covers
        lights = [
            e
            for e in area.entities
            if e.domain == "light" and not busy(e) and _is_lamp(e, device_domains) and not _appliance(e, by_device)
        ]
        # A light group in the room stands for its members.
        members = {m for e in lights for m in (e.attributes.get("entity_id") or [])}
        if found_lights := [_light(e) for e in sorted(lights, key=lambda e: e.entity_id) if e.entity_id not in members]:
            room[k.CONF_LIGHTS] = found_lights
            if _bedroom(area):
                # Bedrooms: dimmer lights in the morning (their naps are set by hand).
                room[k.CONF_LIGHTING] = {k.CONF_QUIET_MORNING: True}
        if any(key in room for key in TRACKED):
            rooms.append(room)
    if not found.outdoor and not any(p.get(k.CONF_TEMPERATURE) for p in found.outdoors):
        # No outdoor temperature sensor: the weather entity's.
        found.outdoor = sorted(s.entity_id for s in hass.states.async_all("weather"))[:1]
    return found


def _item_id(item: Any) -> str:
    return item if isinstance(item, str) else str(item.get(k.CONF_ENTITY_ID))


def _complete(current: Any, new: Any) -> tuple[Any, bool]:
    """A device item completed with the settings found that it doesn't have yet (its own ones kept)."""
    if not isinstance(new, dict):
        return current, False
    item = {k.CONF_ENTITY_ID: current} if isinstance(current, str) else dict(current)
    missing = {key: value for key, value in new.items() if key not in item}
    if not missing:
        return current, False
    return {**item, **missing}, True


def merge(options: dict[str, Any], found: Found) -> tuple[dict[str, Any], Report]:
    """Options with what was discovered: existing values kept, missing ones filled in, new rooms and places appended."""
    out = copy.deepcopy(options)
    report = Report()
    rooms = out.setdefault(k.CONF_ROOMS, [])
    for new in found.rooms:
        match = _match(rooms, new)
        if match is None:
            rooms.append(new)
            report.added.append(new[k.CONF_NAME])
            continue
        changed = False
        if match.get(k.CONF_AREA) != new[k.CONF_AREA]:
            match[k.CONF_AREA] = new[k.CONF_AREA]
        for key in (
            k.CONF_TYPE,
            k.CONF_TEMPERATURE,
            k.CONF_CO2,
            k.CONF_TVOC,
            k.CONF_HCHO,
            k.CONF_HUMIDITY,
            k.CONF_NOISE,
        ):
            if key in new and not match.get(key):
                match[key] = new[key]
                changed = True
        if lighting := new.get(k.CONF_LIGHTING):
            own = match.setdefault(k.CONF_LIGHTING, {})
            for key, value in lighting.items():
                if key not in own:
                    own[key] = value
                    changed = True
        for key in (
            k.CONF_PM25,
            k.CONF_PM10,
            k.CONF_AIR_QUALITY,
            k.CONF_OPENINGS,
            k.CONF_CLIMATE,
            k.CONF_FANS,
            k.CONF_PURIFIERS,
            k.CONF_DEHUMIDIFIERS,
            k.CONF_HEATING,
            k.CONF_COVERS,
            k.CONF_LIGHTS,
        ):
            current, items = _list(match.get(key)), _list(new.get(key))
            found_items = {_item_id(i): i for i in items}
            completed_items = []
            for item in current:
                done, completed = _complete(item, found_items.get(_item_id(item)))
                completed_items.append(done)
                changed = changed or completed
            known = {_item_id(i) for i in current}
            if key == k.CONF_CLIMATE:
                known |= {_item_id(i) for i in _list(match.get(k.CONF_HEATING))}  # Set as a heater: left so.
            added = [i for i in items if _item_id(i) not in known]
            if added or completed_items != current:
                merged = completed_items + added
                # One air conditioner alone stays as it is written, without a list.
                match[key] = merged[0] if key == k.CONF_CLIMATE and len(merged) == 1 else merged
                changed = True
        if changed:
            report.updated.append(match[k.CONF_NAME])
    if not rooms:
        out.pop(k.CONF_ROOMS)
    _merge_outdoors(out, found.outdoors, report)
    report.outdoor = _add_sensors(out, k.CONF_OUTDOOR, found.outdoor)
    report.outdoor_noise = _add_sensors(out, k.CONF_OUTDOOR_NOISE, found.outdoor_noise)
    report.outdoor_air = _add_sensors(out, k.CONF_OUTDOOR_AIR, found.outdoor_air)
    return out, report


OUTDOOR_KEYS = (
    (k.CONF_TEMPERATURE, k.CONF_OUTDOOR),
    (k.CONF_AIR_QUALITY, k.CONF_OUTDOOR_AIR),
    (k.CONF_NOISE, k.CONF_OUTDOOR_NOISE),
    (k.CONF_HUMIDITY, k.CONF_OUTDOOR_HUMIDITY),
)


def _merge_outdoors(out: dict[str, Any], found: list[dict[str, Any]], report: Report) -> None:
    """The outdoor places found merged in; their sensors leave the top-level lists (they count once)."""
    places = out.setdefault(k.CONF_OUTDOORS, [])
    for new in found:
        match = _match(places, new)
        if match is None:
            places.append(new)
            report.outdoors_added.append(new[k.CONF_NAME])
        else:
            match[k.CONF_AREA] = new[k.CONF_AREA]
            changed = False
            for key, _ in OUTDOOR_KEYS:
                current = _list(match.get(key))
                added = [e for e in new.get(key, []) if e not in current]
                if added:
                    match[key] = current + added
                    changed = True
            if changed:
                report.outdoors_updated.append(match[k.CONF_NAME])
    for key, top in OUTDOOR_KEYS:
        in_places = {e for p in places for e in _list(p.get(key))}
        current = _list(out.get(top))
        if in_places & set(current):
            if kept := [e for e in current if e not in in_places]:
                out[top] = kept
            else:
                out.pop(top)
    if not places:
        out.pop(k.CONF_OUTDOORS)


def _match(items: list[dict[str, Any]], new: dict[str, Any]) -> dict[str, Any] | None:
    """The room or place of the same area, or of the same name without an area."""
    return next((r for r in items if r.get(k.CONF_AREA) == new[k.CONF_AREA]), None) or next(
        (r for r in items if k.CONF_AREA not in r and slugify(r[k.CONF_NAME]) == slugify(new[k.CONF_NAME])),
        None,
    )


def _list(value: Any) -> list[Any]:
    if not value:
        return []
    return [value] if isinstance(value, (str, dict)) else list(value)


def _add_sensors(options: dict[str, Any], key: str, found: list[str]) -> list[str]:
    """The outdoor sensors in no area found added to the ones set (kept), the ones added returned.

    A weather entity, found for want of a sensor, only when there is no outdoor temperature at all."""
    current = _list(options.get(key))
    if found and all(e.startswith("weather.") for e in found):
        places = options.get(k.CONF_OUTDOORS) or []
        if current or any(p.get(k.CONF_TEMPERATURE) for p in places):
            return []
    added = [e for e in found if e not in current]
    if added:
        options[key] = current + added
    return added
