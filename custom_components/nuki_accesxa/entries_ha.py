"""Entrées identifiées dans la maison principale : journal local, photo, alerte de nuit.

Point d'entrée unique : ``async_note_events`` est appelé pour chaque lot d'événements du journal Nuki. Il reconnaît
l'entrée (code de profil, code temporaire, accès adopté ou télécommande liée, sinon « non identifiée »), la range dans le
journal local (libellés seulement : jamais de code, jamais de nom Nuki), puis, si besoin, prend la photo et prévient.

Un événement du journal n'est enregistré qu'une fois (clé ``<serrure>:<journal>``). L'historique d'amorçage (premier
cycle) est rangé sans photo ni alerte ; au-delà de 3 h, une alerte n'a plus de sens et n'est pas envoyée.
"""

from __future__ import annotations

import asyncio
import hashlib
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.util import dt as dt_util

from . import night_ha, photos_ha, tempcodes_ha
from .const import (
    CONF_NIGHT_FAMILY, CONF_NIGHT_SILENT, CONF_PHOTO_ENABLED, CONF_PHOTO_FAMILY, CONF_PHOTO_NOTIFY, CONF_PROP_ID, CONF_PROP_NAME,
    CONF_TEMP_NOTIFY_USE, ENTRIES_MAX, EVENT_NIGHT, RESIDENCE_PRIMARY,
)
from .household import is_outside, sched_from_dict
from .homewatch import is_night_at, make_entry, night_should_alert, trim_entries
from .imported import imported_id
from .messages import method_label, tr
from .notify_ha import actions, notify_home
from .profiles import profile_to_dict

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator

_LOGGER = logging.getLogger(__name__)
_UNLOCKS = frozenset({"unlock", "unlatch", "lock_n_go", "lock_n_go_unlatch", "opener_open"})
_METHODS = {"keypad_code": "keypad_code", "fingerprint": "fingerprint", "app": "app", "fob": "fob", "keypad_nfc": "badge"}
PHOTO_MAX_AGE = timedelta(minutes=10)  # au-delà, la scène a changé : pas de photo
ALERT_MAX_AGE = timedelta(hours=3)


def records(main: NukiLocationCoordinator) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = main._stored.setdefault("entries", [])
    return result


def _identify(main: NukiLocationCoordinator, prop: dict[str, Any], lock_id: str, ev: Any) -> dict[str, Any] | None:
    """Qui est entré : libellés locaux seulement. None = ne pas enregistrer (séjour de voyageur, autre maison)."""
    if ev.reservation_key:
        return None
    pid = prop[CONF_PROP_ID]
    method = "fingerprint" if ev.source == "fingerprint" else "keypad_code"
    if ev.profile_key:
        rec = tempcodes_ha.records(main).get(ev.profile_key)
        if rec is not None:
            if rec.get("property_id") != pid:
                return None
            return {"kind": None, "profile_id": None, "label": rec.get("label") or None, "person": None,
                    "family": False, "method": method, "temp": True, "outside": False,
                    "single_use": bool(rec.get("single_use"))}
        slot = next((s for s in main.slots_of(prop) if s.key == ev.profile_key), None)
        if slot is None:
            return None
        sched = None if slot.profile.calendar_driven else sched_from_dict(profile_to_dict(slot.profile))
        return {"kind": slot.profile.kind, "profile_id": slot.profile.id, "label": slot.profile.label,
                "person": slot.person, "family": slot.profile.kind == "family", "method": method, "temp": False,
                "outside": is_outside(sched, ev.date, dt_util.get_default_time_zone())}
    if ev.auth_id:
        adopt = main.adoptions.get(str(ev.auth_id))
        link = main.fob_link(str(ev.auth_id)) if ev.actor_type == "fob" else None
        meta = (main.auth_index.get(lock_id) or {}).get(ev.auth_id) or {}
        if adopt and adopt.get("property_id") in (None, pid):
            kind = adopt.get("kind")
            return {"kind": kind, "profile_id": imported_id(ev.auth_id), "label": None, "person": adopt.get("person"),
                    "family": kind == "family", "method": _METHODS.get(ev.actor_type) or _method_of_type(meta.get("type")),
                    "temp": False, "outside": False}
        if link and link.get("property_id") == pid:
            prof = next((p for p in main.profiles_of(prop) if p.id == link.get("profile_id")), None)
            if prof is not None:
                return {"kind": prof.kind, "profile_id": prof.id, "label": prof.label, "person": None,
                        "family": prof.kind == "family", "method": "fob", "temp": False, "outside": False}
    return {"kind": None, "profile_id": None, "label": None, "person": None, "family": False,
            "method": _METHODS.get(ev.actor_type) or "other", "temp": False, "outside": False, "unknown": True}


