"""0.14.0 — profil lié à un calendrier : même code entre les événements, filtre sur le titre (vrai Home Assistant, faux Nuki)."""

from __future__ import annotations

import json
import logging
import re
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_capture_events, async_mock_service

from custom_components.nuki_accesxa import coordinator as coordinator_module
from custom_components.nuki_accesxa.const import DOMAIN

from .test_ha_care import frozen, main_of, no_pin, quick_lock_confirmation  # noqa: F401
from .test_ha_events import event
from .test_ha_household import _load, home
from .test_ha_setup import make_entry

CAL = "calendar.voisins"
NEIGHBOURS = {"id": "dddddddd", "kind": "friends", "label": "Voisins", "calendar_entity": CAL, "keep_code": True, "notify": False}
SITTER = {"id": "eeeeeeee", "kind": "guardian", "label": "Garde du chat", "calendar_entity": CAL, "title_filter": "chat", "notify": False}
KEY = "maison:dddddddd"
PIN = re.compile(r"(?<![\w.])[1-9]{6}(?![\w])")


@pytest.fixture(autouse=True)
def quick_waits():
    """Attente d'une autorisation (60 s) et pauses entre écritures ramenées à presque rien."""
    with patch.object(coordinator_module, "AUTH_PROPAGATION_TIMEOUT", 0.3), patch.object(coordinator_module, "AUTH_PROPAGATION_INTERVAL", 0.1), \
            patch.object(coordinator_module, "API_PAUSE", 0):
        yield


def named(fake_nuki, tag: str) -> list[dict]:
    return [a for a in fake_nuki.auths if f"{tag}-" in (a.get("name") or "")]


def one(fake_nuki, tag: str) -> dict:
    found = named(fake_nuki, tag)
    assert len(found) == 1, found
    return found[0]


def mine(caplog, level: int = logging.DEBUG) -> str:
    """Messages de l'intégration seulement (le débogage du banc de test écrit le stockage, codes compris)."""
    return "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("custom_components.nuki_accesxa") and r.levelno >= level)


def view(main, profile_id: str = "dddddddd") -> dict:
    return next(p for p in main.data["maison"].profiles if p["id"] == profile_id)


def status_entity(hass: HomeAssistant, profile_id: str = "dddddddd") -> str:
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"maison_profile_{profile_id}_status")
    assert entity_id
    return entity_id


async def cycle(hass: HomeAssistant, main) -> None:
    await main.async_refresh()
    await hass.async_block_till_done()


async def start(hass: HomeAssistant, fake_nuki, fake_calendars, frozen, events, profiles=(NEIGHBOURS,), **extra):
    fake_calendars.events[CAL] = events
    entry = make_entry([home(profiles=list(profiles), **extra)])
    await _load(hass, entry)
    return entry, main_of(entry)


