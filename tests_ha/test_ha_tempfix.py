"""Codes temporaires : jamais « actif » sans autorisation réelle chez Nuki (correctif 0.13.0 d'un cas réel)."""

from __future__ import annotations

import json
import logging
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events

from custom_components.nuki_accesxa import tempcodes_ha
from custom_components.nuki_accesxa.codes import managed_name
from custom_components.nuki_accesxa.const import DOMAIN

from . import test_ha_care
from .test_ha_care import main_of, no_pin
from .test_ha_household import _load, home
from .test_ha_setup import make_entry


frozen = test_ha_care.frozen  # horloge figée (fixture partagée)


@pytest.fixture(autouse=True)
def quick_wait():
    """L'attente réelle d'une autorisation (60 s) est ramenée à une fraction de seconde."""
    with patch.object(tempcodes_ha, "AUTH_PROPAGATION_TIMEOUT", 0.3), patch.object(tempcodes_ha, "AUTH_PROPAGATION_INTERVAL", 0.1), \
            patch.object(tempcodes_ha, "API_PAUSE", 0):
        yield


async def _create(hass: HomeAssistant, admin=None, **extra):
    data = {"property_id": "maison", "duration": "2h", "label": "Livreur", **extra}
    ctx = Context(user_id=admin.id) if admin else None
    return await hass.services.async_call(DOMAIN, "create_temporary_code", data, blocking=True, return_response=True, context=ctx)


def _warnings(caplog) -> str:
    """Messages d'avertissement de l'intégration (le débogage du banc de test écrit le stockage, codes compris)."""
    return "\n".join(r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING)


def _temp(main):
    return tempcodes_ha.temp_list(main, "maison")


def _tmp_auths(fake_nuki):
    return [a for a in fake_nuki.auths if "TMP-" in (a.get("name") or "")]


def _issue(hass: HomeAssistant, entry, key: str):
    return ir.async_get(hass).async_get_issue(DOMAIN, f"{entry.entry_id}_tempsync_{key}")


async def test_create_sends_remote_allowed_false_and_records_verification(hass: HomeAssistant, fake_nuki, hass_admin_user) -> None:
    entry = make_entry([home()])
    await _load(hass, entry)
    out = await _create(hass, hass_admin_user)
    assert fake_nuki.puts[-1]["remoteAllowed"] is False and fake_nuki.puts[-1]["type"] == 13
    rec = tempcodes_ha.records(main_of(entry))[out["key"]]
    assert rec["verified_at"] and "error" not in rec
    assert [v["status"] for v in _temp(main_of(entry))] == ["active"] and _temp(main_of(entry))[0]["synced"] is True


async def test_create_without_lock_is_refused_before_anything_is_stored(hass: HomeAssistant, fake_nuki, caplog) -> None:
    entry = make_entry([home(smartlock_ids=[])])
    await _load(hass, entry)
    main = main_of(entry)
    before = len(fake_nuki.writes)
    with caplog.at_level(logging.WARNING), pytest.raises(HomeAssistantError) as err:
        await _create(hass)
    assert err.value.translation_key == "temp_no_lock"
    assert tempcodes_ha.records(main) == {} and not any(k.endswith(":" + k.split(":")[-1]) and "TMP" in k for k in main._stored["codes"])
    assert len(fake_nuki.writes) == before and "no lock is configured" in caplog.text