def _method_of_type(auth_type: Any) -> str:
    return {13: "keypad_code", 0: "app", 5: "badge", 2: "fob"}.get(auth_type, "unknown")


def who_of(main: NukiLocationCoordinator, entry: dict[str, Any]) -> str:
    """Nom pour l'affichage local : personne Home Assistant, sinon libellé du profil ou du code temporaire."""
    return main.person_name(entry.get("person")) or entry.get("label") or tr(main.lang, "who_unknown")


async def async_note_events(main: NukiLocationCoordinator, lock_id: str, events: list[Any], *, silent: bool) -> None:
    """Range les entrées du lot ; photo et alerte pour les entrées récentes (en tâche de fond)."""
    unlocks = [ev for ev in events if ev.success and ev.category in ("lock", "opener") and ev.action in _UNLOCKS]
    if not unlocks:
        return
    items = records(main)
    seen = {e.get("log") for e in items[-400:]}
    now = dt_util.utcnow()
    tz = dt_util.get_default_time_zone()
    added: list[tuple[dict[str, Any], dict[str, Any], datetime]] = []
    for ev in unlocks:
        for prop in main.properties_of_lock(lock_id):
            if main.residence_type(prop) != RESIDENCE_PRIMARY:
                continue
            log = log_key(lock_id, ev.log_id, prop[CONF_PROP_ID])
            if log in seen:
                continue
            ident = _identify(main, prop, lock_id, ev)
            if ident is None:
                continue
            unknown = ident.pop("unknown", False)
            single_use = ident.pop("single_use", False)
            start, end = night_ha.window(prop)
            entry = make_entry(
                when=ev.date, pid=prop[CONF_PROP_ID], lock=lock_id, night=is_night_at(ev.date, tz, start, end), **ident)
            if unknown:
                entry["group"] = "unknown"
            if ident.get("temp") or single_use:
                entry["single_use"] = bool(single_use)
            entry["log"] = log
            seen.add(log)
            items.append(entry)
            added.append((prop, entry, ev.date))
    if not added:
        return
    items[:] = trim_entries(items, ENTRIES_MAX, now)
    await main.async_save()
    main.async_update_listeners()
    for prop, entry, when in added:
        # Même au premier cycle (silent=True), une entrée assez récente pour une photo n'est pas assourdie.
        if silent and now - when > PHOTO_MAX_AGE:
            continue
        if now - when <= ALERT_MAX_AGE and any(e is entry for e in items):
            main.entry.async_create_background_task(
                main.hass, _followup(main, prop, entry, when), f"{main.entry.entry_id}_entry_followup")


def wants_photo(prop: dict[str, Any], entry: dict[str, Any]) -> bool:
    """Photo : option active, entrée identifiée (ou entrée de nuit non identifiée), famille selon le réglage."""
    if not photos_ha.enabled(prop):
        return False
    if entry.get("group") == "unknown" and not entry.get("night"):
        return False
    if entry.get("family") and not prop.get(CONF_PHOTO_FAMILY, True):
        return False
    return True


def night_alert(main: NukiLocationCoordinator, prop: dict[str, Any], entry: dict[str, Any]) -> bool:
    return bool(entry.get("night")) and night_ha.is_enabled(main, prop[CONF_PROP_ID]) and night_should_alert(
        entry, alert_family=bool(prop.get(CONF_NIGHT_FAMILY, False)), silent_persons=prop.get(CONF_NIGHT_SILENT) or [])


