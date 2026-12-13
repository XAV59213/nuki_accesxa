"""Commandes WebSocket pour les cartes Lovelace (aucun PIN, aucun nom de voyageur)."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # Home Assistant ≥ 2026.9 valide avec probatio (même API) ; « voluptuous » y est un alias
    import probatio as vol

    from .coordinator import NukiLocationCoordinator
else:
    import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.util import dt as dt_util

from .authz import auth_status
from .codes import reservation_key
from . import (
    autolock_ha, battery_ha, children_ha, doorwatch_ha, entries_ha, housekeeping_ha, night_ha, photos_ha, report_ha, tempcodes_ha,
    vacation_ha, welcome_ha,
)
from .const import (
    CONF_LOCKS, CONF_PROP_ID, CONF_PROP_NAME, CONF_RETURN_SCHEDULE, CONF_VACATION_KEEP, DOMAIN,
    PROFILE_HISTORY_MAX, RESIDENCE_PRIMARY, RESIDENCE_RENTAL, TEMP_DURATIONS,
)
from .data import NukiConfigEntry
from .cleaning import slots_between as turnover_slots
from .profiles import occurrences
from .household_ha import access_plan
from .status import build_status, error_kind


def _entries(hass: HomeAssistant) -> list[NukiConfigEntry]:
    return [e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED]


def _reveal_allowed(hass: HomeAssistant) -> bool:
    """Vrai si toutes les entrées chargées autorisent l'affichage des codes (le bouton « œil » des cartes)."""
    entries = _entries(hass)
    return bool(entries) and all(e.runtime_data.main.reveal_allowed for e in entries)


def _cleaner_map(main: Any, property_id: str) -> dict[str, dict[str, Any]]:
    """État du code ménage par séjour d'une location (aucun code, aucun nom) ; vide si la fonction est désactivée."""
    prop = next((p for p in main.properties if p[CONF_PROP_ID] == property_id), None)
    if prop is None or main.residence_type(prop) != RESIDENCE_RENTAL:
        return {}
    return {v["stay_key"]: {"state": v["state"], "from": v["from"], "until": v["until"], "skipped": v["skipped"]}
            for v in housekeeping_ha.stay_views(main, prop)}


