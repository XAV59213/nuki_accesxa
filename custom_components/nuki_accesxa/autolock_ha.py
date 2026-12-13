"""Maison principale : verrouillage automatique quand tout le monde est parti.

Règles (voir ``homecare.autolock_decision``) : interrupteur par maison (désactivé par défaut), présence de la famille
connue et nulle depuis le délai choisi, serrure déverrouillée, porte fermée, aucune personne de passage estimée sur
place (option). La seule action envoyée est ``lock`` : l'intégration ne déverrouille jamais toute seule.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .api import NukiApiError
from .const import (
    CONF_AUTOLOCK_DELAY, CONF_AUTOLOCK_NOTIFY, CONF_AUTOLOCK_VISITORS, CONF_LOCKS, CONF_PROP_ID, CONF_PROP_NAME,
    DEFAULT_AUTOLOCK_DELAY, DOMAIN, EVENT_AUTO_LOCK, RESIDENCE_PRIMARY,
)
from .homecare import autolock_decision
from .household_ha import family_view, household
from .messages import tr
from .notify_ha import actions, notify_home

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator


@dataclass(slots=True)
class _Runtime:
    """État mémoire d'une absence (remis à zéro dès que quelqu'un rentre)."""

    away_since: datetime | None = None
    sent: set[str] = field(default_factory=set)  # alertes déjà envoyées pendant cette absence
    tried: set[str] = field(default_factory=set)  # serrures déjà tentées (pas d'acharnement en cas d'échec)


def _runtime(main: NukiLocationCoordinator, pid: str) -> _Runtime:
    result: _Runtime = main.autolock_rt.setdefault(pid, _Runtime())
    return result


def is_enabled(main: NukiLocationCoordinator, pid: str) -> bool:
    return bool((main._stored.get("autolock") or {}).get(pid, {}).get("enabled", False))


async def async_set_enabled(main: NukiLocationCoordinator, pid: str, value: bool) -> None:
    if main.prop_by_id(pid) is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
    main._stored.setdefault("autolock", {}).setdefault(pid, {})["enabled"] = bool(value)
    main.autolock_rt.pop(pid, None)
    await main.async_save()
    main.async_update_listeners()


def _lock_snapshot(main: NukiLocationCoordinator, lock_id: str) -> dict[str, Any]:
    st = (main.locks.data or {}).get(lock_id) if main.locks is not None else None
    return dict(st.snapshot) if st is not None else {}


def _delay(prop: dict[str, Any]) -> int:
    try:
        return max(0, int(prop.get(CONF_AUTOLOCK_DELAY, DEFAULT_AUTOLOCK_DELAY)))
    except (TypeError, ValueError):
        return DEFAULT_AUTOLOCK_DELAY


def status(main: NukiLocationCoordinator, prop: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Vue exposable : activé, état courant, minutes d'absence, délai. Aucune donnée personnelle."""
    now = now or dt_util.utcnow()
    pid = prop[CONF_PROP_ID]
    rt = _runtime(main, pid)
    someone = family_view(main, prop)["someone_home"]
    away = (now - rt.away_since).total_seconds() / 60 if rt.away_since else 0.0
    if not is_enabled(main, pid):
        state = "off"
    elif someone is None:
        state = "unknown"
    elif someone:
        state = "occupied"
    elif "door_open" in rt.sent:
        state = "door_open"
    elif "visitor" in rt.sent:
        state = "visitor"
    elif away < _delay(prop):
        state = "waiting"
    else:
        state = "idle"
    return {"enabled": is_enabled(main, pid), "state": state, "away_minutes": round(away, 1), "delay": _delay(prop),
            "skip_visitors": bool(prop.get(CONF_AUTOLOCK_VISITORS, True)), "last": (main._stored.get("autolock") or {}).get(pid, {}).get("last")}


def _visitors_inside(main: NukiLocationCoordinator, prop: dict[str, Any]) -> bool:
    """Estimation : un profil non familial (soignant, ménage, ami…) semble encore sur place."""
    view = household(main, prop)
    return any(e["present"] for g in view["groups"] if g["id"] != "family" for e in g["entries"])


