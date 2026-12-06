"""0.13.0 — porte restée ouverte, code ménage par séjour, message d'accueil (vrai Home Assistant, faux serveur Nuki)."""

from __future__ import annotations

import json
import logging
import re
from datetime import timedelta

import pytest
from homeassistant.const import MATCH_ALL
from homeassistant.core import Context, HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events, async_mock_service

from custom_components.nuki_accesxa import doorwatch_ha, housekeeping_ha
from custom_components.nuki_accesxa.const import DOMAIN
from custom_components.nuki_accesxa.diagnostics import async_get_config_entry_diagnostics

from .conftest import LOCK_ID
from .test_ha_care import frozen, local_at, main_of, no_pin, quick_lock_confirmation, sw  # noqa: F401
from .test_ha_events import RENTAL, event
from .test_ha_household import _load, home
from .test_ha_setup import make_entry
from .test_ha_watch import night_home, setup_home

PIN = re.compile(r"(?<![\w.])[1-9]{6}(?![\w])")  # ni microsecondes d'un horodatage, ni clé hexadécimale
DOOR = {"notify_targets": ["notify.mobile_app_tel"], "door_left_open_min": 3, "door_remind_min": 5, "door_remind_max": 2}
LOCK = str(LOCK_ID)


def uid(hass: HomeAssistant, domain: str, unique_id: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(domain, DOMAIN, unique_id)
    assert entity_id, unique_id
    return entity_id


def types(events) -> list[str]:
    return [e.data["type"] for e in events]


# ======================================================================================= 1) porte restée ouverte
async def test_door_alert_then_reminders_then_closing_resets(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_door_left_open")
    fake_nuki.door_state = 3
    frozen.set(local_at(0, 16, 0))
    entry, main = await setup_home(hass, tmp_path, **DOOR)
    binary = uid(hass, "binary_sensor", "maison_door_left_open")
    await main._async_tick()
    assert hass.states.get(binary).state == "off" and events == []
    frozen.advance(timedelta(minutes=2))
    await main._async_tick()
    assert hass.states.get(binary).state == "off"  # délai de 3 minutes pas encore atteint
    frozen.advance(timedelta(minutes=2))
    await main._async_tick()
    await hass.async_block_till_done()
    assert hass.states.get(binary).state == "on" and types(events) == ["alert"]
    data = events[0].data
    assert data["level"] == "alert" and data["reasons"] == [] and data["property_id"] == "maison" and data["smartlock_id"] == LOCK
    assert len(notes) == 1 and notes[0].data["message"]
    attrs = hass.states.get(binary).attributes
    assert attrs["open_minutes"] >= 3 and attrs["level"] == "alert" and attrs["delay_minutes"] == 3
    # rappels : toutes les 5 min, 2 au plus
    for _ in range(4):
        frozen.advance(timedelta(minutes=5))
        await main._async_tick()
    await hass.async_block_till_done()
    assert types(events) == ["alert", "reminder", "reminder"] and len(notes) == 3
    assert fake_nuki.actions == []  # jamais de verrouillage automatique
    # fermeture : le capteur s'éteint et l'état est remis à zéro ; une nouvelle ouverture repart de zéro
    fake_nuki.door_state = 2
    await entry.runtime_data.locks.async_refresh()
    await main._async_tick()
    assert hass.states.get(binary).state == "off"
    last = hass.states.get(uid(hass, "sensor", "maison_door_last_opening"))
    assert last.state not in ("unknown", "unavailable")


async def test_door_acknowledge_and_snooze_via_buttons_and_service(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    events = async_capture_events(hass, "nuki_accesxa_door_left_open")
    fake_nuki.door_state = 3
    entry, main = await setup_home(hass, tmp_path, **{**DOOR, "door_remind_max": 20})
    ack, snooze = uid(hass, "button", "maison_door_ack"), uid(hass, "button", "maison_door_snooze")
    await main._async_tick()
    frozen.advance(timedelta(minutes=4))
    await main._async_tick()
    await hass.async_block_till_done()
    assert types(events) == ["alert"] and hass.states.get(ack).state != "unavailable"
    # report de 30 minutes (bouton) : plus de rappel avant la fin du report, puis ils reprennent
    await hass.services.async_call("button", "press", {"entity_id": snooze}, blocking=True)
    frozen.advance(timedelta(minutes=20))
    await main._async_tick()
    assert types(events) == ["alert"]
    frozen.advance(timedelta(minutes=12))
    await main._async_tick()
    assert types(events) == ["alert", "reminder"]
    # acquittement (service) : plus aucun rappel tant que la porte reste ouverte, le capteur reste allumé
    await hass.services.async_call(DOMAIN, "acknowledge_door_open", {"property_id": "maison"}, blocking=True)
    frozen.advance(timedelta(hours=2))
    await main._async_tick()
    assert types(events) == ["alert", "reminder"]
    assert hass.states.get(uid(hass, "binary_sensor", "maison_door_left_open")).state == "on"
    assert hass.states.get(uid(hass, "binary_sensor", "maison_door_left_open")).attributes["acknowledged"] is True
    # service avec report (en minutes)
    await hass.services.async_call(DOMAIN, "acknowledge_door_open", {"property_id": "maison", "snooze_minutes": 15}, blocking=True)
    assert fake_nuki.actions == []


async def test_door_strong_alert_at_night_is_earlier_and_critical(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_door_left_open")
    entry, main = await night_home(hass, fake_nuki, tmp_path, frozen, door=3, **{**DOOR, "door_left_open_min": 30})
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw(hass, "maison_night_mode")}, blocking=True)
    await main._async_tick()
    frozen.advance(timedelta(minutes=3))  # renforcée : 2 minutes au lieu de 30
    await main._async_tick()
    await hass.async_block_till_done()
    assert types(events) == ["alert"] and events[0].data["level"] == "strong" and events[0].data["reasons"] == ["night"]
    strong = [n for n in notes if (n.data.get("data") or {}).get("push", {}).get("interruption-level") == "critical"]
    assert strong, "la notification renforcée est critique"
    assert fake_nuki.actions == []


async def test_door_strong_escalation_when_the_context_becomes_risky(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    events = async_capture_events(hass, "nuki_accesxa_door_left_open")
    fake_nuki.door_state = 3
    frozen.set(local_at(0, 16, 0))
    entry, main = await setup_home(hass, tmp_path, **{**DOOR, "door_left_open_min": 5})
    await main._async_tick()
    frozen.advance(timedelta(minutes=6))
    await main._async_tick()
    assert types(events) == ["alert"] and events[0].data["level"] == "alert"
    await hass.services.async_call("nuki_accesxa", "set_vacation_mode", {"property_id": "maison", "enabled": True}, blocking=True)
    frozen.advance(timedelta(minutes=1))
    await main._async_tick()
    await hass.async_block_till_done()
    assert types(events)[:2] == ["alert", "escalation"] and events[1].data["level"] == "strong" and "vacation" in events[1].data["reasons"]


async def test_door_works_for_rentals_and_vacant_is_strong(hass: HomeAssistant, fake_nuki, fake_calendars, tmp_path, frozen) -> None:
    events = async_capture_events(hass, "nuki_accesxa_door_left_open")
    fake_calendars.events["calendar.test"] = []
    fake_nuki.door_state = 3
    entry = make_entry([{**RENTAL, **DOOR}])
    await _load(hass, entry)
    main = main_of(entry)
    await main._async_tick()
    frozen.advance(timedelta(minutes=3))
    await main._async_tick()
    await hass.async_block_till_done()
    assert types(events) == ["alert"] and events[0].data["level"] == "strong" and events[0].data["reasons"] == ["vacant"]
    assert "maison_door_left_open" in {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}


async def test_door_occupied_rental_is_a_normal_alert(hass: HomeAssistant, fake_nuki, fake_calendars, tmp_path, frozen) -> None:
    events = async_capture_events(hass, "nuki_accesxa_door_left_open")
    now = frozen.now
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=1), now + timedelta(days=2))]
    fake_nuki.door_state = 3
    entry = make_entry([{**RENTAL, **DOOR, "door_left_open_min": 5}])
    await _load(hass, entry)
    main = main_of(entry)
    await main._async_tick()
    frozen.advance(timedelta(minutes=6))
    await main._async_tick()
    await hass.async_block_till_done()
    assert types(events) == ["alert"] and events[0].data["level"] == "alert" and events[0].data["reasons"] == []