def _stay(entry: NukiConfigEntry, property_id: str, res: Any, cleaner: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    main = entry.runtime_data.main
    key = reservation_key(property_id, res.uid)
    state = (main.data or {}).get(property_id)
    cmap = _cleaner_map(main, property_id) if cleaner is None else cleaner
    return {
        "cleaner": cmap.get(key),
        "key": key,
        "property_id": property_id,
        "start": res.start.isoformat(),
        "end": res.end.isoformat(),
        "nights": max(1, (res.end.date() - res.start.date()).days),
        "code_status": state.code_status.get(key, "none") if state else "none",
        "actual_arrival": main.real_arrival(property_id, key),
    }


def _stay_ref(entry: NukiConfigEntry, property_id: str, info_res: Any, key: str | None) -> dict[str, Any] | None:
    return _stay(entry, property_id, info_res) if info_res is not None and key else None


def _profiles_of(main: NukiLocationCoordinator, pid: str) -> list[dict[str, Any]]:
    """Vues des profils d'un logement (liste vide avant la première synchronisation)."""
    state = (main.data or {}).get(pid)
    return state.profiles if state is not None else []


def _profile(view: dict[str, Any]) -> dict[str, Any]:
    """Vue d'un profil pour les cartes : ni code, ni nom Nuki."""
    return {k: view[k] for k in (
        "id", "kind", "label", "enabled", "status", "weekdays", "time_from", "time_until",
        "date_from", "date_to", "last_pass", "window", "members", "keep_code", "title_filter",
    )} | {"calendar": bool(view.get("calendar_entity"))}


def _recent(event: dict[str, Any], is_admin: bool) -> dict[str, Any]:
    """Entrée d'activité pour la carte : le nom d'une autorisation existante n'est montré qu'aux administrateurs."""
    return event if is_admin else {**event, "actor_name": None}


def _recent_with_photo(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, main: Any, lock_id: str, event: dict[str, Any],
) -> dict[str, Any]:
    """Entrée d'activité + vignette (lien signé) si une photo a été prise pour cet événement."""
    out = _recent(event, connection.user.is_admin)
    if connection.user.is_admin and event.get("log_id"):
        photos = entries_ha.photo_map(main)
        for prop in main.properties_of_lock(lock_id):
            photo = photos.get(entries_ha.log_key(lock_id, event["log_id"], prop[CONF_PROP_ID]))
            if photo:
                return {**out, "photo_url": _photo_url(hass, connection, photo)}
    return out


def _photo_url(hass: HomeAssistant, connection: websocket_api.ActiveConnection, photo_id: str | None) -> str | None:
    """Lien signé (1 h) vers une photo d'entrée : administrateurs seulement ; jamais une URL permanente."""
    return photos_ha.signed_url(hass, photo_id, 60) if photo_id and connection.user.is_admin else None


def _care(hass: HomeAssistant, main: Any, prop: dict[str, Any], connection: websocket_api.ActiveConnection) -> dict[str, Any]:
    """Fonctions de la maison principale pour les cartes : enfants, verrouillage auto, codes temporaires, vacances.

    Aucun code, aucun nom Nuki. Les libellés (enfants, codes temporaires, accès à garder) sont locaux à Home Assistant ;
    la liste des accès adoptés n'est donnée qu'aux administrateurs.
    """
    is_admin = connection.user.is_admin
    pid = prop[CONF_PROP_ID]
    registry = er.async_get(hass)
    vac = vacation_ha.status(main, prop)
    vac["keep_ids"] = [str(x) for x in (prop.get(CONF_VACATION_KEEP) or [])]
    vac["keep_options"] = vacation_ha.keep_options(main, prop) if is_admin else []
    return {
        "children": children_ha.children_view(main, prop),
        "return_schedule": dict(prop.get(CONF_RETURN_SCHEDULE) or {}),
        "autolock": autolock_ha.status(main, prop),
        "temp_codes": tempcodes_ha.temp_list(main, pid),
        "temp_durations": list(TEMP_DURATIONS),
        "vacation": vac,
        "night": night_ha.status(main, prop),
        "photo": {
            "enabled": photos_ha.enabled(prop), "camera": prop.get("photo_camera") if is_admin else None,
            "retention_days": photos_ha.retention_days(prop), "source": prop.get("photo_source", "camera"),
            "frigate": photos_ha.frigate_detected(hass, prop.get("photo_camera")),
            "storage": prop.get("photo_storage", "config"), "notify": bool(prop.get("photo_notify", True)),
            "warnings": photos_ha.photo_warnings(hass, main, prop) if is_admin else [],
        },
        "report": {**report_ha.status(main, prop), "preview": report_ha.build(main, prop),
                   "last": ((main._stored.get("report") or {}).get(pid) or {}).get("last")},
        "entries": [{**{k: v for k, v in e.items() if k != "photo"}, "photo_url": _photo_url(hass, connection, e.get("photo"))}
                    for e in entries_ha.recent_entries(main, pid, 25)],
        "entities": {
            "auto_lock": registry.async_get_entity_id("switch", DOMAIN, f"{pid}_auto_lock"),
            "vacation": registry.async_get_entity_id("switch", DOMAIN, f"{pid}_vacation_mode"),
            "night_mode": registry.async_get_entity_id("switch", DOMAIN, f"{pid}_night_mode"),
        },
    }


@callback
def async_setup(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_overview)
    websocket_api.async_register_command(hass, ws_stays)
    websocket_api.async_register_command(hass, ws_get_code)
    websocket_api.async_register_command(hass, ws_profile_slots)
    websocket_api.async_register_command(hass, ws_authorizations)
    websocket_api.async_register_command(hass, ws_profile_history)
    websocket_api.async_register_command(hass, ws_status)
    websocket_api.async_register_command(hass, ws_access_plan)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/overview"})
@callback
def ws_overview(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Logements, serrures (état, batterie), séjour en cours/prochain, activité récente."""
    props: list[dict[str, Any]] = []
    locks: dict[str, Any] = {}
    registry = er.async_get(hass)
    webhook: dict[str, Any] | None = None
    for entry in _entries(hass):
        main, lock_coord = entry.runtime_data.main, entry.runtime_data.locks
        for p in main.properties:
            pid = p[CONF_PROP_ID]
            info = main.current_occupancy(pid)
            props.append({
                "id": pid, "name": p[CONF_PROP_NAME], "locks": [str(x) for x in p.get(CONF_LOCKS, [])],
                "current": _stay_ref(entry, pid, info["current"], info["current_key"]),
                "next": _stay_ref(entry, pid, info["next"], info["next_key"]),
                "residence_type": main.residence_type(p),
                "door": doorwatch_ha.status(main, p),
                "cleaner": housekeeping_ha.status(main, p) if main.residence_type(p) != RESIDENCE_PRIMARY else None,
                "welcome": welcome_ha.status(main, p) if main.residence_type(p) != RESIDENCE_PRIMARY else None,
                "entities": {
                    "door_left_open": registry.async_get_entity_id("binary_sensor", DOMAIN, f"{pid}_door_left_open"),
                    "door_ack": registry.async_get_entity_id("button", DOMAIN, f"{pid}_door_ack"),
                    "door_snooze": registry.async_get_entity_id("button", DOMAIN, f"{pid}_door_snooze"),
                    "welcome": registry.async_get_entity_id("button", DOMAIN, f"{pid}_welcome_message"),
                },
                "household": main.household(pid) if main.residence_type(p) == RESIDENCE_PRIMARY else None,
                "location": main.location_of(p),
                "care": _care(hass, main, p, connection) if main.residence_type(p) == RESIDENCE_PRIMARY else None,
                "profiles": [_profile(v) for v in _profiles_of(main, pid)],
                "imported": main.imported_view(pid) if connection.user.is_admin else [],
                "persons": sorted({m["entity"] for v in _profiles_of(main, pid) for m in v["members"] if m["entity"]}),
            })
        for lock_id in main.lock_ids():
            st = (lock_coord.data or {}).get(lock_id)
            summaries = [s.auth_summaries[lock_id] for s in (main.data or {}).values() if lock_id in s.auth_summaries]
            summary = summaries[0] if summaries else None
            opened = main.door_opened_at(lock_id)
            open_minutes = None
            if opened:
                start = dt_util.parse_datetime(opened)
                if start is not None:
                    open_minutes = max(0, int((dt_util.utcnow() - start).total_seconds() // 60))
            locks[lock_id] = {
                "snapshot": st.snapshot if st else {}, "optimistic": bool(st and st.optimistic),
                "door_opened_at": opened, "door_open_minutes": open_minutes,
                "recent": [_recent_with_photo(hass, connection, main, lock_id, e) for e in (st.recent[:15] if st else [])],
                "battery": battery_ha.lock_view(main, lock_id, st.snapshot if st else {}),
                "auths": ({"total": summary["total"], "by_type": summary["by_type"], "managed": summary["managed"],
                           "by_category": summary["by_category"], "existing": summary["existing"],
                           "keypad_codes": summary["keypad_codes"], "limit": main.code_limits(lock_id).limit} if summary else None),
                "lock_entity_enabled": bool(entry.options.get("enable_lock_entity")),
                "opener_actions_enabled": bool(entry.options.get("enable_opener_actions")),
            }
        if main.webhook is not None:
            wh = main.webhook.as_dict()
            webhook = {k: wh[k] for k in ("status", "last_event", "last_feature", "received")}
    connection.send_result(msg["id"], {"properties": props, "locks": locks, "is_admin": connection.user.is_admin,
                                       "webhook": webhook, "reveal_allowed": _reveal_allowed(hass)})


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/stays", vol.Optional("property_id"): str,
    vol.Required("start"): str, vol.Required("end"): str,
})
@callback
def ws_stays(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Séjours chevauchant [start, end[ (tous les logements ou un seul), enrichis (état du code, arrivée réelle)."""
    start, end = dt_util.parse_datetime(msg["start"]), dt_util.parse_datetime(msg["end"])
    if start is None or end is None:
        connection.send_error(msg["id"], "invalid_format", "start/end must be ISO 8601 dates")
        return
    out: list[dict[str, Any]] = []
    for entry in _entries(hass):
        main = entry.runtime_data.main
        for pid, state in (main.data or {}).items():
            if msg.get("property_id") and msg["property_id"] != pid:
                continue
            cmap = _cleaner_map(main, pid)
            out += [{**_stay(entry, pid, r, cmap), "property_name": state.name}
                    for r in state.reservations if r.end > start and r.start < end]
    out.sort(key=lambda s: (s["start"], s["key"]))
    connection.send_result(msg["id"], {"stays": out})


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/get_code", vol.Required("property_id"): str, vol.Required("reservation_key"): str,
})
@callback
def ws_get_code(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Code d'un séjour, uniquement pour un administrateur et à la demande (jamais en attribut)."""
    for entry in _entries(hass):
        main = entry.runtime_data.main
        if any(p[CONF_PROP_ID] == msg["property_id"] for p in main.properties):
            if not main.reveal_allowed:
                connection.send_error(msg["id"], "reveal_disabled", "Code display is disabled in the options")
                return
            code = main.get_code(msg["property_id"], msg["reservation_key"])
            if code is None:
                connection.send_error(msg["id"], "no_code", "No code for this stay")
                return
            connection.send_result(msg["id"], {"code": code})
            return
    connection.send_error(msg["id"], "not_found", "Unknown property")


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/profile_slots", vol.Optional("property_id"): str,
    vol.Required("start"): str, vol.Required("end"): str,
})
@callback
def ws_profile_slots(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Créneaux récurrents des profils d'accès sur [start, end[ pour la carte calendrier."""
    start, end = dt_util.parse_datetime(msg["start"]), dt_util.parse_datetime(msg["end"])
    if start is None or end is None:
        connection.send_error(msg["id"], "invalid_format", "start/end must be ISO 8601 dates")
        return
    out: list[dict[str, Any]] = []
    for entry in _entries(hass):
        main = entry.runtime_data.main
        for prop in main.properties:
            if msg.get("property_id") and msg["property_id"] != prop[CONF_PROP_ID]:
                continue
            tz = dt_util.get_default_time_zone()
            if main.residence_type(prop) == RESIDENCE_RENTAL:  # code ménage par séjour (aucun code ni nom)
                for v in housekeeping_ha.stay_views(main, prop):
                    if not v["from"] or not v["until"] or v["state"] in ("skipped", "too_short", "overlap"):
                        continue
                    begin, finish = dt_util.parse_datetime(v["from"]), dt_util.parse_datetime(v["until"])
                    if begin is None or finish is None or finish <= start or begin >= end:
                        continue
                    for occ in turnover_slots([(begin, finish)], start, end, tz):
                        occ.pop("turnover", None)
                        out.append({**occ, "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME],
                                    "profile_id": f"cleaner:{v['stay_key']}", "kind": "stay_cleaning", "label": "", "cleaner": True,
                                    "state": v["state"], "stay_key": v["stay_key"]})
            for p in main.profiles_of(prop):
                if not p.enabled:
                    continue
                if p.turnover:  # ménage entre séjours : créneaux calculés depuis les réservations
                    for occ in turnover_slots(main.turnover_slots(prop[CONF_PROP_ID]), start, end, tz):
                        out.append({**occ, "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME],
                                    "profile_id": p.id, "kind": p.kind, "label": p.label})
                    continue
                for occ in occurrences(p, start.date(), end.date()):
                    out.append({**occ, "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME],
                                "profile_id": p.id, "kind": p.kind, "label": p.label})
    out.sort(key=lambda o: (o["date"], o["from"], o["profile_id"]))
    connection.send_result(msg["id"], {"slots": out})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/authorizations", vol.Optional("lock_id"): str})
@callback
def ws_authorizations(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Toutes les autorisations d'une serrure (comptes, codes, empreintes, badges), sans aucun code.

    Réservé aux administrateurs : les noms (locaux à Home Assistant) y figurent si l'option est active.
    ``fingerprints`` n'est qu'une propriété d'un code Keypad : l'API Nuki Web n'a pas de ressource « empreinte ».
    """
    now = dt_util.utcnow()
    out: dict[str, Any] = {}
    manage = False
    names = True
    for entry in _entries(hass):
        main = entry.runtime_data.main
        manage = manage or main.manage_existing
        names = names and main.show_auth_names
        users = main.users_view()
        for lock_id in main.lock_ids():
            if msg.get("lock_id") and msg["lock_id"] != lock_id:
                continue
            summary = next((st.auth_summaries[lock_id] for st in (main.data or {}).values() if lock_id in st.auth_summaries), None)
            if summary is None:
                continue
            items = []
            for i in summary["items"]:
                row = {**i, "status": auth_status(i, now)}
                if i.get("category") == "fob":
                    link = main.fob_link(str(i.get("id") or ""))
                    if link:
                        row["profile_id"] = link.get("profile_id")
                        row["profile_label"] = link.get("label")
                items.append(row)
            out[lock_id] = {
                "total": summary["total"], "by_category": summary["by_category"], "by_type": summary["by_type"],
                "managed": summary["managed"], "existing": summary["existing"], "limit": main.code_limits(lock_id).limit,
                "items": items, "users": users, "users_error": main.users_error,
            }
    connection.send_result(msg["id"], {"locks": out, "can_manage_existing": manage, "names_visible": names,
                                       "reveal_allowed": _reveal_allowed(hass)})


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/profile_history",
    vol.Optional("property_id"): str,
    vol.Optional("profile_id"): str,
    vol.Optional("limit", default=100): vol.All(int, vol.Range(min=1, max=200)),
    vol.Optional("include_door", default=True): bool,
    vol.Optional("include_fob", default=True): bool,
})
@callback
def ws_profile_history(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Historique local : passages des profils, porte et télécommandes (sans aucun code)."""
    limit = msg["limit"]
    events: list[dict[str, Any]] = []
    profiles: list[dict[str, Any]] = []
    for entry in _entries(hass):
        main = entry.runtime_data.main
        for prop in main.properties:
            if msg.get("property_id") and msg["property_id"] != prop[CONF_PROP_ID]:
                continue
            for p in main.profiles_of(prop):
                profiles.append({"id": p.id, "label": p.label, "kind": p.kind,
                                 "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME]})
            if connection.user.is_admin:  # libellés des accès existants : administrateurs seulement
                profiles += [{"id": r["id"], "label": r["label"], "kind": r["kind"] or "imported", "imported": True,
                              "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME]}
                             for r in main.imported_view(prop[CONF_PROP_ID])]
        journal = main.activity_journal(
            msg.get("property_id"), profile_id=msg.get("profile_id"), limit=PROFILE_HISTORY_MAX,
            include_door=msg.get("include_door", True), include_fob=msg.get("include_fob", True),
            include_imported=connection.user.is_admin,
        )
        if connection.user.is_admin:  # vignettes : photos prises à l'entrée (liens signés, administrateurs seulement)
            photos = entries_ha.photo_map(main)
            for ev in journal:
                pids = [ev["property_id"]] if ev.get("property_id") else list(ev.get("property_ids") or [])
                photo = next((photos[k] for pid in pids if (k := f"{pid}@{ev.get('date')}") in photos), None)
                if photo:
                    ev["photo_url"] = _photo_url(hass, connection, photo)
        events += journal
    events.sort(key=lambda e: e.get("date") or "", reverse=True)
    connection.send_result(msg["id"], {"events": events[:limit], "profiles": profiles})


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/access_plan", vol.Optional("property_id"): str,
    vol.Required("start"): str, vol.Required("end"): str,
})
@callback
def ws_access_plan(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Planning des accès des maisons principales sur [start, end[ : créneaux, passages réels, manqués et hors créneau."""
    start, end = dt_util.parse_datetime(msg["start"]), dt_util.parse_datetime(msg["end"])
    if start is None or end is None:
        connection.send_error(msg["id"], "invalid_format", "start/end must be ISO 8601 dates")
        return
    out: list[dict[str, Any]] = []
    for entry in _entries(hass):
        main = entry.runtime_data.main
        for prop in main.properties:
            if main.residence_type(prop) != RESIDENCE_PRIMARY or msg.get("property_id", prop[CONF_PROP_ID]) != prop[CONF_PROP_ID]:
                continue
            out.append({"property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME], **access_plan(main, prop, start, end)})
    connection.send_result(msg["id"], {"plans": out})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/status"})
@callback
def ws_status(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Page « Statut » : dernière synchronisation, cadence, appels API, codes contre la limite, webhooks, erreurs, réparations.

    Les détails d'erreur sont réduits à une catégorie ; aucun jeton, code, nom ni URL n'y figure.
    """
    now = dt_util.utcnow()
    registry = ir.async_get(hass)
    entries: list[dict[str, Any]] = []
    for entry in _entries(hass):
        main, lock_coord = entry.runtime_data.main, entry.runtime_data.locks
        locks = []
        for lock_id in main.lock_ids():
            counts = [s.keypad_counts[lock_id] for s in (main.data or {}).values() if lock_id in s.keypad_counts]
            summaries = [s.auth_summaries[lock_id] for s in (main.data or {}).values() if lock_id in s.auth_summaries]
            total = summaries[0]["keypad_codes"] if summaries else (max(counts) if counts else 0)
            managed = summaries[0]["managed"] if summaries else None
            lim = main.code_limits(lock_id)
            locks.append({"id": lock_id, "codes": int(total or 0), "managed": managed,
                          "limit": lim.limit, "soft_limit": lim.soft, "warn": lim.warn,
                          "properties": [p[CONF_PROP_NAME] for p in main.properties_of_lock(lock_id)]})
        errors = [{"property_id": pid, "property_name": st.name, "kind": error_kind(st.last_error)}
                  for pid, st in (main.data or {}).items() if st.last_error]
        issues = []
        prefix = f"{entry.entry_id}_"
        for (domain, issue_id), issue in registry.issues.items():
            if domain != DOMAIN or not issue_id.startswith(prefix) or issue.dismissed_version:
                continue
            placeholders = issue.translation_placeholders or {}
            issues.append({"id": issue_id[len(prefix):], "key": issue.translation_key, "fixable": bool(issue.is_fixable),
                           "severity": str(getattr(issue.severity, "value", issue.severity)),
                           "property": placeholders.get("property")})
        webhook = None
        if main.webhook is not None:
            wh = main.webhook.as_dict()
            webhook = {k: wh[k] for k in ("status", "last_event", "received", "rejected")}
        entries.append(build_status(
            now, last_sync_main=main.last_sync, last_sync_locks=lock_coord.last_sync,
            interval_main_s=int((main.update_interval or timedelta(0)).total_seconds()),
            interval_locks_s=int((lock_coord.update_interval or timedelta(0)).total_seconds()),
            api=main.api.stats.snapshot(now), locks=locks, webhook=webhook, pending=main.pending_count(),
            errors=errors, issues=issues,
            update_ok=bool(main.last_update_success and lock_coord.last_update_success),
        ))
    connection.send_result(msg["id"], {"entries": entries, "is_admin": connection.user.is_admin})