async def _followup(main: NukiLocationCoordinator, prop: dict[str, Any], entry: dict[str, Any], when: datetime) -> None:
    """Photo puis notification unique (alerte de nuit et photo fusionnées). Ne lève jamais d'exception."""
    try:
        alert = night_alert(main, prop, entry)
        photo_ok = wants_photo(prop, entry) and dt_util.utcnow() - when <= PHOTO_MAX_AGE
        if photo_ok:
            await asyncio.sleep(photos_ha.delay_s(prop))
            data, source = await photos_ha.async_snapshot(main.hass, prop)
            if data:
                entry["photo"] = await photos_ha.async_store(main.hass, prop, data)
                entry["photo_source"] = source
                await main.async_save()
                main.async_update_listeners()
            else:
                _LOGGER.warning("Entry photo could not be captured for home %s", prop[CONF_PROP_ID])
        lang = main.lang
        name = prop[CONF_PROP_NAME]
        time = f"{dt_util.as_local(when):%H:%M}"
        image = photos_ha.notification_image_url(main.hass, entry["photo"], 24 * 60) if entry.get("photo") else None
        if alert:
            if entry.get("group") == "unknown":
                text = tr(lang, "night_entry_unknown", time=time, name=name, method=method_label(lang, entry.get("method")))
            else:
                text = tr(lang, "night_entry", who=who_of(main, entry), time=time, name=name)
            main.hass.bus.async_fire(EVENT_NIGHT, {
                "type": "entry", "property_id": prop[CONF_PROP_ID], "property_name": name, "group": entry["group"],
                "label": entry.get("label"), "date": when.isoformat(), "photo": bool(entry.get("photo"))})
            notify_home(main, prop, text, image=image, tag=f"nax_night_{prop[CONF_PROP_ID]}",
                        buttons=actions(lang, ("lock", prop[CONF_PROP_ID], "now", "act_lock_now")))
        elif entry.get("temp") and prop.get(CONF_TEMP_NOTIFY_USE, True):
            # Une seule notification au premier usage : texte « code utilisé » + cliché s'il a pu être pris.
            key = "temp_used_single" if entry.get("single_use") else "temp_used"
            notify_home(main, prop, tr(lang, key, who=who_of(main, entry), label=entry.get("label") or "—",
                                       time=time, name=name),
                        image=image, tag=f"nax_entry_{prop[CONF_PROP_ID]}")
        elif prop.get(CONF_PHOTO_NOTIFY, True) and (
            entry.get("photo") or (
                prop.get(CONF_PHOTO_ENABLED)
                and (entry.get("group") != "unknown" or entry.get("night"))
                and not (entry.get("family") and not prop.get(CONF_PHOTO_FAMILY, True))
            )
        ):
            # Cliché joint s'il a réussi ; sinon un texte de repli (pas de caméra, instantané raté).
            notify_home(main, prop, tr(lang, "entry_photo", who=who_of(main, entry), time=time, name=name),
                        image=image, tag=f"nax_entry_{prop[CONF_PROP_ID]}")
    except Exception:  # noqa: BLE001 : une photo ou une notification ratée ne doit jamais bloquer le suivi des accès
        _LOGGER.warning("Entry follow-up failed", exc_info=_LOGGER.isEnabledFor(logging.DEBUG))


# --------------------------------------------------------------------------- vues (cartes, capteurs)
def log_key(lock_id: Any, log_id: Any, pid: str) -> str:
    """Clé de dédoublonnage : empreinte courte, sans identifiant de serrure ni de journal en clair."""
    return hashlib.sha1(f"{lock_id}:{log_id}:{pid}".encode()).hexdigest()[:16]  # noqa: S324 - simple empreinte, pas de secret


def photo_map(main: NukiLocationCoordinator) -> dict[str, str]:
    """``{clé: id de photo}`` : par journal Nuki (voir ``log_key``) et par maison et instant (``pid@instant``)."""
    out: dict[str, str] = {}
    for e in records(main):
        if e.get("photo"):
            out[e["log"]] = e["photo"]
            out[f"{e['pid']}@{e['at']}"] = e["photo"]
    return out


def recent_entries(main: NukiLocationCoordinator, pid: str, limit: int = 30) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for e in reversed(records(main)):
        if e.get("pid") != pid:
            continue
        out.append({k: e.get(k) for k in ("id", "at", "group", "kind", "profile_id", "label", "method", "night", "outside", "temp", "family", "photo")}
                   | {"who": who_of(main, e) if e.get("group") != "unknown" else None, "person": e.get("person")})
        if len(out) >= limit:
            break
    return out
