"""Lecture des réservations d'un logement : URL iCal et/ou calendriers Home Assistant.

Utilisée par le coordinateur (cycle de synchronisation) et par l'assistant « rattacher un calendrier » (aperçu).
Aucun contenu d'événement n'est journalisé ; l'URL iCal est un secret et n'apparaît jamais dans un message d'erreur.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, time, timedelta, tzinfo
from functools import partial
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CALENDAR_ENTITIES, CONF_CHECKIN, CONF_CHECKOUT, CONF_ICAL_URLS, CONF_IGNORE_PATTERNS,
    DEFAULT_CHECKIN, DEFAULT_CHECKOUT, DEFAULT_IGNORE_PATTERNS, DOMAIN,
)
from .ical import Reservation, parse_ics
from .jsonutil import as_dict, as_list


def parse_time(value: Any, default: str) -> time:
    try:
        return time.fromisoformat(value)
    except (TypeError, ValueError):
        return time.fromisoformat(default)


def _event_time(raw: Any, default: time, tz: tzinfo) -> datetime | None:
    """Instant d'un événement de calendrier ; un jour entier prend l'heure par défaut (arrivée / départ)."""
    text = str(raw)
    day = dt_util.parse_date(text)  # « 2026-12-16 » : événement sur la journée (Home Assistant ne renvoie alors qu'une date)
    if day is not None:
        return datetime.combine(day, default, tzinfo=tz)
    moment = dt_util.parse_datetime(text)
    if moment is None:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=tz)  # heure sans fuseau : celle du logement


async def async_fetch_reservations(hass: HomeAssistant, prop: dict[str, Any]) -> list[Reservation]:
    """Réservations d'un logement (triées), depuis ses URL iCal et ses calendriers Home Assistant."""
    tz = dt_util.get_default_time_zone()
    checkin = parse_time(prop.get(CONF_CHECKIN), DEFAULT_CHECKIN)
    checkout = parse_time(prop.get(CONF_CHECKOUT), DEFAULT_CHECKOUT)
    patterns = tuple(prop.get(CONF_IGNORE_PATTERNS) or DEFAULT_IGNORE_PATTERNS)
    session = async_get_clientsession(hass)
    out: dict[str, Reservation] = {}
    for url in prop.get(CONF_ICAL_URLS, []):
        try:
            async with asyncio.timeout(30):
                async with session.get(url) as resp:
                    resp.raise_for_status()
                    text = await resp.text()
        except (aiohttp.ClientError, TimeoutError) as err:
            # L'URL iCal est un secret (contient un jeton) : jamais dans les logs
            raise UpdateFailed(translation_domain=DOMAIN, translation_key="ical_unreachable",
                               translation_placeholders={"error": type(err).__name__}) from err
        # Analyse hors de la boucle d'événements : les fuseaux nommés du flux (TZID) sont lus sur le disque
        # (ZoneInfo) et un gros calendrier ne doit pas bloquer Home Assistant.
        parsed = await hass.async_add_executor_job(
            partial(parse_ics, text, default_tz=tz, checkin=checkin, checkout=checkout, ignore_patterns=patterns)
        )
        for res in parsed:
            out.setdefault(res.uid, res)
    for entity_id in prop.get(CONF_CALENDAR_ENTITIES, []):
        start = dt_util.now() - timedelta(days=1)
        cal_resp = await hass.services.async_call(
            "calendar", "get_events",
            {"entity_id": entity_id, "start_date_time": start, "end_date_time": start + timedelta(days=400)},
            blocking=True, return_response=True,
        )
        for ev in as_list(as_dict(as_dict(cal_resp).get(entity_id)).get("events")):
            s = _event_time(ev.get("start"), checkin, tz)
            e = _event_time(ev.get("end"), checkout, tz)
            if s is None or e is None:
                continue  # date illisible : événement ignoré
            uid = f"cal:{entity_id}:{s.isoformat()}:{e.isoformat()}"
            out.setdefault(uid, Reservation(uid, s, e, ev.get("summary", ""), ev.get("description", "") or ""))
    return sorted(out.values(), key=lambda r: (r.start, r.uid))