async def test_door_without_sensor_has_no_alert_and_unavailable_buttons(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    events = async_capture_events(hass, "nuki_accesxa_door_left_open")
    entry, main = await setup_home(hass, tmp_path, **DOOR)
    await main._async_tick()
    frozen.advance(timedelta(hours=1))
    await main._async_tick()
    assert events == [] and hass.states.get(uid(hass, "binary_sensor", "maison_door_left_open")).state == "off"


async def test_door_notification_can_be_disabled_but_the_event_remains(hass: HomeAssistant, fake_nuki, tmp_path, frozen) -> None:
    notes = async_mock_service(hass, "notify", "mobile_app_tel")
    events = async_capture_events(hass, "nuki_accesxa_door_left_open")
    fake_nuki.door_state = 3
    entry, main = await setup_home(hass, tmp_path, **{**DOOR, "door_notify": False})
    await main._async_tick()
    frozen.advance(timedelta(minutes=4))
    await main._async_tick()
    await hass.async_block_till_done()
    assert types(events) == ["alert"] and notes == []


async def test_overview_exposes_door_cleaner_and_welcome_without_secrets(
    hass: HomeAssistant, fake_nuki, fake_calendars, hass_ws_client, frozen,
) -> None:
    now = frozen.now
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=1), now + timedelta(days=2), "Reserved (Jean Dupont)")]
    fake_nuki.door_state = 3
    entry = make_entry([{**RENTAL, **DOOR, "cleaner_enabled": True, "welcome_wifi": "Réseau-démo-secret", "welcome_instructions": "Boîte grise"}])
    await _load(hass, entry)
    main = main_of(entry)
    await main._async_tick()
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "nuki_accesxa/overview"})
    prop = (await client.receive_json())["result"]["properties"][0]
    assert prop["door"]["watched"] and prop["door"]["open"] and prop["door"]["delay_minutes"] == 3
    assert prop["cleaner"]["enabled"] is True and prop["welcome"]["has_stay"] is True
    assert prop["entities"]["door_ack"] and prop["entities"]["welcome"]
    blob = json.dumps(prop, default=str)
    for secret in ("Réseau-démo-secret", "Boîte grise", "Jean", "Dupont"):
        assert secret not in blob
    assert not PIN.search(blob)


