"""Maison principale : retour des enfants, verrouillage automatique, code temporaire, mode vacances (banc Home Assistant)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events, async_mock_service

from custom_components.nuki_accesxa import tempcodes_ha, vacation_ha
from custom_components.nuki_accesxa.activity import ActivityEvent
from custom_components.nuki_accesxa.const import DOMAIN
from custom_components.nuki_accesxa.messages import tr

from .conftest import LOCK_ID
from .test_ha_household import FAMILY, FRIEND, NURSE, _load, home
from .test_ha_setup import make_entry

PIN_RE = r"\b[1-9]{6}\b"
SCHEDULE = dict.fromkeys(("mon", "tue", "wed", "thu", "fri", "sat", "sun"), "17:30")


def main_of(entry):
    return entry.runtime_data.main


def sw(hass: HomeAssistant, uid: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id("switch", DOMAIN, uid)
    assert entity_id, uid
    return entity_id


def local_at(day_offset: int, hour: int, minute: int = 0) -> datetime:
    """Heure locale (fuseau de Home Assistant) d'un jour proche, en UTC : pour figer ``dt_util.utcnow``."""
    tz = dt_util.get_default_time_zone()
    base = datetime(2026, 12, 8, hour, minute, tzinfo=tz) + timedelta(days=day_offset)  # un mardi
    return dt_util.as_utc(base)


class Frozen:
    """Fige l'heure de Home Assistant (``dt_util.utcnow``) et permet de la déplacer."""

    def __init__(self, start: datetime) -> None:
        self.now = start

    def set(self, when: datetime) -> None:
        self.now = when

    def advance(self, delta: timedelta) -> None:
        self.now += delta


@pytest.fixture(autouse=True)
def quick_lock_confirmation():
    """Le contrôle différé de l'état de la serrure (quelques secondes réelles) n'apporte rien ici."""
    with patch("custom_components.nuki_accesxa.lock_coordinator.CONFIRM_DELAYS", ()):
        yield


@pytest.fixture
def frozen():
    f = Frozen(local_at(0, 16, 0))
    with patch("homeassistant.util.dt.utcnow", side_effect=lambda: f.now):
        yield f


def passed(key: str, when: datetime, kind: str = "family") -> ActivityEvent:
    return ActivityEvent(
        log_id=f"l{when.timestamp()}", date=when, smartlock_id=LOCK_ID, category="lock", action="unlock", trigger="keypad",
        state="success", source="keypad_code", actor_type="profile_code", reservation_key=None, success=True,
        profile_key=key, profile_kind=kind)


def slot_key(main, pid: str = "maison", person: str | None = None) -> str:
    return next(s.key for s in main.slots_of(main.prop_by_id(pid)) if person is None or s.person == person)


def no_pin(*blobs) -> None:
    import re
    for blob in blobs:
        assert not re.search(PIN_RE, json.dumps(blob, default=str)), "un code semble présent"


# =========================================================================== 3) code temporaire
async def test_temp_code_returned_only_to_admin_and_never_exposed(hass: HomeAssistant, fake_nuki, hass_admin_user) -> None:
    await _load(hass, make_entry([home()]))
    events = async_capture_events(hass, "nuki_accesxa_temp_code")
    data = {"property_id": "maison", "duration": "2h", "label": "Livreur"}
    out = await hass.services.async_call(DOMAIN, "create_temporary_code", data, blocking=True, return_response=True,
                                         context=Context(user_id=hass_admin_user.id))
    assert out["revealed"] and len(str(out["code"])) == 6 and "0" not in str(out["code"])
    auth = next(a for a in fake_nuki.auths if "TMP-" in a["name"])
    assert auth["name"].endswith(out["key"]) and "Livreur" not in json.dumps(fake_nuki.auths, default=str)  # libellé jamais envoyé
    assert auth["code"] == out["code"] and auth["allowedUntilDate"]
    anon = await hass.services.async_call(DOMAIN, "create_temporary_code", {"property_id": "maison", "duration": "1h"},
                                          blocking=True, return_response=True)  # automatisation : jamais de code dans la réponse
    assert anon["code"] is None and anon["revealed"] is False
    await hass.async_block_till_done()
    states = {s.entity_id: [s.state, dict(s.attributes)] for s in hass.states.async_all()}
    no_pin(states, [e.data for e in events])
    assert [e.data["type"] for e in events] == ["created", "created"] and "code" not in events[0].data
    assert hass.states.get("sensor.maison_temporary_codes").state == "2"


async def test_temp_code_refused_for_non_admin_and_when_reveal_disabled(hass: HomeAssistant, fake_nuki, hass_read_only_user, hass_admin_user) -> None:
    entry = make_entry([home()])
    await _load(hass, entry)
    with pytest.raises(Unauthorized):
        await hass.services.async_call(DOMAIN, "create_temporary_code", {"property_id": "maison"}, blocking=True,
                                       return_response=True, context=Context(user_id=hass_read_only_user.id))
    hass.config_entries.async_update_entry(entry, options={**entry.options, "allow_code_reveal": False})
    out = await hass.services.async_call(DOMAIN, "create_temporary_code", {"property_id": "maison"}, blocking=True,
                                         return_response=True, context=Context(user_id=hass_admin_user.id))
    assert out["code"] is None and out["revealed"] is False and any("TMP-" in a["name"] for a in fake_nuki.auths)


