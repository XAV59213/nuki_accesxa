"""Actions (services) avec un vrai Home Assistant et le faux serveur Nuki : chemins nominaux et erreurs traduites.

Aucune serrure réelle : chaque écriture est enregistrée par ``fake_nuki``.
"""

from __future__ import annotations

from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.nuki_accesxa import lock_coordinator as lock_coordinator_module
from custom_components.nuki_accesxa import services as services_module
from custom_components.nuki_accesxa.api import (
    NukiApiAuthError, NukiApiError, NukiApiForbiddenError, NukiApiLockedError, NukiApiRateLimitError,
    NukiApiUpgradeRequiredError,
)
from custom_components.nuki_accesxa.const import DOMAIN

from .conftest import LOCK_ID
from .test_ha_household import _load
from .test_ha_setup import make_entry

LOCK = str(LOCK_ID)
MANUAL = {"id": "c" * 24, "authId": 7, "type": 13, "enabled": True, "name": "Voisin", "code": 345678,
          "allowedWeekDays": 127, "allowedFromTime": 0, "allowedUntilTime": 0}


@pytest.fixture(autouse=True)
async def notifications(hass: HomeAssistant):
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, "persistent_notification", {})


@pytest.fixture(autouse=True)
def quick():
    with patch.object(services_module, "AUTH_PROPAGATION_TIMEOUT", 0.2), patch.object(services_module, "AUTH_PROPAGATION_INTERVAL", 0.05), \
            patch.object(lock_coordinator_module, "CONFIRM_DELAYS", (0,)):
        yield


async def call(hass: HomeAssistant, service: str, data: dict | None = None, response: bool = False):
    return await hass.services.async_call(DOMAIN, service, data or {}, blocking=True, return_response=response)


def entry_with(**options) -> MockConfigEntry:
    base = make_entry()
    return MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, title=base.title, data=dict(base.data), options={**base.options, **options})


async def test_services_need_a_loaded_entry(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()
    await _load(hass, entry)
    await hass.config_entries.async_unload(entry.entry_id)
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "refresh")
    assert err.value.translation_key == "no_entry"


async def test_refresh_cleanup_sync_and_unknown_targets(hass: HomeAssistant, fake_nuki) -> None:
    await _load(hass, make_entry())
    await call(hass, "refresh")
    await call(hass, "cleanup_orphans")
    await call(hass, "sync_lock", {"smartlock_id": LOCK})
    assert ("POST", f"/smartlock/{LOCK}/sync") in fake_nuki.calls
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "sync_lock", {"smartlock_id": "999"})
    assert err.value.translation_key == "unknown_lock"
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "get_access_info", {"property_id": "nowhere"}, response=True)
    assert err.value.translation_key == "unknown_property"


async def test_lock_and_opener_actions(hass: HomeAssistant, fake_nuki) -> None:
    await _load(hass, make_entry())
    await call(hass, "lock_action", {"smartlock_id": LOCK, "action": "lock", "full_lock": True})
    await hass.async_block_till_done()
    assert fake_nuki.actions == [2]
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "opener_action", {"smartlock_id": LOCK, "action": "electric_strike"})
    assert err.value.translation_key == "opener_disabled"


async def test_opener_service_rules(hass: HomeAssistant, fake_nuki) -> None:
    await _load(hass, entry_with(enable_opener_actions=True))
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "opener_action", {"smartlock_id": LOCK, "action": "electric_strike"})
    assert err.value.translation_key == "not_an_opener"


async def test_opener_service_and_lock_action_refused_on_opener(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.device_type = 2
    await _load(hass, entry_with(enable_opener_actions=True))
    await call(hass, "opener_action", {"smartlock_id": LOCK, "action": "electric_strike"})
    await hass.async_block_till_done()
    assert len(fake_nuki.actions) == 1
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "lock_action", {"smartlock_id": LOCK, "action": "unlock"})
    assert err.value.translation_key == "not_a_lock"


@pytest.mark.parametrize(("error", "key"), [
    (NukiApiForbiddenError(403, "x"), "forbidden"),
    (NukiApiRateLimitError(), "rate_limited_service"),
    (NukiApiUpgradeRequiredError(426, "x"), "upgrade_required"),
    (NukiApiLockedError(423, "x"), "lock_busy"),
    (NukiApiError(500, "x"), "api_error"),
    (NukiApiAuthError(401, "x"), "auth_failed"),
])
async def test_api_errors_are_translated(hass: HomeAssistant, fake_nuki, error, key) -> None:
    entry = make_entry()
    await _load(hass, entry)
    with patch.object(entry.runtime_data.main.api, "async_sync", AsyncMock(side_effect=error)):
        with pytest.raises(HomeAssistantError) as err:
            await call(hass, "sync_lock", {"smartlock_id": LOCK})
    assert err.value.translation_key == key
    if key == "auth_failed":
        await hass.async_block_till_done()
        assert any(f["context"]["source"] == "reauth" for f in hass.config_entries.flow.async_progress())