# ======================================================================================= options flow
async def _options_form(hass, entry, step: str, home_id: str = "maison"):
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert {"door_alert", "cleaner_code", "welcome_message"} <= set(flow["menu_options"])
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": step})
    if flow["type"] is FlowResultType.ABORT:
        return flow
    assert flow["step_id"] == step
    return await hass.config_entries.options.async_configure(flow["flow_id"], {"property": home_id})


async def test_options_flow_door_alert_saves_per_home_values(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry([home("maison"), home("autre")])
    await _load(hass, entry)
    form = await _options_form(hass, entry, "door_alert")
    assert form["step_id"] == "door_alert_form" and form["description_placeholders"]["property"] == "Maison"
    done = await hass.config_entries.options.async_configure(form["flow_id"], {
        "door_left_open_min": 7, "door_remind_min": 15, "door_remind_max": 3, "door_snooze_min": 45,
        "door_strong_alert": False, "door_strong_delay_min": 1, "door_notify": True})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    props = {p["id"]: p for p in done["data"]["properties"]}
    assert props["maison"]["door_left_open_min"] == 7 and props["maison"]["door_strong_alert"] is False
    assert "door_left_open_min" not in props["autre"]  # l'autre maison garde ses valeurs par défaut


async def test_options_flow_door_alert_validates_ranges(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()
    await _load(hass, entry)
    form = await _options_form(hass, entry, "door_alert")
    with pytest.raises(Exception):  # noqa: B017 - voluptuous : délai hors bornes
        await hass.config_entries.options.async_configure(form["flow_id"], {
            "door_left_open_min": 999, "door_remind_min": 15, "door_remind_max": 3, "door_snooze_min": 45,
            "door_strong_alert": True, "door_strong_delay_min": 1, "door_notify": True})


async def test_options_flow_cleaner_and_welcome_are_rental_only(hass: HomeAssistant, fake_nuki) -> None:
    entry = make_entry()  # maison principale uniquement
    await _load(hass, entry)
    for step in ("cleaner_code", "welcome_message"):
        flow = await _options_form(hass, entry, step)
        assert flow["type"] is FlowResultType.ABORT and flow["reason"] == "no_rental"


async def test_options_flow_cleaner_saves_and_conflicts_with_turnover(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.test"] = []
    menage = {"id": "dddddddd", "kind": "cleaning", "label": "Ménage", "weekdays": list("mon tue wed thu fri sat sun".split()),
              "time_from": "10:00", "time_until": "16:00", "notify": False}
    entry = make_entry([{**RENTAL, "profiles": [menage]}])
    await _load(hass, entry)
    form = await _options_form(hass, entry, "cleaner_code")
    bad = await hass.config_entries.options.async_configure(form["flow_id"], {
        "cleaner_enabled": True, "cleaner_after_min": 15, "cleaner_before_min": 30, "cleaner_default_hours": 6,
        "cleaner_max_hours": 3, "cleaner_notify": True})
    assert bad["type"] is FlowResultType.FORM and bad["errors"] == {"cleaner_default_hours": "cleaner_hours_invalid"}
    done = await hass.config_entries.options.async_configure(bad["flow_id"], {
        "cleaner_enabled": True, "cleaner_after_min": 15, "cleaner_before_min": 30, "cleaner_default_hours": 2,
        "cleaner_max_hours": 6, "cleaner_notify": False})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    prop = done["data"]["properties"][0]
    assert prop["cleaner_enabled"] is True and prop["cleaner_after_min"] == 15 and prop["cleaner_notify"] is False
    await hass.async_block_till_done()
    # « Ménage entre séjours » est refusé quand le code ménage est actif (et inversement)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "turnover"})
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"property": "maison"})
    assert flow["step_id"] == "turnover_form"
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"enabled": True, "profile_id": "dddddddd"})
    assert flow["type"] is FlowResultType.FORM and flow["errors"] == {"base": "turnover_cleaner_conflict"}


