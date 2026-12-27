"""Notifications et événements Home Assistant avec un faux calendrier (aucun réseau, aucun jeton réel)."""

from __future__ import annotations

import threading
from datetime import timedelta

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events, async_mock_service

from custom_components.nuki_accesxa.const import (
    DOMAIN, EVENT_ARRIVAL, EVENT_CODE_CREATED, EVENT_DEPARTURE,
)

from .conftest import FAKE_TOKEN
from .conftest import async_wait_initial_sync
from .test_ha_setup import PROPERTY, make_entry

RENTAL = {
    **PROPERTY, "residence_type": "rental", "calendar_entities": ["calendar.test"], "ical_urls": [],
    "checkin_time": "16:00:00", "checkout_time": "10:00:00", "margin_before_min": 0, "margin_after_min": 0,
}


def event(start, end, summary="Reserved (Jean Dupont)"):
    return {"start": start.isoformat(), "end": end.isoformat(), "summary": summary, "description": "Phone: 0102030405"}


async def _setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await async_wait_initial_sync(hass, entry)
    assert entry.state is ConfigEntryState.LOADED


def _entry():
    entry = make_entry([RENTAL])
    hass_options = {**entry.options, "notify_service": "notify.test"}
    return MockEntry(entry, hass_options)


def MockEntry(entry, options):  # noqa: N802 - petite aide de lisibilité
    return type(entry)(domain=DOMAIN, unique_id=DOMAIN, title="Nuki Accès XA", data={"token": FAKE_TOKEN}, options=options)


@pytest.mark.parametrize(("language", "arrival", "departure", "created"), [
    ("en", "Arrival at Maison.", "Departure from Maison.", "Keypad code created for Maison"),
    ("fr", "Arrivée au logement Maison.", "Départ du logement Maison.", "Code Keypad créé pour Maison"),
])
async def test_arrival_departure_events_and_notifications(
    hass: HomeAssistant, fake_nuki, fake_calendars, clock, language, arrival, departure, created,
) -> None:
    hass.config.language = language
    notifications = async_mock_service(hass, "notify", "test")
    arrivals, departures = async_capture_events(hass, EVENT_ARRIVAL), async_capture_events(hass, EVENT_DEPARTURE)
    codes = async_capture_events(hass, EVENT_CODE_CREATED)
    now = dt_util.now()
    # 1) Aucun séjour au démarrage : le premier passage du minuteur n'annonce rien.
    fake_calendars.events["calendar.test"] = [event(now + timedelta(days=30), now + timedelta(days=33))]
    entry = _entry()
    await _setup(hass, entry)
    main = entry.runtime_data.main
    await main._async_tick()
    assert not arrivals and not departures and fake_nuki.writes == []

    # 2) Un séjour commence : événement d'arrivée + notification, et un code Keypad est créé pour sa durée.
    # Début du séjour aujourd'hui même entre 00:00 et 01:00 : sinon « il y a 1 h » tombe la veille et le
    # séjour compte 4 nuits (écart entre les dates de début et de fin) au lieu de 3.
    stay_start = now - timedelta(hours=1) if now.hour >= 1 else now
    fake_calendars.events["calendar.test"] = [event(stay_start, now + timedelta(days=3))]
    await main.async_refresh()
    await main._async_tick()
    await hass.async_block_till_done()
    assert [e.data["property_name"] for e in arrivals] == ["Maison"]
    assert arrivals[0].data["nights"] == 3 and "end" in arrivals[0].data
    messages = [c.data["message"] for c in notifications]
    assert arrival in messages
    assert any(m.startswith(created) for m in messages)
    assert any(w == ("PUT", "/smartlock/auth") for w in fake_nuki.writes)
    assert len(codes) == 1 and codes[0].data["kind"] == "guest"
    # Aucune donnée personnelle (code, titre ou description de l'événement) dans les événements ni les notifications.
    blob = repr([e.data for e in arrivals + codes + departures]) + repr(messages)
    assert "Dupont" not in blob and "0102030405" not in blob and "'code': " not in blob

    # 3) Une deuxième minute ne ré-annonce pas la même arrivée.
    await main._async_tick()
    assert len(arrivals) == 1

    # 4) Le séjour se termine : événement de départ + notification, une seule fois.
    clock.advance(timedelta(days=4))  # la date de fin du séjour est passée (même événement : même référence)
    await main.async_refresh()
    await main._async_tick()
    await main._async_tick()
    await hass.async_block_till_done()
    assert len(departures) == 1 and departures[0].data["property_id"] == "maison"
    assert departure in [c.data["message"] for c in notifications]