async def test_create_rolls_back_and_raises_when_nuki_never_creates_the_auth(hass: HomeAssistant, fake_nuki, caplog) -> None:
    entry = make_entry([home()])
    await _load(hass, entry)
    main = main_of(entry)
    events = async_capture_events(hass, "nuki_accesxa_temp_code")
    codes_before = dict(main._stored["codes"])
    fake_nuki.drop_puts = True  # 204 sans création
    with caplog.at_level(logging.WARNING), pytest.raises(HomeAssistantError) as err:
        await _create(hass)
    assert err.value.translation_key == "temp_not_synced" and err.value.translation_placeholders["lock"]
    assert tempcodes_ha.records(main) == {} and main._stored["codes"] == codes_before  # plus aucune trace locale
    assert _tmp_auths(fake_nuki) == [] and _temp(main) == []
    assert "was not visible on Nuki lock" in caplog.text and "rolled back" in caplog.text
    assert [e.data["type"] for e in events] == ["failed"]
    assert hass.states.get("sensor.maison_temporary_codes").state == "0"
    logs = _warnings(caplog)
    no_pin(logs, [e.data for e in events], str(err.value))
    assert not any(str(p["code"]) in logs for p in fake_nuki.puts)  # le code n'est jamais journalisé


async def test_create_logs_api_error_without_code_and_rolls_back(hass: HomeAssistant, fake_nuki, caplog) -> None:
    entry = make_entry([home()])
    await _load(hass, entry)
    main = main_of(entry)
    fake_nuki.put_error = 500
    with caplog.at_level(logging.WARNING), pytest.raises(HomeAssistantError) as err:
        await _create(hass)
    assert err.value.translation_key == "api_error"
    assert "creation failed on Nuki lock" in caplog.text and "HTTP 500" in caplog.text
    assert tempcodes_ha.records(main) == {} and _tmp_auths(fake_nuki) == []
    no_pin(_warnings(caplog))


async def test_ghost_code_is_flagged_error_then_retried_with_a_new_code(hass: HomeAssistant, fake_nuki, hass_admin_user) -> None:
    entry = make_entry([home()])
    await _load(hass, entry)
    main = main_of(entry)
    events = async_capture_events(hass, "nuki_accesxa_temp_code")
    out = await _create(hass, hass_admin_user)
    fake_nuki.auths = [a for a in fake_nuki.auths if "TMP-" not in a["name"]]  # supprimé dans l'appli Nuki / jamais appliqué
    await main.async_refresh()
    await hass.async_block_till_done()
    view = _temp(main)[0]
    assert view["status"] == "error" and view["synced"] is False  # jamais « Actif »
    assert tempcodes_ha.records(main)[out["key"]]["error"]
    assert _issue(hass, entry, out["key"]) is not None
    assert [e.data["type"] for e in events][-1] == "missing" and "code" not in events[-1].data
    assert hass.states.get("sensor.maison_temporary_codes").state == "0"
    await main.async_refresh()  # idempotent : un seul événement
    assert [e.data["type"] for e in events].count("missing") == 1
    # nouvelle tentative : même libellé, nouveau code, ancienne ligne retirée
    retry = await hass.services.async_call(DOMAIN, "retry_temporary_code", {"property_id": "maison", "key": out["key"]},
                                           blocking=True, return_response=True, context=Context(user_id=hass_admin_user.id))
    assert retry["key"] != out["key"] and retry["label"] == "Livreur" and retry["revealed"] and len(str(retry["code"])) == 6
    assert out["key"] not in tempcodes_ha.records(main) and len(_tmp_auths(fake_nuki)) == 1
    assert _issue(hass, entry, out["key"]) is None
    await main.async_refresh()
    assert [v["status"] for v in _temp(main)] == ["active"]


