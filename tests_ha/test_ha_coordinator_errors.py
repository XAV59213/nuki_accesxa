"""Coordinateur principal : erreurs Nuki pendant un cycle, utilisateurs du compte, lecture de code et rattachement (adoption)."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from custom_components.nuki_accesxa.api import (
    NukiApiAuthError, NukiApiConnectionError, NukiApiError, NukiApiForbiddenError, NukiApiRateLimitError,
)

from custom_components.nuki_accesxa import coordinator as coordinator_module, night_ha

from .test_ha_events import RENTAL, event
from .test_ha_household import _load
from .test_ha_setup import make_entry

APP_ID, CODE_ID = "a" * 24, "c" * 24
APP = {"id": APP_ID, "authId": 5, "type": 0, "name": "Téléphone test", "enabled": True}
MANUAL = {"id": CODE_ID, "authId": 6, "type": 13, "name": "Code manuel test", "enabled": True, "code": [234567]}


@pytest.fixture(autouse=True)
async def notifications(hass: HomeAssistant):
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, "persistent_notification", {})


async def _cycle(hass: HomeAssistant, main) -> None:
    await main.async_refresh()
    await hass.async_block_till_done()


@pytest.mark.parametrize(("error", "expected"), [
    (NukiApiConnectionError(None, "x"), "unreachable"), (NukiApiRateLimitError(30), "rate_limited"), (NukiApiError(500, "x"), "nuki_500"),
])
async def test_cycle_errors_keep_the_last_state(hass: HomeAssistant, fake_nuki, error, expected) -> None:
    entry = make_entry()
    await _load(hass, entry)
    main = entry.runtime_data.main
    with patch.object(main.api, "async_get_auths", AsyncMock(side_effect=error)):
        await _cycle(hass, main)
    assert main.data["maison"].last_error == expected
    await _cycle(hass, main)
    assert main.data["maison"].last_error is None


async def test_auth_error_during_a_cycle_starts_reauth(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()
    await _load(hass, entry)
    main = entry.runtime_data.main
    with patch.object(main.api, "async_get_auths", AsyncMock(side_effect=NukiApiAuthError(401, "x"))):
        await _cycle(hass, main)
    assert main.last_update_success is False
    assert any(f["context"]["source"] == "reauth" for f in hass.config_entries.flow.async_progress_by_handler("nuki_accesxa"))


async def test_account_users_errors(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()
    await _load(hass, entry)
    main = entry.runtime_data.main
    for error, expected in ((NukiApiForbiddenError(403, "x"), "forbidden"), (NukiApiError(502, "x"), "nuki_502")):
        main._users_at = None
        with patch.object(main.api, "async_get_account_users", AsyncMock(side_effect=error)):
            await _cycle(hass, main)
        assert main.users_error == expected
    main._users_at = None
    await _cycle(hass, main)
    assert main.users_error is None


async def test_reveal_and_adopt_guards(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.auths += [dict(APP), dict(MANUAL)]
    entry = make_entry()
    await _load(hass, entry)
    main = entry.runtime_data.main
    with pytest.raises(HomeAssistantError) as err:
        await main.async_reveal_code("0" * 24)
    assert err.value.translation_key == "unknown_auth"
    assert await main.async_reveal_code(CODE_ID) == 234567  # code lu chez Nuki, jamais conservé
    with pytest.raises(HomeAssistantError) as err:
        await main.async_reveal_code(APP_ID)
    assert err.value.translation_key == "no_code"
    fake_nuki.auths = [a for a in fake_nuki.auths if a["id"] != CODE_ID]  # retirée entre deux cycles
    with pytest.raises(HomeAssistantError) as err:
        await main.async_reveal_code(CODE_ID)
    assert err.value.translation_key == "unknown_auth"

    for args, key in (
        (("0" * 24, "family", None), "unknown_auth"),
        ((APP_ID, "family", None, "ailleurs"), "unknown_property"),
        ((APP_ID, "family", "person.inconnu"), "invalid_input"),
        ((APP_ID, "pas_un_type", None), "invalid_input"),
    ):
        with pytest.raises(HomeAssistantError) as err:
            await main.async_adopt(*args)
        assert err.value.translation_key == key, args
    await main.async_adopt(APP_ID, "friends", None)
    assert main.adoptions[APP_ID]["kind"] == "friends"
    await main.async_adopt(APP_ID, None, None)
    assert APP_ID not in main.adoptions


async def test_a_failing_home_step_does_not_stop_the_tick(hass: HomeAssistant, fake_nuki, caplog) -> None:
    entry = make_entry()
    await _load(hass, entry)
    main = entry.runtime_data.main
    for error in (HomeAssistantError("x"), NukiApiError(500, "x"), RuntimeError("x")):
        with patch.object(night_ha, "async_night_tick", AsyncMock(side_effect=error)):
            await main._async_tick()
    assert sum("Home feature step" in r.getMessage() for r in caplog.records) >= 3


async def test_access_info_and_regenerate(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    from datetime import timedelta
    from homeassistant.util import dt as dt_util

    with patch.object(coordinator_module, "AUTH_PROPAGATION_TIMEOUT", 0.2), \
            patch.object(coordinator_module, "AUTH_PROPAGATION_INTERVAL", 0.05), patch.object(coordinator_module, "API_PAUSE", 0):
        now = dt_util.now()
        fake_calendars.events["calendar.test"] = [event(now + timedelta(hours=20), now + timedelta(days=3))]
        entry = make_entry([{**RENTAL, "profiles": [{"id": "dddddddd", "kind": "cleaning", "label": "Ménage",
                                                     "weekdays": ["mon"], "time_from": "10:00", "time_until": "16:00"}]}])
        await _load(hass, entry)
        main = entry.runtime_data.main
        key = next(iter(main.data["maison"].code_status))
        info = main.access_info("maison", key=key)
        assert info["arrival"] and info["code"] is not None
        assert main.access_info("maison", profile_id="dddddddd")["kind"] == "cleaning"
        for kwargs, err_key in (({"property_id": "ailleurs"}, "unknown_property"),
                                ({"property_id": "maison", "profile_id": "zzzzzzzz"}, "profile_not_found")):
            with pytest.raises(HomeAssistantError) as err:
                main.access_info(**kwargs)
            assert err.value.translation_key == err_key
        before = {a["id"] for a in fake_nuki.auths}
        await main.async_regenerate("maison", key)
        await hass.async_block_till_done()
        assert {a["id"] for a in fake_nuki.auths} != before  # ancien code supprimé, nouveau créé
        with pytest.raises(HomeAssistantError):
            await main.async_regenerate("ailleurs", key)
