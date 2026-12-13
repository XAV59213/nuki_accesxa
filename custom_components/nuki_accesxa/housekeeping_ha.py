"""Code ménage automatique par séjour (locations) : synchronisation Nuki, état, ignorer / régénérer.

La synchronisation s'exécute dans le cycle normal du coordinateur (jamais au premier cycle bloquant : voir ``__init__``) ;
une minuterie d'une minute ne fait que demander un cycle anticipé (au plus toutes les 5 min par maison) quand un code est dû
ou doit être supprimé. Le code lui-même n'est ni un état, ni un attribut, ni un événement, ni une ligne de journal.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .api import NukiApiError, find_auth
from .codes import generate_code, managed_name, parse_managed
from .const import (
    API_PAUSE, AUTH_PROPAGATION_INTERVAL, AUTH_PROPAGATION_TIMEOUT, CLEANER_CHANGES_MAX, CLEANER_CHANGES_WINDOW,
    CLEANER_RETRY_SECONDS, CONF_LOCKS, CONF_PROP_ID, CONF_PROP_NAME, CONF_TURNOVER, DOMAIN, EVENT_CLEANER,
    RESIDENCE_RENTAL,
)
from .housekeeping import (
    KIND, CleanerSettings, CleanWindow, apply_budget, guard_mass_delete, parse_settings, plan_cleaner,
    stay_status, windows,
)
from .cleaning import current_window as turnover_current, parse_settings as parse_turnover
from .messages import short_date, tr
from .notify_ha import notify_home
from .rotation import keypad_auths, to_nuki_date

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator

_LOGGER = logging.getLogger(__name__)
VIEW_PAST_DAYS = 7
VIEW_FUTURE_DAYS = 90


def settings_of(prop: dict[str, Any]) -> CleanerSettings:
    return parse_settings(prop)


def _store(main: NukiLocationCoordinator, pid: str) -> dict[str, Any]:
    store: dict[str, Any] = main._stored.setdefault("cleaner", {}).setdefault(pid, {"skipped": {}})
    return store


def skipped_stays(main: NukiLocationCoordinator, pid: str) -> set[str]:
    return set(((main._stored.get("cleaner") or {}).get(pid) or {}).get("skipped", {}))


def _reservations(main: NukiLocationCoordinator, pid: str) -> list[Any]:
    state = (main.data or {}).get(pid)
    return list(state.reservations) if state else []


def _wins(main: NukiLocationCoordinator, prop: dict[str, Any]) -> list[CleanWindow]:
    return windows(prop[CONF_PROP_ID], _reservations(main, prop[CONF_PROP_ID]), settings_of(prop))


def foreign_keys(main: NukiLocationCoordinator, prop: dict[str, Any]) -> set[str]:
    """Clés ménage des autres logements (jamais supprimées comme « orphelines » sur une serrure partagée)."""
    out: set[str] = set()
    for other in main.properties:
        if other[CONF_PROP_ID] == prop[CONF_PROP_ID]:
            continue
        pid = other[CONF_PROP_ID]
        res = main.reservations_of(pid)
        out |= {w.key for w in windows(pid, res, settings_of(other))}
    return out


def present_names(main: NukiLocationCoordinator, prop: dict[str, Any]) -> set[str]:
    names: set[str] = set()
    for lock in [str(x) for x in prop.get(CONF_LOCKS, [])]:
        names |= {str(v.get("name")) for v in (main.auth_index.get(lock) or {}).values() if v.get("name")}
    return names


def pending_names(main: NukiLocationCoordinator, prop: dict[str, Any]) -> set[str]:
    pending = main._stored.get("pending") or {}
    locks = {str(x) for x in prop.get(CONF_LOCKS, [])}
    return {k.split(":", 1)[1] for k in pending if k.split(":", 1)[0] in locks}


def window_active(main: NukiLocationCoordinator, prop: dict[str, Any], now: datetime) -> bool:
    """Un ménage est en cours (créneau du code ménage par séjour ou du profil « ménage entre séjours »)."""
    s = settings_of(prop)
    if s.enabled:
        skipped = skipped_stays(main, prop[CONF_PROP_ID])
        for w in _wins(main, prop):
            if w.start and w.end and w.stay_key not in skipped and w.start <= now < w.end:
                return True
    ts = parse_turnover(prop.get(CONF_TURNOVER))
    if ts.enabled and ts.profile_id:
        cur = turnover_current(_reservations(main, prop[CONF_PROP_ID]), ts, dt_util.get_default_time_zone(), now)
        return bool(cur and cur[0] <= now < cur[1])
    return False


def stay_views(main: NukiLocationCoordinator, prop: dict[str, Any], now: datetime | None = None) -> list[dict[str, Any]]:
    """Créneaux ménage des séjours récents et à venir : état, début, fin. Jamais de code ni de nom."""
    now = now or dt_util.utcnow()
    s = settings_of(prop)
    if not s.enabled:
        return []
    pid = prop[CONF_PROP_ID]
    state = (main.data or {}).get(pid)
    skipped = skipped_stays(main, pid)
    present, pending = present_names(main, prop), pending_names(main, prop)
    blocked = set(getattr(state, "cleaner_blocked", []) or [])
    out: list[dict[str, Any]] = []
    for w in _wins(main, prop):
        if w.departure < now - timedelta(days=VIEW_PAST_DAYS) or w.departure > now + timedelta(days=VIEW_FUTURE_DAYS):
            continue
        name = managed_name(main.prefix, w.key, KIND)
        st = stay_status(now, w, enabled=True, skipped=w.stay_key in skipped, present=name in present,
                         pending=name in pending, blocked=w.stay_key in blocked)
        out.append({
            "stay_key": w.stay_key, "state": st, "departure": w.departure.isoformat(),
            "from": w.start.isoformat() if w.start else None, "until": w.end.isoformat() if w.end else None,
            "has_next": w.has_next, "skipped": w.stay_key in skipped,
        })
    return sorted(out, key=lambda v: v["departure"])


def status(main: NukiLocationCoordinator, prop: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Vue exposable (entités, cartes) : prochain créneau et compteurs par état."""
    now = now or dt_util.utcnow()
    s = settings_of(prop)
    views = stay_views(main, prop, now)
    upcoming = next((v for v in views if v["state"] in ("active", "scheduled", "pending", "waiting", "blocked") and v["until"]
                     and dt_util.parse_datetime(v["until"]) > now), None)  # type: ignore[operator]
    counts: dict[str, int] = {}
    for v in views:
        counts[v["state"]] = counts.get(v["state"], 0) + 1
    return {
        "enabled": s.enabled, "after_min": s.after_min, "before_min": s.before_min, "default_hours": s.default_hours,
        "max_hours": s.max_hours, "next": upcoming, "counts": counts,
        "active": any(v["state"] == "active" for v in views),
        "guard": {"limit": CLEANER_CHANGES_MAX, "used": changes_in_window(main, now)},
    }


