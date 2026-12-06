"""Maison principale : entités famille, retrait des entités de séjours, changement de type, profils rattachés à la maison, alertes."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import Context, HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events, async_mock_service

from custom_components.nuki_accesxa.const import DOMAIN
from custom_components.nuki_accesxa.household_ha import access_plan, async_check_missed, note_pass
from custom_components.nuki_accesxa.messages import tr
from custom_components.nuki_accesxa.profiles import parse_profile

from .conftest import async_wait_initial_sync, device_by_identifier
from .test_ha_setup import PROPERTY, make_entry

FAMILY = {"id": "aaaaaaaa", "kind": "family", "label": "Famille", "members": ["person.alice", "person.bob"], "notify": False}
NURSE = {"id": "bbbbbbbb", "kind": "nurse", "label": "Infirmière", "weekdays": list("mon tue wed thu fri sat sun".split()),
         "time_from": "08:00", "time_until": "10:00", "notify": True}
FRIEND = {"id": "cccccccc", "kind": "friends", "label": "Amis", "time_from": "09:00", "time_until": "22:00", "notify": False}
RENTAL_UIDS = ("occupancy", "next_arrival", "actual_arrival", "current_stay", "occupied", "calendar")
FAMILY_UIDS = ("family_presence", "someone_home", "last_opened_by", "last_opened_at")
SECRET = 424242
AUTH_A, AUTH_B = "a" * 24, "b" * 24


def home(pid: str = "maison", profiles: list | None = None, **extra) -> dict:
    return {**PROPERTY, "id": pid, "name": pid.capitalize(), "profiles": profiles or [], **extra}


async def _load(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await async_wait_initial_sync(hass, entry)


def _uids(hass: HomeAssistant, entry) -> set[str]:
    return {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}


def _by_uid(hass: HomeAssistant, uid: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, uid) or er.async_get(hass).async_get_entity_id(
        "binary_sensor", DOMAIN, uid)
    assert entity_id, uid
    return entity_id


async def test_primary_home_has_family_entities_and_no_rental_ones(hass: HomeAssistant, fake_nuki) -> None:
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})
    hass.states.async_set("person.bob", "not_home", {"friendly_name": "Bob"})
    entry = make_entry([home(profiles=[FAMILY])])
    await _load(hass, entry)
    uids = _uids(hass, entry)
    assert {f"maison_{s}" for s in FAMILY_UIDS} <= uids
    assert {"maison_member_alice", "maison_member_bob"} <= uids
    assert not {f"maison_{s}" for s in RENTAL_UIDS} & uids
    assert hass.states.get(_by_uid(hass, "maison_family_presence")).state == "1"
    assert hass.states.get(_by_uid(hass, "maison_family_presence")).attributes["persons_home"] == ["Alice"]
    assert hass.states.get(_by_uid(hass, "maison_someone_home")).state == "on"
    assert hass.states.get(_by_uid(hass, "maison_member_alice")).state == "on"
    assert hass.states.get(_by_uid(hass, "maison_member_bob")).state == "off"
    hass.states.async_set("person.alice", "not_home", {"friendly_name": "Alice"})  # suivi des personnes en direct
    await hass.async_block_till_done()
    assert hass.states.get(_by_uid(hass, "maison_someone_home")).state == "off"
    assert hass.states.get(_by_uid(hass, "maison_family_presence")).state == "0"


async def test_rental_home_keeps_stay_entities_and_has_no_family_ones(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry([home(residence_type="rental", calendar_entities=[], ical_urls=[])])
    await _load(hass, entry)
    uids = _uids(hass, entry)
    assert {f"maison_{s}" for s in RENTAL_UIDS} <= uids
    assert not {f"maison_{s}" for s in FAMILY_UIDS} & uids


async def test_switching_type_migrates_entities_both_ways(hass: HomeAssistant, fake_nuki) -> None:
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})
    entry = make_entry([home(profiles=[FAMILY], residence_type="rental", calendar_entities=[], ical_urls=[])])
    await _load(hass, entry)
    assert "maison_occupancy" in _uids(hass, entry) and "maison_family_presence" not in _uids(hass, entry)
    for target in ("primary", "rental"):
        props = [{**p, "residence_type": target} for p in entry.options["properties"]]
        hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": props})
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        uids = _uids(hass, entry)
        if target == "primary":
            assert "maison_family_presence" in uids and "maison_member_alice" in uids
            assert not {f"maison_{s}" for s in RENTAL_UIDS} & uids
        else:
            assert "maison_occupancy" in uids and "maison_calendar" in uids
            assert not ({f"maison_{s}" for s in FAMILY_UIDS} | {"maison_member_alice"}) & uids


async def test_options_flow_switches_type_with_confirmation(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.demo"] = []
    entry = make_entry([home(residence_type="rental", calendar_entities=["calendar.demo"], ical_urls=[], checkin_time="17:00:00")])
    await _load(hass, entry)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert "change_type" in flow["menu_options"]
    step = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "change_type"})
    step = await hass.config_entries.options.async_configure(step["flow_id"], {"property": "maison"})
    assert step["step_id"] == "change_type_form"
    confirm = await hass.config_entries.options.async_configure(step["flow_id"], {"residence_type": "primary"})
    assert confirm["type"] is FlowResultType.MENU and confirm["step_id"] == "change_type_confirm"
    assert "effects" in confirm["description_placeholders"] and confirm["description_placeholders"]["property"] == "Maison"
    done = await hass.config_entries.options.async_configure(confirm["flow_id"], {"next_step_id": "change_type_apply"})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    prop = entry.options["properties"][0]
    assert prop["residence_type"] == "primary"
    assert prop["calendar_entities"] == ["calendar.demo"] and prop["checkin_time"] == "17:00:00"  # conservés pour revenir
    assert "maison_family_presence" in _uids(hass, entry) and "maison_calendar" not in _uids(hass, entry)


async def test_primary_home_never_fetches_stays(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.demo"] = []
    entry = make_entry([home(calendar_entities=["calendar.demo"])])
    await _load(hass, entry)
    assert fake_calendars.calls == 0
    assert entry.runtime_data.main.data["maison"].reservations == []


def _imported(auth_id: str, name: str = "Accès démo") -> dict:
    return {"id": auth_id, "authId": 80, "type": 13, "name": name, "enabled": True, "code": SECRET, "lockCount": 2, "allowedWeekDays": 127}


async def test_household_follows_the_profiles_attached_to_the_selected_home(hass: HomeAssistant, fake_nuki) -> None:
    """Deux maisons sur une même serrure : chacune ne montre que ses profils créés ou rattachés."""
    fake_nuki.auths += [_imported(AUTH_A, "Papa"), _imported(AUTH_B, "Inconnu")]
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})
    entry = make_entry([home("maison", [FAMILY, NURSE]), home("studio", [FRIEND])])
    await _load(hass, entry)
    main = entry.runtime_data.main
    await main.async_adopt(AUTH_A, "doctor", None, "maison")  # rattaché explicitement à « maison »
    await main.async_adopt(AUTH_B, "friends", None)  # sans maison, serrure partagée : n'appartient à aucune
    await main.async_refresh()
    await hass.async_block_till_done()

    def groups(pid: str) -> dict[str, list[str]]:
        view = main.household(pid)
        return {g["id"]: sorted(e["kind"] for e in g["entries"]) for g in view["groups"]}

    assert groups("maison") == {"family": ["family", "family"], "carers": ["doctor", "nurse"]}
    assert groups("studio") == {"friends": ["friends"]}  # ni l'infirmière, ni la famille, ni l'accès de l'autre maison
    # Rattachement ensuite à « studio » : il quitte « maison » et apparaît chez « studio » (mise à jour dynamique)
    await main.async_adopt(AUTH_A, "doctor", None, "studio")
    assert groups("maison") == {"family": ["family", "family"], "carers": ["nurse"]}
    assert groups("studio") == {"carers": ["doctor"], "friends": ["friends"]}
    await main.async_adopt(AUTH_A, None, None)  # libéré : disparaît partout, le groupe vide est masqué
    assert "carers" not in groups("studio")
    # Création / suppression d'un profil : le groupe apparaît puis disparaît
    pid = await main.async_upsert_profile("studio", {"kind": "cleaning", "label": "Ménage", "weekdays": ["mon"]})
    await hass.async_block_till_done()
    assert "services" in groups("studio") and "services" not in groups("maison")
    await main.async_delete_profile("studio", pid)
    await hass.async_block_till_done()
    assert "services" not in groups("studio")


async def test_no_code_in_states_attributes_or_household_view(hass: HomeAssistant, fake_nuki) -> None:
    fake_nuki.auths.append(_imported(AUTH_A, "Maman"))
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})
    entry = make_entry([home(profiles=[FAMILY, NURSE])])
    await _load(hass, entry)
    main = entry.runtime_data.main
    await main.async_adopt(AUTH_A, "family", "person.alice", "maison")
    await main.async_refresh()
    await hass.async_block_till_done()
    blob = json.dumps(main.household("maison"), default=str)
    blob += json.dumps([(s.state, dict(s.attributes)) for s in hass.states.async_all()], default=str)
    assert str(SECRET) not in blob
    assert main.household("maison")["family"]["persons"][0]["entity"] == "person.alice"


async def test_extend_profile_access_is_admin_only_and_moves_the_end_date(
    hass: HomeAssistant, fake_nuki, hass_admin_user, hass_read_only_user,
) -> None:
    entry = make_entry([home(profiles=[FRIEND])])
    await _load(hass, entry)
    data = {"property_id": "maison", "profile_id": "cccccccc", "days": 7}
    with pytest.raises(Unauthorized):
        await hass.services.async_call(DOMAIN, "extend_profile_access", data, blocking=True, context=Context(user_id=hass_read_only_user.id))
    out = await hass.services.async_call(
        DOMAIN, "extend_profile_access", data, blocking=True, return_response=True, context=Context(user_id=hass_admin_user.id))
    assert out["date_to"] == (dt_util.now().date() + timedelta(days=7)).isoformat()
    again = await hass.services.async_call(
        DOMAIN, "extend_profile_access", {**data, "days": 3}, blocking=True, return_response=True, context=Context(user_id=hass_admin_user.id))
    assert again["date_to"] == (dt_util.now().date() + timedelta(days=10)).isoformat()  # prolonge à partir de la date de fin


async def test_family_presence_alerts_are_off_by_default_and_optional(hass: HomeAssistant, fake_nuki) -> None:
    calls = async_mock_service(hass, "notify", "test")
    events = async_capture_events(hass, "nuki_accesxa_family_presence")
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})
    entry = make_entry([home(profiles=[FAMILY])])
    hass.config_entries  # noqa: B018 - lisibilité
    entry = type(entry)(domain=DOMAIN, unique_id=DOMAIN, title="Nuki Accès XA", data=entry.data,
                        options={**entry.options, "notify_service": "notify.test"})
    await _load(hass, entry)
    hass.states.async_set("person.alice", "not_home", {"friendly_name": "Alice"})
    await hass.async_block_till_done()
    assert len(events) == 1 and events[0].data["state"] == "left" and events[0].data["person_name"] == "Alice"
    assert calls == []  # désactivé par défaut : l'événement part, pas la notification
    props = [{**p, "household_notify": ["family_presence"]} for p in entry.options["properties"]]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": props})
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})
    await hass.async_block_till_done()
    assert len(calls) == 1 and "Alice" in calls[0].data["message"]
    hass.states.async_set("person.alice", "not_home", {"friendly_name": "Alice"})
    await hass.async_block_till_done()
    assert len(calls) == 3  # « est parti » puis « plus personne »


async def test_missed_visit_and_out_of_hours_alerts(hass: HomeAssistant, fake_nuki) -> None:
    await hass.config.async_set_time_zone("Europe/Paris")
    calls = async_mock_service(hass, "notify", "test")
    alerts = async_capture_events(hass, "nuki_accesxa_household_alert")
    entry = make_entry([home(profiles=[NURSE])])
    entry = type(entry)(domain=DOMAIN, unique_id=DOMAIN, title="Nuki Accès XA", data=entry.data,
                        options={**entry.options, "notify_service": "notify.test"})
    await _load(hass, entry)
    main = entry.runtime_data.main
    main._stored["init"] = True  # le premier passage de la minuterie n'a pas encore eu lieu
    tz = dt_util.get_default_time_zone()
    noon = datetime(2026, 12, 7, 12, 0, tzinfo=tz)  # lundi, créneau 08:00–10:00 terminé depuis 2 h
    with patch("homeassistant.util.dt.utcnow", return_value=noon.astimezone(dt_util.UTC)):
        view = main.household("maison")
        nurse = view["groups"][0]["entries"][0]
        assert nurse["missed"] and nurse["slots_today"] == [{"from": "08:00", "until": "10:00"}]
        await async_check_missed(main, noon.astimezone(dt_util.UTC))
        await hass.async_block_till_done()
        assert len(alerts) == 1 and alerts[0].data["type"] == "missed_visit" and calls == []  # option désactivée
        await async_check_missed(main, noon.astimezone(dt_util.UTC))
        await hass.async_block_till_done()
        assert len(alerts) == 1  # une seule fois par jour
    # Option activée : notification ; passage hors créneau : alerte
    props = [{**p, "household_notify": ["missed_visit", "out_of_hours"]} for p in main.properties]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "properties": props})
    prop = main.prop_by_id("maison")
    profile = parse_profile({**NURSE})
    late = datetime(2026, 12, 7, 21, 30, tzinfo=tz)
    assert note_pass(main, prop, profile, late, "Infirmière") is True
    await hass.async_block_till_done()
    assert alerts[-1].data["type"] == "out_of_hours" and len(calls) == 1
    assert note_pass(main, prop, profile, datetime(2026, 12, 7, 9, 2, tzinfo=tz), "Infirmière") is False
    main._stored["household_fired"] = {}
    with patch("homeassistant.util.dt.utcnow", return_value=noon.astimezone(dt_util.UTC)):
        await async_check_missed(main, noon.astimezone(dt_util.UTC))
    await hass.async_block_till_done()
    assert alerts[-1].data["type"] == "missed_visit" and len(calls) == 2


async def test_visit_resets_missed_flag(hass: HomeAssistant, fake_nuki) -> None:
    await hass.config.async_set_time_zone("Europe/Paris")
    entry = make_entry([home(profiles=[NURSE])])
    await _load(hass, entry)
    main = entry.runtime_data.main
    tz = dt_util.get_default_time_zone()
    visit = datetime(2026, 12, 7, 9, 2, tzinfo=tz)
    main._stored["profile_history"] = [{
        "date": visit.astimezone(dt_util.UTC).isoformat(), "property_id": "maison", "profile_id": "bbbbbbbb", "key": "bbbbbbbb",
        "kind": "nurse", "member": None, "action": "unlock", "method": "keypad_code", "source": "default", "actor_type": "profile_code"}]
    noon = datetime(2026, 12, 7, 12, 0, tzinfo=tz)
    with patch("homeassistant.util.dt.utcnow", return_value=noon.astimezone(dt_util.UTC)):
        nurse = main.household("maison")["groups"][0]["entries"][0]
        last = main.household("maison")["last_opening"]
    assert nurse["missed"] is False and nurse["visits_today"] == 1 and nurse["present"] is False
    assert last["who"] == "Infirmière" and last["kind"] == "nurse"
    with patch("homeassistant.util.dt.utcnow", return_value=(visit + timedelta(minutes=30)).astimezone(dt_util.UTC)):
        assert main.household("maison")["groups"][0]["entries"][0]["present"] is True  # passage récent : sur place (estimé)


def _hist(key: str, kind: str, when: datetime) -> dict:
    return {"date": when.astimezone(dt_util.UTC).isoformat(), "property_id": "maison", "profile_id": key, "key": key, "kind": kind,
            "member": None, "action": "unlock", "method": "keypad_code", "source": "default", "actor_type": "profile_code"}


async def test_adopted_profile_is_a_full_entry_of_its_home(hass: HomeAssistant, fake_nuki) -> None:
    """Un accès adopté est dans son groupe avec identifiant (jamais le code), horaires, passages ; il reste visible après adoption."""
    fake_nuki.auths.append({**_imported(AUTH_A, "Dr Démo"), "allowedWeekDays": 80, "allowedFromTime": 480, "allowedUntilTime": 780})
    entry = make_entry([home(profiles=[FAMILY])])
    await _load(hass, entry)
    main = entry.runtime_data.main
    await main.async_adopt(AUTH_A, "doctor", None, "maison")
    await main.async_refresh()
    await hass.async_block_till_done()
    view = main.household("maison")
    carers = next(g for g in view["groups"] if g["id"] == "carers")
    doctor = carers["entries"][0]
    assert doctor["source"] == "imported" and doctor["adopted"] is True and doctor["auth_id"] == AUTH_A and doctor["has_code"] is True
    assert str(SECRET) not in json.dumps(view, default=str)
    assert any(e["auth_id"] == AUTH_A for e in next(p for p in main.properties if p["id"] == "maison") and
               main.imported_view("maison"))  # la ligne reste disponible pour « Modifier » / « Libérer »
    assert all("auth_id" in e and "has_code" in e for g in view["groups"] for e in g["entries"])


async def test_access_plan_follows_attached_profiles_and_marks_missed_and_outside(hass: HomeAssistant, fake_nuki) -> None:
    await hass.config.async_set_time_zone("Europe/Paris")
    fake_nuki.auths.append({**_imported(AUTH_A, "Dr Démo"), "allowedWeekDays": 80, "allowedFromTime": 480, "allowedUntilTime": 780})
    entry = make_entry([home("maison", [NURSE, FRIEND]), home("studio", [])])
    await _load(hass, entry)
    main = entry.runtime_data.main
    await main.async_adopt(AUTH_A, "doctor", None, "maison")
    tz = dt_util.get_default_time_zone()
    mon = datetime(2026, 12, 7, 0, 0, tzinfo=tz)
    main._stored["profile_history"] = [
        _hist("bbbbbbbb", "nurse", datetime(2026, 12, 8, 9, 2, tzinfo=tz)),    # mardi : visite dans le créneau
        _hist("bbbbbbbb", "nurse", datetime(2026, 12, 9, 21, 30, tzinfo=tz)),  # mercredi soir : hors créneau
    ]
    main._stored["imported_history"] = [{"auth_id": AUTH_A, "date": datetime(2026, 12, 7, 8, 30, tzinfo=tz).astimezone(dt_util.UTC).isoformat()}]
    noon = datetime(2026, 12, 10, 12, 0, tzinfo=tz)  # jeudi midi
    with patch("homeassistant.util.dt.utcnow", return_value=noon.astimezone(dt_util.UTC)):
        plan = access_plan(main, main.prop_by_id("maison"), mon, mon + timedelta(days=7))
        other = access_plan(main, main.prop_by_id("studio"), mon, mon + timedelta(days=7))
    assert other == {"slots": [], "visits": []}  # une maison sans profil rattaché n'affiche rien
    nurse = [s for s in plan["slots"] if s["kind"] == "nurse"]
    assert len(nurse) == 7 and {s["group"] for s in nurse} == {"carers"} and nurse[0]["from"] == "08:00"
    by_day = {s["date"]: s for s in nurse}
    assert by_day["2026-12-07"]["missed"] is True       # lundi : rien constaté
    assert by_day["2026-12-08"]["missed"] is False      # mardi : visite vue
    assert by_day["2026-12-12"]["missed"] is False      # samedi : pas encore passé
    doctor = [s for s in plan["slots"] if s["kind"] == "doctor"]
    assert [s["date"] for s in doctor] == ["2026-12-07", "2026-12-09"]  # lundi et mercredi seulement, horaires de l'accès adopté
    assert doctor[0]["from"] == "08:00" and doctor[0]["until"] == "13:00" and doctor[0]["missed"] is False  # vu lundi 08:30
    assert doctor[1]["missed"] is True
    friends = [s for s in plan["slots"] if s["kind"] == "friends"]
    assert len(friends) == 7 and all(not s["missed"] for s in friends) and friends[0]["group"] == "friends"
    outside = [v for v in plan["visits"] if v["outside"]]
    assert [v["date"] for v in outside] == ["2026-12-09"] and outside[0]["kind"] == "nurse"
    blob = json.dumps(plan, default=str)
    assert str(SECRET) not in blob and "Dr Démo" not in blob  # ni code, ni nom Nuki


async def test_access_plan_websocket_and_calendar_entity_only_for_primary(hass: HomeAssistant, hass_ws_client, fake_nuki) -> None:
    await hass.config.async_set_time_zone("Europe/Paris")
    entry = make_entry([home("maison", [NURSE]), home("loc", residence_type="rental", calendar_entities=[], ical_urls=[])])
    await _load(hass, entry)
    uids = _uids(hass, entry)
    assert "maison_access_plan" in uids and "maison_calendar" not in uids
    assert "loc_calendar" in uids and "loc_access_plan" not in uids
    start = dt_util.now().replace(hour=0, minute=0, second=0, microsecond=0)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "nuki_accesxa/access_plan", "start": start.isoformat(), "end": (start + timedelta(days=7)).isoformat()})
    res = await client.receive_json()
    assert res["success"] and [p["property_id"] for p in res["result"]["plans"]] == ["maison"]  # la location n'a pas de planning
    assert len(res["result"]["plans"][0]["slots"]) == 7
    cal = er.async_get(hass).async_get_entity_id("calendar", DOMAIN, "maison_access_plan")
    events = await hass.services.async_call("calendar", "get_events", {
        "entity_id": cal, "start_date_time": start.isoformat(), "end_date_time": (start + timedelta(days=7)).isoformat()},
        blocking=True, return_response=True)
    assert len(events[cal]["events"]) == 7 and events[cal]["events"][0]["summary"] == "Infirmière"


async def test_overview_exposes_household_only_for_primary_homes(hass: HomeAssistant, hass_ws_client, fake_nuki) -> None:
    entry = make_entry([home("maison", [FAMILY]), home("loc", residence_type="rental", calendar_entities=[], ical_urls=[])])
    await _load(hass, entry)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "nuki_accesxa/overview"})
    res = await client.receive_json()
    props = {p["id"]: p for p in res["result"]["properties"]}
    assert props["maison"]["residence_type"] == "primary" and props["maison"]["household"]["groups"]
    assert props["loc"]["residence_type"] == "rental" and props["loc"]["household"] is None


RENTAL_WORDS = re.compile(r"s[ée]jour|voyageur|r[ée]serv|check-?in|guest|\bstay|occup|booking|prochaine arriv|next arriv|arriv[ée]e r[ée]elle|actual arrival", re.I)


@pytest.mark.parametrize("language", ["fr", "en"])
async def test_primary_mode_exposes_no_rental_entities_or_vocabulary(hass: HomeAssistant, fake_nuki, language: str) -> None:
    hass.config.language = language
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})
    entry = make_entry([home(profiles=[FAMILY, NURSE])])
    await _load(hass, entry)
    ent_reg, dev_reg = er.async_get(hass), dr.async_get(hass)
    device = device_by_identifier(hass, (DOMAIN, "maison"), entry)
    assert device.model == ("Maison principale" if language == "fr" else "Primary home")
    names = [device.model]
    for ent in er.async_entries_for_device(ent_reg, device.id):
        state = hass.states.get(ent.entity_id)
        names.append(state.attributes.get("friendly_name", "") if state else "")
        assert not re.search(r"occupancy|next_arrival|actual_arrival|current_stay|reservation|occupied", ent.entity_id), ent.entity_id
        assert ent.domain != "calendar" or ent.unique_id.endswith("access_plan")
    assert not RENTAL_WORDS.search(" ".join(names)), names
    for key in ("family_arrived", "family_left", "family_empty", "out_of_hours", "missed_visit"):
        assert not RENTAL_WORDS.search(tr(language, key, who="x", name="y", time="09:00", names="z", label="l", slot="s")), key


def _current_default(form) -> str:
    key = next(k for k in form["data_schema"].schema if k == "residence_type")
    return key.default()


@pytest.mark.parametrize("current", ["primary", "rental"])
async def test_change_type_preselects_the_current_type_and_same_choice_is_plain_info(
    hass: HomeAssistant, fake_nuki, current: str,
) -> None:
    extra = {} if current == "primary" else {"calendar_entities": [], "ical_urls": []}
    entry = make_entry([home(residence_type=current, **extra)])
    await _load(hass, entry)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    step = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "change_type"})
    form = await hass.config_entries.options.async_configure(step["flow_id"], {"property": "maison"})
    assert form["step_id"] == "change_type_form" and _current_default(form) == current  # présélection = type actuel
    assert not form.get("errors")
    # Valider sans rien changer : information simple (abandon avec message), jamais une erreur, et rien n'est modifié
    done = await hass.config_entries.options.async_configure(form["flow_id"], {"residence_type": _current_default(form)})
    assert done["type"] is FlowResultType.ABORT and done["reason"] == "same_type" and "errors" not in done
    assert done["description_placeholders"]["property"] == "Maison"
    await hass.async_block_till_done()
    assert entry.options["properties"][0].get("residence_type", "rental") == current


async def test_same_type_message_is_in_abort_strings_not_errors() -> None:
    import json
    from pathlib import Path
    base = Path(__file__).resolve().parent.parent / "custom_components" / "nuki_accesxa"
    for name in ("strings.json", "translations/en.json", "translations/fr.json"):
        opts = json.loads((base / name).read_text(encoding="utf-8"))["options"]
        assert "same_type" in opts["abort"] and "same_type" not in opts["error"]
        assert "{property}" in opts["abort"]["same_type"] and "{current}" in opts["abort"]["same_type"]


def _devices(hass: HomeAssistant, entry) -> dict[str, dr.DeviceEntry]:
    out = {}
    for dev in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id):
        ident = next(i for d, i in dev.identifiers if d == DOMAIN)
        out["account" if ident.startswith("account_") else "lock" if ident.startswith("lock_") else ident] = dev
    return out


@pytest.mark.parametrize("language,home_label,account_label,lock_label", [
    ("fr", "Maison principale", "Compte Nuki Web", "Smart Lock Pro (5e gén.)"),
    ("en", "Primary home", "Nuki Web account", "Smart Lock Pro (5th gen)"),
])
async def test_device_labels_apply_to_the_right_devices(
    hass: HomeAssistant, fake_nuki, language: str, home_label: str, account_label: str, lock_label: str,
) -> None:
    from . import conftest

    base = conftest.smartlock

    def pro(*args, **kwargs) -> dict:
        return {**base(*args, **kwargs), "type": 5, "firmwareVersion": 0x050203, "hardwareVersion": 0x0A18,
                "config": {"name": "Porte test", "productVariant": 2, "keypad2Paired": True}}

    hass.config.language = language
    with patch("tests_ha.conftest.smartlock", new=pro):
        entry = make_entry([home(profiles=[FAMILY])])
        await _load(hass, entry)
    dev = _devices(hass, entry)
    assert dev["maison"].model == home_label and dev["maison"].model_id == "primary_home"
    assert dev["account"].model == account_label and dev["account"].model_id == "nuki_web_api"
    assert dev["lock"].model == lock_label and dev["lock"].model_id == "smartlock_5"
    assert dev["lock"].sw_version == "5.2.3" and dev["lock"].hw_version == "10.24"
    for key in ("account", "lock"):
        assert dev[key].model not in ("Maison principale", "Location", "Primary home", "Rental")


async def test_existing_devices_are_relabelled_at_startup(hass: HomeAssistant, fake_nuki) -> None:
    """Un registre déjà faussé (ancienne version) est corrigé au démarrage : le compte et la serrure ne portent plus un libellé de logement."""
    hass.config.language = "fr"
    entry = make_entry([home(profiles=[FAMILY]), home("loc", residence_type="rental", calendar_entities=[], ical_urls=[], name="Gîte")])
    entry.add_to_hass(hass)
    reg = dr.async_get(hass)
    for ident, model in ((f"account_{entry.entry_id}", "Location"), ("lock_1111111111", "Location"), ("maison", "Location"), ("loc", "Maison principale")):
        reg.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, ident)}, name=ident, model=model, model_id="ancien")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await async_wait_initial_sync(hass, entry)
    dev = _devices(hass, entry)
    assert (dev["account"].model, dev["account"].model_id) == ("Compte Nuki Web", "nuki_web_api")
    assert dev["lock"].model == "Smart Lock (3e / 4e gén.)" and dev["lock"].model_id == "smartlock_3_4"
    assert dev["lock"].model_id != "ancien" and dev["account"].model_id != "ancien"
    assert (dev["maison"].model, dev["maison"].model_id) == ("Maison principale", "primary_home")
    assert (dev["loc"].model, dev["loc"].model_id) == ("Location", "rental_home")