# ============================================================================ même code entre les événements
async def test_kept_code_is_disabled_between_events_then_reenabled_with_the_same_code(
    hass: HomeAssistant, fake_nuki, fake_calendars, frozen,
) -> None:
    t0 = frozen.now
    first = event(t0 + timedelta(hours=1), t0 + timedelta(hours=5), "Voisins")
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [first])
    assert [a["enabled"] for a in named(fake_nuki, "AMI")] == [True] and len(fake_nuki.puts) == 1
    code = main._stored["codes"][KEY]
    assert one(fake_nuki, "AMI")["code"] == code
    assert view(main)["status"] == "scheduled" or view(main)["status"] == "waiting"

    frozen.advance(timedelta(hours=2))  # pendant l'événement
    await cycle(hass, main)
    assert view(main)["status"] == "active" and hass.states.get(status_entity(hass)).state == "active"

    frozen.advance(timedelta(hours=6))  # après l'événement, aucun suivant : désactivé, jamais supprimé
    await cycle(hass, main)
    auth = one(fake_nuki, "AMI")
    first_from = auth["allowedFromDate"]
    assert auth["enabled"] is False and auth["code"] == code and main._stored["codes"][KEY] == code
    assert not [c for c in fake_nuki.calls if c[0] == "DELETE"] and len(fake_nuki.puts) == 1
    assert view(main)["status"] == "between" and hass.states.get(status_entity(hass)).state == "between"
    writes = len(fake_nuki.writes)
    await cycle(hass, main)
    assert len(fake_nuki.writes) == writes  # plus aucune écriture tant que rien ne change

    second = event(frozen.now + timedelta(days=10), frozen.now + timedelta(days=11), "Voisins")
    fake_calendars.events[CAL] = [first, second]
    await cycle(hass, main)
    assert one(fake_nuki, "AMI")["enabled"] is False and view(main)["status"] == "between"  # trop loin : reste désactivé

    frozen.advance(timedelta(days=9))  # moins de 2 jours avant l'événement : réactivé, mêmes code et autorisation, nouvelles dates
    await cycle(hass, main)
    auth2 = one(fake_nuki, "AMI")
    assert auth2["id"] == auth["id"] and auth2["enabled"] is True and auth2["code"] == code
    assert auth2["allowedFromDate"] != first_from and "AMI" in auth2["name"]
    assert len(fake_nuki.puts) == 1 and not [c for c in fake_nuki.calls if c[0] == "DELETE"]
    assert view(main)["status"] == "waiting"

    frozen.advance(timedelta(days=1, hours=1))  # pendant le deuxième événement
    await cycle(hass, main)
    assert view(main)["status"] == "active" and main._stored["codes"][KEY] == code

    frozen.advance(timedelta(days=2))  # fin : désactivé de nouveau
    await cycle(hass, main)
    assert one(fake_nuki, "AMI")["enabled"] is False and view(main)["status"] == "between"
    # aucun code dans les états, attributs, événements
    states = {s.entity_id: [s.state, dict(s.attributes)] for s in hass.states.async_all()}
    no_pin(states)
    attrs = hass.states.get(status_entity(hass)).attributes
    assert attrs["keep_code"] is True and attrs["title_filter"] == ""


async def test_without_keep_code_the_code_is_still_deleted_and_regenerated(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    plain = {**NEIGHBOURS, "keep_code": False}
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [event(t0, t0 + timedelta(hours=3), "Voisins")], profiles=[plain])
    assert len(named(fake_nuki, "AMI")) == 1
    frozen.advance(timedelta(hours=4))
    await cycle(hass, main)
    assert named(fake_nuki, "AMI") == [] and KEY not in main._stored["codes"]  # comportement d'avant la 0.14.0


# ============================================================================ filtre sur le titre
async def test_title_filter_lets_one_calendar_serve_several_profiles(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    events = [
        event(t0 + timedelta(hours=1), t0 + timedelta(hours=4), "Voisins"),
        event(t0 + timedelta(hours=10), t0 + timedelta(hours=30), "Garde du CHAT (vacances)"),
        event(t0 + timedelta(days=40), t0 + timedelta(days=41), "autre"),
    ]
    other = {**NEIGHBOURS, "id": "ffffffff", "label": "Jardinier", "kind": "custom", "keep_code": False, "title_filter": "jardin"}
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, events, profiles=[{**NEIGHBOURS, "title_filter": "VOISINS"}, SITTER, other])
    ami, gar = one(fake_nuki, "AMI"), one(fake_nuki, "GAR")
    assert named(fake_nuki, "PER") == []  # aucun événement « jardin » : aucun code
    w_neigh, w_sitter = view(main)["window"], view(main, "eeeeeeee")["window"]
    assert w_neigh[0].startswith(events[0]["start"][:13]) and w_sitter[0].startswith(events[1]["start"][:13])
    assert ami["allowedUntilDate"] != gar["allowedUntilDate"]
    assert view(main, "ffffffff")["window"] is None and view(main, "ffffffff")["title_filter"] == "jardin"
    # le titre ne part jamais chez Nuki
    assert "Voisins" not in json.dumps(fake_nuki.puts) and "CHAT" not in json.dumps(fake_nuki.puts)