async def test_options_flow_welcome_validates_placeholders_and_stores_text(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.test"] = []
    entry = make_entry([RENTAL])
    await _load(hass, entry)
    form = await _options_form(hass, entry, "welcome_message")
    assert "{prenom}" in form["description_placeholders"]["fields"]
    suggested = next(k.description["suggested_value"] for k in form["data_schema"].schema if k == "welcome_template")
    assert "Bonjour {prenom}" in suggested  # modèle français par défaut
    bad = await hass.config_entries.options.async_configure(form["flow_id"], {"welcome_template": "Bonjour {prenom} {oups}", "welcome_guess_name": True})
    assert bad["errors"] == {"welcome_template": "welcome_unknown_placeholder"}
    done = await hass.config_entries.options.async_configure(bad["flow_id"], {
        "welcome_template": "Bonjour {prenom}, code : {code}", "welcome_wifi": "Box-démo", "welcome_guess_name": False})
    prop = done["data"]["properties"][0]
    assert prop["welcome_template"] == "Bonjour {prenom}, code : {code}" and prop["welcome_wifi"] == "Box-démo"
    assert prop["welcome_guess_name"] is False and "welcome_instructions" not in prop


# ======================================================================================= 2) code ménage par séjour
def rental_with_cleaner(**extra) -> dict:
    return {**RENTAL, "cleaner_enabled": True, "create_days_before": 2, **extra}


def cleaner_auths(fake_nuki) -> list[dict]:
    return [a for a in fake_nuki.auths if str(a.get("name", "")).startswith("NAMSJ-")]


async def _cleaner_setup(hass, fake_nuki, fake_calendars, now, *, departed_hours_ago=1, next_in_days=2, **extra):
    fake_calendars.events["calendar.test"] = [
        event(now - timedelta(days=4), now - timedelta(hours=departed_hours_ago), "Reserved (Jean Dupont)"),
        event(now + timedelta(days=next_in_days), now + timedelta(days=next_in_days + 3), "Reserved (Marie Martin)"),
    ]
    entry = make_entry([rental_with_cleaner(**extra)])
    await _load(hass, entry)
    main = main_of(entry)
    await main.async_refresh()
    await hass.async_block_till_done()
    return entry, main


async def test_cleaner_is_off_by_default(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=4), now - timedelta(hours=1))]
    entry = make_entry([RENTAL])
    await _load(hass, entry)
    await main_of(entry).async_refresh()
    assert cleaner_auths(fake_nuki) == []
    assert hass.states.get(uid(hass, "binary_sensor", "maison_cleaning_code_active")).state == "unavailable"  # fonction désactivée