# ------------------------------------------------------------------ garde-fou horaire
def changes_in_window(main: NukiLocationCoordinator, now: datetime | None = None) -> int:
    now = now or dt_util.utcnow()
    main._cleaner_changes = [t for t in main._cleaner_changes if (now - t).total_seconds() < CLEANER_CHANGES_WINDOW]
    return len(main._cleaner_changes)


def budget(main: NukiLocationCoordinator, now: datetime | None = None) -> int:
    return max(0, CLEANER_CHANGES_MAX - changes_in_window(main, now))


# ------------------------------------------------------------------ synchronisation Nuki
def _event(main: NukiLocationCoordinator, prop: dict[str, Any], kind: str, **extra: Any) -> None:
    main.hass.bus.async_fire(EVENT_CLEANER, {
        "type": kind, "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME], **extra})


async def async_sync(
    main: NukiLocationCoordinator, now: datetime, prop: dict[str, Any], state: Any,
    auths_by_lock: dict[str, list[dict[str, Any]]], used: set[Any],
) -> None:
    """Codes ménage d'un logement sur chacune de ses serrures (après les codes voyageurs, même cycle)."""
    s = settings_of(prop)
    pid = prop[CONF_PROP_ID]
    state.cleaner_blocked, state.cleaner_deferred = [], 0
    for lock, auths in list(auths_by_lock.items()):
        has_codes = any((parse_managed(main.prefix, a.get("name")) or ("", ""))[0] == KIND for a in keypad_auths(auths))
        if not s.enabled and not has_codes:
            continue
        plan = plan_cleaner(
            now, pid, list(state.reservations), auths, s, prefix=main.prefix, skipped=skipped_stays(main, pid),
            foreign=foreign_keys(main, prop), soft_limit=main.code_limits(lock).soft, count=len(keypad_auths(auths)))
        pending = main._stored.setdefault("pending", {})
        plan.creates = [c for c in plan.creates if main._pending_key(lock, c.name) not in pending]
        if main._only_deletes:
            plan.creates.clear()
            plan.updates.clear()
        if guard_mass_delete(plan):
            main._raise_issue(f"guard_{pid}", "mass_delete_blocked", {"property": state.name})
        apply_budget(plan, budget(main, now))
        state.cleaner_blocked += plan.blocked_by_guard
        state.cleaner_deferred += plan.deferred
        state.pending_guard += len(plan.blocked_by_guard)
        if plan.blocked_by_guard:
            main._raise_issue(f"limit_{lock}", "code_limit",
                              {"property": state.name, "lock": lock[-4:], "count": str(len(keypad_auths(auths))), "limit": str(main.code_limits(lock).limit)})
        if plan.deferred or plan.blocked_by_guard:
            if s.notify and not main._stored.setdefault("cleaner_blocked_notified", {}).get(pid):
                main._stored["cleaner_blocked_notified"][pid] = now.isoformat()
                notify_home(main, prop, tr(main.lang, "cleaner_blocked", name=state.name))
        else:
            main._stored.setdefault("cleaner_blocked_notified", {}).pop(pid, None)
        if not (plan.creates or plan.updates or plan.deletes):
            continue
        await _execute(main, lock, prop, state, plan, used, s, auths)
        await asyncio.sleep(API_PAUSE)
        auths_by_lock[lock] = await main.api.async_get_auths(lock)
        state.keypad_counts[lock] = len(keypad_auths(auths_by_lock[lock]))


async def _execute(
    main: NukiLocationCoordinator, lock: str, prop: dict[str, Any], state: Any, plan: Any, used: set[Any], s: CleanerSettings,
    auths: list[dict[str, Any]] | None = None,
) -> None:
    pid = prop[CONF_PROP_ID]
    tz = dt_util.get_default_time_zone()
    stay_by_key = {w.key: w for w in windows(pid, list(state.reservations), s)}
    for d in plan.deletes:
        deleted = await main.async_delete_verified(lock, d.auth_id)
        main._cleaner_changes.append(dt_util.utcnow())
        if not deleted:
            continue  # toujours listée chez Nuki : nouvel essai plus tard (backoff), aucun événement « supprimé »
        if d.key:
            main._stored["codes"].pop(f"{pid}:{d.key}", None)
            main._stored.setdefault("pending", {}).pop(main._pending_key(lock, managed_name(main.prefix, d.key, KIND)), None)
        _event(main, prop, "deleted", reason=d.reason, stay_key=getattr(stay_by_key.get(d.key or ""), "stay_key", None))
        if s.notify and d.reason == "ended":
            notify_home(main, prop, tr(main.lang, "cleaner_deleted", name=state.name))
        await asyncio.sleep(API_PAUSE)
    for u in plan.updates:
        await main.api.async_update_auth_dates(
            lock, u.auth_id, allowed_from=to_nuki_date(u.allowed_from), allowed_until=to_nuki_date(u.allowed_until),
            current=find_auth(auths or [], auth_id=u.auth_id))
        main._cleaner_changes.append(dt_util.utcnow())
        _event(main, prop, "updated", stay_key=getattr(stay_by_key.get(u.key), "stay_key", None),
               valid_from=u.allowed_from.isoformat(), valid_until=u.allowed_until.isoformat())
        await asyncio.sleep(API_PAUSE)
    for c in plan.creates:
        skey = f"{pid}:{c.key}"
        code = main._stored["codes"].get(skey)
        if code is None:
            code = generate_code(used)
            main._stored["codes"][skey] = code  # persistant AVANT l'appel API
            await main.async_save()
        used.add(code)
        sent = await main.async_create_or_pending(lock, c.name, main.api.async_create_keypad_code(
            lock, name=c.name, code=code, allowed_from=to_nuki_date(c.allowed_from), allowed_until=to_nuki_date(c.allowed_until)))
        main._cleaner_changes.append(dt_util.utcnow())
        if not sent:
            continue  # issue inconnue : en attente, jamais renvoyée à l'aveugle
        appeared = await main.api.async_wait_for_auth(
            lock, name=c.name, present=True, timeout=AUTH_PROPAGATION_TIMEOUT, interval=AUTH_PROPAGATION_INTERVAL)
        pending = main._stored.setdefault("pending", {})
        if appeared is None:
            pending[main._pending_key(lock, c.name)] = dt_util.utcnow().timestamp()
        else:
            pending.pop(main._pending_key(lock, c.name), None)
        local_from, local_until = c.allowed_from.astimezone(tz), c.allowed_until.astimezone(tz)
        _event(main, prop, "created", stay_key=getattr(stay_by_key.get(c.key), "stay_key", None),
               valid_from=c.allowed_from.isoformat(), valid_until=c.allowed_until.isoformat())
        if s.notify:
            notify_home(main, prop, tr(main.lang, "cleaner_created", name=state.name, date=short_date(main.lang, local_from),
                                       start=f"{local_from:%H:%M}", end=f"{local_until:%H:%M}"))
        await asyncio.sleep(API_PAUSE)


# ------------------------------------------------------------------ minuterie
async def async_cleaner_tick(main: NukiLocationCoordinator, now: datetime | None = None) -> None:
    """Demande un cycle anticipé (au plus toutes les 5 min par maison) quand un code ménage est dû ou à supprimer."""
    now = now or dt_util.utcnow()
    for prop in main.properties:
        if main.residence_type(prop) != RESIDENCE_RENTAL:
            continue
        pid = prop[CONF_PROP_ID]
        s = settings_of(prop)
        state = (main.data or {}).get(pid)
        if state is None or main.bootstrap:
            continue
        names = present_names(main, prop)
        due = False
        blocked = set(getattr(state, "cleaner_blocked", []) or [])
        skipped = skipped_stays(main, pid)
        for w in _wins(main, prop):
            name = managed_name(main.prefix, w.key, KIND)
            if s.enabled and w.start and w.end and w.stay_key not in skipped and w.stay_key not in blocked \
                    and w.departure <= now < w.end and name not in names and name not in pending_names(main, prop) \
                    and not getattr(state, "cleaner_deferred", 0):
                due = True
            if name in names and (w.end is None or now >= w.end):
                due = True
        last = main._cleaner_retry.get(pid)
        if due and (last is None or (now - last).total_seconds() >= CLEANER_RETRY_SECONDS):
            main._cleaner_retry[pid] = now
            main.hass.async_create_task(main.async_request_refresh())


# ------------------------------------------------------------------ ignorer / régénérer
def _find(main: NukiLocationCoordinator, pid: str, stay_key: str) -> tuple[dict[str, Any], CleanWindow]:
    prop = main.prop_by_id(pid)
    if prop is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
    if main.residence_type(prop) != RESIDENCE_RENTAL:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="cleaner_not_rental")
    if not settings_of(prop).enabled:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="cleaner_disabled")
    win = next((w for w in _wins(main, prop) if w.stay_key == stay_key), None)
    if win is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="cleaner_unknown_stay")
    return prop, win


