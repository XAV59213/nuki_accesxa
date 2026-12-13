"""Points de fiabilité de l'audit du 13/12/2026 (vrai Home Assistant, faux Nuki, aucune écriture réelle).

1. Flux iCal vide ou tronqué : un code n'est supprimé qu'après N synchronisations réussies sans la réservation,
   jamais pendant un séjour en cours ou imminent (problème dans Réparations à la place).
3. Limite de codes par appareil : 100 sur Smart Lock 1.0/2.0 et Opener.
4. Suppression acceptée (204) mais pas appliquée : compteur, backoff exponentiel, problème, puis levée.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir

from custom_components.nuki_accesxa import coordinator as coordinator_module
from custom_components.nuki_accesxa.const import DOMAIN

from .conftest import LOCK_ID
from .test_ha_care import frozen, quick_lock_confirmation  # noqa: F401
from .test_ha_events import RENTAL, event
from .test_ha_household import _load
from .test_ha_setup import make_entry

CAL = "calendar.test"
PIN = re.compile(r"(?<![\w.])[1-9]{6}(?![\w])")


@pytest.fixture(autouse=True)
def quick_waits():
    with patch.object(coordinator_module, "AUTH_PROPAGATION_TIMEOUT", 0.3), patch.object(coordinator_module, "AUTH_PROPAGATION_INTERVAL", 0.1), \
            patch.object(coordinator_module, "API_PAUSE", 0):
        yield


def guest_codes(fake_nuki) -> list[dict]:
    return [a for a in fake_nuki.auths if "VOY-" in (a.get("name") or "")]


def deletes(fake_nuki) -> int:
    return len([c for c in fake_nuki.calls if c[0] == "DELETE"])


def issue(hass: HomeAssistant, entry, issue_id: str):
    return ir.async_get(hass).async_get_issue(DOMAIN, f"{entry.entry_id}_{issue_id}")


async def cycle(hass: HomeAssistant, main) -> None:
    await main.async_refresh()
    await hass.async_block_till_done()


async def start(hass: HomeAssistant, fake_calendars, events, **options):
    fake_calendars.events[CAL] = events
    entry = make_entry([RENTAL])
    if options:
        entry = type(entry)(domain=DOMAIN, unique_id=DOMAIN, title=entry.title, data=dict(entry.data), options={**entry.options, **options})
    await _load(hass, entry)
    return entry, entry.runtime_data.main


def mine(caplog) -> str:
    return "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("custom_components.nuki_accesxa"))


# ============================================================================ 1) flux vide ou tronqué
async def test_future_stay_code_deleted_only_after_three_missing_syncs(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    stay = event(t0 + timedelta(hours=36), t0 + timedelta(days=4))  # dans la fenêtre de création (J-2), à plus de 24 h
    entry, main = await start(hass, fake_calendars, [stay])
    assert len(guest_codes(fake_nuki)) == 1
    fake_calendars.events[CAL] = []  # flux « réussi » mais vide (panne Airbnb/Booking)
    await cycle(hass, main)
    await cycle(hass, main)
    assert len(guest_codes(fake_nuki)) == 1 and deletes(fake_nuki) == 0  # 2 synchronisations : code conservé
    await cycle(hass, main)
    assert guest_codes(fake_nuki) == [] and deletes(fake_nuki) == 1  # 3e synchronisation consécutive : suppression
    assert not any(main._stored["missing"].values())  # compteurs nettoyés


async def test_reappearing_reservation_resets_the_counter(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    stay = event(t0 + timedelta(hours=40), t0 + timedelta(days=4))
    entry, main = await start(hass, fake_calendars, [stay])
    for feed in ([], [], [stay], [], []):  # disparition, réapparition, nouvelle disparition : jamais 3 d'affilée
        fake_calendars.events[CAL] = feed
        await cycle(hass, main)
    assert len(guest_codes(fake_nuki)) == 1 and deletes(fake_nuki) == 0


async def test_option_one_sync_restores_immediate_deletion(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    entry, main = await start(hass, fake_calendars, [event(t0 + timedelta(hours=36), t0 + timedelta(days=4))],
                              missing_syncs_before_delete=1)
    assert main.missing_syncs == 1
    fake_calendars.events[CAL] = []
    await cycle(hass, main)
    assert guest_codes(fake_nuki) == []


async def test_in_progress_stay_is_never_deleted_and_raises_a_repair(
    hass: HomeAssistant, fake_nuki, fake_calendars, frozen, caplog,
) -> None:
    caplog.set_level(logging.DEBUG)
    t0 = frozen.now
    stay = event(t0 - timedelta(hours=2), t0 + timedelta(days=3), "Reserved (Jean Dupont)")
    entry, main = await start(hass, fake_calendars, [stay])
    code = guest_codes(fake_nuki)[0]
    fake_calendars.events[CAL] = []
    for _ in range(6):
        await cycle(hass, main)
    assert guest_codes(fake_nuki) == [code] and deletes(fake_nuki) == 0  # jamais supprimé pendant le séjour
    found = issue(hass, entry, "stay_missing_maison")
    assert found is not None and found.translation_key == "reservation_missing_active"
    placeholders = found.translation_placeholders or {}
    assert placeholders["codes"] == code["name"] and placeholders["count"] == "1"
    blob = json.dumps(placeholders) + mine(caplog)
    assert "Dupont" not in blob and not PIN.search(json.dumps(placeholders))  # ni nom de voyageur ni code
    assert str(code["code"]) not in mine(caplog)
    # action explicite cleanup_orphans : la protection du séjour en cours tient toujours
    await main.async_cleanup_orphans()
    await hass.async_block_till_done()
    assert guest_codes(fake_nuki) == [code]
    # le flux revient : le problème disparaît
    fake_calendars.events[CAL] = [stay]
    await cycle(hass, main)
    assert issue(hass, entry, "stay_missing_maison") is None


async def test_imminent_stay_is_protected(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    entry, main = await start(hass, fake_calendars, [event(t0 + timedelta(hours=5), t0 + timedelta(days=2))])
    fake_calendars.events[CAL] = []
    for _ in range(4):
        await cycle(hass, main)
    assert len(guest_codes(fake_nuki)) == 1 and issue(hass, entry, "stay_missing_maison") is not None


async def test_protected_code_still_expires_after_the_planned_end(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    entry, main = await start(hass, fake_calendars, [event(t0 - timedelta(hours=2), t0 + timedelta(hours=6))])
    fake_calendars.events[CAL] = []
    await cycle(hass, main)
    assert len(guest_codes(fake_nuki)) == 1
    frozen.advance(timedelta(hours=7))  # fin prévue dépassée : code expiré, supprimé comme orphelin
    await cycle(hass, main)
    assert guest_codes(fake_nuki) == [] and issue(hass, entry, "stay_missing_maison") is None


# ============================================================================ 3) limite par appareil
@pytest.mark.parametrize(("device_type", "limit", "created"), [(0, 100, False), (2, 100, False), (4, 200, True), (5, 200, True)])
async def test_code_limit_depends_on_the_device(
    hass: HomeAssistant, fake_nuki, fake_calendars, frozen, device_type, limit, created,
) -> None:
    fake_nuki.device_type = device_type
    fake_nuki.auths = [
        {"id": f"{i + 1:024x}", "authId": i, "type": 13, "enabled": True, "name": f"Manuel {i}", "code": None}
        for i in range(95)
    ]
    t0 = frozen.now
    entry, main = await start(hass, fake_calendars, [event(t0 + timedelta(hours=30), t0 + timedelta(days=3))])
    assert main.code_limits(str(LOCK_ID)).limit == limit
    assert bool(guest_codes(fake_nuki)) is created  # 95 codes : plein pour un appareil à 100 (seuil 95), libre à 200
    near = issue(hass, entry, f"nearlimit_{LOCK_ID}")
    blocked = issue(hass, entry, f"limit_{LOCK_ID}")
    if limit == 100:
        assert near is not None and near.translation_placeholders["limit"] == "100"
        assert blocked is not None and blocked.translation_placeholders["limit"] == "100"
    else:
        assert near is None and blocked is None
    sensor = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"maison_{LOCK_ID}_keypad_codes")
    assert sensor and hass.states.get(sensor).attributes["limit"] == limit


# ============================================================================ 4) suppression qui « ne prend pas »
async def test_delete_not_applied_backoff_repair_and_recovery(
    hass: HomeAssistant, fake_nuki, fake_calendars, frozen, caplog,
) -> None:
    caplog.set_level(logging.INFO)
    t0 = frozen.now
    entry, main = await start(hass, fake_calendars, [event(t0 - timedelta(days=2), t0 + timedelta(hours=1))])
    code = guest_codes(fake_nuki)[0]
    fake_nuki.drop_deletes = True  # Nuki répond 204 mais garde l'autorisation
    frozen.advance(timedelta(hours=2))  # séjour terminé : suppression « ended »
    await cycle(hass, main)
    assert deletes(fake_nuki) == 1 and main.delete_failures_of(str(LOCK_ID))[0]["count"] == 1
    await cycle(hass, main)
    assert deletes(fake_nuki) == 1  # backoff (15 min) : aucun nouvel appel
    frozen.advance(timedelta(minutes=16))
    await cycle(hass, main)
    assert deletes(fake_nuki) == 2 and main.delete_failures_of(str(LOCK_ID))[0]["count"] == 2
    frozen.advance(timedelta(minutes=29))
    await cycle(hass, main)
    assert deletes(fake_nuki) == 2  # 30 min après le 2e échec : pas encore
    frozen.advance(timedelta(minutes=2))
    await cycle(hass, main)
    assert deletes(fake_nuki) == 3 and issue(hass, entry, f"delete_stuck_{LOCK_ID}") is None
    await cycle(hass, main)  # vérification au cycle suivant : 3 échecs -> problème
    found = issue(hass, entry, f"delete_stuck_{LOCK_ID}")
    assert found is not None and found.translation_key == "delete_not_applied"
    assert found.translation_placeholders["attempts"] == "3" and found.translation_placeholders["lock"] == str(LOCK_ID)[-4:]
    assert str(code["code"]) not in mine(caplog) and code["name"] not in mine(caplog) and code["id"] not in mine(caplog)
    # Nuki finit par appliquer la suppression : vérifiée au cycle suivant, compteur et problème levés
    fake_nuki.drop_deletes = False
    fake_nuki.auths = [a for a in fake_nuki.auths if a["id"] != code["id"]]
    await cycle(hass, main)
    assert main.delete_failures_of(str(LOCK_ID)) == [] and issue(hass, entry, f"delete_stuck_{LOCK_ID}") is None
    assert "Deletion now confirmed" in mine(caplog)


async def test_delete_failures_survive_a_restart(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    entry, main = await start(hass, fake_calendars, [event(t0 - timedelta(days=2), t0 + timedelta(hours=1))])
    fake_nuki.drop_deletes = True
    frozen.advance(timedelta(hours=2))
    await cycle(hass, main)
    assert main._stored["delete_failures"]  # persisté dans le Store (.storage)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    main = entry.runtime_data.main
    await cycle(hass, main)
    assert deletes(fake_nuki) == 1  # le backoff est conservé après rechargement


# ============================================================================ option dans le flux d'options
async def test_settings_step_offers_missing_syncs_option(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    entry, main = await start(hass, fake_calendars, [])
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    form = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "settings"})
    keys = {str(k): k for k in form["data_schema"].schema}
    assert "missing_syncs_before_delete" in keys
    assert keys["missing_syncs_before_delete"].default() == 3
    values = form["data_schema"]({**{k: v for k, v in entry.options.items() if k in keys}, "missing_syncs_before_delete": 5})
    res = await hass.config_entries.options.async_configure(form["flow_id"], values)
    await hass.async_block_till_done()
    assert res["type"] == "create_entry" and entry.options["missing_syncs_before_delete"] == 5
    assert entry.runtime_data.main.missing_syncs == 5
