"""Intégration Nuki Accès XA : codes Keypad Nuki pour logements en location."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
import re

from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.typing import ConfigType

from . import websocket
from .const import DOMAIN
from .coordinator import NukiLocationCoordinator
from .data import NukiConfigEntry, NukiRuntimeData
from .frontend import async_register_cards
from .lock_coordinator import NukiLockCoordinator
from .services import async_setup_services

PLATFORMS: list[str] = ["binary_sensor", "calendar", "lock", "sensor", "switch"]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

# Rétro-compatibilité des noms d'origine
NukiLocationConfigEntry = NukiConfigEntry


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Actions, API WebSocket et cartes : enregistrées une fois, indépendamment des entrées."""
    async_setup_services(hass)
    websocket.async_setup(hass)
    await async_register_cards(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry) -> bool:
    main = NukiLocationCoordinator(hass, entry)
    await main.async_setup()
    await main.async_config_entry_first_refresh()
    locks = NukiLockCoordinator(hass, entry, main)
    await locks.async_config_entry_first_refresh()
    entry.runtime_data = NukiRuntimeData(main=main, locks=locks)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _async_remove_stale_profile_entities(hass, entry)
    return True


_PROFILE_UID = re.compile(r"^.+_profile_([0-9a-f]{8})_(?:status|enabled)$")


def _async_remove_stale_profile_entities(hass: HomeAssistant, entry: NukiConfigEntry) -> None:
    """Supprime les entités des profils retirés de la configuration."""
    main = entry.runtime_data.main
    valid = {prof.id for p in main.properties for prof in main.profiles_of(p)}
    registry = er.async_get(hass)
    for ent in er.async_entries_for_config_entry(registry, entry.entry_id):
        match = _PROFILE_UID.match(ent.unique_id or "")
        if match and match.group(1) not in valid:
            registry.async_remove(ent.entity_id)


async def async_unload_entry(hass: HomeAssistant, entry: NukiConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
