"""Porte restée ouverte (location et maison principale) : suivi par maison, alertes, rappels, acquittement et report.

* Le délai se règle par maison (Options → Porte restée ouverte) ; à défaut, le réglage général « Porte ouverte (minutes) ».
* Contexte à risque (alerte **renforcée**, délai raccourci, notification critique) : mode nuit actif, tout le monde parti,
  mode vacances, ou logement vide (location sans séjour ni ménage en cours).
* Rappels à intervalle réglable, en nombre limité ; l'acquittement les arrête jusqu'à la fermeture, le report les suspend.
* **Aucune action sur la serrure** : l'intégration ne verrouille jamais toute seule une porte ouverte.
* Rien de personnel : ni code, ni nom de voyageur, ni nom de personne dans les états, événements ou notifications.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from . import housekeeping_ha, night_ha, vacation_ha
from .const import (
    CONF_DOOR_OPEN_MINUTES, CONF_LOCKS, CONF_PROP_ID, CONF_PROP_NAME, DEFAULT_DOOR_OPEN_MINUTES, DOMAIN,
    EVENT_DOOR_LEFT_OPEN, RESIDENCE_PRIMARY,
)
from .doorwatch import (
    Decision, DoorSettings, acknowledge, apply_decision, aware, clean_reasons, decide, fresh_record, is_left_open,
    parse_iso, parse_settings, threshold,
)
from .household_ha import family_view
from .messages import tr
from .notify_ha import actions, notify_home
from .rotation import occupancy

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator

SAME_OPENING_TOLERANCE_S = 90  # deux relevés de l'heure d'ouverture à moins de 90 s = la même ouverture


def settings_of(main: NukiLocationCoordinator, prop: dict[str, Any]) -> DoorSettings:
    return parse_settings(prop, int(main.entry.options.get(CONF_DOOR_OPEN_MINUTES, DEFAULT_DOOR_OPEN_MINUTES)))


def _store(main: NukiLocationCoordinator) -> dict[str, Any]:
    result: dict[str, Any] = main._stored.setdefault("doorwatch", {})
    return result


def _home(main: NukiLocationCoordinator, pid: str) -> dict[str, Any]:
    result: dict[str, Any] = _store(main).setdefault(pid, {"opened_at": None, "rec": fresh_record(), "last_open": None, "left_open": False})
    return result


def _snapshot(main: NukiLocationCoordinator, lock_id: str) -> dict[str, Any]:
    st = (main.locks.data or {}).get(lock_id) if main.locks is not None else None
    return dict(st.snapshot) if st is not None else {}


def watched_locks(main: NukiLocationCoordinator, prop: dict[str, Any]) -> list[str]:
    """Serrures de la maison avec un détecteur de porte appairé (ni Opener, ni serrure sans détecteur)."""
    out = []
    for lock in [str(x) for x in prop.get(CONF_LOCKS, [])]:
        snap = _snapshot(main, lock)
        if snap.get("door_sensor_paired") and not snap.get("is_opener"):
            out.append(lock)
    return out


def open_since(main: NukiLocationCoordinator, prop: dict[str, Any]) -> tuple[datetime | None, str | None]:
    """Début de l'ouverture la plus ancienne parmi les serrures de la maison dont la porte est ouverte."""
    best: tuple[datetime, str] | None = None
    for lock in watched_locks(main, prop):
        if _snapshot(main, lock).get("door_state") != "opened":
            continue
        opened = parse_iso(main.door_opened_at(lock))
        if opened is not None and (best is None or opened < best[0]):
            best = (opened, lock)
    return (best[0], best[1]) if best else (None, None)


def risk_reasons(main: NukiLocationCoordinator, prop: dict[str, Any], now: datetime) -> list[str]:
    """Raisons d'une alerte renforcée (jamais de nom) : ``night`` ``away`` ``vacation`` ``vacant``."""
    pid = prop[CONF_PROP_ID]
    reasons: set[str] = set()
    if main.residence_type(prop) == RESIDENCE_PRIMARY:
        if night_ha.is_enabled(main, pid) and night_ha.is_night_now(prop, now):
            reasons.add("night")
        if family_view(main, prop)["someone_home"] is False:
            reasons.add("away")
        if vacation_ha.is_active(main, pid):
            reasons.add("vacation")
    else:
        state = (main.data or {}).get(pid)
        stays = state.reservations if state else []
        if not occupancy(now, stays)["occupied"] and not housekeeping_ha.window_active(main, prop, now):
            reasons.add("vacant")
    return clean_reasons(reasons)


def last_opening(main: NukiLocationCoordinator, prop: dict[str, Any]) -> datetime | None:
    """Dernière ouverture connue de la porte : détecteur (suivi minute par minute) ou journal Nuki (``door_opened``)."""
    pid = prop[CONF_PROP_ID]
    candidates = [parse_iso(_home(main, pid).get("last_open"))]
    locks = {str(x) for x in prop.get(CONF_LOCKS, [])}
    for item in main._stored.get("door_history") or []:
        if item.get("action") == "door_opened" and str(item.get("smartlock_id")) in locks:
            candidates.append(parse_iso(item.get("date")))
    found = [c for c in candidates if c is not None]
    return max(found) if found else None