async def test_ghost_code_can_be_deleted_and_never_returns_a_code_to_automations(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry([home()])
    await _load(hass, entry)
    main = main_of(entry)
    out = await _create(hass)
    fake_nuki.auths = []
    await main.async_refresh()
    assert _temp(main)[0]["status"] == "error"
    retry = await hass.services.async_call(DOMAIN, "retry_temporary_code", {"property_id": "maison", "key": out["key"]},
                                           blocking=True, return_response=True)  # automatisation : pas de code
    assert retry["code"] is None and retry["revealed"] is False
    await hass.services.async_call(DOMAIN, "delete_temporary_code", {"property_id": "maison", "key": retry["key"]}, blocking=True)
    assert tempcodes_ha.records(main) == {} and _tmp_auths(fake_nuki) == [] and _temp(main) == []


async def test_legacy_ghost_at_startup_is_pending_during_grace_then_error(hass: HomeAssistant, fake_nuki) -> None:
    """Code créé par la 0.12.1 (sans contrôle) et jamais apparu chez Nuki : « en attente » puis « erreur »."""
    entry = make_entry([home()])
    await _load(hass, entry)
    main = main_of(entry)
    now = dt_util.utcnow()
    recs = tempcodes_ha.records(main)
    recs["aaaa0001"] = {"property_id": "maison", "label": "Livreur", "created": (now - timedelta(seconds=30)).isoformat(),
                        "valid_from": now.isoformat(), "valid_until": (now + timedelta(hours=2)).isoformat(),
                        "single_use": False, "used_at": None, "source": "service"}
    recs["aaaa0002"] = {**recs["aaaa0001"], "label": "Artisan", "created": (now - timedelta(minutes=30)).isoformat()}
    main._stored["codes"]["maison:aaaa0001"] = 111222
    main._stored["codes"]["maison:aaaa0002"] = 333444
    await main.async_refresh()
    status = {v["key"]: v["status"] for v in _temp(main)}
    assert status == {"aaaa0001": "pending", "aaaa0002": "error"}
    assert "error" not in recs["aaaa0001"] and recs["aaaa0002"]["error"]
    assert _issue(hass, entry, "aaaa0002") is not None and _issue(hass, entry, "aaaa0001") is None
    # le code finit par apparaître : l'erreur disparaît
    fake_nuki.auths.append({"id": "f" * 24, "type": 13, "enabled": True, "name": managed_name(main.prefix, "aaaa0002", "temp"), "code": 333444})
    await main.async_refresh()
    assert {v["key"]: v["status"] for v in _temp(main)}["aaaa0002"] == "active" and "error" not in recs["aaaa0002"]
    assert _issue(hass, entry, "aaaa0002") is None
    await hass.async_block_till_done()


async def test_retry_refused_when_less_than_five_minutes_remain_or_unknown(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry([home()])
    await _load(hass, entry)
    main = main_of(entry)
    now = dt_util.utcnow()
    tempcodes_ha.records(main)["bbbb0001"] = {
        "property_id": "maison", "label": "x", "created": (now - timedelta(minutes=30)).isoformat(), "valid_from": now.isoformat(),
        "valid_until": (now + timedelta(minutes=3)).isoformat(), "single_use": False, "used_at": None, "source": "service"}
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(DOMAIN, "retry_temporary_code", {"property_id": "maison", "key": "bbbb0001"}, blocking=True, return_response=True)
    assert err.value.translation_key == "temp_retry_expired"
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(DOMAIN, "retry_temporary_code", {"property_id": "maison", "key": "cccc0001"}, blocking=True, return_response=True)
    assert err.value.translation_key == "temp_unknown"


async def test_error_state_exposes_no_code_in_states_diagnostics_or_websocket(hass: HomeAssistant, fake_nuki, hass_ws_client, frozen) -> None:
    from custom_components.nuki_accesxa.diagnostics import async_get_config_entry_diagnostics

    entry = make_entry([home()])
    await _load(hass, entry)
    main = main_of(entry)
    await _create(hass)
    code = str(next(p["code"] for p in fake_nuki.puts if "TMP" in p["name"]))
    fake_nuki.auths = []
    await main.async_refresh()
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/overview"})
    care = (await client.receive_json())["result"]["properties"][0]["care"]
    assert care["temp_codes"][0]["status"] == "error"
    blob = json.dumps([care, [dict(s.attributes) for s in hass.states.async_all()], repr(await async_get_config_entry_diagnostics(hass, entry))], default=str)
    assert code not in blob and "Livreur" not in repr(await async_get_config_entry_diagnostics(hass, entry))
    no_pin(care)