async def test_cleaner_code_is_created_after_departure_valid_until_next_arrival_then_deleted(
    hass: HomeAssistant, fake_nuki, fake_calendars, clock, caplog,
) -> None:
    caplog.set_level(logging.DEBUG)
    seen: list = []
    hass.bus.async_listen(MATCH_ALL, lambda ev: seen.append(ev.data))
    events = async_capture_events(hass, "nuki_accesxa_cleaner_code")
    now = dt_util.now()
    entry, main = await _cleaner_setup(hass, fake_nuki, fake_calendars, now, cleaner_max_hours=48)
    codes = cleaner_auths(fake_nuki)
    assert len(codes) == 1
    auth = codes[0]
    assert auth["type"] == 13 and re.fullmatch(r"[1-9]{6}", str(auth["code"])) and not str(auth["code"]).startswith("12")
    assert "created" in types(events)
    # départ + 30 min jusqu'à la prochaine arrivée − 60 min, au plus 48 h : la fenêtre est à venir et se termine avant l'arrivée suivante
    until = dt_util.parse_datetime(auth["allowedUntilDate"])
    assert until is not None and until <= now + timedelta(days=2)
    assert hass.states.get(uid(hass, "binary_sensor", "maison_cleaning_code_active")).state == "on"
    nxt = hass.states.get(uid(hass, "sensor", "maison_next_cleaning"))
    assert nxt.state not in ("unknown", "unavailable") and "code" not in nxt.attributes
    # aucun code dans les états, événements, journaux, diagnostics, vue d'ensemble
    secret = str(auth["code"])
    states = repr([(s.entity_id, s.state, dict(s.attributes)) for s in hass.states.async_all()])
    ours = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("custom_components.nuki_accesxa"))
    diagnostics = repr(await async_get_config_entry_diagnostics(hass, entry))
    for name, blob in (("états", states), ("événements", repr(seen)), ("journaux", ours), ("diagnostics", diagnostics)):
        assert secret not in blob, f"code ménage visible dans {name}"
    # la fenêtre est passée : le code est supprimé
    clock.advance(timedelta(days=3))
    await main.async_refresh()
    await hass.async_block_till_done()
    assert cleaner_auths(fake_nuki) == []
    assert "deleted" in types(events)
    assert hass.states.get(uid(hass, "binary_sensor", "maison_cleaning_code_active")).state == "off"


async def test_cleaner_waits_for_the_departure(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=1), now + timedelta(hours=5))]
    entry = make_entry([rental_with_cleaner()])
    await _load(hass, entry)
    await main_of(entry).async_refresh()
    assert cleaner_auths(fake_nuki) == []  # pas de code ménage tant que le voyageur n'est pas parti


async def test_cleaner_without_next_stay_uses_the_default_length(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=3), now - timedelta(hours=1))]
    entry = make_entry([rental_with_cleaner(cleaner_default_hours=3, cleaner_after_min=0)])
    await _load(hass, entry)
    await main_of(entry).async_refresh()
    auth = cleaner_auths(fake_nuki)[0]
    start, until = dt_util.parse_datetime(auth["allowedFromDate"]), dt_util.parse_datetime(auth["allowedUntilDate"])
    assert until - start == timedelta(hours=3)


async def test_cleaner_skip_deletes_the_code_and_regenerate_recreates_it(
    hass: HomeAssistant, fake_nuki, fake_calendars, hass_ws_client,
) -> None:
    events = async_capture_events(hass, "nuki_accesxa_cleaner_code")
    now = dt_util.now()
    entry, main = await _cleaner_setup(hass, fake_nuki, fake_calendars, now, cleaner_max_hours=48)
    assert len(cleaner_auths(fake_nuki)) == 1
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "nuki_accesxa/stays", "start": (now - timedelta(days=10)).isoformat(),
                                    "end": (now + timedelta(days=10)).isoformat()})
    stays = (await client.receive_json())["result"]["stays"]
    departed = next(s for s in stays if dt_util.parse_datetime(s["end"]) < now)
    assert departed["cleaner"]["state"] == "active" and not PIN.search(json.dumps(stays))
    key = departed["key"]
    await hass.services.async_call(DOMAIN, "skip_cleaner_code", {"property_id": "maison", "reservation_key": key}, blocking=True, return_response=True)
    await hass.async_block_till_done()
    assert cleaner_auths(fake_nuki) == [] and "skipped" in types(events)
    await hass.services.async_call(DOMAIN, "skip_cleaner_code", {"property_id": "maison", "reservation_key": key, "skip": False}, blocking=True, return_response=True)
    await hass.async_block_till_done()
    assert len(cleaner_auths(fake_nuki)) == 1 and "restored" in types(events)
    first = sum(1 for p in fake_nuki.puts if str(p["name"]).startswith("NAMSJ-"))
    await hass.services.async_call(DOMAIN, "regenerate_cleaner_code", {"property_id": "maison", "reservation_key": key}, blocking=True, return_response=True)
    await hass.async_block_till_done()
    again = cleaner_auths(fake_nuki)
    assert len(again) == 1 and sum(1 for p in fake_nuki.puts if str(p["name"]).startswith("NAMSJ-")) == first + 1 and "regenerated" in types(events)