def status(main: NukiLocationCoordinator, prop: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Vue exposable (entités, cartes) : minutes, niveau, raisons, acquittement, report. Aucune donnée personnelle."""
    now = aware(now or dt_util.utcnow())
    pid = prop[CONF_PROP_ID]
    s = settings_of(main, prop)
    opened, _lock = open_since(main, prop)
    reasons = risk_reasons(main, prop, now) if opened else []
    strong = bool(reasons) and s.strong
    rec = _home(main, pid)["rec"]
    snooze = parse_iso(rec.get("snooze_until"))
    snoozed = bool(snooze and now < snooze)
    last = last_opening(main, prop)
    return {
        "watched": bool(watched_locks(main, prop)),
        "open": opened is not None,
        "left_open": is_left_open(opened, now, s, strong),
        "opened_at": opened.isoformat() if opened else None,
        "open_minutes": max(0, int((now - opened).total_seconds() // 60)) if opened else 0,
        "delay_minutes": s.delay_min, "threshold_minutes": int(threshold(s, strong).total_seconds() // 60),
        "strong": strong, "level": "strong" if strong else "alert", "reasons": reasons,
        "acknowledged": bool(rec.get("ack")), "snoozed": snoozed,
        "snooze_until": snooze.isoformat() if snoozed and snooze else None,
        "reminders": int(rec.get("reminders", 0)), "remind_minutes": s.remind_min, "remind_max": s.remind_max,
        "snooze_minutes": s.snooze_min, "strong_delay_minutes": s.strong_delay_min, "strong_enabled": s.strong,
        "last_opening": last.isoformat() if last else None,
    }


async def async_acknowledge(main: NukiLocationCoordinator, pid: str, *, snooze_minutes: int | None = None) -> dict[str, Any]:
    """Acquitte la porte ouverte (plus de rappel jusqu'à la fermeture) ou reporte les rappels. Aucune action sur la serrure."""
    prop = main.prop_by_id(pid)
    if prop is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
    now = dt_util.utcnow()
    opened, _lock = open_since(main, prop)
    if opened is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="door_not_open")
    home = _home(main, pid)
    home["opened_at"] = opened.isoformat()
    home["rec"] = acknowledge(home["rec"], now, snooze_minutes=snooze_minutes)
    await main.async_save()
    main.async_update_listeners()
    return status(main, prop, now)


def _event(main: NukiLocationCoordinator, prop: dict[str, Any], lock_id: str, decision: Decision, view: dict[str, Any],
           reminders: int) -> None:
    pid = prop[CONF_PROP_ID]
    main.hass.bus.async_fire(EVENT_DOOR_LEFT_OPEN, {
        "type": decision.kind, "level": decision.level, "reasons": view["reasons"],
        "property_id": pid, "property_name": prop[CONF_PROP_NAME], "smartlock_id": lock_id, "properties": [pid],
        "opened_at": view["opened_at"], "open_minutes": view["open_minutes"], "threshold_minutes": view["threshold_minutes"],
        "reminder": reminders,
    })


def _notify(main: NukiLocationCoordinator, prop: dict[str, Any], decision: Decision, view: dict[str, Any], s: DoorSettings) -> None:
    if not s.notify:
        return
    pid = prop[CONF_PROP_ID]
    lang = main.lang
    reasons = ", ".join(tr(lang, f"door_reason_{r}") for r in view["reasons"])
    strong = decision.level == "strong"
    key = {("alert", False): "door_open_alert", ("reminder", False): "door_open_reminder",
           ("alert", True): "door_open_strong", ("escalation", True): "door_open_strong",
           ("reminder", True): "door_open_strong_reminder"}.get((decision.kind, strong), "door_open_alert")
    notify_home(
        main, prop, tr(lang, key, name=prop[CONF_PROP_NAME], minutes=view["open_minutes"], reasons=reasons),
        critical=decision.level == "strong", tag=f"nax_door_{pid}",
        buttons=actions(lang, ("door_ack", pid, "", "act_door_ack"), ("door_snooze", pid, str(s.snooze_min), "act_door_snooze")),
        title=prop[CONF_PROP_NAME])


async def async_door_tick(main: NukiLocationCoordinator, now: datetime | None = None) -> None:
    """Chaque minute, pour chaque maison dotée d'un détecteur de porte : ouverture, alerte, rappel, fermeture."""
    now = aware(now or dt_util.utcnow())
    changed = notify_ui = False
    for prop in main.properties:
        pid = prop[CONF_PROP_ID]
        locks = watched_locks(main, prop)
        if not locks:
            continue
        home = _home(main, pid)
        s = settings_of(main, prop)
        opened, lock_id = open_since(main, prop)
        if opened is None:
            if home["opened_at"] or home["left_open"] or home["rec"] != fresh_record():
                home.update(opened_at=None, rec=fresh_record(), left_open=False)
                for lock in locks:
                    main.clear_issue(f"dooropen_{lock}")
                changed = notify_ui = True
            continue
        previous = parse_iso(home.get("opened_at"))
        if previous is None or abs((previous - opened).total_seconds()) > SAME_OPENING_TOLERANCE_S:
            home.update(opened_at=opened.isoformat(), rec=fresh_record(), left_open=False)  # nouvelle ouverture
            changed = True
        last = parse_iso(home.get("last_open"))
        if last is None or opened > last:
            home["last_open"] = opened.isoformat()
            changed = notify_ui = True
        reasons = risk_reasons(main, prop, now)
        strong = bool(reasons) and s.strong
        decision = decide(opened, now, s, strong, home["rec"])
        left = is_left_open(opened, now, s, strong)
        if left != home["left_open"]:
            home["left_open"] = left
            changed = notify_ui = True
        if decision is None:
            continue
        home["rec"] = apply_decision(home["rec"], decision, now)
        view = status(main, prop, now)
        view["reasons"] = reasons
        _event(main, prop, lock_id or locks[0], decision, view, int(home["rec"]["reminders"]))
        main.raise_issue(f"dooropen_{lock_id or locks[0]}", "door_left_open",
                         {"lock": str(lock_id or locks[0])[-4:], "minutes": str(view["open_minutes"])})
        _notify(main, prop, decision, view, s)
        changed = notify_ui = True
    if changed:
        await main.async_save()
    if notify_ui:
        main.async_update_listeners()