async def test_log_and_authorization_listing(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.auths = [dict(MANUAL)]
    fake_nuki.log = [{"id": "l1", "smartlockId": LOCK_ID, "authId": 7, "action": 1, "trigger": 255, "state": 0,
                      "date": "2026-12-12T10:00:00.000Z", "source": 1, "name": "Voisin"}]
    await _load(hass, make_entry())
    log = await call(hass, "get_activity_log", {"smartlock_id": LOCK, "limit": 10, "from_date": datetime(2026, 12, 1)}, response=True)
    assert isinstance(log["events"], list)
    auths = await call(hass, "list_authorizations", {"smartlock_id": LOCK}, response=True)
    assert "345678" not in str(auths)  # le code n'est jamais renvoyé par la liste


async def test_create_keypad_code_paths(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.auths = [dict(MANUAL)]
    await _load(hass, make_entry())
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "create_keypad_code", {"smartlock_id": LOCK, "name": "NA-pirate"}, response=True)
    assert err.value.translation_key == "reserved_prefix"
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "create_keypad_code", {"smartlock_id": LOCK, "name": "Ami", "code": 123456}, response=True)
    assert err.value.translation_key == "invalid_input"
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "create_keypad_code", {"smartlock_id": LOCK, "name": "Ami", "code": 345678}, response=True)
    assert err.value.translation_key == "code_in_use"
    res = await call(hass, "create_keypad_code", {
        "smartlock_id": LOCK, "name": "Ami", "allowed_from": datetime(2026, 12, 20, 15), "allowed_until": datetime(2026, 12, 22, 10),
        "weekdays": ["mon", "fri"], "from_time": 480, "until_time": 1200}, response=True)
    assert res["visible_on_lock"] is True and len(str(res["code"])) == 6
    fake_nuki.auths += [{"id": f"{i:024x}", "type": 13, "name": f"x{i}"} for i in range(200, 400)]
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "create_keypad_code", {"smartlock_id": LOCK, "name": "Encore"}, response=True)
    assert err.value.translation_key == "code_limit_reached"


async def test_update_and_delete_authorization(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.auths = [dict(MANUAL)]
    await _load(hass, make_entry())
    data = {"smartlock_id": LOCK, "auth_id": MANUAL["id"], "enabled": False}
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "update_authorization", data)
    assert err.value.translation_key == "unmanaged_auth"
    await call(hass, "update_authorization", {**data, "confirm_unmanaged": True, "weekdays": ["sat", "sun"], "from_time": 60,
                                              "allowed_until": datetime(2027, 1, 1)})
    body = fake_nuki.update_log[-1]
    assert body["enabled"] is False and body["allowedWeekDays"] == 3 and "code" not in body
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "update_authorization", {**data, "auth_id": "d" * 24, "confirm_unmanaged": True})
    assert err.value.translation_key == "auth_not_found"
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "update_authorization", {"smartlock_id": LOCK, "auth_id": MANUAL["id"], "confirm_unmanaged": True,
                                                  "name": "x" * 40})
    assert err.value.translation_key == "invalid_input"
    await call(hass, "delete_authorization", {"smartlock_id": LOCK, "auth_id": MANUAL["id"], "confirm_unmanaged": True})
    assert fake_nuki.auths == []


async def test_set_lock_config(hass: HomeAssistant, fake_nuki) -> None:
    await _load(hass, make_entry())
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "set_lock_config", {"smartlock_id": LOCK})
    assert err.value.translation_key == "invalid_input"
    with pytest.raises(HomeAssistantError):
        await call(hass, "set_lock_config", {"smartlock_id": LOCK, "config": {"ledBrightness": 9}})
    await call(hass, "set_lock_config", {"smartlock_id": LOCK, "config": {"ledEnabled": True},
                                          "advanced_config": {"autoLock": True, "autoLockTimeout": 30}})
    paths = [p for m, p in fake_nuki.writes]
    assert f"/smartlock/{LOCK}/config" in paths and f"/smartlock/{LOCK}/advanced/config" in paths


async def test_get_code_and_reveal_rules(hass: HomeAssistant, fake_nuki) -> None:
    await _load(hass, make_entry())
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "get_code", {"property_id": "maison", "reservation_key": "abcdef12"}, response=True)
    assert err.value.translation_key in ("reveal_disabled", "no_code")
    with pytest.raises((HomeAssistantError, ServiceValidationError)) as err:
        await call(hass, "reveal_code", {"auth_id": "a" * 24}, response=True)
    assert err.value.translation_key == "admin_required"


async def test_get_code_regenerate_adopt_and_history_services(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.auths.append({"id": "a" * 24, "authId": 5, "type": 0, "name": "Téléphone test", "enabled": True})
    entry = make_entry()
    await _load(hass, entry)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "allow_code_reveal": False})
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "get_code", {"property_id": "maison", "reservation_key": "abcdef12"}, response=True)
    assert err.value.translation_key == "reveal_disabled"
    hass.config_entries.async_update_entry(entry, options={**entry.options, "allow_code_reveal": True})
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "get_code", {"property_id": "maison", "reservation_key": "abcdef12"}, response=True)
    assert err.value.translation_key == "no_code"

    await call(hass, "regenerate_code", {"property_id": "maison", "reservation_key": "abcdef12"})
    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "adopt_authorization", {"auth_id": "0" * 24, "kind": "friends"})
    assert err.value.translation_key == "unknown_auth"
    await call(hass, "adopt_authorization", {"auth_id": "a" * 24, "kind": "friends"})
    assert entry.runtime_data.main.adoptions["a" * 24]["kind"] == "friends"
    out = await call(hass, "get_profile_history", {"property_id": "maison", "limit": 5}, response=True)
    assert out == {"events": []}