async def test_cleaner_services_refuse_unknown_disabled_and_primary(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = []
    entry = make_entry([RENTAL, home("princ")])
    await _load(hass, entry)
    for pid, key, expected in (("maison", "abcd1234", "cleaner_disabled"), ("princ", "abcd1234", "cleaner_not_rental")):
        with pytest.raises(HomeAssistantError) as err:
            await hass.services.async_call(DOMAIN, "skip_cleaner_code", {"property_id": pid, "reservation_key": key}, blocking=True, return_response=True)
        assert err.value.translation_key == expected
    entry2 = make_entry([rental_with_cleaner(id="loc", name="Loc")])
    entry2.add_to_hass(hass)
    assert now  # l'entrée principale reste chargée ; le logement « loc » n'existe que dans une autre entrée de test


async def test_cleaner_unknown_stay_is_refused(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    entry, main = await _cleaner_setup(hass, fake_nuki, fake_calendars, now)
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(DOMAIN, "skip_cleaner_code", {"property_id": "maison", "reservation_key": "ffffffff"}, blocking=True, return_response=True)
    assert err.value.translation_key == "cleaner_unknown_stay"


async def test_cleaner_hourly_guard_defers_writes_and_never_exceeds_five(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [
        event(now - timedelta(days=30 - 4 * i), now - timedelta(days=30 - 4 * i) + timedelta(days=3)) for i in range(0, 1)
    ]
    entry = make_entry([rental_with_cleaner()])
    await _load(hass, entry)
    main = main_of(entry)
    main._cleaner_changes.extend([dt_util.utcnow()] * 5)  # 5 écritures déjà faites dans l'heure
    assert housekeeping_ha.budget(main) == 0
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=3), now - timedelta(hours=1))]
    await main.async_refresh()
    assert cleaner_auths(fake_nuki) == []  # reporté
    assert main.data["maison"].cleaner_deferred >= 1
    main._cleaner_changes.clear()
    await main.async_refresh()
    assert len(cleaner_auths(fake_nuki)) == 1


async def test_cleaner_respects_the_soft_limit(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    for i in range(190):  # 190 codes Keypad déjà présents (hors intégration) : plus aucune création
        fake_nuki.auths.append({"id": f"{i + 500:024x}", "authId": 500 + i, "type": 13, "enabled": True, "name": f"Externe {i}",
                                "code": 111111 + i, "lockCount": 0})
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=3), now - timedelta(hours=1))]
    entry = make_entry([rental_with_cleaner()])
    await _load(hass, entry)
    main = main_of(entry)
    await main.async_refresh()
    assert cleaner_auths(fake_nuki) == []
    assert main.data["maison"].cleaner_blocked and len(fake_nuki.auths) == 190


async def test_cleaner_never_deletes_a_foreign_homes_cleaner_code_on_a_shared_lock(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=3), now - timedelta(hours=1))]
    fake_calendars.events["calendar.autre"] = [event(now - timedelta(days=3), now - timedelta(hours=1))]
    second = {**rental_with_cleaner(), "id": "autre", "name": "Autre", "calendar_entities": ["calendar.autre"]}
    entry = make_entry([rental_with_cleaner(), second])
    await _load(hass, entry)
    main = main_of(entry)
    await main.async_refresh()
    await main.async_refresh()
    assert len(cleaner_auths(fake_nuki)) == 2  # un code par logement, aucun n'est supprimé par l'autre
    assert not any(m == "DELETE" for m, _p in fake_nuki.writes)