async def _lock(main: NukiLocationCoordinator, prop: dict[str, Any], lock_id: str, rt: _Runtime, *, notify: bool) -> bool:
    pid = prop[CONF_PROP_ID]
    name = prop[CONF_PROP_NAME]
    try:
        await main.locks.async_action(lock_id, "lock")
    except NukiApiError:
        rt.tried.add(lock_id)
        main.hass.bus.async_fire(EVENT_AUTO_LOCK, {"property_id": pid, "property_name": name, "smartlock_id": lock_id, "result": "failed"})
        if notify and "failed" not in rt.sent:
            notify_home(main, prop, tr(main.lang, "auto_failed", name=name),
                        buttons=actions(main.lang, ("lock", pid, "now", "act_lock_now")), tag=f"nax_autolock_{pid}")
        rt.sent.add("failed")
        return False
    rt.tried.add(lock_id)
    main.hass.bus.async_fire(EVENT_AUTO_LOCK, {"property_id": pid, "property_name": name, "smartlock_id": lock_id, "result": "locked"})
    rec = main._stored.setdefault("autolock", {}).setdefault(pid, {})
    rec["last"] = dt_util.utcnow().isoformat()
    await main.async_save()
    if notify:
        notify_home(main, prop, tr(main.lang, "auto_locked", name=name),
                    buttons=actions(main.lang, ("autolock_off", pid, "off", "act_autolock_off")), tag=f"nax_autolock_{pid}")
    return True


async def async_check_autolock(main: NukiLocationCoordinator, now: datetime | None = None) -> None:
    """Chaque minute : applique la décision à chaque serrure des maisons principales dont l'interrupteur est actif."""
    now = now or dt_util.utcnow()
    for prop in main.properties:
        if main.residence_type(prop) != RESIDENCE_PRIMARY:
            continue
        pid = prop[CONF_PROP_ID]
        rt = _runtime(main, pid)
        someone = family_view(main, prop)["someone_home"]
        if someone is not False:
            if rt.away_since is not None or rt.sent or rt.tried:
                rt.away_since, rt.sent, rt.tried = None, set(), set()  # quelqu'un est rentré : nouvelle absence au prochain départ
            continue
        rt.away_since = rt.away_since or now
        if not is_enabled(main, pid):
            continue
        away = (now - rt.away_since).total_seconds() / 60
        notify = bool(prop.get(CONF_AUTOLOCK_NOTIFY, True))
        visitors: bool | None = None
        for lock_id in [str(x) for x in prop.get(CONF_LOCKS, [])]:
            if lock_id in rt.tried:
                continue
            snap = _lock_snapshot(main, lock_id)
            if visitors is None and away >= _delay(prop) and prop.get(CONF_AUTOLOCK_VISITORS, True):
                visitors = _visitors_inside(main, prop)
            decision = autolock_decision(
                enabled=True, someone_home=someone, away_minutes=away, delay_min=_delay(prop),
                visitors_inside=bool(visitors), skip_visitors=bool(prop.get(CONF_AUTOLOCK_VISITORS, True)),
                lock_state=snap.get("lock_state"), door_state=snap.get("door_state"), is_opener=bool(snap.get("is_opener")),
            )
            if decision == "lock":
                rt.sent.discard("door_open")
                await _lock(main, prop, lock_id, rt, notify=notify)
            elif decision in ("door_open", "visitor") and decision not in rt.sent:
                rt.sent.add(decision)
                main.hass.bus.async_fire(EVENT_AUTO_LOCK, {
                    "property_id": pid, "property_name": prop[CONF_PROP_NAME], "smartlock_id": lock_id, "result": decision})
                if notify:
                    key = "auto_door_open" if decision == "door_open" else "auto_visitor"
                    notify_home(main, prop, tr(main.lang, key, name=prop[CONF_PROP_NAME]),
                                buttons=actions(main.lang, ("lock", pid, "now", "act_lock_now")), tag=f"nax_autolock_{pid}")
        main.async_update_listeners()


async def async_lock_now(main: NukiLocationCoordinator, pid: str) -> int:
    """« Verrouiller maintenant » (bouton de notification) : verrouille les serrures déverrouillées, porte fermée seulement."""
    prop = main.prop_by_id(pid)
    if prop is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
    rt = _runtime(main, pid)
    count = 0
    for lock_id in [str(x) for x in prop.get(CONF_LOCKS, [])]:
        snap = _lock_snapshot(main, lock_id)
        if snap.get("is_opener") or snap.get("lock_state") not in ("unlocked", "unlatched", "unlocked_lock_n_go") or snap.get("door_state") == "opened":
            continue
        count += 1 if await _lock(main, prop, lock_id, rt, notify=False) else 0
    return count