async def async_skip(main: NukiLocationCoordinator, pid: str, stay_key: str, skip: bool = True) -> dict[str, Any]:
    """Ignore (ou rétablit) le code ménage d'un séjour ; un code déjà créé est supprimé au cycle qui suit."""
    prop, win = _find(main, pid, stay_key)
    rec = _store(main, pid)
    if skip:
        rec["skipped"][stay_key] = dt_util.utcnow().isoformat()
    else:
        rec["skipped"].pop(stay_key, None)
    await main.async_save()
    _event(main, prop, "skipped" if skip else "restored", stay_key=stay_key)
    if skip and settings_of(prop).notify:
        local = win.departure.astimezone(dt_util.get_default_time_zone())
        notify_home(main, prop, tr(main.lang, "cleaner_skipped", name=prop[CONF_PROP_NAME], date=short_date(main.lang, local)))
    await main.async_refresh()
    return next((v for v in stay_views(main, prop) if v["stay_key"] == stay_key), {"stay_key": stay_key, "state": "skipped" if skip else "waiting"})


async def async_regenerate(main: NukiLocationCoordinator, pid: str, stay_key: str) -> dict[str, Any]:
    """Supprime le code ménage du séjour (nouveau code créé au cycle suivant). Garde-fou : 2 écritures sur le budget horaire."""
    prop, win = _find(main, pid, stay_key)
    if win.start is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="cleaner_no_window")
    locks = [str(x) for x in prop.get(CONF_LOCKS, [])]
    name = managed_name(main.prefix, win.key, KIND)
    found: list[tuple[str, str]] = []
    for lock in locks:
        try:
            auths = await main.api.async_get_auths(lock)
        except NukiApiError as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="api_error",
                                     translation_placeholders={"status": str(err.status)}) from err
        found += [(lock, str(a["id"])) for a in keypad_auths(auths) if a.get("name") == name]
    if not found:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="cleaner_no_code")
    if budget(main) < len(found) * 2:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="too_many_changes",
                                 translation_placeholders={"max": str(CLEANER_CHANGES_MAX)})
    for lock, auth_id in found:
        await main.api.async_delete_auth(lock, auth_id)
        main._cleaner_changes.append(dt_util.utcnow())
        await main.api.async_wait_for_auth(
            lock, auth_id=auth_id, present=False, timeout=AUTH_PROPAGATION_TIMEOUT, interval=AUTH_PROPAGATION_INTERVAL)
        main._stored.setdefault("pending", {}).pop(main._pending_key(lock, name), None)
    main._stored["codes"].pop(f"{pid}:{win.key}", None)
    await main.async_save()
    _event(main, prop, "regenerated", stay_key=stay_key)
    await main.async_refresh()
    return next((v for v in stay_views(main, prop) if v["stay_key"] == stay_key), {"stay_key": stay_key, "state": "pending"})

