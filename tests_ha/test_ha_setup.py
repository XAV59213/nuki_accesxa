"""Tests avec un vrai Home Assistant : assistant de configuration, démarrage, nettoyage du registre, réparation."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.nuki_accesxa.const import DOMAIN

from .conftest import FAKE_TOKEN, LOCK_ID, async_wait_initial_sync

PROPERTY = {
    "id": "maison", "name": "Maison", "smartlock_ids": [str(LOCK_ID)], "residence_type": "primary",
    "create_days_before": 2, "profiles": [],
}


def make_entry(properties: list[dict] | None = None) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, unique_id=DOMAIN, title="Nuki Accès XA", data={"token": FAKE_TOKEN},
        options={"properties": properties if properties is not None else [PROPERTY], "prefix": "NA", "scan_interval": 5},
    )


async def test_config_flow_creates_entry(hass: HomeAssistant, fake_nuki) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"token": FAKE_TOKEN})
    assert result["step_id"] == "residence"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"residence_type": "primary"})
    assert result["step_id"] == "property"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Maison", "smartlock_ids": [str(LOCK_ID)], "create_days_before": 2})
    assert result["step_id"] == "more"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "finish"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["properties"][0]["id"] == "maison"
    assert fake_nuki.writes == []


async def test_setup_and_unload(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await async_wait_initial_sync(hass, entry)
    assert entry.state is config_entries.ConfigEntryState.LOADED
    assert fake_nuki.writes == []  # rien n'est écrit chez Nuki tant qu'il n'y a ni séjour ni profil
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is config_entries.ConfigEntryState.NOT_LOADED


async def test_stale_entities_are_removed(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry([{**PROPERTY, "residence_type": "rental", "calendar_entities": [], "ical_urls": []}])
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    stale = {
        "sensor": ["ancien_occupancy", "ancien_profile_0a1b2c3d_status", f"ancien_{LOCK_ID}_keypad_codes", "lock_2222222222_battery"],
        "switch": ["ancien_profile_0a1b2c3d_enabled"],
    }
    for domain, uids in stale.items():
        for uid in uids:
            registry.async_get_or_create(domain, DOMAIN, uid, config_entry=entry)
    keep = registry.async_get_or_create("sensor", DOMAIN, "maison_occupancy", config_entry=entry)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await async_wait_initial_sync(hass, entry)
    remaining = {e.unique_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)}
    for uids in stale.values():
        assert not remaining.intersection(uids)
    assert keep.unique_id in remaining


async def test_calendar_issue_is_fixable_and_fix_flow_updates_property(hass: HomeAssistant, fake_nuki) -> None:
    from custom_components.nuki_accesxa.repairs import async_create_fix_flow, async_raise_issue

    rental = {**PROPERTY, "residence_type": "rental", "calendar_entities": ["calendar.vieux"], "ical_urls": []}
    entry = make_entry([rental])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await async_wait_initial_sync(hass, entry)
    data = {"entry_id": entry.entry_id, "property_id": "maison"}
    async_raise_issue(hass, entry, "calendar_maison", "calendar_unreachable", {"property": "Maison"}, fix_data=data)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"{entry.entry_id}_calendar_maison")
    assert issue is not None and issue.is_fixable

    flow = await async_create_fix_flow(hass, issue.issue_id, issue.data)
    flow.hass = hass
    form = await flow.async_step_init()
    assert form["type"] is FlowResultType.FORM and form["step_id"] == "confirm"
    empty = await flow.async_step_confirm({"calendar_entities": [], "ical_urls": []})
    assert empty["errors"] == {"base": "no_source"}
    done = await flow.async_step_confirm({"calendar_entities": ["calendar.nouveau"], "ical_urls": []})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["properties"][0]["calendar_entities"] == ["calendar.nouveau"]


async def test_unfixable_issue_raises(hass: HomeAssistant) -> None:
    from custom_components.nuki_accesxa.repairs import async_create_fix_flow

    with pytest.raises(ValueError):
        await async_create_fix_flow(hass, "x", None)


async def test_options_flow_warns_once_for_a_shared_lock(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await async_wait_initial_sync(hass, entry)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "add_property"})
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"residence_type": "primary"})
    payload = {"name": "Studio", "smartlock_ids": [str(LOCK_ID)], "create_days_before": 2}
    first = await hass.config_entries.options.async_configure(flow["flow_id"], payload)
    assert first["type"] is FlowResultType.FORM and first["errors"] == {"base": "lock_shared"}
    second = await hass.config_entries.options.async_configure(flow["flow_id"], payload)
    assert second["type"] is FlowResultType.CREATE_ENTRY
    assert {p["id"] for p in second["data"]["properties"]} == {"maison", "studio"}


async def test_setup_does_not_await_background_sync(hass: HomeAssistant, fake_nuki) -> None:
    """Le premier cycle (écritures, journaux, iCal, utilisateurs) part en tâche de fond : le démarrage ne l'attend pas."""
    import asyncio
    import time

    from custom_components.nuki_accesxa.coordinator import NukiLocationCoordinator
    from custom_components.nuki_accesxa.lock_coordinator import NukiLockCoordinator

    # Un code géré périmé : le cycle complet attendrait sa suppression (jusqu'à 60 s).
    fake_nuki.auths.append({
        "id": "a" * 24, "authId": 1, "type": 13, "enabled": True,
        "name": "NA-maison-oldstay", "code": 234567, "lockCount": 0,
        "allowedFromDate": "2024-01-01T10:00:00.000Z", "allowedUntilDate": "2024-01-03T10:00:00.000Z",
    })

    main_started, locks_started = asyncio.Event(), asyncio.Event()
    release = asyncio.Event()
    main_orig = NukiLocationCoordinator._async_update_data
    locks_orig = NukiLockCoordinator._async_update_data

    async def main_wrapped(self):
        if not self.bootstrap:
            main_started.set()
            await release.wait()
        return await main_orig(self)

    async def locks_wrapped(self):
        if not self.bootstrap:
            locks_started.set()
            await release.wait()
        return await locks_orig(self)

    entry = make_entry()
    entry.add_to_hass(hass)
    t0 = time.monotonic()
    with (
        patch.object(NukiLocationCoordinator, "_async_update_data", main_wrapped),
        patch.object(NukiLockCoordinator, "_async_update_data", locks_wrapped),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        elapsed = time.monotonic() - t0
        assert elapsed < 5, f"setup took {elapsed:.2f}s, expected under 5 s"
        assert entry.state is config_entries.ConfigEntryState.LOADED
        # Lectures minimales seulement : pas de journal, pas de compte, pas d'écriture.
        paths = [path for _method, path in fake_nuki.calls]
        assert any("/auth" in path for path in paths)
        assert any(path.startswith(f"/smartlock/{LOCK_ID}") and "/auth" not in path and "/log" not in path for path in paths)
        assert not any("/log" in path for path in paths)
        assert not any(path.startswith("/account") for path in paths)
        assert fake_nuki.writes == []
        await asyncio.wait_for(main_started.wait(), timeout=2)
        assert not release.is_set()  # le cycle de fond n'est pas encore terminé
        release.set()
        await hass.async_block_till_done()
        assert entry.runtime_data.main.last_sync is not None
        assert entry.runtime_data.locks.last_sync is not None
