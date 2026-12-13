"""Batterie anticipée : historique du niveau, estimation des jours restants, rappel et problème de réparation.

* Serrure : le niveau en % est relevé à chaque cycle (pas pendant la charge) ; la tendance est une régression linéaire
  sur 30 à 90 jours. Une remontée d'au moins 10 points (pile changée) repart d'une tendance neuve ; trop peu de
  relevés (moins de 5, ou moins de 3 jours de recul) : « inconnu », jamais une estimation hasardeuse.
* Keypad : l'API Nuki ne donne **que** l'indicateur « batterie critique », pas de pourcentage. Il n'y a donc pas
  d'estimation pour le Keypad : seulement l'alerte (et le problème de réparation) quand Nuki le signale.
* Aucune donnée personnelle : niveaux, dates et quatre derniers chiffres de l'identifiant de la serrure.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from homeassistant.util import dt as dt_util

from .const import (
    BATTERY_REPLACE_PCT, CONF_BATTERY_REMIND_DAYS, CONF_BATTERY_WINDOW, DEFAULT_BATTERY_REMIND_DAYS,
    DEFAULT_BATTERY_WINDOW, EVENT_BATTERY_FORECAST, RESIDENCE_PRIMARY,
)
from .homewatch import add_battery_point, battery_reminder_due, estimate_battery
from .messages import short_date, tr
from .notify_ha import notify_home

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator

_EMPTY = {"reason": "no_data", "days": None, "date": None, "pct": None, "points": 0, "slope_per_day": None, "swap": False}


def _store(main: NukiLocationCoordinator, lock_id: str) -> dict[str, Any]:
    result: dict[str, Any] = main._stored.setdefault("battery", {}).setdefault(str(lock_id), {})
    return result


def settings(main: NukiLocationCoordinator, lock_id: str) -> tuple[int, int]:
    """(jours de rappel, fenêtre en jours) : réglages de la première maison principale de la serrure, sinon par défaut."""
    props = [p for p in main.properties_of_lock(str(lock_id)) if main.residence_type(p) == RESIDENCE_PRIMARY]
    prop = props[0] if props else {}
    try:
        remind = max(1, min(60, int(prop.get(CONF_BATTERY_REMIND_DAYS, DEFAULT_BATTERY_REMIND_DAYS))))
        win = max(30, min(90, int(prop.get(CONF_BATTERY_WINDOW, DEFAULT_BATTERY_WINDOW))))
    except (TypeError, ValueError):
        remind, win = DEFAULT_BATTERY_REMIND_DAYS, DEFAULT_BATTERY_WINDOW
    return remind, win


def forecast(main: NukiLocationCoordinator, lock_id: str, now: datetime | None = None) -> dict[str, Any]:
    """Estimation courante (recalculée à la demande : quelques centaines de points au plus)."""
    rec = (main._stored.get("battery") or {}).get(str(lock_id))
    if not rec:
        return dict(_EMPTY)
    _, win = settings(main, lock_id)
    return estimate_battery(rec.get("points") or [], now or dt_util.utcnow(), window_days=win)


def lock_view(main: NukiLocationCoordinator, lock_id: str, snapshot: dict[str, Any]) -> dict[str, Any]:
    """Vue pour les cartes et le bilan : niveau, estimation, indicateurs critiques (Keypad : indicateur seulement)."""
    est = forecast(main, lock_id)
    return {
        "lock": str(lock_id)[-4:], "pct": snapshot.get("battery_pct"), "charging": bool(snapshot.get("battery_charging")),
        "critical": bool(snapshot.get("battery_critical")),
        "keypad": bool(snapshot.get("keypad_paired")),
        "keypad_critical": bool(snapshot.get("keypad_battery_critical")) if snapshot.get("keypad_paired") else None,
        "days": est["days"], "date": est["date"], "reason": est["reason"], "points": est["points"], "swap": est["swap"],
        "threshold": BATTERY_REPLACE_PCT,
    }


def report_rows(main: NukiLocationCoordinator, prop: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for lock_id in [str(x) for x in prop.get("smartlock_ids", [])]:
        st = (main.locks.data or {}).get(lock_id) if main.locks is not None else None
        if st is None or st.snapshot.get("is_opener"):
            continue
        v = lock_view(main, lock_id, st.snapshot)
        rows.append({k: v[k] for k in ("lock", "pct", "critical", "keypad_critical", "days")})
    return rows


def _notify_lock(main: NukiLocationCoordinator, lock_id: str, message: str, tag: str) -> None:
    props = main.properties_of_lock(str(lock_id))
    primary = [p for p in props if main.residence_type(p) == RESIDENCE_PRIMARY]
    if primary:
        for p in primary:
            notify_home(main, p, message, tag=tag)
    else:
        main._notify(message)


async def async_note_lock(main: NukiLocationCoordinator, lock_id: str, snapshot: dict[str, Any]) -> None:
    """Appelé à chaque lecture de la serrure : relevé, rappel à l'avance, alerte et réparation « batterie critique »."""
    lock_id = str(lock_id)
    if snapshot.get("is_opener"):
        return
    now = dt_util.utcnow()
    rec = _store(main, lock_id)
    points: list[list[Any]] = rec.setdefault("points", [])
    changed = add_battery_point(points, now, snapshot.get("battery_pct"), snapshot.get("battery_charging"))
    est = forecast(main, lock_id, now)
    remind_days, _ = settings(main, lock_id)
    suffix = lock_id[-4:]
    if est["swap"] and est["pct"] is not None and est["pct"] > BATTERY_REPLACE_PCT and rec.get("remind"):
        rec["remind"] = None  # pile changée : le rappel repart de zéro
        changed = True
    if battery_reminder_due(est, remind_days, rec.get("remind"), now) and not snapshot.get("battery_critical"):
        rec["remind"] = now.isoformat()
        changed = True
        main.hass.bus.async_fire(EVENT_BATTERY_FORECAST, {
            "smartlock_id": lock_id, "pct": est["pct"], "days": est["days"], "date": est["date"]})
        when = dt_util.parse_datetime(est["date"]) if est["date"] else None
        _notify_lock(main, lock_id, tr(main.lang, "battery_remind", lock=suffix, pct=est["pct"], days=int(est["days"] or 0),
                                       date=short_date(main.lang, dt_util.as_local(when)) if when else "—"),
                     f"nax_battery_{suffix}")
    for key, flag, msg in (("lock", "battery_critical", "battery_critical"), ("keypad", "keypad_battery_critical", "keypad_battery_critical")):
        issue = f"battery_{key}_{lock_id}"
        since = f"crit_{key}"
        if snapshot.get(flag) and (key == "lock" or snapshot.get("keypad_paired")):
            main.raise_issue(issue, f"battery_{key}_critical", {"lock": suffix})
            if not rec.get(since):
                rec[since] = now.isoformat()
                changed = True
                _notify_lock(main, lock_id, tr(main.lang, msg, lock=suffix), f"nax_battery_{key}_{suffix}")
        elif rec.get(since) or issue in main._sticky_issues:
            main.clear_issue(issue)
            if rec.get(since):
                rec[since] = None
                changed = True
    if changed:
        await main.async_save()