async def test_title_filter_without_match_keeps_a_kept_code_disabled(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    entry, main = await start(
        hass, fake_nuki, fake_calendars, frozen, [event(t0, t0 + timedelta(hours=3), "Voisins")], profiles=[{**NEIGHBOURS, "title_filter": "voisins"}])
    assert one(fake_nuki, "AMI")["enabled"] is True
    fake_calendars.events[CAL] = [event(t0, t0 + timedelta(hours=3), "Baby-sitter")]  # le titre ne correspond plus
    await cycle(hass, main)
    assert one(fake_nuki, "AMI")["enabled"] is False


# ============================================================================ autorisation supprimée hors de l'intégration
async def test_auth_deleted_outside_is_recreated_with_the_same_code_when_due(
    hass: HomeAssistant, fake_nuki, fake_calendars, frozen, caplog,
) -> None:
    caplog.set_level(logging.DEBUG, logger="custom_components.nuki_accesxa")
    t0 = frozen.now
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [event(t0 - timedelta(hours=1), t0 + timedelta(hours=3), "Voisins")])
    code = main._stored["codes"][KEY]
    name = one(fake_nuki, "AMI")["name"]
    fake_nuki.delete_outside(name)  # supprimé depuis l'appli Nuki pendant l'événement
    await cycle(hass, main)
    auth = one(fake_nuki, "AMI")
    assert auth["code"] == code and auth["enabled"] is True and len(fake_nuki.puts) == 2 and fake_nuki.puts[-1]["code"] == code
    assert "created with its kept code" in mine(caplog) and str(code) not in mine(caplog)

    frozen.advance(timedelta(hours=5))  # entre deux événements : supprimé dehors → rien n'est recréé (pas de code inutile)
    await cycle(hass, main)
    fake_nuki.delete_outside(name)
    puts = len(fake_nuki.puts)
    await cycle(hass, main)
    assert named(fake_nuki, "AMI") == [] and len(fake_nuki.puts) == puts and main._stored["codes"][KEY] == code
    assert view(main)["status"] == "waiting"


async def test_kept_code_taken_by_another_authorization_is_replaced_and_logged(
    hass: HomeAssistant, fake_nuki, fake_calendars, frozen, caplog,
) -> None:
    async_mock_service(hass, "persistent_notification", "create")
    caplog.set_level(logging.DEBUG, logger="custom_components.nuki_accesxa")
    t0 = frozen.now
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [event(t0 - timedelta(hours=1), t0 + timedelta(hours=3), "Voisins")])
    code = main._stored["codes"][KEY]
    fake_nuki.delete_outside(one(fake_nuki, "AMI")["name"])
    fake_nuki.auths.append({"id": "f" * 24, "type": 13, "enabled": True, "name": "Code posé à la main", "code": code, "lockCount": 0})
    await cycle(hass, main)
    new = main._stored["codes"][KEY]
    assert new != code and one(fake_nuki, "AMI")["code"] == new
    warnings = mine(caplog, logging.WARNING)
    assert "a new code is generated" in warnings and str(code) not in warnings and str(new) not in warnings
    await hass.async_block_till_done()


async def test_kept_code_refused_by_nuki_is_replaced_once(hass: HomeAssistant, fake_nuki, fake_calendars, frozen, caplog) -> None:
    t0 = frozen.now
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [event(t0 - timedelta(hours=1), t0 + timedelta(hours=3), "Voisins")])
    code = main._stored["codes"][KEY]
    fake_nuki.delete_outside(one(fake_nuki, "AMI")["name"])
    fake_nuki.put_errors.append((code, 400))
    await cycle(hass, main)
    assert main._stored["codes"][KEY] != code and one(fake_nuki, "AMI")["code"] == main._stored["codes"][KEY]
    assert [p["code"] for p in fake_nuki.puts[-2:]][0] == code  # une tentative avec l'ancien code, une avec le nouveau
    assert "Nuki refused the kept Keypad code" in mine(caplog, logging.WARNING) and str(code) not in mine(caplog)


