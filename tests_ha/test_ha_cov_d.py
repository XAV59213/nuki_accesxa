"""Couverture : calendriers, lecture des calendriers Home Assistant, batterie, journal des entrées, cartes."""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from homeassistant.components.calendar import DATA_COMPONENT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.nuki_accesxa import battery_ha, entries_ha, reservations
from custom_components.nuki_accesxa.const import CONF_BATTERY_REMIND_DAYS, DOMAIN
from custom_components.nuki_accesxa.frontend import async_register_cards

from .conftest import LOCK_ID
from .test_ha_care import frozen, main_of  # noqa: F401
from .test_ha_events import RENTAL, _setup
from .test_ha_household import FAMILY, _load, home
from .test_ha_setup import make_entry

LOCK = str(LOCK_ID)


def _calendar(hass: HomeAssistant, unique_id: str):
    entity_id = er.async_get(hass).async_get_entity_id("calendar", DOMAIN, unique_id)
    assert entity_id, unique_id
    return hass.data[DATA_COMPONENT].get_entity(entity_id)


async def test_rental_calendar_lists_stays_and_the_access_plan_survives_a_missing_home(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [{"start": (now + timedelta(days=2)).isoformat(), "end": (now + timedelta(days=4)).isoformat(),
                                               "summary": "Réservé", "description": ""}]
    entry = make_entry([RENTAL])
    await _setup(hass, entry)
    cal = _calendar(hass, "maison_calendar")
    assert len(await cal.async_get_events(hass, now, now + timedelta(days=10))) == 1
    assert await cal.async_get_events(hass, now + timedelta(days=30), now + timedelta(days=40)) == []
    with patch.object(type(cal), "prop", None):  # logement retiré entre-temps
        assert await cal.async_get_events(hass, now, now + timedelta(days=10)) == []


async def test_access_plan_calendar_without_its_home(hass: HomeAssistant, fake_nuki) -> None:
    hass.states.async_set("person.alice", "home", {"friendly_name": "Alice"})
    entry = make_entry([home(profiles=[FAMILY])])
    await _load(hass, entry)
    cal = _calendar(hass, "maison_access_plan")
    with patch.object(main_of(entry), "prop_by_id", return_value=None):
        assert cal.event is None and await cal.async_get_events(hass, dt_util.now(), dt_util.now() + timedelta(days=3)) == []


async def test_calendar_entities_read_all_day_and_ignore_unreadable_dates(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    today = dt_util.now().date()
    fake_calendars.events["calendar.test"] = [
        {"start": (today + timedelta(days=3)).isoformat(), "end": (today + timedelta(days=5)).isoformat(), "summary": "Journée entière"},
        {"start": "pas une date", "end": "demain", "summary": "Illisible"},
        {"start": (today + timedelta(days=8)).isoformat() + "T14:00:00", "end": (today + timedelta(days=9)).isoformat() + "T11:00:00",
         "summary": "Heure sans fuseau"},
    ]
    entry = make_entry([RENTAL])
    await _setup(hass, entry)
    found = await reservations.async_fetch_reservations(hass, entry.options["properties"][0])
    assert len(found) == 2  # l'événement illisible est ignoré
    day_long, naive = found
    assert (day_long.start.hour, day_long.end.hour) == (16, 10) and day_long.start.tzinfo is not None  # heures du logement
    assert naive.start.tzinfo is not None and naive.start.hour == 14


def test_battery_and_entries_helpers() -> None:
    assert entries_ha._method_of_type(13) == "keypad_code" and entries_ha._method_of_type(99) == "unknown"


async def test_battery_settings_and_notification_fallback(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry = make_entry([home()])
    await _load(hass, entry)
    main = main_of(entry)
    prop = {**main.prop_by_id("maison"), CONF_BATTERY_REMIND_DAYS: "abc"}
    with patch.object(main, "properties_of_lock", return_value=[prop]):
        assert battery_ha.settings(main, LOCK) == (battery_ha.DEFAULT_BATTERY_REMIND_DAYS, battery_ha.DEFAULT_BATTERY_WINDOW)
    with patch.object(main, "properties_of_lock", return_value=[]), patch.object(main, "_notify") as notify:
        battery_ha._notify_lock(main, LOCK, "message", "tag")
    notify.assert_called_once_with("message")


async def test_entries_journal_views_and_non_primary_homes(hass: HomeAssistant, fake_nuki, frozen) -> None:
    entry = make_entry([home()])
    await _load(hass, entry)
    main = main_of(entry)
    await entries_ha.async_note_events(main, LOCK, [], silent=True)  # rien à noter
    unlock = SimpleNamespace(success=True, category="lock", action=next(iter(entries_ha._UNLOCKS)), log_id="1")
    with patch.object(main, "residence_type", return_value="rental"):
        await entries_ha.async_note_events(main, LOCK, [unlock], silent=True)  # location : pas de journal des entrées
    assert entries_ha.records(main) == []
    entries_ha.records(main).extend([
        {"id": "1", "pid": "maison", "at": "2026-12-14T10:00:00+00:00", "group": "unknown"},
        {"id": "2", "pid": "autre", "at": "2026-12-14T11:00:00+00:00", "group": "unknown"},
        {"id": "3", "pid": "maison", "at": "2026-12-14T12:00:00+00:00", "group": "unknown"},
    ])
    assert [e["id"] for e in entries_ha.recent_entries(main, "maison")] == ["3", "1"]
    assert [e["id"] for e in entries_ha.recent_entries(main, "maison", limit=1)] == ["3"]


async def test_cards_are_not_registered_without_http() -> None:
    await async_register_cards(SimpleNamespace())  # type: ignore[arg-type]
