"""Maison principale : mode vacances (suspension réversible des accès, dates prévues ou commande manuelle).

* Suspendre = ``enabled: false`` côté Nuki (jamais de suppression) ; le rétablissement remet exactement ce qui était
  actif au départ : un accès déjà suspendu avant les vacances n'est pas réactivé.
* Codes gérés (``NA-…``, profils) : suspendus par lots de ``VACATION_BATCH`` par minute (débit de l'API ménagé).
* Accès adoptés (codes Keypad existants rattachés) : seulement si l'option « gérer les accès existants » est activée, et
  par le garde-fou habituel (5 modifications par heure) : l'excédent attend l'heure suivante, visible dans la carte.
* Accès existants non adoptés : jamais touchés.
* Photographie prise à l'activation : un profil créé pendant les vacances n'est pas suspendu.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import (
    CONF_PROP_ID, CONF_PROP_NAME, CONF_VACATION_FAMILY, CONF_VACATION_KEEP, CONF_VACATION_NOTIFY, DOMAIN,
    EVENT_VACATION, EXISTING_CHANGES_MAX, RESIDENCE_PRIMARY, VACATION_BATCH,
)
from .homecare import parse_vacation_dates, take, vacation_phase, vacation_targets
from .household_ha import attached_here
from .messages import tr
from .notify_ha import notify_home

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator


def _error(key: str, **placeholders: str) -> HomeAssistantError:
    return HomeAssistantError(translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders)


def rec_of(main: NukiLocationCoordinator, pid: str) -> dict[str, Any]:
    result: dict[str, Any] = main._stored.setdefault("vacation", {}).setdefault(pid, {"mode": "off"})
    return result


def suspended_profiles(main: NukiLocationCoordinator, pid: str) -> set[str]:
    """Profils actuellement suspendus par le mode vacances (superposés à la configuration, qui ne change pas)."""
    rec = (main._stored.get("vacation") or {}).get(pid) or {}
    return set(rec.get("profiles", [])) if rec.get("mode") in ("active", "ending") else set()


def is_active(main: NukiLocationCoordinator, pid: str) -> bool:
    result: bool = (main._stored.get("vacation") or {}).get(pid, {}).get("mode") == "active"
    return result


def keep_options(main: NukiLocationCoordinator, prop: dict[str, Any]) -> list[dict[str, str]]:
    """Accès qu'on peut garder pendant les vacances : profils de la maison et accès adoptés (libellés locaux)."""
    out = [{"id": p.id, "label": p.label, "source": "profile"} for p in main.profiles_of(prop, effective=False)]
    for r in _adopted(main, prop):
        out.append({"id": r["auth_id"], "label": r["label"], "source": "adopted"})
    return out


def _adopted(main: NukiLocationCoordinator, prop: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        r for r in main.imported_view(prop[CONF_PROP_ID])
        if r.get("adopted") and r.get("type") == "keypad_code" and attached_here(main, prop, r.get("adopt_property_id"), r["lock_id"])
    ]


def _targets(main: NukiLocationCoordinator, prop: dict[str, Any], keep: set[str], include_family: bool) -> Any:
    profiles = [{"id": p.id, "kind": p.kind, "enabled": p.enabled} for p in main.profiles_of(prop, effective=False)]
    adopted = [{"auth": r["auth_id"], "lock": r["lock_id"], "kind": r.get("kind"), "enabled": r.get("enabled"), "type": r.get("type")}
               for r in _adopted(main, prop)]
    return vacation_targets(profiles, adopted, keep=keep, include_family=include_family)