# ============================================================================ 204 asynchrone de Nuki
async def test_async_204_never_duplicates_creation_nor_update(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    fake_nuki.hold = True  # Nuki répond 204 mais n'applique qu'environ 16 s plus tard
    t0 = frozen.now
    first = event(t0 - timedelta(hours=1), t0 + timedelta(hours=3), "Voisins")
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [first])
    assert len(fake_nuki.puts) == 1 and named(fake_nuki, "AMI") == []  # pas encore visible
    assert view(main)["status"] in ("pending", "active")  # jamais « en attente du prochain événement » : la création est en route
    await cycle(hass, main)
    await cycle(hass, main)
    assert len(fake_nuki.puts) == 1  # pas de doublon pendant l'attente
    assert fake_nuki.deliver() == 1
    await cycle(hass, main)
    auth = one(fake_nuki, "AMI")
    assert auth["enabled"] is True and len(fake_nuki.puts) == 1 and view(main)["status"] == "active"
    code = main._stored["codes"][KEY]

    frozen.advance(timedelta(hours=5))  # fin de l'événement : la désactivation est acceptée (204) mais pas encore appliquée
    await cycle(hass, main)
    body = fake_nuki.update_log[-1]
    assert body["auth_id"] == auth["id"] and body["enabled"] is False and one(fake_nuki, "AMI")["enabled"] is True
    # Corps complet (recommandation Nuki) : les restrictions horaires accompagnent toujours la désactivation
    assert {"allowedWeekDays", "allowedFromTime", "allowedUntilTime", "name"} <= body.keys() and "code" not in body
    await cycle(hass, main)  # Nuki n'a toujours rien appliqué : l'ordre est renvoyé (idempotent), jamais de création ni de suppression
    assert len(fake_nuki.puts) == 1 and not [c for c in fake_nuki.calls if c[0] == "DELETE"]
    fake_nuki.deliver()
    await cycle(hass, main)
    assert one(fake_nuki, "AMI")["enabled"] is False and view(main)["status"] == "between"
    sent = len(fake_nuki.update_log)
    await cycle(hass, main)
    assert len(fake_nuki.update_log) == sent  # appliqué : plus rien à envoyer

    nxt = event(frozen.now + timedelta(hours=20), frozen.now + timedelta(hours=30), "Voisins")  # réactivation, elle aussi asynchrone
    fake_calendars.events[CAL] = [first, nxt]
    await cycle(hass, main)
    body = fake_nuki.update_log[-1]
    assert body["enabled"] is True and body["allowedFromDate"] and body["allowedUntilDate"]
    assert view(main)["status"] == "between"  # Nuki n'a pas encore appliqué la réactivation : le code est toujours désactivé
    fake_nuki.deliver()
    await cycle(hass, main)
    assert one(fake_nuki, "AMI")["enabled"] is True and one(fake_nuki, "AMI")["code"] == code and len(fake_nuki.puts) == 1


# ============================================================================ calendrier injoignable
async def test_calendar_outage_never_cuts_a_kept_code(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [event(t0 - timedelta(hours=1), t0 + timedelta(hours=3), "Voisins")])
    assert one(fake_nuki, "AMI")["enabled"] is True
    del fake_calendars.events[CAL]  # le service du calendrier échoue
    await cycle(hass, main)
    assert one(fake_nuki, "AMI")["enabled"] is True and not fake_nuki.update_log
    frozen.advance(timedelta(hours=5))  # la dernière fenêtre connue est dépassée : désactivé, mais jamais supprimé
    await cycle(hass, main)
    assert one(fake_nuki, "AMI")["enabled"] is False


# ============================================================================ mode vacances
async def _vacation(hass: HomeAssistant, main, enabled: bool) -> None:
    await hass.services.async_call(DOMAIN, "set_vacation_mode", {"property_id": "maison", "enabled": enabled}, blocking=True, return_response=True)
    await main._async_tick()
    await hass.async_block_till_done()
    await cycle(hass, main)


