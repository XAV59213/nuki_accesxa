"""Sécurité de nuit (maison principale) : fenêtre horaire, verrouillage au début de la nuit, porte ouverte trop longtemps.

* Interrupteur par maison, **désactivé par défaut**.
* Au début de la nuit (ou à l'activation en pleine nuit), pour chaque serrure : déverrouillée et porte fermée (ou sans
  détecteur) → verrouillée ; porte ouverte → alerte « porte ouverte ». La seule action envoyée est ``lock`` :
  l'intégration ne déverrouille jamais.
* Pendant la nuit, chaque entrée déclenche une alerte (qui, quand, photo si activée) : voir ``entries_ha``.
* Porte ouverte depuis plus de N minutes la nuit : alerte critique, une fois par ouverture.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .api import NukiApiError
from .const import (
    CONF_LOCKS, CONF_NIGHT_END, CONF_NIGHT_NOTIFY, CONF_NIGHT_OPEN_MIN, CONF_NIGHT_START, CONF_PROP_ID, CONF_PROP_NAME,
    DEFAULT_NIGHT_END, DEFAULT_NIGHT_OPEN_MIN, DEFAULT_NIGHT_START, DOMAIN, EVENT_NIGHT, RESIDENCE_PRIMARY,
)
from .homecare import UNLOCKED_STATES
from .homewatch import door_open_critical, in_night, night_id, night_window, parse_dt
from .messages import tr
from .notify_ha import actions, notify_home

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator


def window(prop: dict[str, Any]) -> tuple[int, int]:
    return night_window(prop.get(CONF_NIGHT_START, DEFAULT_NIGHT_START), prop.get(CONF_NIGHT_END, DEFAULT_NIGHT_END))


def open_minutes(prop: dict[str, Any]) -> int:
    try:
        return max(1, min(240, int(prop.get(CONF_NIGHT_OPEN_MIN, DEFAULT_NIGHT_OPEN_MIN))))
    except (TypeError, ValueError):
        return DEFAULT_NIGHT_OPEN_MIN


def _rec(main: NukiLocationCoordinator, pid: str) -> dict[str, Any]:
    result: dict[str, Any] = main._stored.setdefault("night", {}).setdefault(pid, {})
    return result


def is_enabled(main: NukiLocationCoordinator, pid: str) -> bool:
    return bool((main._stored.get("night") or {}).get(pid, {}).get("enabled", False))


async def async_set_enabled(main: NukiLocationCoordinator, pid: str, value: bool) -> None:
    if main.prop_by_id(pid) is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
    rec = _rec(main, pid)
    rec["enabled"] = bool(value)
    rec.pop("last_start", None)  # réactivé en pleine nuit : le verrouillage de début de nuit est rejoué une fois
    rec.pop("critical", None)
    await main.async_save()
    main.async_update_listeners()


def is_night_now(prop: dict[str, Any], now: datetime | None = None) -> bool:
    local = dt_util.as_local(now or dt_util.utcnow())
    start, end = window(prop)
    return in_night(local.hour * 60 + local.minute, start, end)


def status(main: NukiLocationCoordinator, prop: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Vue exposable : sans donnée personnelle."""
    pid = prop[CONF_PROP_ID]
    rec = (main._stored.get("night") or {}).get(pid, {})
    start, end = window(prop)
    return {
        "enabled": is_enabled(main, pid), "in_night": is_night_now(prop, now),
        "start": f"{start // 60:02d}:{start % 60:02d}", "end": f"{end // 60:02d}:{end % 60:02d}",
        "door_open_minutes": open_minutes(prop), "last_start": rec.get("last_start"), "last_result": rec.get("result"),
    }


def _snapshot(main: NukiLocationCoordinator, lock_id: str) -> dict[str, Any]:
    st = (main.locks.data or {}).get(lock_id) if main.locks is not None else None
    return dict(st.snapshot) if st is not None else {}


def _event(main: NukiLocationCoordinator, prop: dict[str, Any], kind: str, **extra: Any) -> None:
    main.hass.bus.async_fire(EVENT_NIGHT, {"type": kind, "property_id": prop[CONF_PROP_ID],
                                           "property_name": prop[CONF_PROP_NAME], **extra})


def _notify(main: NukiLocationCoordinator, prop: dict[str, Any], key: str, *, critical: bool = False, **kw: Any) -> None:
    if not prop.get(CONF_NIGHT_NOTIFY, True):
        return
    pid = prop[CONF_PROP_ID]
    notify_home(main, prop, tr(main.lang, key, name=prop[CONF_PROP_NAME], **kw), critical=critical,
                tag=f"nax_night_{pid}", buttons=actions(main.lang, ("lock", pid, "now", "act_lock_now")))


async def _on_start(main: NukiLocationCoordinator, prop: dict[str, Any]) -> str:
    """Début de nuit : verrouille (porte fermée) ou alerte (porte ouverte). Retourne le résultat le plus grave."""
    result = "ok"
    for lock_id in [str(x) for x in prop.get(CONF_LOCKS, [])]:
        snap = _snapshot(main, lock_id)
        if not snap or snap.get("is_opener"):
            continue
        if snap.get("door_state") == "opened":
            result = "door_open"
            _event(main, prop, "start_door_open", smartlock_id=lock_id)
            _notify(main, prop, "night_started_open")
            continue
        if snap.get("lock_state") not in UNLOCKED_STATES:
            continue
        try:
            await main.locks.async_action(lock_id, "lock")
        except NukiApiError:
            result = "failed"
            _event(main, prop, "start_lock_failed", smartlock_id=lock_id)
            _notify(main, prop, "night_lock_failed")
            continue
        if result == "ok":
            result = "locked"
        _event(main, prop, "start_locked", smartlock_id=lock_id)
        _notify(main, prop, "night_started_locked")
    return result


async def async_night_tick(main: NukiLocationCoordinator, now: datetime | None = None) -> None:
    """Chaque minute : début de nuit puis surveillance de la porte, pour les maisons dont l'interrupteur est actif."""
    now = now or dt_util.utcnow()
    local = dt_util.as_local(now)
    changed = False
    for prop in main.properties:
        pid = prop[CONF_PROP_ID]
        if main.residence_type(prop) != RESIDENCE_PRIMARY or not is_enabled(main, pid):
            continue
        start, end = window(prop)
        nid = night_id(local, start, end)
        if nid is None:
            continue
        rec = _rec(main, pid)
        if rec.get("last_start") != nid:
            rec["last_start"] = nid
            rec["result"] = await _on_start(main, prop)
            changed = True
        crit: dict[str, str] = rec.setdefault("critical", {})
        for lock_id in [str(x) for x in prop.get(CONF_LOCKS, [])]:
            opened_raw = main.door_opened_at(lock_id)
            opened = parse_dt(opened_raw)
            if door_open_critical(opened, now, open_minutes(prop), crit.get(lock_id) == opened_raw):
                crit[lock_id] = opened_raw or ""
                minutes = max(1, int((now - opened).total_seconds() // 60)) if opened else open_minutes(prop)
                _event(main, prop, "door_open_critical", smartlock_id=lock_id, minutes=minutes)
                _notify(main, prop, "night_door_critical", critical=True, minutes=minutes)
                changed = True
    if changed:
        await main.async_save()
        main.async_update_listeners()