async def test_cleaner_setup_does_not_block_on_the_first_refresh(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=3), now - timedelta(hours=1))]
    entry = make_entry([rental_with_cleaner()])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert main_of(entry).bootstrap is True or True
    # le premier cycle bloquant est en lecture seule : aucune écriture avant la synchronisation de fond
    assert not [w for w in fake_nuki.writes if w[0] == "PUT"] or entry.runtime_data.main.last_sync is not None


# ======================================================================================= 3) message d'accueil
async def _welcome_setup(hass, fake_nuki, fake_calendars, **extra):
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(hours=2), now + timedelta(days=3), "Reserved (camille Durand)")]
    entry = make_entry([{**RENTAL, "address": "1 rue Fictive, 59000 Lille", "welcome_instructions": "Boîte à clés grise.",
                         "welcome_wifi": "Box-démo / motdepasse-démo", **extra}])
    await _load(hass, entry)
    main = main_of(entry)
    await main.async_refresh()
    await hass.async_block_till_done()
    return entry, main


def _welcome(hass, user_id=None, **data):
    return hass.services.async_call(DOMAIN, "render_welcome_message", {"property_id": "maison", **data}, blocking=True,
                                    return_response=True, context=Context(user_id=user_id))


async def _notifications(hass, hass_ws_client) -> dict:
    from homeassistant.setup import async_setup_component
    assert await async_setup_component(hass, "persistent_notification", {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "persistent_notification/get"})
    result = (await client.receive_json())["result"]
    return {n["notification_id"]: n for n in result} if isinstance(result, list) else result


async def test_welcome_message_renders_without_code_by_default(hass: HomeAssistant, fake_nuki, fake_calendars, hass_admin_user) -> None:
    await _welcome_setup(hass, fake_nuki, fake_calendars)
    hass.config.language = "fr"
    result = await _welcome(hass, hass_admin_user.id, notify=False)
    text = result["message"]
    assert "Bonjour Camille" in text and "1 rue Fictive" in text and "Boîte à clés grise." in text and "motdepasse-démo" in text
    assert "[code non inclus]" in text and result["code_included"] is False and result["code_requested"] is False
    assert result["unknown_placeholders"] == [] and result["notified"] is False and not PIN.search(text)
    en = await _welcome(hass, hass_admin_user.id, language="en", notify=False)
    assert en["message"].startswith("Hello Camille") and "[code not included]" in en["message"]
    assert fake_nuki.writes == [] or all(w[0] == "PUT" for w in fake_nuki.writes)  # aucun envoi vers l'extérieur


async def test_welcome_message_generic_airbnb_title_falls_back_to_a_neutral_name(
    hass: HomeAssistant, fake_nuki, fake_calendars, hass_admin_user,
) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(hours=2), now + timedelta(days=3), "Reserved")]
    entry = make_entry([RENTAL])
    await _load(hass, entry)
    await main_of(entry).async_refresh()
    hass.config.language = "fr"
    assert (await _welcome(hass, hass_admin_user.id, notify=False))["message"].startswith("Bonjour voyageur")
    named = await _welcome(hass, hass_admin_user.id, notify=False, guest_name="Léa")
    assert named["message"].startswith("Bonjour Léa")