async def test_vacation_end_never_reenables_a_kept_code_outside_its_events(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [event(t0 - timedelta(hours=1), t0 + timedelta(hours=3), "Voisins")])
    await _vacation(hass, main, True)  # vacances pendant l'événement : tout est suspendu
    assert one(fake_nuki, "AMI")["enabled"] is False and view(main)["vacation"] is True
    frozen.advance(timedelta(hours=5))  # l'événement se termine pendant les vacances
    await cycle(hass, main)
    await _vacation(hass, main, False)  # fin des vacances hors événement : le code reste désactivé
    assert main._stored["vacation"]["maison"]["mode"] == "off"
    assert one(fake_nuki, "AMI")["enabled"] is False and view(main)["status"] == "between" and view(main)["enabled"] is True
    await cycle(hass, main)
    assert one(fake_nuki, "AMI")["enabled"] is False
    # un événement commence ensuite : le code est réactivé par le calendrier
    fake_calendars.events[CAL] = [event(frozen.now - timedelta(hours=1), frozen.now + timedelta(hours=3), "Voisins")]
    await cycle(hass, main)
    assert one(fake_nuki, "AMI")["enabled"] is True and view(main)["status"] == "active"


async def test_vacation_end_during_an_event_reenables_the_kept_code(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [event(t0 - timedelta(hours=1), t0 + timedelta(days=2), "Voisins")])
    await _vacation(hass, main, True)
    assert one(fake_nuki, "AMI")["enabled"] is False
    await _vacation(hass, main, False)  # événement toujours en cours : le calendrier rend le code
    assert one(fake_nuki, "AMI")["enabled"] is True and view(main)["status"] == "active"


async def test_event_starting_during_vacation_waits_for_its_end(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [event(t0 - timedelta(days=5), t0 - timedelta(days=4), "Voisins")])
    assert one(fake_nuki, "AMI")["enabled"] is False if named(fake_nuki, "AMI") else True
    await _vacation(hass, main, True)
    fake_calendars.events[CAL] = [event(t0 + timedelta(hours=1), t0 + timedelta(hours=9), "Voisins")]
    frozen.advance(timedelta(hours=2))
    await cycle(hass, main)
    assert not named(fake_nuki, "AMI") or one(fake_nuki, "AMI")["enabled"] is False  # pas de code actif pendant les vacances
    await _vacation(hass, main, False)
    assert one(fake_nuki, "AMI")["enabled"] is True


