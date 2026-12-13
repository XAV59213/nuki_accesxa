"""Intégration Nuki Accès XA : codes Keypad Nuki pour logements en location."""

from __future__ import annotations

import asyncio
import re
from typing import Any

from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from homeassistant.helpers import config_validation as cv, device_registry as dr, entity_registry as er
from homeassistant.helpers.typing import ConfigType

from . import photos_ha, websocket
from .api import NukiApi
from .const import CONF_PROP_ID, CONF_TOKEN, DOMAIN, RESIDENCE_PRIMARY, STORAGE_VERSION
from .coordinator import NukiLocationCoordinator
from .data import NukiConfigEntry, NukiRuntimeData
from .devices import account_model, home_model, lock_model
from .frontend import async_register_cards
from .children_ha import child_entities, slug_of
from .household_ha import family_entities
from .hygiene import detached_lock_unique_ids, device_is_current, mode_stale_unique_ids, stale_unique_ids
from .lock_coordinator import NukiLockCoordinator
from .realtime import async_remove_realtime, async_setup_realtime
from .services import async_setup_services

PLATFORMS: list[str] = ["binary_sensor", "button", "calendar", "lock", "sensor", "switch"]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

# Rétro-compatibilité des noms d'origine
NukiLocationConfigEntry = NukiConfigEntry


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Actions, API WebSocket et cartes : enregistrées une fois, indépendamment des entrées."""
    async_setup_services(hass)
    websocket.async_setup(hass)
    hass.http.register_view(photos_ha.PhotoView())
    await async_register_cards(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry) -> bool:
    main = NukiLocationCoordinator(hass, entry)
    await main.async_setup()
    locks = NukiLockCoordinator(hass, entry, main)
    main.locks = locks
    # Premier cycle bloquant : lectures minimales en parallèle (auths + état des serrures).
    # Écritures, journaux, iCal, utilisateurs et compte partent en tâche de fond.
    await asyncio.gather(main.async_config_entry_first_refresh(), locks.async_config_entry_first_refresh())
    main.bootstrap = False
    locks.bootstrap = False
    entry.runtime_data = NukiRuntimeData(main=main, locks=locks)
    await async_setup_realtime(hass, entry)  # option webhooks (désactivée par défaut)
    locks.update_interval = locks.target_interval()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _async_remove_stale_entities(hass, entry)
    _async_sync_devices(hass, entry)

    async def _initial_sync() -> None:
        await main.async_refresh()
        await locks.async_refresh()

    @callback
    def _schedule(_event: Event | None = None) -> None:
        entry.async_create_background_task(hass, _initial_sync(), f"{entry.entry_id}_initial_sync")

    if hass.is_running:
        _schedule()
    else:
        entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _schedule))
    return True


_CHILD_UID = re.compile(r"^(.+?)_child_([a-z0-9_]+?)_(?:home_today|last_return)$")
_PROFILE_UID = re.compile(r"^.+_profile_([0-9a-f]{8})_(?:status|enabled)$")


def _async_remove_stale_entities(hass: HomeAssistant, entry: NukiConfigEntry) -> None:
    """Retire du registre les entités des profils, logements et serrures retirés de la configuration."""
    main = entry.runtime_data.main
    valid_profiles = {prof.id for p in main.properties for prof in main.profiles_of(p)}
    registry = er.async_get(hass)
    entries = er.async_entries_for_config_entry(registry, entry.entry_id)
    stale = set(stale_unique_ids(
        (ent.unique_id for ent in entries), {p[CONF_PROP_ID] for p in main.properties}, set(main.all_lock_ids())))
    stale |= set(detached_lock_unique_ids((ent.unique_id for ent in entries), set(main.lock_ids())))  # serrure détachée d'un logement
    # Changement de type de logement : retire les entités de séjours (principale) ou de présence familiale (location)
    stale |= set(mode_stale_unique_ids(
        (ent.unique_id for ent in entries), {p[CONF_PROP_ID]: main.residence_type(p) for p in main.properties}))
    for p in main.properties:  # capteurs d'enfants qui ne sont plus suivis dans cette maison
        keep_children = {slug_of(c) for c in child_entities(p)} if main.residence_type(p) == RESIDENCE_PRIMARY else set()
        for ent in entries:
            m = _CHILD_UID.match(ent.unique_id or "")
            if m and m.group(1) == p[CONF_PROP_ID] and m.group(2) not in keep_children:
                stale.add(ent.unique_id)
    for p in main.properties:  # présences de personnes qui ne sont plus de la famille de cette maison
        if main.residence_type(p) == RESIDENCE_PRIMARY:
            keep = {f"{p[CONF_PROP_ID]}_member_{e.split('.', 1)[-1]}" for e in family_entities(main, p)}
            stale |= {ent.unique_id for ent in entries
                      if (ent.unique_id or "").startswith(f"{p[CONF_PROP_ID]}_member_") and ent.unique_id not in keep}
    for ent in entries:
        match = _PROFILE_UID.match(ent.unique_id or "")
        if ent.unique_id in stale or (match and match.group(1) not in valid_profiles):
            registry.async_remove(ent.entity_id)
    devices = dr.async_get(hass)
    property_ids, lock_ids = {p[CONF_PROP_ID] for p in main.properties}, set(main.all_lock_ids())
    for dev in dr.async_entries_for_config_entry(devices, entry.entry_id):
        if not device_is_current(dev.identifiers, DOMAIN, entry.entry_id, property_ids, lock_ids):
            devices.async_remove_device(dev.id)


def _async_sync_devices(hass: HomeAssistant, entry: NukiConfigEntry) -> None:
    """Remet à jour les appareils existants : « Maison principale » / « Location » pour les logements seulement,
    « Compte Nuki Web » pour le compte, vrai modèle (et versions) pour chaque serrure ; libellés dans la langue de Home Assistant."""
    main, locks = entry.runtime_data.main, entry.runtime_data.locks
    lang = hass.config.language
    devices = dr.async_get(hass)
    for dev in dr.async_entries_for_config_entry(devices, entry.entry_id):
        wanted: dict[str, Any] | None = None
        for dom, ident in dev.identifiers:
            if dom != DOMAIN:
                continue
            if ident == f"account_{entry.entry_id}":
                model, model_id = account_model(lang)
                wanted = {"model": model, "model_id": model_id}
            elif ident.startswith("lock_"):
                state = (locks.data or {}).get(ident[len("lock_"):])
                if state is None:
                    continue
                snap = state.snapshot
                model, model_id = lock_model(lang, snap)
                wanted = {"model": model, "model_id": model_id}
                if snap.get("firmware"):
                    wanted["sw_version"] = snap["firmware"]
                if snap.get("hardware"):
                    wanted["hw_version"] = snap["hardware"]
            elif (prop := main.prop_by_id(ident)) is not None:
                model, model_id = home_model(lang, main.residence_type(prop) == RESIDENCE_PRIMARY)
                wanted = {"model": model, "model_id": model_id}
        changes = {k: v for k, v in (wanted or {}).items() if getattr(dev, k) != v}
        if changes:
            devices.async_update_device(dev.id, **changes)


async def async_remove_config_entry_device(hass: HomeAssistant, entry: NukiConfigEntry, device_entry: dr.DeviceEntry) -> bool:
    """Autorise la suppression d'un appareil depuis l'interface seulement s'il n'est plus dans la configuration."""
    main = entry.runtime_data.main
    return not device_is_current(
        device_entry.identifiers, DOMAIN, entry.entry_id, {p[CONF_PROP_ID] for p in main.properties}, set(main.all_lock_ids()))


async def async_unload_entry(hass: HomeAssistant, entry: NukiConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: NukiConfigEntry) -> None:
    """Suppression de l'entrée : retire le webhook Nuki et le cloudhook éventuels (au mieux)."""
    await photos_ha.async_remove_files(hass)  # confidentialité : les photos d'entrées ne survivent pas à l'intégration
    store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
    stored: dict[str, Any] = await store.async_load() or {}
    if stored.get("webhook"):
        api = NukiApi(async_get_clientsession(hass), entry.data[CONF_TOKEN])
        await async_remove_realtime(hass, api, stored["webhook"])