async def test_temp_code_survives_sync_then_expires(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry = make_entry([home()])
    await _load(hass, entry)
    main = main_of(entry)
    events = async_capture_events(hass, "nuki_accesxa_temp_code")
    await hass.services.async_call(DOMAIN, "create_temporary_code", {"property_id": "maison", "duration": "1h"}, blocking=True,
                                   return_response=True)
    await main.async_refresh()  # la synchronisation ne prend pas le code temporaire pour un orphelin
    assert any("TMP-" in a["name"] for a in fake_nuki.auths)
    frozen.advance(timedelta(hours=1, minutes=1))
    await main._async_tick()
    assert any("TMP-" in a["name"] for a in fake_nuki.auths)  # encore là pendant les 2 minutes de grâce
    frozen.advance(timedelta(minutes=2))
    await main._async_tick()
    recs = tempcodes_ha.records(main)
    assert not any("TMP-" in a["name"] for a in fake_nuki.auths)
    assert len(recs) == 1 and next(iter(recs.values())).get("tombstone") is True  # libellé conservé pour une entrée tardive
    assert [e.data["type"] for e in events][-1] == "expired"
    frozen.advance(timedelta(hours=3))
    await main._async_tick()
    assert tempcodes_ha.records(main) == {}


async def test_temp_single_use_is_deleted_after_first_pass_and_notifies(hass: HomeAssistant, fake_nuki, frozen, hass_admin_user) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    entry = make_entry([home(notify_targets=["notify.mobile_app_tel"], temp_notify_use=True)])
    await _load(hass, entry)
    main = main_of(entry)
    out = await hass.services.async_call(DOMAIN, "create_temporary_code", {"property_id": "maison", "duration": "day", "single_use": True,
                                                                         "label": "Artisan"}, blocking=True, return_response=True,
                                         context=Context(user_id=hass_admin_user.id))
    rec = tempcodes_ha.records(main)[out["key"]]
    until = dt_util.parse_datetime(rec["valid_until"])
    assert until - dt_util.parse_datetime(rec["valid_from"]) <= timedelta(hours=2)  # fenêtre courte : pas de code à usage unique chez Nuki
    await main.async_note_profile_pass(str(LOCK_ID), passed(out["key"], frozen.now + timedelta(minutes=5), "temp"), silent=False)
    await hass.async_block_till_done()
    assert [c.data["message"] for c in notes] == [tr("fr" if hass.config.language.startswith("fr") else "en", "temp_used_single",
                                                    label="Artisan", time=f"{dt_util.as_local(frozen.now + timedelta(minutes=5)):%H:%M}", name="Maison")]
    no_pin([c.data for c in notes])
    await main._async_tick()
    assert not any("TMP-" in a["name"] for a in fake_nuki.auths)


async def test_temp_code_respects_soft_limit(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.auths += [{"id": f"{i:024x}", "authId": 1000 + i, "type": 13, "enabled": True, "name": f"Autre {i}", "code": 100000 + i}
                        for i in range(1, 191)]
    await _load(hass, make_entry([home()]))
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(DOMAIN, "create_temporary_code", {"property_id": "maison"}, blocking=True, return_response=True)
    assert err.value.translation_key == "temp_limit" and not any("TMP-" in (a.get("name") or "") for a in fake_nuki.auths)


async def test_orphan_temp_code_is_swept_and_delete_service(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.auths.append({"id": "c" * 24, "authId": 5, "type": 13, "enabled": True, "name": "NATMP-deadbeef", "code": 111222})
    entry = make_entry([home()])
    await _load(hass, entry)
    assert not any("TMP-" in (a.get("name") or "") for a in fake_nuki.auths)  # sans propriétaire : supprimé à la synchronisation
    out = await hass.services.async_call(DOMAIN, "create_temporary_code", {"property_id": "maison"}, blocking=True, return_response=True)
    await hass.services.async_call(DOMAIN, "delete_temporary_code", {"property_id": "maison", "key": out["key"]}, blocking=True)
    assert not any("TMP-" in (a.get("name") or "") for a in fake_nuki.auths) and not tempcodes_ha.records(main_of(entry))


async def test_notification_button_creates_a_temp_code_without_showing_it(hass: HomeAssistant, fake_nuki) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    entry = make_entry([home(notify_targets=["notify.mobile_app_tel"])])
    await _load(hass, entry)
    hass.bus.async_fire("mobile_app_notification_action", {"action": "NAX|temp|maison|120"})
    hass.bus.async_fire("mobile_app_notification_action", {"action": "NAX|temp|maison|7"})  # durée non prévue : ignorée
    hass.bus.async_fire("mobile_app_notification_action", {"action": "NAX|temp|inconnue|120"})  # maison inconnue : ignorée
    await hass.async_block_till_done()
    assert len(tempcodes_ha.records(main_of(entry))) == 1
    assert len(notes) == 1 and not __import__("re").search(PIN_RE, notes[0].data["message"])


async def test_temp_code_unavailable_on_rental_home(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.demo"] = []
    await _load(hass, make_entry([home(residence_type="rental", calendar_entities=["calendar.demo"], ical_urls=[])]))
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(DOMAIN, "create_temporary_code", {"property_id": "maison"}, blocking=True, return_response=True)
    assert err.value.translation_key == "temp_not_primary"


# =========================================================================== 4) mode vacances
def codes_enabled(fake_nuki) -> dict[str, bool]:
    """Nom Nuki (sans libellé) → activé, pour les codes gérés."""
    return {a["name"]: a["enabled"] for a in fake_nuki.auths if (a.get("name") or "").startswith("NA")}


async def _vacation_home(hass, fake_nuki, **extra):
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})
    entry = make_entry([home(profiles=[FAMILY, NURSE, FRIEND], **extra)])
    await _load(hass, entry)
    assert len(codes_enabled(fake_nuki)) >= 4  # famille (2 membres), infirmière, amis
    return entry, main_of(entry)


def kind_of(name: str) -> str:
    return name.split("-")[0][-3:]  # préfixe du banc « NA » + type court (FAM, INF, AMI…)


async def test_vacation_suspends_non_family_codes_then_restores_exactly(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _vacation_home(hass, fake_nuki)
    events = async_capture_events(hass, "nuki_accesxa_vacation")
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_vacation_mode")}, blocking=True)
    assert hass.states.get(sw(hass, "maison_vacation_mode")).state == "on"
    await main._async_tick()  # lot de suspension
    await hass.async_block_till_done()
    await main.async_refresh()
    state = {kind_of(n): e for n, e in codes_enabled(fake_nuki).items()}
    assert state["FAM"] is True and state["INF"] is False and state["AMI"] is False  # famille gardée par défaut
    assert [p["vacation"] for p in main.data["maison"].profiles if p["kind"] == "nurse"] == [True]
    assert [p["enabled"] for p in main.data["maison"].profiles if p["kind"] == "nurse"] == [True]  # la configuration ne bouge pas
    assert not any(a["name"].startswith("NA") and "deleted" in a["name"] for a in fake_nuki.auths) and len(codes_enabled(fake_nuki)) >= 4
    await hass.services.async_call("switch", "turn_off", {"entity_id": sw(hass, "maison_vacation_mode")}, blocking=True)
    await main._async_tick()
    await hass.async_block_till_done()
    await main.async_refresh()
    assert all(codes_enabled(fake_nuki).values())
    assert main._stored["vacation"]["maison"]["mode"] == "off"
    assert [e.data["type"] for e in events] == ["started", "ended"]


async def test_vacation_never_reenables_what_was_already_suspended(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _vacation_home(hass, fake_nuki)
    await hass.services.async_call(DOMAIN, "set_profile_enabled", {"property_id": "maison", "profile_id": FRIEND["id"], "enabled": False}, blocking=True)
    await hass.async_block_till_done()
    await main.async_refresh()
    assert {kind_of(n): e for n, e in codes_enabled(fake_nuki).items()}["AMI"] is False
    await hass.services.async_call(DOMAIN, "set_vacation_mode", {"property_id": "maison", "enabled": True}, blocking=True, return_response=True)
    await main._async_tick()
    await hass.services.async_call(DOMAIN, "set_vacation_mode", {"property_id": "maison", "enabled": False}, blocking=True, return_response=True)
    await main._async_tick()
    await hass.async_block_till_done()
    await main.async_refresh()
    state = {kind_of(n): e for n, e in codes_enabled(fake_nuki).items()}
    assert state["AMI"] is False and state["INF"] is True  # l'accès déjà suspendu avant reste suspendu


async def test_vacation_keep_list_and_family_option(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _vacation_home(hass, fake_nuki)
    await hass.services.async_call(DOMAIN, "set_vacation_mode", {
        "property_id": "maison", "enabled": True, "keep": [NURSE["id"]], "include_family": True}, blocking=True, return_response=True)
    await main._async_tick()
    await hass.async_block_till_done()
    await main.async_refresh()
    state = {kind_of(n): e for n, e in codes_enabled(fake_nuki).items()}
    assert state["INF"] is True and state["AMI"] is False and state["FAM"] is False  # infirmière gardée, famille suspendue


async def test_vacation_dry_run_writes_nothing_and_validates_dates(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _vacation_home(hass, fake_nuki)
    before = list(fake_nuki.writes)
    out = await hass.services.async_call(DOMAIN, "set_vacation_mode", {"property_id": "maison", "enabled": True, "dry_run": True},
                                         blocking=True, return_response=True)
    assert out["dry_run"] and out["profiles"] == 2 and out["adopted"] == 0 and fake_nuki.writes == before
    assert main._stored.get("vacation", {}).get("maison", {"mode": "off"})["mode"] == "off"
    today = dt_util.as_local(frozen.now).date()
    for bad in ({"end": today.isoformat()}, {"start": (today + timedelta(days=5)).isoformat(), "end": (today + timedelta(days=2)).isoformat()}):
        with pytest.raises(HomeAssistantError) as err:
            await hass.services.async_call(DOMAIN, "set_vacation_mode", {"property_id": "maison", "enabled": True, **bad},
                                           blocking=True, return_response=True)
        assert err.value.translation_key == "vacation_invalid_dates"


async def test_vacation_planned_dates_start_and_end_by_themselves(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _vacation_home(hass, fake_nuki)
    today = dt_util.as_local(frozen.now).date()
    await hass.services.async_call(DOMAIN, "set_vacation_mode", {
        "property_id": "maison", "enabled": True, "start": (today + timedelta(days=1)).isoformat(),
        "end": (today + timedelta(days=3)).isoformat()}, blocking=True, return_response=True)
    assert main._stored["vacation"]["maison"]["mode"] == "scheduled" and not vacation_ha.suspended_profiles(main, "maison")
    await main._async_tick()
    assert main._stored["vacation"]["maison"]["mode"] == "scheduled"  # pas avant le départ
    frozen.advance(timedelta(days=1))
    await main._async_tick()
    assert main._stored["vacation"]["maison"]["mode"] == "active" and vacation_ha.suspended_profiles(main, "maison")
    frozen.advance(timedelta(days=1))
    await main._async_tick()
    assert main._stored["vacation"]["maison"]["mode"] == "active"
    frozen.advance(timedelta(days=1))  # jour de retour : rétabli dès minuit
    await main._async_tick()
    await main._async_tick()
    assert main._stored["vacation"]["maison"]["mode"] == "off" and not vacation_ha.suspended_profiles(main, "maison")


async def test_vacation_state_survives_a_restart(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _vacation_home(hass, fake_nuki)
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_vacation_mode")}, blocking=True)
    await main._async_tick()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    again = main_of(entry)
    assert again is not main and again._stored["vacation"]["maison"]["mode"] == "active"
    assert hass.states.get(sw(hass, "maison_vacation_mode")).state == "on" and vacation_ha.suspended_profiles(again, "maison")


async def _adopt_seven(hass, fake_nuki, main) -> list[str]:
    async_mock_service(hass, "persistent_notification", "create")  # nouvelles autorisations hors intégration : avis de l'intégration
    ids = []
    for i in range(7):
        auth_id = f"{i + 1:024x}".replace("0", "e")
        fake_nuki.auths.append({"id": auth_id, "authId": 900 + i, "type": 13, "enabled": True, "name": f"Voisin {i}", "code": 211000 + i})
        ids.append(auth_id)
    await main.async_refresh()
    for auth_id in ids:
        await main.async_adopt(auth_id, "friends", None)
    return ids


async def test_vacation_adopted_codes_follow_the_five_per_hour_guard(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _vacation_home(hass, fake_nuki, manage_existing_auths=True)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "manage_existing_auths": True})
    await hass.async_block_till_done()
    main = main_of(entry)
    ids = await _adopt_seven(hass, fake_nuki, main)
    await hass.services.async_call(DOMAIN, "set_vacation_mode", {"property_id": "maison", "enabled": True, "keep": []}, blocking=True, return_response=True)
    await main._async_tick()
    disabled = [a for a in fake_nuki.auths if a["id"] in ids and not a["enabled"]]
    assert len(disabled) == 5  # le garde-fou (5 par heure) n'est jamais dépassé
    st = vacation_ha.status(main, main.prop_by_id("maison"))
    assert st["waiting_guard"] == 2 and st["skipped_option"] == 0
    await main._async_tick()
    assert len([a for a in fake_nuki.auths if a["id"] in ids and not a["enabled"]]) == 5  # rien de plus avant l'heure suivante
    frozen.advance(timedelta(hours=1, minutes=1))
    await main._async_tick()
    assert all(not a["enabled"] for a in fake_nuki.auths if a["id"] in ids)
    await hass.services.async_call(DOMAIN, "set_vacation_mode", {"property_id": "maison", "enabled": False}, blocking=True, return_response=True)
    frozen.advance(timedelta(hours=1, minutes=1))
    for _ in range(3):
        await main._async_tick()
    frozen.advance(timedelta(hours=1, minutes=1))
    for _ in range(3):
        await main._async_tick()
    assert all(a["enabled"] for a in fake_nuki.auths if a["id"] in ids)


async def test_vacation_leaves_adopted_codes_alone_without_the_option_and_never_touches_unadopted(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _vacation_home(hass, fake_nuki)
    ids = await _adopt_seven(hass, fake_nuki, main)
    fake_nuki.auths.append({"id": "d" * 24, "authId": 950, "type": 13, "enabled": True, "name": "Jamais adopté", "code": 311000})
    await hass.services.async_call(DOMAIN, "set_vacation_mode", {"property_id": "maison", "enabled": True, "keep": []}, blocking=True, return_response=True)
    await main._async_tick()
    assert all(a["enabled"] for a in fake_nuki.auths if a["id"] in ids or a["id"] == "d" * 24)
    assert vacation_ha.status(main, main.prop_by_id("maison"))["skipped_option"] == 7


# =========================================================================== 2) verrouillage automatique
async def _autolock_home(hass, fake_nuki, *, state: int = 3, door: int = 2, away: bool = True, **extra):
    fake_nuki.lock_state, fake_nuki.door_state = state, door
    hass.states.async_set("person.alice", "not_home" if away else "home", {"friendly_name": "Alice"})
    entry = make_entry([home(profiles=[FAMILY], autolock_delay_min=5, notify_targets=["notify.mobile_app_tel"], **extra)])
    await _load(hass, entry)
    return entry, main_of(entry)


async def _wait_and_tick(main, frozen, minutes: int = 6) -> None:
    await main._async_tick()  # début de l'absence
    frozen.advance(timedelta(minutes=minutes))
    await main._async_tick()


async def test_autolock_switch_is_off_by_default_and_never_acts_when_off(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _autolock_home(hass, fake_nuki)
    assert hass.states.get(sw(hass, "maison_auto_lock")).state == "off"
    await _wait_and_tick(main, frozen)
    assert fake_nuki.actions == []


async def test_autolock_locks_after_delay_and_only_locks(hass: HomeAssistant, fake_nuki, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_auto_lock")
    entry, main = await _autolock_home(hass, fake_nuki)
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_auto_lock")}, blocking=True)
    await main._async_tick()
    frozen.advance(timedelta(minutes=3))
    await main._async_tick()
    assert fake_nuki.actions == []  # le délai n'est pas écoulé
    frozen.advance(timedelta(minutes=3))
    await main._async_tick()
    await hass.async_block_till_done()
    assert fake_nuki.actions == [2]  # 2 = verrouiller ; jamais 1 (déverrouiller)
    assert [e.data["result"] for e in events] == ["locked"]
    assert len(notes) == 1 and notes[0].data["data"]["actions"][0]["action"] == "NAX|autolock_off|maison|off"
    await main._async_tick()
    assert fake_nuki.actions == [2]  # une seule fois


async def test_autolock_does_not_lock_with_the_door_open_then_locks_when_it_closes(hass: HomeAssistant, fake_nuki, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_auto_lock")
    entry, main = await _autolock_home(hass, fake_nuki, door=3)
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_auto_lock")}, blocking=True)
    await _wait_and_tick(main, frozen)
    await main._async_tick()
    await hass.async_block_till_done()
    assert fake_nuki.actions == [] and [e.data["result"] for e in events] == ["door_open"]  # alerte une seule fois
    assert len(notes) == 1 and "porte" in notes[0].data["message"].lower() or "door" in notes[0].data["message"].lower()
    fake_nuki.door_state = 2
    await entry.runtime_data.locks.async_refresh()
    await main._async_tick()
    await hass.async_block_till_done()
    assert fake_nuki.actions == [2]


async def test_autolock_respects_a_visitor_estimated_inside(hass: HomeAssistant, fake_nuki, frozen) -> None:
    frozen.set(local_at(0, 9, 0))  # pendant le créneau de l'infirmière (08:00-10:00)
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    entry, main = await _autolock_home(hass, fake_nuki)
    prop = main.prop_by_id("maison")
    nurse_key = next(s.key for s in main.slots_of({**prop, "profiles": [NURSE]}))
    main.entry  # noqa: B018
    hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": [{**prop, "profiles": [FAMILY, NURSE]}]})
    await hass.async_block_till_done()
    main = main_of(entry)
    nurse_key = next(s.key for s in main.slots_of(main.prop_by_id("maison")) if s.profile.kind == "nurse")
    main._stored["profile_history"].append({
        "date": (frozen.now - timedelta(minutes=20)).isoformat(), "property_id": "maison", "profile_id": NURSE["id"], "key": nurse_key,
        "outside": False, "kind": "nurse", "member": None, "action": "unlock", "method": "keypad_code", "source": "keypad_code",
        "actor_type": "profile_code", "turnover": False})
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_auto_lock")}, blocking=True)
    await _wait_and_tick(main, frozen)
    await hass.async_block_till_done()
    assert fake_nuki.actions == [] and len(notes) == 1  # personne de passage estimée à l'intérieur : pas de verrouillage
    props = [{**main.prop_by_id("maison"), "autolock_skip_visitors": False}]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": props})
    await hass.async_block_till_done()
    main = main_of(entry)
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_auto_lock")}, blocking=True)
    await _wait_and_tick(main, frozen)
    assert fake_nuki.actions == [2]


async def test_autolock_needs_known_presence_and_resets_when_someone_returns(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _autolock_home(hass, fake_nuki, away=False)
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_auto_lock")}, blocking=True)
    await _wait_and_tick(main, frozen, 30)
    assert fake_nuki.actions == []  # quelqu'un est là
    hass.states.async_set("person.alice", "unavailable")
    await _wait_and_tick(main, frozen, 30)
    assert fake_nuki.actions == []  # présence inconnue : jamais à l'aveugle
    hass.states.async_set("person.alice", "not_home", {"friendly_name": "Alice"})
    await main._async_tick()
    frozen.advance(timedelta(minutes=3))
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})  # retour avant la fin du délai
    await main._async_tick()
    hass.states.async_set("person.alice", "not_home", {"friendly_name": "Alice"})
    frozen.advance(timedelta(minutes=3))
    await main._async_tick()
    assert fake_nuki.actions == []  # le délai repart de zéro à chaque départ


async def test_autolock_ignores_an_already_locked_door_and_notification_button_turns_it_off(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _autolock_home(hass, fake_nuki, state=1)
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_auto_lock")}, blocking=True)
    await _wait_and_tick(main, frozen)
    assert fake_nuki.actions == []
    hass.bus.async_fire("mobile_app_notification_action", {"action": "NAX|autolock_off|maison|off"})
    await hass.async_block_till_done()
    assert hass.states.get(sw(hass, "maison_auto_lock")).state == "off"


# =========================================================================== 1) retour des enfants
CHILD = {"child_members": ["person.alice"], "return_schedule": SCHEDULE, "return_grace_min": 30,
         "notify_targets": ["notify.mobile_app_tel"]}


async def _child_home(hass, fake_nuki, profiles=None, **extra):
    hass.states.async_set("person.alice", "not_home", {"friendly_name": "Alice"})
    hass.states.async_set("person.bob", "home", {"friendly_name": "Bob"})
    family = [{**FAMILY, "members": ["person.alice", "person.bob"]}] if profiles is None else profiles
    entry = make_entry([home(profiles=family, **{**CHILD, **extra})])
    await _load(hass, entry)
    return entry, main_of(entry)


def child_entities(hass) -> tuple[str, str]:
    reg = er.async_get(hass)
    return (reg.async_get_entity_id("binary_sensor", DOMAIN, "maison_child_alice_home_today"),
            reg.async_get_entity_id("sensor", DOMAIN, "maison_child_alice_last_return"))


async def test_child_return_by_code_event_notification_and_sensors(hass: HomeAssistant, fake_nuki, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_child_home")
    entry, main = await _child_home(hass, fake_nuki)
    home_today, last = child_entities(hass)
    assert home_today and hass.states.get(home_today).state == "off" and hass.states.get(home_today).attributes["status"] == "waiting"
    frozen.set(local_at(0, 17, 5))
    await main.async_note_profile_pass(str(LOCK_ID), passed(slot_key(main, person="person.alice"), frozen.now), silent=False)
    await hass.async_block_till_done()
    assert [e.data["method"] for e in events] == ["keypad_code"] and events[0].data["person"] == "person.alice"
    assert len(notes) == 1 and "Alice" in notes[0].data["message"]
    assert hass.states.get(home_today).state == "on" and hass.states.get(last).state.startswith("2026-12-0")
    await main.async_note_profile_pass(str(LOCK_ID), passed(slot_key(main, person="person.alice"), frozen.now + timedelta(minutes=2)), silent=False)
    await hass.async_block_till_done()
    assert len(events) == 1 and len(notes) == 1  # un seul retour par jour
    frozen.set(local_at(1, 9, 0))  # remis à zéro à minuit
    main.async_update_listeners()
    await hass.async_block_till_done()
    assert hass.states.get(home_today).state == "off" and hass.states.get(last).state != "unknown"


async def test_child_morning_pass_is_a_departure_not_a_return(hass: HomeAssistant, fake_nuki, frozen) -> None:
    events = async_capture_events(hass, "nuki_accesxa_child_home")
    entry, main = await _child_home(hass, fake_nuki)
    frozen.set(local_at(0, 7, 55))
    await main.async_note_profile_pass(str(LOCK_ID), passed(slot_key(main, person="person.alice"), frozen.now), silent=False)
    await hass.async_block_till_done()
    assert events == [] and hass.states.get(child_entities(hass)[0]).state == "off"


async def test_child_return_by_adopted_app_or_fingerprint(hass: HomeAssistant, fake_nuki, frozen) -> None:
    events = async_capture_events(hass, "nuki_accesxa_child_home")
    fake_nuki.auths.append({"id": "f" * 24, "authId": 31, "type": 0, "enabled": True, "name": "Appli enfant", "lockCount": 1})
    entry, main = await _child_home(hass, fake_nuki, profiles=[])
    await main.async_refresh()
    await main.async_adopt("f" * 24, "family", "person.alice")
    frozen.set(local_at(0, 16, 50))
    await main._child_pass_of_adopted(str(LOCK_ID), "f" * 24, frozen.now, "app")
    await hass.async_block_till_done()
    assert [e.data["method"] for e in events] == ["app"]


async def test_child_late_alert_once_with_buttons_then_return_after_alert(hass: HomeAssistant, fake_nuki, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    late = async_capture_events(hass, "nuki_accesxa_child_late")
    entry, main = await _child_home(hass, fake_nuki)
    frozen.set(local_at(0, 17, 45))
    await main._async_tick()
    assert late == []  # dans la tolérance
    frozen.set(local_at(0, 18, 1))
    await main._async_tick()
    await main._async_tick()
    await hass.async_block_till_done()
    assert len(late) == 1 and late[0].data["expected"] == "17:30" and len(notes) == 1
    acts = [a["action"] for a in notes[0].data["data"]["actions"]]
    assert acts == ["NAX|ack|maison|alice", "NAX|home|maison|alice"]
    assert hass.states.get(child_entities(hass)[0]).attributes["status"] == "late"
    frozen.set(local_at(0, 18, 20))
    await main.async_note_profile_pass(str(LOCK_ID), passed(slot_key(main, person="person.alice"), frozen.now), silent=False)
    await hass.async_block_till_done()
    assert "après l'alerte" in notes[1].data["message"] or "after the late alert" in notes[1].data["message"]


async def test_child_ack_and_mark_home_actions(hass: HomeAssistant, fake_nuki, frozen) -> None:
    late = async_capture_events(hass, "nuki_accesxa_child_late")
    entry, main = await _child_home(hass, fake_nuki)
    frozen.set(local_at(0, 18, 1))
    hass.bus.async_fire("mobile_app_notification_action", {"action": "NAX|ack|maison|alice"})
    await hass.async_block_till_done()
    await main._async_tick()
    assert late == [] or hass.states.get(child_entities(hass)[0]).attributes["status"] in ("acked", "late")
    hass.bus.async_fire("mobile_app_notification_action", {"action": "NAX|home|maison|alice"})
    hass.bus.async_fire("mobile_app_notification_action", {"action": "NAX|home|maison|zoe"})  # inconnu : ignoré
    await hass.async_block_till_done()
    assert hass.states.get(child_entities(hass)[0]).state == "on" and hass.states.get(child_entities(hass)[0]).attributes["method"] == "manual"


async def test_mark_child_home_service(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry, main = await _child_home(hass, fake_nuki)
    await hass.services.async_call(DOMAIN, "mark_child_home", {"property_id": "maison", "person": "person.alice"}, blocking=True)
    assert hass.states.get(child_entities(hass)[0]).state == "on"
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(DOMAIN, "mark_child_home", {"property_id": "maison", "person": "person.bob"}, blocking=True)
    assert err.value.translation_key == "unknown_child"


async def test_child_no_alert_on_skipped_days_or_without_schedule(hass: HomeAssistant, fake_nuki, frozen) -> None:
    late = async_capture_events(hass, "nuki_accesxa_child_late")
    hass.states.async_set("input_boolean.vacances", "on")
    hass.states.async_set("binary_sensor.workday", "on")
    entry, main = await _child_home(hass, fake_nuki, return_skip_entity="input_boolean.vacances")
    frozen.set(local_at(0, 18, 30))
    await main._async_tick()
    assert late == [] and hass.states.get(child_entities(hass)[0]).attributes["status"] == "skipped"
    hass.states.async_set("input_boolean.vacances", "off")
    props = [{**main.prop_by_id("maison"), "return_workday_entity": "binary_sensor.workday", "return_skip_entity": None}]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": props})
    await hass.async_block_till_done()
    main = main_of(entry)
    hass.states.async_set("binary_sensor.workday", "off")  # week-end / jour férié
    await main._async_tick()
    assert late == []
    hass.states.async_set("binary_sensor.workday", "on")
    await main._async_tick()
    assert len(late) == 1
    entry2_props = [{**main.prop_by_id("maison"), "return_schedule": {"wed": "12:30"}}]  # pas d'horaire le mardi
    hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": entry2_props})
    await hass.async_block_till_done()
    main = main_of(entry)
    frozen.set(local_at(0, 22, 0))
    await main._async_tick()
    assert len(late) == 1  # mardi sans horaire : aucune alerte nouvelle


async def test_child_presence_is_the_fallback(hass: HomeAssistant, fake_nuki, frozen) -> None:
    events = async_capture_events(hass, "nuki_accesxa_child_home")
    entry, main = await _child_home(hass, fake_nuki)
    frozen.set(local_at(0, 17, 10))
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})
    await hass.async_block_till_done()
    assert [e.data["method"] for e in events] == ["presence"] and hass.states.get(child_entities(hass)[0]).state == "on"


async def test_child_sensors_removed_when_child_is_no_longer_tracked(hass: HomeAssistant, fake_nuki) -> None:
    entry, main = await _child_home(hass, fake_nuki)
    assert all(child_entities(hass))
    props = [{k: v for k, v in main.prop_by_id("maison").items() if k not in ("child_members",)}]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": props})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert not any(child_entities(hass))


# =========================================================================== entités, options, API
async def test_new_entities_only_on_primary_homes(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.demo"] = []
    entry = make_entry([home("princ"), home("loc", residence_type="rental", calendar_entities=["calendar.demo"], ical_urls=[])])
    await _load(hass, entry)
    uids = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    assert {"princ_auto_lock", "princ_vacation_mode", "princ_temp_codes"} <= uids
    assert not {"loc_auto_lock", "loc_vacation_mode", "loc_temp_codes"} & uids
    props = [{**p, "residence_type": "rental", "calendar_entities": ["calendar.demo"]} if p["id"] == "princ" else p for p in entry.options["properties"]]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": props})  # le type change : les entités partent
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    uids = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    assert not {"princ_auto_lock", "princ_vacation_mode", "princ_temp_codes"} & uids


async def test_overview_exposes_care_without_any_code(hass: HomeAssistant, fake_nuki, hass_ws_client, frozen) -> None:
    entry, main = await _child_home(hass, fake_nuki)
    await hass.services.async_call(DOMAIN, "create_temporary_code", {"property_id": "maison", "label": "Livreur"}, blocking=True, return_response=True)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/overview"})
    msg = await client.receive_json()
    care = msg["result"]["properties"][0]["care"]
    assert care["children"][0]["slug"] == "alice" and care["autolock"]["state"] == "off" and care["vacation"]["state"] == "off"
    assert care["temp_codes"][0]["label"] == "Livreur" and "code" not in care["temp_codes"][0]
    assert care["entities"]["auto_lock"] == sw(hass, "maison_auto_lock") and care["return_schedule"]["mon"] == "17:30"
    no_pin(care)


async def test_diagnostics_hide_children_targets_labels_and_codes(hass: HomeAssistant, fake_nuki) -> None:
    from custom_components.nuki_accesxa.diagnostics import async_get_config_entry_diagnostics

    entry, main = await _child_home(hass, fake_nuki)
    out = await hass.services.async_call(
        DOMAIN, "create_temporary_code", {"property_id": "maison", "label": "Livreur"}, blocking=True, return_response=True,
        context=Context(user_id=(await hass.auth.async_create_user("Admin", group_ids=["system-admin"])).id))
    blob = repr(await async_get_config_entry_diagnostics(hass, entry))
    for secret in ("person.alice", "mobile_app_tel", "Livreur", "17:30", str(out["code"])):
        assert secret not in blob, secret


async def test_options_flow_sets_each_feature_and_keeps_the_rest(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry([home(profiles=[FAMILY, NURSE])])
    await _load(hass, entry)

    async def step(flow_id, user_input):
        return await hass.config_entries.options.async_configure(flow_id, user_input)

    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert "home_features" in flow["menu_options"]
    res = await step(flow["flow_id"], {"next_step_id": "home_features"})
    res = await step(res["flow_id"], {"property": "maison"})
    assert res["step_id"] == "home_features_menu" and "care_vacation" in res["menu_options"]
    assert res["description_placeholders"] == {"property": "Maison"}
    res = await step(res["flow_id"], {"next_step_id": "care_children"})
    res = await step(res["flow_id"], {
        "child_members": ["person.alice"], "return_mon": "17:30:00", "return_wed": "12:30:00", "return_grace_min": 20,
        "return_skip_entity": "input_boolean.vacances", "child_notify_home": True, "child_notify_late": False})
    assert res["type"] == "create_entry"
    prop = entry.options["properties"][0]
    assert prop["child_members"] == ["person.alice"] and prop["return_schedule"] == {"mon": "17:30", "wed": "12:30"}
    assert prop["return_grace_min"] == 20 and prop["child_notify_late"] is False and len(prop["profiles"]) == 2
    await hass.async_block_till_done()
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    res = await step(flow["flow_id"], {"next_step_id": "home_features"})
    res = await step(res["flow_id"], {"property": "maison"})
    res = await step(res["flow_id"], {"next_step_id": "care_vacation"})
    res = await step(res["flow_id"], {"vacation_keep": [NURSE["id"]], "vacation_include_family": True, "vacation_notify": False})
    prop = entry.options["properties"][0]
    assert prop["vacation_keep"] == [NURSE["id"]] and prop["vacation_include_family"] is True and prop["child_members"] == ["person.alice"]
    await hass.async_block_till_done()
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    res = await step(flow["flow_id"], {"next_step_id": "home_features"})
    res = await step(res["flow_id"], {"property": "maison"})
    res = await step(res["flow_id"], {"next_step_id": "care_notify"})
    res = await step(res["flow_id"], {"notify_targets": ["notify.mobile_app_tel", "pas un service", "notify.bad;rm"]})
    assert entry.options["properties"][0]["notify_targets"] == ["notify.mobile_app_tel"]  # valeurs libres nettoyées


async def test_property_edit_keeps_feature_settings_and_no_primary_home_aborts(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    entry = make_entry([home(**CHILD, autolock_delay_min=9)])
    await _load(hass, entry)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    res = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "edit_property"})
    res = await hass.config_entries.options.async_configure(res["flow_id"], {"property": "maison"})
    res = await hass.config_entries.options.async_configure(res["flow_id"], {"name": "Maison", "smartlock_ids": [str(LOCK_ID)], "create_days_before": 2})
    assert res["type"] == "create_entry"
    prop = entry.options["properties"][0]
    assert prop["child_members"] == ["person.alice"] and prop["autolock_delay_min"] == 9 and prop["notify_targets"] == ["notify.mobile_app_tel"]
    fake_calendars.events["calendar.demo"] = []
    rental = make_entry([home(residence_type="rental", calendar_entities=["calendar.demo"], ical_urls=[])])
    await hass.config_entries.async_remove(entry.entry_id)
    await _load(hass, rental)
    flow = await hass.config_entries.options.async_init(rental.entry_id)
    res = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "home_features"})
    assert res["type"] == "abort" and res["reason"] == "no_primary_home"


# ----------------------------------------------------------------- options (pures, nécessitent voluptuous)
def test_notify_targets_are_cleaned_and_apply_replaces_keys() -> None:
    from custom_components.nuki_accesxa import care_options

    assert care_options.clean_targets([" notify.mobile_app_tel ", "notify.", "script.x", "notify.a-b", "notify.mobile_app_tel", None]) == ["notify.mobile_app_tel"]
    out = care_options.apply({"id": "p", "a": 1, "b": 2}, ("a",), {"c": 3})
    assert out == {"id": "p", "b": 2, "c": 3}
    assert care_options.autolock_schema({}) and care_options.temp_schema({})
    assert care_options.vacation_schema({}, [{"id": "x", "label": "Gardien", "source": "profile"}])
