"""Health of the configuration: the entities it names that no longer exist, and how to take them out of it.

Pure Python: works on the options (the YAML's shape), not on Home Assistant.
"""

from __future__ import annotations

import re
from typing import Any

from .const import CONF_AREA, CONF_ENTITY_ID, CONF_NAME, CONF_NOTIFY, CONF_PRESENCE_LIGHTS, CONF_TAG, CONF_URL

ENTITY_ID = re.compile(r"^[a-z0-9_]+\.[a-z0-9_]+$")
# Keys whose values may look like entity ids without being entities (notify actions, names of rooms and areas).
SKIPPED = frozenset({CONF_NOTIFY, CONF_URL, CONF_TAG, CONF_NAME, CONF_AREA})


def _skipped(key: str | None, value: Any) -> bool:
    """Not entities of the configuration: notify actions, and a room's lights on presence (a mapping, moved to House
    Rules, no longer read; the presence entities of the home and of a cover are the same key, as entity ids)."""
    return key in SKIPPED or (key == CONF_PRESENCE_LIGHTS and isinstance(value, dict))


def referenced(options: Any) -> set[str]:
    """Every entity id the options name (rooms, devices, sensors, outdoor places, central heating…)."""
    found: set[str] = set()

    def walk(value: Any, key: str | None = None) -> None:
        if _skipped(key, value):
            return
        if isinstance(value, str):
            if ENTITY_ID.match(value):
                found.add(value)
        elif isinstance(value, dict):
            for k, v in value.items():
                walk(v, str(k))
        elif isinstance(value, list | tuple):
            for v in value:
                walk(v, key)

    walk(options)
    return found


def _names(value: Any, gone: set[str]) -> bool:
    """The value is one of the entities, or a device (a mapping) whose entity it is."""
    if isinstance(value, str):
        return value in gone
    return isinstance(value, dict) and value.get(CONF_ENTITY_ID) in gone


def without(options: Any, gone: set[str]) -> Any:
    """The options without the entities: removed from their lists, a key naming one dropped, a device of one (its
    settings with it) dropped. Everything else is kept as it is."""

    def clean(value: Any, key: str | None = None) -> Any:
        if _skipped(key, value):
            return value
        if isinstance(value, dict):
            return {k: clean(v, str(k)) for k, v in value.items() if not _names(v, gone)}
        if isinstance(value, list):
            return [clean(v, key) for v in value if not _names(v, gone)]
        return value

    return clean(options)
