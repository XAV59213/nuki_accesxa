"""Interrupteurs : autorisations existantes (option explicite), profils, verrouillage auto, nuit, vacances.

Faux serveur Nuki uniquement ; les autorisations de test portent des libellés fictifs, aucun code n'est affiché.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from custom_components.nuki_accesxa import coordinator as coordinator_module

from .conftest import LOCK_ID
from .test_ha_household import _load, home
from .test_ha_platforms import eid, with_options
from .test_ha_setup import make_entry

LOCK = str(LOCK_ID)
AUTH_ID = "a" * 24
PHONE = {"id": AUTH_ID, "authId": 5, "type": 0, "name": "Téléphone test", "enabled": True, "lockCount": 3}
MENAGE = {"id": "dddddddd", "kind": "cleaning", "label": "Ménage", "weekdays": ["mon"], "time_from": "10:00",
          "time_until": "16:00", "notify": False}


@pytest.fixture(autouse=True)
async def notifications(hass: HomeAssistant):
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, "persistent_notification", {})


@pytest.fixture(autouse=True)
def quick():
    with patch.object(coordinator_module, "AUTH_PROPAGATION_TIMEOUT", 0.2), \
            patch.object(coordinator_module, "AUTH_PROPAGATION_INTERVAL", 0.05), \
            patch.object(coordinator_module, "API_PAUSE", 0):
        yield


async def _switch(hass: HomeAssistant, service: str, entity_id: str) -> None:
    await hass.services.async_call("switch", service, {"entity_id": entity_id}, blocking=True)
    await hass.async_block_till_done()


async def test_existing_authorization_switch(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.auths.append(dict(PHONE))
    entry = with_options(manage_existing_auths=True)
    await _load(hass, entry)
    main = entry.runtime_data.main
    main._refresh_later = AsyncMock()
    entity_id = eid(hass, "switch", f"lock_{LOCK}_auth_{AUTH_ID}_enabled")
    assert entity_id
    state = hass.states.get(entity_id)
    assert state.state == "on" and state.attributes["type"] is not None and "code" not in state.attributes
    await _switch(hass, "turn_off", entity_id)
    assert fake_nuki.update_log[-1]["enabled"] is False
    assert hass.states.get(entity_id).state == "off"
    await _switch(hass, "turn_on", entity_id)
    assert fake_nuki.update_log[-1]["enabled"] is True
    # Garde-fou : au plus quelques modifications par heure
    with pytest.raises(HomeAssistantError):
        for _ in range(10):
            await _switch(hass, "turn_off", entity_id)
    # Autorisation retirée côté Nuki : l'interrupteur devient indisponible ; une nouvelle apparaît
    fake_nuki.auths = [{**PHONE, "id": "b" * 24, "authId": 6, "name": "Badge test", "type": 2}]
    await main.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "unavailable"
    assert eid(hass, "switch", f"lock_{LOCK}_auth_{'b' * 24}_enabled")


async def test_existing_authorization_switches_are_opt_in(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.auths.append(dict(PHONE))
    await _load(hass, make_entry())
    assert eid(hass, "switch", f"lock_{LOCK}_auth_{AUTH_ID}_enabled") is None


async def test_profile_and_home_switches(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry([home(profiles=[MENAGE])])
    await _load(hass, entry)
    profile = eid(hass, "switch", "maison_profile_dddddddd_enabled")
    assert profile and hass.states.get(profile).state == "on"
    await _switch(hass, "turn_off", profile)
    assert hass.states.get(profile).state == "off"
    await _switch(hass, "turn_on", profile)
    assert entry.options["properties"][0]["profiles"][0]["enabled"] is True
    await entry.runtime_data.main.async_refresh()  # la mise à jour demandée est regroupée (anti-rebond) : on force le cycle
    await hass.async_block_till_done()
    assert hass.states.get(profile).state == "on"

    for key, attr in (("auto_lock", "delay_minutes"), ("night_mode", "start"), ("vacation_mode", "suspended")):
        entity_id = eid(hass, "switch", f"maison_{key}")
        assert entity_id, key
        assert hass.states.get(entity_id).state == "off" and attr in hass.states.get(entity_id).attributes
        await _switch(hass, "turn_on", entity_id)
        assert hass.states.get(entity_id).state == "on", key
        await _switch(hass, "turn_off", entity_id)
        assert hass.states.get(entity_id).state == "off", key
