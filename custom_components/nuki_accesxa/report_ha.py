"""Bilan de la semaine (maison principale) : envoi planifié ou à la demande, aperçu pour la carte.

Contenu : entrées par groupe et par profil, visites de soins faites / prévues / manquées, entrées hors créneau et de
nuit, codes temporaires créés et utilisés, état des batteries. Uniquement des **libellés de profils** locaux, des groupes
et des compteurs : ni code, ni nom de voyageur, ni nom Nuki.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from homeassistant.components import persistent_notification
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from . import battery_ha, entries_ha, tempcodes_ha
from .const import (
    CONF_PROP_ID, CONF_PROP_NAME, CONF_REPORT_DAY, CONF_REPORT_ENABLED, CONF_REPORT_PERSISTENT, CONF_REPORT_TIME,
    DEFAULT_REPORT_DAY, DEFAULT_REPORT_TIME, DOMAIN, EVENT_WEEKLY_REPORT, RESIDENCE_PRIMARY,
)
from .household import ALL_DAYS, sched_from_dict
from .homewatch import build_report, report_due, week_days
from .messages import weekly_text
from .notify_ha import notify_home
from .profiles import profile_to_dict

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator


def enabled(prop: dict[str, Any]) -> bool:
    return bool(prop.get(CONF_REPORT_ENABLED, False))


def schedule(prop: dict[str, Any]) -> tuple[str, str]:
    day = prop.get(CONF_REPORT_DAY, DEFAULT_REPORT_DAY)
    return (day if day in ALL_DAYS else DEFAULT_REPORT_DAY), str(prop.get(CONF_REPORT_TIME, DEFAULT_REPORT_TIME))


def profile_rows(main: NukiLocationCoordinator, prop: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"id": p.id, "label": p.label, "kind": p.kind,
             "sched": None if p.calendar_driven else sched_from_dict(profile_to_dict(p))}
            for p in main.profiles_of(prop, effective=False)]


def build(main: NukiLocationCoordinator, prop: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Bilan des 7 derniers jours (aujourd'hui inclus), calculé à la demande."""
    now = now or dt_util.utcnow()
    tz = dt_util.get_default_time_zone()
    pid = prop[CONF_PROP_ID]
    first = week_days(now.astimezone(tz))[0]
    since = datetime(first.year, first.month, first.day, tzinfo=tz)
    entries = [e for e in entries_ha.records(main) if e.get("pid") == pid]
    return build_report(
        now, tz, entries, profile_rows(main, prop), temp_created=tempcodes_ha.created_count(main, pid, since),
        batteries=battery_ha.report_rows(main, prop))


def status(main: NukiLocationCoordinator, prop: dict[str, Any]) -> dict[str, Any]:
    day, at = schedule(prop)
    rec = (main._stored.get("report") or {}).get(prop[CONF_PROP_ID], {})
    return {"enabled": enabled(prop), "day": day, "time": at, "last_sent": rec.get("last_sent")}


async def async_send(main: NukiLocationCoordinator, pid: str, *, manual: bool = False) -> dict[str, Any]:
    """Construit puis envoie le bilan (notification, notification persistante facultative, événement)."""
    prop = main.prop_by_id(pid)
    if prop is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
    if main.residence_type(prop) != RESIDENCE_PRIMARY:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="report_not_primary")
    now = dt_util.utcnow()
    report = build(main, prop, now)
    title, message = weekly_text(main.lang, report, prop[CONF_PROP_NAME])
    notify_home(main, prop, message, title=title, tag=f"nax_report_{pid}")
    if prop.get(CONF_REPORT_PERSISTENT, True):
        persistent_notification.async_create(main.hass, message, title=title, notification_id=f"{DOMAIN}_report_{pid}")
    rec = main._stored.setdefault("report", {}).setdefault(pid, {})
    rec["last_sent"], rec["last"] = now.isoformat(), report
    await main.async_save()
    main.hass.bus.async_fire(EVENT_WEEKLY_REPORT, {
        "property_id": pid, "property_name": prop[CONF_PROP_NAME], "manual": manual, "report": report})
    main.async_update_listeners()
    return {"property_id": pid, "title": title, "message": message, "report": report}


async def async_report_tick(main: NukiLocationCoordinator, now: datetime | None = None) -> None:
    """Chaque minute : envoie le bilan des maisons dont le jour et l'heure sont atteints (une fois par jour)."""
    now = now or dt_util.utcnow()
    local = dt_util.as_local(now)
    for prop in main.properties:
        if main.residence_type(prop) != RESIDENCE_PRIMARY or not enabled(prop):
            continue
        day, at = schedule(prop)
        rec = (main._stored.get("report") or {}).get(prop[CONF_PROP_ID], {})
        if report_due(local, day, at, rec.get("last_sent")):
            await async_send(main, prop[CONF_PROP_ID])