async def test_vacation_keep_list_lets_the_kept_code_follow_its_calendar(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    entry, main = await start(
        hass, fake_nuki, fake_calendars, frozen, [event(t0 - timedelta(hours=1), t0 + timedelta(hours=8), "Voisins")], vacation_keep=["dddddddd"])
    await _vacation(hass, main, True)
    assert one(fake_nuki, "AMI")["enabled"] is True  # « à garder actif » pendant les vacances
    frozen.advance(timedelta(hours=9))
    await cycle(hass, main)
    assert one(fake_nuki, "AMI")["enabled"] is False  # et désactivé tout de même à la fin de l'événement


async def test_editing_a_profile_during_vacation_does_not_persist_the_suspension(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    t0 = frozen.now
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [event(t0, t0 + timedelta(hours=3), "Voisins")], profiles=[NEIGHBOURS, SITTER])
    await _vacation(hass, main, True)
    await hass.services.async_call(DOMAIN, "update_profile", {"property_id": "maison", "profile_id": "eeeeeeee", "title_filter": "chat"}, blocking=True)
    await hass.async_block_till_done()
    stored = {p["id"]: p["enabled"] for p in entry.options["properties"][0]["profiles"]}
    assert stored == {"dddddddd": True, "eeeeeeee": True}  # la suspension des vacances n'est jamais écrite dans la configuration


# ============================================================================ options, services, carte
async def _profile_form(hass: HomeAssistant, entry, step: str):
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    return await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": step})


async def test_options_flow_saves_keep_code_and_title_filter_and_requires_a_calendar(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events[CAL] = []
    entry = make_entry([home()])
    await _load(hass, entry)
    form = await _profile_form(hass, entry, "add_profile")
    fields = {str(k): k for k in form["data_schema"].schema}
    assert "keep_code" in fields and "title_filter" in fields
    base = {"property": "maison", "kind": "friends", "label": "Voisins", "weekdays": ["mon"], "time_from": "08:00", "time_until": "18:00",
            "notify": False, "notify_member": False}
    bad = await hass.config_entries.options.async_configure(form["flow_id"], {**base, "keep_code": True})
    assert bad["type"] is FlowResultType.FORM and bad["errors"] == {"base": "calendar_required"}
    done = await hass.config_entries.options.async_configure(
        bad["flow_id"], {**base, "calendar_entity": CAL, "keep_code": True, "title_filter": "  Voisins  "})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    saved = done["data"]["properties"][0]["profiles"][0]
    assert saved["keep_code"] is True and saved["title_filter"] == "Voisins" and saved["calendar_entity"] == CAL


async def test_services_create_and_update_profile_with_the_new_fields(hass: HomeAssistant, fake_nuki, fake_calendars, hass_admin_user) -> None:
    fake_calendars.events[CAL] = []
    entry = make_entry([home()])
    await _load(hass, entry)
    main = main_of(entry)
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(DOMAIN, "create_profile", {
            "property_id": "maison", "kind": "friends", "label": "Voisins", "keep_code": True}, blocking=True, return_response=True)
    out = await hass.services.async_call(DOMAIN, "create_profile", {
        "property_id": "maison", "kind": "friends", "label": "Voisins", "calendar_entity": CAL, "keep_code": True, "title_filter": "voisins"},
        blocking=True, return_response=True)
    pid = out["profile_id"]
    await hass.async_block_till_done()
    p = next(x for x in main.profiles_of(main.prop_by_id("maison")) if x.id == pid)
    assert p.keeps_code and p.title_filter == "voisins"
    await hass.services.async_call(DOMAIN, "update_profile", {"property_id": "maison", "profile_id": pid, "keep_code": False, "title_filter": ""}, blocking=True)
    await hass.async_block_till_done()
    p = next(x for x in main.profiles_of(main.prop_by_id("maison")) if x.id == pid)
    assert not p.keep_code and p.title_filter == ""


async def test_card_data_shows_status_and_options_without_any_code(
    hass: HomeAssistant, fake_nuki, fake_calendars, frozen, hass_ws_client,
) -> None:
    t0 = frozen.now
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [event(t0 + timedelta(hours=1), t0 + timedelta(hours=3), "Voisins")],
                              profiles=[{**NEIGHBOURS, "title_filter": "voisins"}])
    frozen.advance(timedelta(hours=4))
    await cycle(hass, main)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "nuki_accesxa/overview"})
    prop = (await client.receive_json())["result"]["properties"][0]
    profile = next(p for p in prop["profiles"] if p["id"] == "dddddddd")
    assert profile["status"] == "between" and profile["keep_code"] is True and profile["title_filter"] == "voisins" and profile["calendar"] is True
    blob = json.dumps(prop, default=str)
    assert not PIN.search(blob) and "Voisins" not in json.dumps(fake_nuki.puts)


async def test_unknown_event_flow_events_do_not_carry_titles_or_codes(hass: HomeAssistant, fake_nuki, fake_calendars, frozen) -> None:
    events = async_capture_events(hass, "nuki_accesxa_code_created")
    t0 = frozen.now
    entry, main = await start(hass, fake_nuki, fake_calendars, frozen, [event(t0, t0 + timedelta(hours=3), "Voisins Dupont")])
    await hass.async_block_till_done()
    blob = json.dumps([e.data for e in events], default=str)
    assert "Dupont" not in blob and not PIN.search(blob)