async def test_stay_in_progress_at_startup_is_not_announced(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    notifications = async_mock_service(hass, "notify", "test")
    arrivals = async_capture_events(hass, EVENT_ARRIVAL)
    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now - timedelta(days=1), now + timedelta(days=2))]
    entry = _entry()
    await _setup(hass, entry)
    await entry.runtime_data.main._async_tick()
    await hass.async_block_till_done()
    assert arrivals == []
    assert not [c for c in notifications if "Arrival" in c.data["message"]]


async def test_unreachable_calendar_raises_a_repair_and_keeps_the_entry(hass: HomeAssistant, fake_nuki, fake_calendars) -> None:
    from homeassistant.helpers import issue_registry as ir

    now = dt_util.now()
    fake_calendars.events["calendar.test"] = [event(now + timedelta(days=5), now + timedelta(days=7))]
    entry = _entry()
    await _setup(hass, entry)
    del fake_calendars.events["calendar.test"]  # le calendrier disparaît
    await entry.runtime_data.main.async_refresh()
    await hass.async_block_till_done()
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"{entry.entry_id}_calendar_maison")
    assert issue is not None and issue.is_fixable
    fake_calendars.events["calendar.test"] = []  # il revient : la réparation disparaît
    await entry.runtime_data.main.async_refresh()
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"{entry.entry_id}_calendar_maison") is None


async def test_ical_source_is_read_through_the_http_session(hass: HomeAssistant, fake_nuki, aioclient_mock) -> None:
    from .conftest import ICS_TEXT

    aioclient_mock.get("https://ical.example.test/feed.ics", text=ICS_TEXT)
    prop = {**RENTAL, "calendar_entities": [], "ical_urls": ["https://ical.example.test/feed.ics"]}
    entry = make_entry([prop])
    await _setup(hass, entry)
    state = entry.runtime_data.main.data["maison"]
    assert len(state.reservations) == 2
    assert aioclient_mock.call_count >= 1


async def test_ical_feed_is_parsed_in_the_executor_not_in_the_event_loop(hass: HomeAssistant, fake_nuki, aioclient_mock) -> None:
    """Revue HACS : parse_ics (lecture des fuseaux ZoneInfo) tourne dans l'exécuteur, jamais dans la boucle d'événements."""
    from unittest.mock import patch

    from custom_components.nuki_accesxa import reservations
    from custom_components.nuki_accesxa.ical import parse_ics as real_parse

    threads: list[int] = []

    def spy(*args, **kwargs):
        threads.append(threading.get_ident())
        return real_parse(*args, **kwargs)

    feed = "\r\n".join(["BEGIN:VCALENDAR", "BEGIN:VEVENT", "DTSTART;TZID=Europe/Berlin:20990110T150000", "DTEND;TZID=Europe/Berlin:20990112T100000",
                         "UID:tz1", "SUMMARY:Séjour", "END:VEVENT", "END:VCALENDAR"])
    aioclient_mock.get("https://ical.example.test/tz.ics", text=feed)
    prop = {**RENTAL, "calendar_entities": [], "ical_urls": ["https://ical.example.test/tz.ics"]}
    with patch.object(reservations, "parse_ics", spy):
        found = await reservations.async_fetch_reservations(hass, prop)
    assert len(threads) == 1 and threads[0] != threading.get_ident()  # exécuteur, pas le fil de la boucle
    assert len(found) == 1 and found[0].start.hour == 15 and found[0].start.utcoffset() is not None  # le fuseau du flux est appliqué
