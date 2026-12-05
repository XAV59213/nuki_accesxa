"""Intégration Nuki Gestion d'Accès HA : codes Keypad Nuki pour logements en location."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
import homeassistant.helpers.config_validation as cv

from .const import (
    DOMAIN, SERVICE_CLEANUP, SERVICE_GET_CODE, SERVICE_REFRESH, SERVICE_REGENERATE,
)
from .coordinator import NukiLocationCoordinator

PLATFORMS = ["calendar", "sensor", "binary_sensor"]

type NukiLocationConfigEntry = ConfigEntry[NukiLocationCoordinator]

_RES_SCHEMA = vol.Schema(
    {vol.Required("property_id"): cv.string, vol.Required("reservation_key"): cv.string}
)


async def async_setup_entry(hass: HomeAssistant, entry: NukiLocationConfigEntry) -> bool:
    coordinator = NukiLocationCoordinator(hass, entry)
    await coordinator.async_setup()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    _register_services(hass)
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: NukiLocationConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok and not hass.config_entries.async_loaded_entries(DOMAIN):
        for svc in (SERVICE_REFRESH, SERVICE_CLEANUP, SERVICE_REGENERATE, SERVICE_GET_CODE):
            hass.services.async_remove(DOMAIN, svc)
    return ok


def _coordinators(hass: HomeAssistant) -> list[NukiLocationCoordinator]:
    return [e.runtime_data for e in hass.config_entries.async_loaded_entries(DOMAIN)]


def _find(hass: HomeAssistant, property_id: str) -> NukiLocationCoordinator:
    for coord in _coordinators(hass):
        if any(p["id"] == property_id for p in coord.properties):
            return coord
    raise HomeAssistantError("Logement inconnu")


def _register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_REFRESH):
        return

    async def refresh(call: ServiceCall) -> None:
        for coord in _coordinators(hass):
            await coord.async_refresh()

    async def cleanup(call: ServiceCall) -> None:
        for coord in _coordinators(hass):
            await coord.async_cleanup_orphans()

    async def regenerate(call: ServiceCall) -> None:
        coord = _find(hass, call.data["property_id"])
        await coord.async_regenerate(call.data["property_id"], call.data["reservation_key"])

    async def get_code(call: ServiceCall) -> dict:
        coord = _find(hass, call.data["property_id"])
        code = coord.get_code(call.data["property_id"], call.data["reservation_key"])
        return {"code": code}

    hass.services.async_register(DOMAIN, SERVICE_REFRESH, refresh)
    hass.services.async_register(DOMAIN, SERVICE_CLEANUP, cleanup)
    hass.services.async_register(DOMAIN, SERVICE_REGENERATE, regenerate, schema=_RES_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_GET_CODE, get_code, schema=_RES_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