def status(main: NukiLocationCoordinator, prop: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Vue exposable : état, dates, avancement. Aucun code, aucun nom."""
    pid = prop[CONF_PROP_ID]
    rec = (main._stored.get("vacation") or {}).get(pid) or {"mode": "off"}
    waiting = len(rec.get("auth_todo", [])) + (len(rec.get("auth_restore", [])) if rec.get("mode") == "ending" else 0)
    return {
        "state": rec.get("mode", "off"), "start": rec.get("start"), "end": rec.get("end"),
        "include_family": bool(rec.get("include_family", prop.get(CONF_VACATION_FAMILY, False))),
        "suspended": len(rec.get("profiles", [])) + len(rec.get("auth_done", [])),
        "todo": len(rec.get("profiles_todo", [])) + len(rec.get("profiles_restore", [])),
        "waiting_guard": waiting, "skipped_option": int(rec.get("skipped_option", 0)),
        "keep": len(rec.get("keep", prop.get(CONF_VACATION_KEEP) or [])),
        "can_manage": bool(main.manage_existing), "guard_limit": EXISTING_CHANGES_MAX,
    }


def preview(main: NukiLocationCoordinator, prop: dict[str, Any], *, include_family: bool, keep: list[str]) -> dict[str, Any]:
    """Ce que le mode vacances ferait maintenant (aucune écriture) : pour la confirmation dans la carte."""
    t = _targets(main, prop, set(keep), include_family)
    adopted = len(t.auths)
    return {
        "profiles": len(t.profiles), "adopted": adopted if main.manage_existing else 0,
        "adopted_skipped_option": 0 if main.manage_existing else adopted,
        "guard_hours": -(-adopted // EXISTING_CHANGES_MAX) if main.manage_existing and adopted else 0,
        "kept": len(keep), "include_family": include_family,
    }


async def async_set(
    main: NukiLocationCoordinator, pid: str, enabled: bool, *, start: Any = None, end: Any = None,
    include_family: bool | None = None, keep: list[str] | None = None, dry_run: bool = False,
) -> dict[str, Any]:
    prop = main.prop_by_id(pid)
    if prop is None:
        raise _error("unknown_property")
    if main.residence_type(prop) != RESIDENCE_PRIMARY:
        raise _error("vacation_not_primary")
    family = bool(prop.get(CONF_VACATION_FAMILY, False)) if include_family is None else bool(include_family)
    keep_ids = [str(x) for x in (prop.get(CONF_VACATION_KEEP) or [])] if keep is None else [str(x) for x in keep]
    if dry_run:
        return {"dry_run": True, **preview(main, prop, include_family=family, keep=keep_ids)}
    rec = rec_of(main, pid)
    if not enabled:
        _begin_end(main, prop, rec)
        await _save(main)
        return status(main, prop)
    today = dt_util.as_local(dt_util.utcnow()).date()
    try:
        s, e = parse_vacation_dates(start, end, today)
    except ValueError as err:
        raise _error("vacation_invalid_dates") from err
    if rec.get("mode") in ("active", "scheduled"):
        _begin_end(main, prop, rec)  # un nouveau réglage remplace l'ancien : on rétablit d'abord ce qui était suspendu
    if rec.get("mode") == "ending":
        raise _error("vacation_ending")
    rec.clear()
    rec.update({"mode": "scheduled", "start": s.isoformat() if s else None, "end": e.isoformat() if e else None,
                "include_family": family, "keep": keep_ids})
    await _activate_if_due(main, prop, rec, today)
    await _save(main)
    return status(main, prop)


async def _save(main: NukiLocationCoordinator) -> None:
    await main.async_save()
    main.async_update_listeners()


def _fire(main: NukiLocationCoordinator, prop: dict[str, Any], kind: str, **extra: Any) -> None:
    main.hass.bus.async_fire(EVENT_VACATION, {
        "type": kind, "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME], **extra})


async def _activate_if_due(main: NukiLocationCoordinator, prop: dict[str, Any], rec: dict[str, Any], today: Any) -> None:
    if vacation_phase(today, rec) != "active":
        if vacation_phase(today, rec) == "off":
            rec.clear()
            rec["mode"] = "off"
        return
    t = _targets(main, prop, set(rec.get("keep", [])), bool(rec.get("include_family")))
    rec.update({
        "mode": "active", "profiles_todo": list(t.profiles), "profiles": [],
        "auth_todo": list(t.auths) if main.manage_existing else [], "auth_done": [],
        "skipped_option": 0 if main.manage_existing else len(t.auths), "notified_wait": False,
        "since": dt_util.utcnow().isoformat(),
    })
    count = len(t.profiles) + len(t.auths if main.manage_existing else [])
    _fire(main, prop, "started", suspended=count, skipped=rec["skipped_option"])
    if prop.get(CONF_VACATION_NOTIFY, True):
        notify_home(main, prop, tr(main.lang, "vacation_started", name=prop[CONF_PROP_NAME], count=count), tag=f"nax_vacation_{prop[CONF_PROP_ID]}")
        if rec["skipped_option"]:
            notify_home(main, prop, tr(main.lang, "vacation_skipped", name=prop[CONF_PROP_NAME], count=rec["skipped_option"]))


def _begin_end(main: NukiLocationCoordinator, prop: dict[str, Any], rec: dict[str, Any]) -> None:
    """Fin des vacances : ne reste à rétablir que ce qui a réellement été suspendu."""
    if rec.get("mode") == "scheduled":
        rec.clear()
        rec["mode"] = "off"
        return
    if rec.get("mode") != "active":
        return
    rec.update({
        "mode": "ending", "profiles_restore": list(rec.get("profiles", [])), "auth_restore": list(rec.get("auth_done", [])),
        "profiles_todo": [], "auth_todo": [],
    })


async def _step_auths(main: NukiLocationCoordinator, rec: dict[str, Any], todo_key: str, done_key: str, enabled: bool) -> tuple[bool, bool]:
    """Traite les autorisations adoptées une à une jusqu'au garde-fou. Retourne (modifié, bloqué par le garde-fou)."""
    changed = blocked = False
    for item in list(rec.get(todo_key, [])):
        meta = main.auth_index.get(item["lock"], {}).get(item["auth"])
        if meta is None:
            rec[todo_key].remove(item)  # l'accès n'existe plus chez Nuki
            changed = True
            continue
        try:
            await main.async_set_auth_enabled(item["lock"], item["auth"], enabled, confirm_unmanaged=True)
        except HomeAssistantError as err:
            if getattr(err, "translation_key", None) == "too_many_changes":
                blocked = True
                break
            rec[todo_key].remove(item)  # erreur propre à cet accès : on passe au suivant
            changed = True
            continue
        rec[todo_key].remove(item)
        if enabled:
            done = rec.get(done_key, [])
            if item in done:
                done.remove(item)
        else:
            rec.setdefault(done_key, []).append(item)
        changed = True
    return changed, blocked


async def async_vacation_tick(main: NukiLocationCoordinator, now: datetime | None = None) -> None:
    """Chaque minute : active les vacances prévues, suspend / rétablit par lots, termine à la date de retour."""
    today = dt_util.as_local(now or dt_util.utcnow()).date()
    for prop in main.properties:
        pid = prop[CONF_PROP_ID]
        rec = (main._stored.get("vacation") or {}).get(pid)
        if not rec or rec.get("mode", "off") == "off" or main.residence_type(prop) != RESIDENCE_PRIMARY:
            continue
        before = repr(rec)
        phase = vacation_phase(today, rec)
        if rec["mode"] == "scheduled":
            await _activate_if_due(main, prop, rec, today)
        elif rec["mode"] == "active" and phase == "ending":
            _begin_end(main, prop, rec)
        profiles_changed = False
        if rec["mode"] == "active":
            batch, rec["profiles_todo"] = take(rec.get("profiles_todo", []), VACATION_BATCH)
            if batch:
                rec["profiles"] = [*rec.get("profiles", []), *batch]
                profiles_changed = True
            _changed, blocked = await _step_auths(main, rec, "auth_todo", "auth_done", False)
            if blocked and not rec.get("notified_wait") and prop.get(CONF_VACATION_NOTIFY, True):
                rec["notified_wait"] = True
                notify_home(main, prop, tr(main.lang, "vacation_waiting", name=prop[CONF_PROP_NAME],
                                           count=len(rec["auth_todo"]), limit=EXISTING_CHANGES_MAX))
        elif rec["mode"] == "ending":
            batch, rec["profiles_restore"] = take(rec.get("profiles_restore", []), VACATION_BATCH)
            if batch:
                rec["profiles"] = [p for p in rec.get("profiles", []) if p not in batch]
                profiles_changed = True
            await _step_auths(main, rec, "auth_restore", "auth_done", True)
            if not rec.get("profiles_restore") and not rec.get("auth_restore"):
                if not rec.get("profiles"):  # rien ne reste suspendu : fin effective
                    rec.clear()
                    rec["mode"] = "off"
                    _fire(main, prop, "ended")
                    if prop.get(CONF_VACATION_NOTIFY, True):
                        notify_home(main, prop, tr(main.lang, "vacation_ended", name=prop[CONF_PROP_NAME]), tag=f"nax_vacation_{pid}")
        if profiles_changed:
            main.hass.async_create_task(main.async_request_refresh())
        if repr(rec) != before:
            await _save(main)
