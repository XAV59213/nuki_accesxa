"""Révélation d'un code à la demande : réservée aux administrateurs, jamais dans les états, attributs, événements, journaux ni diagnostics."""

from __future__ import annotations

import logging
from datetime import timedelta

import pytest
from homeassistant.const import MATCH_ALL
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from custom_components.nuki_accesxa.const import DOMAIN
from custom_components.nuki_accesxa.diagnostics import async_get_config_entry_diagnostics

from .test_ha_events import RENTAL, event
from .conftest import async_wait_initial_sync
from .test_ha_setup import make_entry

SECRET_CODE = 654321
AUTH_ID = "0123456789abcdef01234567"


def existing_auth() -> dict:
    """Un code Keypad existant (créé dans l'appli Nuki, donc « importé »), valeur fictive."""
    return {"id": AUTH_ID, "authId": 77, "type": 13, "name": "Famille démo", "enabled": True,
            "code": SECRET_CODE, "lockCount": 4, "allowedWeekDays": 127}


async def _loaded(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await async_wait_initial_sync(hass, entry)


def _reveal(hass: HomeAssistant, auth_id: str, user_id: str | None):
    return hass.services.async_call(
        DOMAIN, "reveal_code", {"auth_id": auth_id}, blocking=True, return_response=True, context=Context(user_id=user_id))


async def test_admin_reveals_an_imported_code(hass: HomeAssistant, fake_nuki, hass_admin_user) -> None:
    fake_nuki.auths.append(existing_auth())
    await _loaded(hass, make_entry())
    result = await _reveal(hass, AUTH_ID, hass_admin_user.id)
    assert result == {"code": SECRET_CODE}
    assert fake_nuki.writes == []  # lecture seule chez Nuki
    again = await _reveal(hass, f"ext:{AUTH_ID}", hass_admin_user.id)  # l'identifiant d'un profil importé est accepté
    assert again == {"code": SECRET_CODE}


@pytest.mark.parametrize("who", ["read_only", "nobody"])
async def test_non_admin_and_anonymous_calls_are_refused(
    hass: HomeAssistant, fake_nuki, hass_read_only_user, who,
) -> None:
    fake_nuki.auths.append(existing_auth())
    await _loaded(hass, make_entry())
    user_id = hass_read_only_user.id if who == "read_only" else None
    with pytest.raises(HomeAssistantError) as err:
        await _reveal(hass, AUTH_ID, user_id)
    assert err.value.translation_key == "admin_required"
    assert str(SECRET_CODE) not in str(err.value)


async def test_unknown_authorization_and_non_code_are_refused(hass: HomeAssistant, fake_nuki, hass_admin_user) -> None:
    fake_nuki.auths.append({**existing_auth(), "id": "ffffffffffffffffffffffff", "type": 0, "code": None, "name": "Appli"})
    await _loaded(hass, make_entry())
    with pytest.raises(HomeAssistantError) as unknown:
        await _reveal(hass, "aaaaaaaaaaaaaaaaaaaaaaaa", hass_admin_user.id)
    assert unknown.value.translation_key == "unknown_auth"
    with pytest.raises(HomeAssistantError) as no_code:
        await _reveal(hass, "ffffffffffffffffffffffff", hass_admin_user.id)
    assert no_code.value.translation_key == "no_code"


async def test_option_off_refuses_and_hides_the_eye(hass: HomeAssistant, fake_nuki, hass_admin_user, hass_ws_client) -> None:
    fake_nuki.auths.append(existing_auth())
    entry = make_entry()
    await _loaded(hass, entry)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "nuki_accesxa/overview"})
    assert (await client.receive_json())["result"]["reveal_allowed"] is True  # activée par défaut
    hass.config_entries.async_update_entry(entry, options={**entry.options, "allow_code_reveal": False})
    with pytest.raises(HomeAssistantError) as err:
        await _reveal(hass, AUTH_ID, hass_admin_user.id)
    assert err.value.translation_key == "reveal_disabled"
    await client.send_json_auto_id({"type": "nuki_accesxa/overview"})
    assert (await client.receive_json())["result"]["reveal_allowed"] is False
    await client.send_json_auto_id({"type": "nuki_accesxa/authorizations"})
    assert (await client.receive_json())["result"]["reveal_allowed"] is False
    await client.send_json_auto_id({"type": "nuki_accesxa/get_code", "property_id": "maison", "reservation_key": "x"})
    assert (await client.receive_json())["error"]["code"] == "reveal_disabled"


async def test_integration_created_code_can_be_revealed_and_never_leaks(
    hass: HomeAssistant, fake_nuki, fake_calendars, hass_admin_user, hass_ws_client, caplog,
) -> None:
    caplog.set_level(logging.DEBUG)
    seen: list = []
    hass.bus.async_listen(MATCH_ALL, lambda ev: seen.append(ev.data))
    now = dt_util.now()
    fake_nuki.auths.append(existing_auth())
    fake_calendars.events["calendar.test"] = [event(now - timedelta(hours=1), now + timedelta(days=3), "Reserved (Jean Dupont)")]
    entry = make_entry([RENTAL])
    await _loaded(hass, entry)
    main = entry.runtime_data.main
    await main.async_refresh()  # indexe le code créé par la rotation
    await hass.async_block_till_done()
    created = next(a for a in fake_nuki.auths if a["id"] != AUTH_ID)
    assert (await _reveal(hass, created["id"], hass_admin_user.id)) == {"code": created["code"]}
    assert (await _reveal(hass, AUTH_ID, hass_admin_user.id)) == {"code": SECRET_CODE}

    # Les cartes reçoivent les listes SANS code : seulement « has_code ».
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "nuki_accesxa/authorizations"})
    auths = (await client.receive_json())["result"]
    await client.send_json_auto_id({"type": "nuki_accesxa/overview"})
    overview = (await client.receive_json())["result"]
    for payload in (auths, overview):
        assert str(SECRET_CODE) not in repr(payload) and str(created["code"]) not in repr(payload)
    assert any(i.get("has_code") for i in next(iter(auths["locks"].values()))["items"])

    # Ni états, ni attributs, ni événements, ni journaux, ni diagnostics.
    secrets = {str(SECRET_CODE), str(created["code"])}
    # journaux de l'intégration (le simulateur de stockage des tests journalise ses propres écritures, hors sujet)
    ours = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("custom_components.nuki_accesxa"))
    states = repr([(s.entity_id, s.state, dict(s.attributes)) for s in hass.states.async_all()])
    diagnostics = repr(await async_get_config_entry_diagnostics(hass, entry))
    for name, blob in (("états", states), ("événements", repr(seen)), ("journaux", ours), ("diagnostics", diagnostics)):
        for secret in secrets:
            assert secret not in blob, f"code visible dans {name}"
