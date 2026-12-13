"""Commandes WebSocket des cartes : séjours, code à la demande, créneaux, autorisations, profils, erreurs de format."""

from __future__ import annotations

import re
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.nuki_accesxa import coordinator as coordinator_module

from .conftest import LOCK_ID
from .test_ha_events import RENTAL, event
from .test_ha_household import _load, home
from .test_ha_setup import make_entry

MENAGE = {"id": "dddddddd", "kind": "cleaning", "label": "Ménage", "weekdays": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
          "time_from": "10:00", "time_until": "16:00", "notify": False}
PIN = re.compile(r"^[1-9]{6}$")


@pytest.fixture(autouse=True)
def quick():
    with patch.object(coordinator_module, "AUTH_PROPAGATION_TIMEOUT", 0.2), \
            patch.object(coordinator_module, "AUTH_PROPAGATION_INTERVAL", 0.05), \
            patch.object(coordinator_module, "API_PAUSE", 0):
        yield


async def _ask(client, **msg):
    await client.send_json_auto_id(msg)
    return await client.receive_json()


@pytest.mark.parametrize("command", ["stays", "profile_slots", "access_plan"])
async def test_bad_dates_are_rejected(hass: HomeAssistant, hass_ws_client, fake_nuki, command) -> None:
    await _load(hass, make_entry())
    client = await hass_ws_client(hass)
    reply = await _ask(client, type=f"nuki_accesxa/{command}", start="pas une date", end="2026-12-31T00:00:00")
    assert reply["success"] is False and reply["error"]["code"] == "invalid_format"


async def test_stays_code_and_slots(hass: HomeAssistant, hass_ws_client, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now + timedelta(hours=20), now + timedelta(days=3), "Reserved (Jean Dupont)")]
    rental = {**RENTAL, "profiles": [MENAGE, {**MENAGE, "id": "eeeeeeee", "label": "Jardin", "enabled": False}],
              "cleaner_enabled": True, "cleaner_default_hours": 3, "cleaner_max_hours": 6}
    entry = make_entry([rental, home("annexe", profiles=[{**MENAGE, "id": "ffffffff", "label": "Voisin", "kind": "friends"}])])
    await _load(hass, entry)
    client = await hass_ws_client(hass)
    window = {"start": (now - timedelta(days=1)).isoformat(), "end": (now + timedelta(days=10)).isoformat()}

    stays = (await _ask(client, type="nuki_accesxa/stays", property_id="annexe", **window))["result"]["stays"]
    assert stays == []
    stays = (await _ask(client, type="nuki_accesxa/stays", property_id="maison", **window))["result"]["stays"]
    assert len(stays) == 1 and "Dupont" not in repr(stays) and "code" not in stays[0]
    key = stays[0]["key"]

    got = await _ask(client, type="nuki_accesxa/get_code", property_id="maison", reservation_key=key)
    assert got["success"] and PIN.match(str(got["result"]["code"]))
    none = await _ask(client, type="nuki_accesxa/get_code", property_id="maison", reservation_key="inconnu")
    assert none["error"]["code"] == "no_code"
    unknown = await _ask(client, type="nuki_accesxa/get_code", property_id="ailleurs", reservation_key=key)
    assert unknown["error"]["code"] == "not_found"
    hass.config_entries.async_update_entry(entry, options={**entry.options, "allow_code_reveal": False})
    off = await _ask(client, type="nuki_accesxa/get_code", property_id="maison", reservation_key=key)
    assert off["error"]["code"] == "reveal_disabled"

    slots = (await _ask(client, type="nuki_accesxa/profile_slots", **window))["result"]["slots"]
    ids = {s["profile_id"] for s in slots}
    assert "dddddddd" in ids and "ffffffff" in ids and "eeeeeeee" not in ids  # profil suspendu : pas de créneau
    only = (await _ask(client, type="nuki_accesxa/profile_slots", property_id="annexe", **window))["result"]["slots"]
    assert {s["profile_id"] for s in only} == {"ffffffff"}

    history = (await _ask(client, type="nuki_accesxa/profile_history", property_id="annexe"))["result"]
    assert [p["id"] for p in history["profiles"]] == ["ffffffff"]


async def test_turnover_slots_and_authorizations_filter(hass: HomeAssistant, hass_ws_client, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [
        event(now + timedelta(days=1), now + timedelta(days=3)), event(now + timedelta(days=4), now + timedelta(days=6))]
    rental = {**RENTAL, "profiles": [MENAGE], "turnover": {"enabled": True, "profile_id": "dddddddd"}}
    fake_nuki.auths.append({"id": "c" * 24, "authId": 7, "type": 2, "name": "Badge test", "enabled": True})
    entry = make_entry([rental])
    await _load(hass, entry)
    client = await hass_ws_client(hass)
    window = {"start": now.isoformat(), "end": (now + timedelta(days=10)).isoformat()}
    slots = (await _ask(client, type="nuki_accesxa/profile_slots", **window))["result"]["slots"]
    assert all(s["profile_id"] == "dddddddd" for s in slots)

    every = (await _ask(client, type="nuki_accesxa/authorizations"))["result"]
    other = (await _ask(client, type="nuki_accesxa/authorizations", lock_id="999"))["result"]
    assert str(LOCK_ID) in repr(every) and str(LOCK_ID) not in repr(other)
