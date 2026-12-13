"""Journal Nuki traité par l'intégration : porte, accès existants (appli, télécommande), refus Keypad, liaison de télécommande.

Faux serveur uniquement : libellés fictifs, aucun code. Les entrées sont injectées dans ``fake_nuki.log`` après le premier cycle.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util

from custom_components.nuki_accesxa.const import DOMAIN
from custom_components.nuki_accesxa.rotation import to_nuki_date

from .conftest import LOCK_ID
from .test_ha_household import _load, home
from .test_ha_platforms import with_options

APP_ID, FOB_ID = "a" * 24, "f" * 24
APP = {"id": APP_ID, "authId": 5, "type": 0, "name": "Téléphone test", "enabled": True, "lockCount": 3}
FOB = {"id": FOB_ID, "authId": 9, "type": 2, "name": "Télécommande test", "enabled": True, "lockCount": 1}
MENAGE = {"id": "dddddddd", "kind": "cleaning", "label": "Ménage", "weekdays": ["mon"], "time_from": "10:00",
          "time_until": "16:00", "notify": False}


@pytest.fixture(autouse=True)
async def notifications(hass: HomeAssistant):
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, "persistent_notification", {})


def _log(log_id: str, minutes_ago: float, **fields) -> dict:
    when = dt_util.utcnow() - timedelta(minutes=minutes_ago)
    return {"id": log_id, "date": to_nuki_date(when), "smartlockId": LOCK_ID, "trigger": 0, "state": 0, "source": 0, **fields}


async def test_log_feeds_door_imported_fob_and_invalid_attempts(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.auths += [dict(APP), dict(FOB)]
    entry = with_options(invalid_threshold=2, properties=[home(profiles=[MENAGE])])
    await _load(hass, entry)
    main, locks = entry.runtime_data.main, entry.runtime_data.locks
    fired: dict[str, list] = {}
    for name in ("nuki_accesxa_fob_used", "nuki_accesxa_invalid_code"):
        hass.bus.async_listen(name, lambda e, n=name: fired.setdefault(n, []).append(e.data))

    await hass.services.async_call(DOMAIN, "link_fob", {"auth_id": FOB_ID, "property_id": "maison", "profile_id": "dddddddd"},
                                   blocking=True)
    assert main.fob_link(FOB_ID)["label"] == "Ménage"
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(DOMAIN, "link_fob", {"auth_id": APP_ID, "property_id": "maison", "profile_id": "dddddddd"},
                                       blocking=True)
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(DOMAIN, "link_fob", {"auth_id": FOB_ID, "property_id": "maison", "profile_id": "zzzzzzzz"},
                                       blocking=True)

    fake_nuki.log += [
        _log("l-door-open", 4, action=240),
        _log("l-door-closed", 3.5, action=241),
        _log("l-app", 3, action=1, authId=APP_ID),
        _log("l-fob", 2.5, action=1, trigger=2, authId=FOB_ID),
        _log("l-bad-1", 2, action=1, trigger=255, state=224),
        _log("l-bad-2", 1.5, action=1, trigger=255, state=224),
        _log("l-bad-3", 1, action=1, trigger=255, state=224),
    ]
    await locks.async_refresh()
    await hass.async_block_till_done()

    stored = main._stored
    assert [h["action"] for h in stored["door_history"]][-2:] == ["door_opened", "door_closed"]
    assert any(h["auth_id"] == APP_ID and h["method"] == "app" for h in stored["imported_history"])
    assert fired["nuki_accesxa_fob_used"][0]["profile_id"] == "dddddddd"
    assert fired["nuki_accesxa_invalid_code"][-1]["count"] >= 2
    issues = ir.async_get(hass).issues
    assert any(d == DOMAIN and i.endswith(f"invalid_{LOCK_ID}") for d, i in issues)
    assert all(set(r) <= {"date", "ts", "method"} for r in fired["nuki_accesxa_invalid_code"][-1]["recent"])  # aucun code

    journal = main._imported_journal("maison", None)
    assert journal and journal[0]["auth_id"] in (APP_ID, FOB_ID)
    assert main._imported_journal("ailleurs", None) == []

    every = main.activity_journal("maison", include_imported=True)
    channels = {h.get("channel") for h in every}
    assert {"door", "imported"} <= channels and any(h.get("auth_id") == FOB_ID for h in every)
    assert main.activity_journal("ailleurs", include_imported=True) == []
    only_fob = main.activity_journal("maison", "dddddddd", include_imported=True)
    assert only_fob and all(h.get("profile_id") == "dddddddd" for h in only_fob)

    await hass.services.async_call(DOMAIN, "link_fob", {"auth_id": FOB_ID, "property_id": "maison"}, blocking=True)
    assert main.fob_link(FOB_ID) is None
