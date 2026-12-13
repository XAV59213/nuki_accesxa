"""Appareils dynamiques : toute serrure ou Opener du compte Nuki est créé automatiquement, rattaché ou non à un logement."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.nuki_accesxa.const import DOMAIN
from custom_components.nuki_accesxa.hygiene import detached_lock_unique_ids

from .conftest import LOCK_ID, device_by_identifier, other_smartlock
from .test_ha_household import _load
from .test_ha_platforms import eid, with_options
from .test_ha_setup import PROPERTY, make_entry

OTHER = 2222222222
OPENER = 3333333333


def _device(hass: HomeAssistant, lock_id: int, entry):
    return device_by_identifier(hass, (DOMAIN, f"lock_{lock_id}"), entry)


def _uids(hass: HomeAssistant, entry) -> set[str]:
    return {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}


async def test_unattached_lock_and_opener_get_a_device_and_entities(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.other_locks = [other_smartlock(OTHER), other_smartlock(OPENER, "Portail test", device_type=2)]
    entry = with_options(enable_lock_entity=True, enable_opener_actions=True)
    await _load(hass, entry)
    main = entry.runtime_data.main
    assert main.lock_ids() == [str(LOCK_ID)] and main.all_lock_ids() == [str(LOCK_ID), str(OTHER), str(OPENER)]
    assert _device(hass, OTHER, entry) and _device(hass, OPENER, entry)
    uids = _uids(hass, entry)
    assert {f"lock_{OTHER}_lock_state", f"lock_{OTHER}_battery", f"lock_{OTHER}_lock", f"lock_{OPENER}_opener_ring_to_open",
            f"lock_{OPENER}_opener_electric_strike"} <= uids
    assert f"lock_{OTHER}_authorizations" not in uids and f"lock_{LOCK_ID}_authorizations" in uids  # autorisations : serrures rattachées
    assert hass.states.get(eid(hass, "sensor", f"lock_{OTHER}_lock_state")).state == "locked"
    # une action fonctionne sur une serrure non rattachée
    await hass.services.async_call(DOMAIN, "lock_action", {"smartlock_id": str(OTHER), "action": "unlock"}, blocking=True)
    assert fake_nuki.actions == [1]
    # aucune écriture, aucun appel au journal ni aux autorisations d'une serrure non rattachée
    assert not [c for c in fake_nuki.calls if str(OTHER) in c[1] and ("/auth" in c[1] or "/log" in c[1])]


async def test_lock_added_to_the_account_later_appears_then_disappears(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()
    await _load(hass, entry)
    assert _device(hass, OTHER, entry) is None
    fake_nuki.other_locks = [other_smartlock(OTHER)]
    await entry.runtime_data.locks.async_refresh()
    await hass.async_block_till_done()
    assert _device(hass, OTHER, entry) and f"lock_{OTHER}_lock_state" in _uids(hass, entry)
    fake_nuki.other_locks = []  # retirée du compte Nuki
    await entry.runtime_data.locks.async_refresh()
    await hass.async_block_till_done()
    assert _device(hass, OTHER, entry) is None and f"lock_{OTHER}_lock_state" not in _uids(hass, entry)
    assert str(OTHER) not in entry.runtime_data.locks.data


async def test_attaching_later_keeps_the_same_unique_ids(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.other_locks = [other_smartlock(OTHER)]
    entry = make_entry()
    await _load(hass, entry)
    before = {u for u in _uids(hass, entry) if u.startswith(f"lock_{OTHER}_")}
    device_id = _device(hass, OTHER, entry).id
    assert before
    props = [{**PROPERTY, "smartlock_ids": [str(LOCK_ID), str(OTHER)]}]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": props})
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    after = {u for u in _uids(hass, entry) if u.startswith(f"lock_{OTHER}_")}
    assert before < after and f"lock_{OTHER}_authorizations" in after  # mêmes identifiants + entités des autorisations
    assert _device(hass, OTHER, entry).id == device_id  # même appareil, pas de doublon
    # détacher : les entités d'autorisations disparaissent, l'appareil et l'état restent
    hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": [PROPERTY]})
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _device(hass, OTHER, entry).id == device_id
    now = {u for u in _uids(hass, entry) if u.startswith(f"lock_{OTHER}_")}
    assert now == before


def test_detached_lock_unique_ids() -> None:
    uids = ["lock_1_authorizations", "lock_1_auth_app", "lock_1_lock_state", "lock_2_authorizations", "lock_2_fob_ab",
            "lock_2_imported_cd", "lock_2_battery_days_left", "lock_2_auth_" + "a" * 24 + "_enabled", "maison_occupancy"]
    assert detached_lock_unique_ids(uids, {"1"}) == [
        "lock_2_authorizations", "lock_2_fob_ab", "lock_2_imported_cd", "lock_2_battery_days_left", "lock_2_auth_" + "a" * 24 + "_enabled"]


@pytest.mark.parametrize("empty", [True])
async def test_an_empty_account_listing_never_removes_devices(hass: HomeAssistant, fake_nuki, empty) -> None:
    fake_nuki.other_locks = [other_smartlock(OTHER)]
    entry = make_entry()
    await _load(hass, entry)
    locks = entry.runtime_data.locks
    from unittest.mock import AsyncMock, patch

    with patch.object(locks.api, "async_get_smartlocks", AsyncMock(return_value=[])):
        await locks.async_refresh()
        await hass.async_block_till_done()
    assert _device(hass, OTHER, entry) is not None
