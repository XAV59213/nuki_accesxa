"""Couverture : codes temporaires, mode vacances (cas limites, sans code ni nom de voyageur)."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from custom_components.nuki_accesxa import tempcodes_ha, vacation_ha
from custom_components.nuki_accesxa.api import NukiApiError

from .conftest import LOCK_ID
from .test_ha_care import _vacation_home, frozen, main_of  # noqa: F401
from .test_ha_household import _load, home
from .test_ha_setup import make_entry

LOCK = str(LOCK_ID)


async def _main(hass: HomeAssistant, fake_nuki):
    entry = make_entry([home()])
    await _load(hass, entry)
    return main_of(entry)


def _rec(**extra):
    now = dt_util.utcnow()
    return {"property_id": "maison", "created": now.isoformat(), "valid_from": now.isoformat(),
            "valid_until": (now + timedelta(hours=1)).isoformat(), **extra}


async def test_temp_sync_state_edge_cases(hass: HomeAssistant, fake_nuki, frozen) -> None:
    main = await _main(hass, fake_nuki)
    now = dt_util.utcnow()
    assert tempcodes_ha.synced_state(main, "aaaaaaaa", _rec(property_id="fantome"), now) is None  # maison inconnue
    main._temp_seen.pop(LOCK, None)
    assert tempcodes_ha.synced_state(main, "aaaaaaaa", _rec(verified_at=now.isoformat()), now) is True
    assert tempcodes_ha.synced_state(main, "aaaaaaaa", _rec(), now) is None  # pas encore de relevé
    main._temp_seen[LOCK] = (now - timedelta(hours=2), set())  # relevé plus ancien que le contrôle de création
    assert tempcodes_ha.synced_state(main, "aaaaaaaa", _rec(verified_at=now.isoformat()), now) is True
    assert tempcodes_ha.synced_state(main, "aaaaaaaa", _rec(), now) is None


async def test_temp_check_sync_skips_other_homes_and_expired_codes(hass: HomeAssistant, fake_nuki, frozen) -> None:
    main = await _main(hass, fake_nuki)
    prop = main.prop_by_id("maison")
    recs = tempcodes_ha.records(main)
    recs["bbbbbbbb"] = _rec(property_id="autre")
    recs["cccccccc"] = _rec(valid_until=(dt_util.utcnow() - timedelta(hours=1)).isoformat())
    with patch.object(main, "clear_issue") as clear:
        await tempcodes_ha.async_check_sync(main, prop, {LOCK: []})
    clear.assert_called_once_with("tempsync_cccccccc")
    assert "error" not in recs["bbbbbbbb"] and "error" not in recs["cccccccc"]


async def test_temp_create_validation_and_key_collision(hass: HomeAssistant, fake_nuki, frozen) -> None:
    main = await _main(hass, fake_nuki)
    with pytest.raises(HomeAssistantError) as err:
        await tempcodes_ha.async_create(main, "inconnue", "1h")
    assert err.value.translation_key == "unknown_property"
    with pytest.raises(HomeAssistantError) as err:
        await tempcodes_ha.async_create(main, "maison", "banane")
    assert err.value.translation_key == "temp_invalid_duration"
    tempcodes_ha.records(main)["deadbeef"] = _rec()
    with patch.object(tempcodes_ha, "new_temp_key", side_effect=["deadbeef", "cafebabe"]):
        out = await tempcodes_ha.async_create(main, "maison", "1h")
    assert out["key"] == "cafebabe"


async def test_temp_rollback_survives_nuki_error_and_helpers(hass: HomeAssistant, fake_nuki, frozen) -> None:
    main = await _main(hass, fake_nuki)
    tempcodes_ha.records(main)["deadbeef"] = _rec()
    main._stored["codes"]["maison:deadbeef"] = 123456  # code fictif de test
    with patch.object(tempcodes_ha, "async_delete", AsyncMock(side_effect=NukiApiError(500, "boom"))):
        await tempcodes_ha._rollback(main, "deadbeef")
    assert "deadbeef" not in tempcodes_ha.records(main) and "maison:deadbeef" not in main._stored["codes"]
    assert await tempcodes_ha._purge_on_locks(main, None, "inconnue") is True  # rien à supprimer : maison inconnue
    with pytest.raises(HomeAssistantError) as err:
        await tempcodes_ha.async_delete(main, "inconnue")
    assert err.value.translation_key == "temp_unknown"
    assert await tempcodes_ha.async_note_use(main, "inconnue", dt_util.utcnow()) is False


async def test_temp_sweep_postpones_when_nuki_refuses(hass: HomeAssistant, fake_nuki, frozen) -> None:
    main = await _main(hass, fake_nuki)
    tempcodes_ha.records(main)["deadbeef"] = _rec(valid_until=(dt_util.utcnow() - timedelta(hours=1)).isoformat())
    with patch.object(tempcodes_ha, "_purge_on_locks", AsyncMock(side_effect=NukiApiError(500, "boom"))):
        await tempcodes_ha.async_sweep(main)
    assert not tempcodes_ha.records(main)["deadbeef"].get("tombstone")  # réessayé au cycle suivant


# ---------------------------------------------------------------- vacances
async def test_vacation_replace_end_and_schedule_edge_cases(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _vacation_home(hass, fake_nuki)
    prop = main.prop_by_id("maison")
    with pytest.raises(HomeAssistantError) as err:
        await vacation_ha.async_set(main, "inconnue", True)
    assert err.value.translation_key == "unknown_property"
    with patch.object(main, "residence_type", return_value="rental"), pytest.raises(HomeAssistantError) as err:
        await vacation_ha.async_set(main, "maison", True)
    assert err.value.translation_key == "vacation_not_primary"

    await vacation_ha.async_set(main, "maison", True)
    assert vacation_ha.is_active(main, "maison")
    with pytest.raises(HomeAssistantError) as err:  # un nouveau réglage pendant une vacance active passe d'abord par la fin
        await vacation_ha.async_set(main, "maison", True)
    assert err.value.translation_key == "vacation_ending"
    await vacation_ha.async_set(main, "maison", False)  # déjà en fin : rien de plus à faire
    await main._async_tick()
    await main._async_tick()
    await hass.async_block_till_done()
    assert main._stored["vacation"]["maison"]["mode"] == "off"

    today = dt_util.as_local(frozen.now).date()
    await vacation_ha.async_set(main, "maison", True, start=(today + timedelta(days=2)).isoformat(), end=(today + timedelta(days=4)).isoformat())
    assert main._stored["vacation"]["maison"]["mode"] == "scheduled"
    await vacation_ha.async_set(main, "maison", False)  # annuler un séjour prévu
    assert main._stored["vacation"]["maison"]["mode"] == "off"

    rec = {"mode": "scheduled", "start": "2020-01-01", "end": "2020-01-02"}  # période déjà passée
    await vacation_ha._activate_if_due(main, prop, rec, today)
    assert rec == {"mode": "off"}


async def test_vacation_adopted_options_and_authorization_steps(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _vacation_home(hass, fake_nuki)
    prop = main.prop_by_id("maison")
    with patch.object(vacation_ha, "_adopted", return_value=[{"auth_id": "A1", "label": "Voisin"}]):
        assert {"id": "A1", "label": "Voisin", "source": "adopted"} in vacation_ha.keep_options(main, prop)
    rec = {"auth_todo": [{"lock": LOCK, "auth": "absente"}]}  # l'accès n'existe plus chez Nuki
    assert await vacation_ha._step_auths(main, rec, "auth_todo", "auth_done", False) == (True, False)
    assert rec["auth_todo"] == []
    main.auth_index = {LOCK: {"A1": {"type": 13, "name": "x"}}}
    rec = {"auth_todo": [{"lock": LOCK, "auth": "A1"}]}
    with patch.object(main, "async_set_auth_enabled", AsyncMock(side_effect=HomeAssistantError("refus"))):
        assert await vacation_ha._step_auths(main, rec, "auth_todo", "auth_done", False) == (True, False)
    assert rec["auth_todo"] == [] and not rec.get("auth_done")  # erreur propre à cet accès : on passe au suivant