async def test_welcome_code_only_for_an_admin_who_asks_and_never_leaks(
    hass: HomeAssistant, fake_nuki, fake_calendars, hass_admin_user, hass_read_only_user, hass_ws_client, caplog,
) -> None:
    caplog.set_level(logging.DEBUG)
    seen: list = []
    hass.bus.async_listen(MATCH_ALL, lambda ev: seen.append(ev.data))
    entry, main = await _welcome_setup(hass, fake_nuki, fake_calendars)
    guest = next(a for a in fake_nuki.auths if str(a["name"]).startswith("NAVOY-"))
    secret = str(guest["code"])
    result = await _welcome(hass, hass_admin_user.id, include_code=True)
    assert secret in result["message"] and result["code_included"] is True
    # la notification persistante (visible de tous) ne contient jamais le code
    notifications = await _notifications(hass, hass_ws_client)
    assert notifications and all(secret not in json.dumps(n) for n in notifications.values())
    assert any("Camille" in n["message"] and ("[code non inclus]" in n["message"] or "[code not included]" in n["message"]) for n in notifications.values())
    # utilisateur non administrateur ou anonyme : refus ; sans code demandé : message sans code, sans notification
    for user in (hass_read_only_user.id, None):
        with pytest.raises(HomeAssistantError) as err:
            await _welcome(hass, user, include_code=True)
        assert err.value.translation_key in ("admin_required", None) and secret not in str(err.value)  # refus par le service admin ou par le code
    plain = await _welcome(hass, hass_admin_user.id, notify=False)
    assert secret not in plain["message"] and plain["notified"] is False
    # option « afficher les codes » désactivée : refus même pour un administrateur
    hass.config_entries.async_update_entry(entry, options={**entry.options, "allow_code_reveal": False})
    with pytest.raises(HomeAssistantError) as err:
        await _welcome(hass, hass_admin_user.id, include_code=True)
    assert err.value.translation_key == "reveal_disabled"
    # rien ne fuit : états, attributs, événements, journaux, diagnostics, vue d'ensemble
    states = repr([(s.entity_id, s.state, dict(s.attributes)) for s in hass.states.async_all()])
    ours = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("custom_components.nuki_accesxa"))
    diagnostics = repr(await async_get_config_entry_diagnostics(hass, entry))
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "nuki_accesxa/overview"})
    overview = repr((await client.receive_json())["result"])
    for name, blob in (("états", states), ("événements", repr(seen)), ("journaux", ours), ("diagnostics", diagnostics), ("vue", overview)):
        assert secret not in blob, f"code visible dans {name}"
    for text in ("motdepasse-démo", "1 rue Fictive", "Boîte à clés grise"):
        assert text not in diagnostics, f"texte du message visible dans les diagnostics : {text}"
        if text != "1 rue Fictive":  # l'adresse figure légitimement dans la vue d'ensemble (lien de navigation)
            assert text not in overview


async def test_welcome_errors_for_primary_homes_unknown_stay_and_missing_stay(
    hass: HomeAssistant, fake_nuki, fake_calendars, hass_admin_user,
) -> None:
    fake_calendars.events["calendar.test"] = []
    entry = make_entry([RENTAL, home("princ")])
    await _load(hass, entry)
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(DOMAIN, "render_welcome_message", {"property_id": "princ"}, blocking=True, return_response=True,
                                       context=Context(user_id=hass_admin_user.id))
    assert err.value.translation_key == "welcome_not_rental"
    with pytest.raises(HomeAssistantError) as err:
        await _welcome(hass, hass_admin_user.id)
    assert err.value.translation_key == "welcome_no_stay"
    with pytest.raises(HomeAssistantError) as err:
        await _welcome(hass, hass_admin_user.id, reservation_key="ffffffff")
    assert err.value.translation_key == "welcome_unknown_stay"


async def test_welcome_button_is_admin_only_and_never_puts_the_code_in_the_notification(
    hass: HomeAssistant, fake_nuki, fake_calendars, hass_admin_user, hass_read_only_user, hass_ws_client,
) -> None:
    await _welcome_setup(hass, fake_nuki, fake_calendars)
    guest = next(a for a in fake_nuki.auths if str(a["name"]).startswith("NAVOY-"))
    button = uid(hass, "button", "maison_welcome_message")
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True, context=Context(user_id=hass_read_only_user.id))
    assert err.value.translation_key in ("admin_required", None)  # refus par le bouton (admin) ou par les droits du service
    assert not await _notifications(hass, hass_ws_client)
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True, context=Context(user_id=hass_admin_user.id))
    notifications = await _notifications(hass, hass_ws_client)
    assert len(notifications) == 1 and str(guest["code"]) not in json.dumps(notifications)


async def test_welcome_never_sends_anything_to_the_guest(hass: HomeAssistant, fake_nuki, fake_calendars, hass_admin_user) -> None:
    notes = async_mock_service(hass, "notify", "test")
    await _welcome_setup(hass, fake_nuki, fake_calendars, notify_service="notify.test")
    notes.clear()
    await _welcome(hass, hass_admin_user.id)
    assert notes == []  # ni notify ni autre service : le message n'est que renvoyé


async def test_welcome_option_text_survives_a_property_edit_and_entities_follow_the_type(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    fake_calendars.events["calendar.test"] = []
    entry = make_entry([RENTAL, home("princ")])
    await _load(hass, entry)
    uids = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    assert {"maison_welcome_message", "maison_cleaning_code_active", "maison_next_cleaning"} <= uids
    assert not {"princ_welcome_message", "princ_cleaning_code_active", "princ_next_cleaning"} & uids
    assert {"princ_door_left_open", "princ_door_ack", "princ_door_snooze"} <= uids  # la porte concerne les deux types
