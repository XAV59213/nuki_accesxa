"""Maison principale (Home Assistant) : vues famille / visiteurs, alertes facultatives, prolongation d'accès.

Branché sur le coordinateur principal ; la logique pure est dans ``household.py``. Aucun code, aucun nom Nuki.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import TrackStates, async_track_state_change_filtered
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CHILD_MEMBERS, CONF_FAMILY_MEMBERS, CONF_HOUSEHOLD_NOTIFY, CONF_LOCKS, CONF_PROP_ID, CONF_PROP_NAME, DOMAIN,
    EVENT_FAMILY_PRESENCE, EVENT_HOUSEHOLD_ALERT, HOUSEHOLD_NOTIFY, RESIDENCE_PRIMARY,
)
from .household import (
    EARLY_VISIT_MIN, EXPECTED_KINDS, build_entry, family_summary, group_entries, group_of, hhmm_to_min, is_outside,
    merge_visits, min_to_hhmm, person_home, person_transition, sched_from_dict, slots_on,
)
from .codes import managed_name
from .messages import tr
from .profiles import expand, profile_to_dict

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator

MISSED_WINDOW = timedelta(hours=3)  # on n'alerte que dans les 3 h qui suivent la fin du créneau
_UNLOCKS = frozenset({"unlock", "unlatch", "lock_n_go", "lock_n_go_unlatch", "opener_open", "fob_used"})


def is_primary(main: NukiLocationCoordinator, prop: dict[str, Any]) -> bool:
    return main.residence_type(prop) == RESIDENCE_PRIMARY


def notify_set(prop: dict[str, Any]) -> set[str]:
    return {x for x in (prop.get(CONF_HOUSEHOLD_NOTIFY) or []) if x in HOUSEHOLD_NOTIFY}


def _dt(value: Any) -> datetime | None:
    return dt_util.parse_datetime(value) if isinstance(value, str) and value else None


def attached_here(main: NukiLocationCoordinator, prop: dict[str, Any], adopt_property_id: str | None, lock_id: str) -> bool:
    """Un accès existant rattaché appartient-il à cette maison ?

    Rattaché explicitement à un logement : celui-là seulement. Sans logement précisé : seulement si la serrure n'est
    utilisée que par cette maison (avec plusieurs maisons sur une même serrure, on ne devine pas).
    """
    if adopt_property_id:
        result: bool = adopt_property_id == prop[CONF_PROP_ID]
        return result
    return len(main.properties_of_lock(lock_id)) == 1


def family_entities(main: NukiLocationCoordinator, prop: dict[str, Any]) -> list[str]:
    """Personnes de la famille : profils Famille, accès existants rattachés à une personne et personnes ajoutées à la main."""
    out: list[str] = []
    for p in main.profiles_of(prop):
        if p.kind == "family":
            out += list(p.members)
    locks = {str(x) for x in prop.get(CONF_LOCKS, [])}
    for aid, rec in main.adoptions.items():
        meta = main._auth_meta(str(aid))
        if rec.get("person") and rec.get("kind") in (None, "family") and meta and meta[0] in locks \
                and attached_here(main, prop, rec.get("property_id"), meta[0]):
            out.append(rec["person"])
    out += [str(x) for x in (prop.get(CONF_FAMILY_MEMBERS) or [])]
    out += [str(x) for x in (prop.get(CONF_CHILD_MEMBERS) or [])]  # les enfants suivis font partie de la famille
    return list(dict.fromkeys(out))


def family_view(main: NukiLocationCoordinator, prop: dict[str, Any]) -> dict[str, Any]:
    persons = []
    for entity in family_entities(main, prop):
        state = main.hass.states.get(entity)
        persons.append({
            "entity": entity, "name": main.person_name(entity) or entity,
            "home": person_home(state.state if state else None),
        })
    return family_summary(persons)


def last_opening(main: NukiLocationCoordinator, prop: dict[str, Any]) -> dict[str, Any] | None:
    """Dernière ouverture par code/empreinte/télécommande : profil, code temporaire ou personne (jamais un code)."""
    pid = prop[CONF_PROP_ID]
    best: tuple[str, dict[str, Any]] | None = None

    def _keep(when: str | None, row: dict[str, Any]) -> None:
        nonlocal best
        if not when:
            return
        if best is None or when > best[0]:
            best = (when, row)

    for it in main.activity_journal(pid, limit=60, include_door=False, include_fob=True, include_imported=True):
        if it.get("channel") not in ("profile", "imported", "fob") or (it.get("action") or "") not in _UNLOCKS:
            continue
        if it.get("channel") in ("imported", "fob") and not attached_here(
                main, prop, ((main.adoptions.get(str(it.get("auth_id"))) or {}).get("property_id")) or it.get("property_id"),
                str(it.get("smartlock_id"))):
            continue  # accès existant rattaché à une autre maison qui partage la serrure
        who = it.get("member_name") or it.get("label") or tr(main.lang, "who_existing")
        _keep(it.get("date"), {"who": who, "kind": it.get("kind"), "group": group_of(it.get("kind")) if it.get("kind") else None,
                               "when": it.get("date"), "method": it.get("method") or it.get("channel")})
    for e in main._stored.get("entries") or []:
        if e.get("pid") != pid:
            continue
        if e.get("group") == "unknown" and not e.get("temp"):
            continue
        who = main.person_name(e.get("person")) or e.get("label") or tr(main.lang, "who_unknown")
        _keep(e.get("at"), {"who": who, "kind": e.get("kind"), "group": e.get("group"),
                            "when": e.get("at"), "method": e.get("method") or ("keypad_code" if e.get("temp") else None)})
    return best[1] if best else None


def managed_auth_id(main: NukiLocationCoordinator, prop: dict[str, Any], kind: str, key: str) -> str | None:
    """Identifiant (pas le code) de l'autorisation Nuki d'un code de profil géré, sur la première serrure qui le porte."""
    name = managed_name(main.prefix, key, kind)
    for lock in prop.get(CONF_LOCKS, []):
        for aid, meta in (main.auth_index.get(str(lock)) or {}).items():
            if meta.get("name") == name:
                return str(aid)
    return None


def _sources(main: NukiLocationCoordinator, prop: dict[str, Any], now: datetime, tz: Any) -> list[dict[str, Any]]:
    """Profils créés, accès existants rattachés à cette maison et personnes ajoutées : arguments de ``build_entry``."""
    pid = prop[CONF_PROP_ID]
    state = (main.data or {}).get(pid)
    views = {v["id"]: v for v in (state.profiles if state else [])}
    key_times: dict[str, list[datetime]] = {}
    for h in main._stored.get("profile_history", []):
        if h.get("property_id") == pid and (t := _dt(h.get("date"))):
            key_times.setdefault(h["key"], []).append(t)
    auth_times: dict[str, list[datetime]] = {}
    for h in main._stored.get("imported_history", []):
        if (t := _dt(h.get("date"))):
            auth_times.setdefault(h["auth_id"], []).append(t)
    out: list[dict[str, Any]] = []
    for p in main.profiles_of(prop):
        sched = None if p.calendar_driven else sched_from_dict(profile_to_dict(p))
        view = views.get(p.id) or {}
        members = {m["key"]: m for m in view.get("members", [])}
        for slot in expand(p):
            m = members.get(slot.key) or {}
            person_state = main.hass.states.get(slot.person) if slot.person else None
            auth_id = managed_auth_id(main, prop, p.kind, slot.key)
            out.append(dict(
                extra={"auth_id": auth_id, "has_code": auth_id is not None, "adopted": False},
                entry_id=f"{p.id}:{slot.key}" if slot.person else p.id, source="profile", kind=p.kind,
                label=(main.person_name(slot.person) if slot.person else None) or p.label,
                person=slot.person, person_name=main.person_name(slot.person) if slot.person else None,
                person_state=person_state.state if person_state else None,
                enabled=p.enabled, status=(m.get("status") if slot.person else view.get("status")) or view.get("status"),
                sched=sched, times=key_times.get(slot.key, []),
                last_pass=_dt(m.get("last_pass") if slot.person else view.get("last_pass")),
            ))
    for r in main.imported_view(pid):
        if not r.get("adopted") or not (r.get("kind") or r.get("person")):
            continue
        if not attached_here(main, prop, r.get("adopt_property_id"), r["lock_id"]):
            continue  # rattaché à une autre maison qui partage la serrure
        person_state = main.hass.states.get(r["person"]) if r.get("person") else None
        out.append(dict(
            extra={"auth_id": r["auth_id"], "has_code": bool(r.get("has_code")), "adopted": True,
                   "category": r.get("category"), "fingerprints": r.get("fingerprints", 0)},
            entry_id=r["id"], source="imported", kind=r.get("kind") or "family",
            label=(r.get("person_name") if r.get("person") else None) or (r["label"] if r.get("named") else tr(main.lang, "who_existing")),
            person=r.get("person"), person_name=r.get("person_name"),
            person_state=person_state.state if person_state else None,
            enabled=bool(r.get("enabled")), status=r.get("status"), sched=sched_from_dict(r),
            times=auth_times.get(r["auth_id"], []), last_pass=_dt(r.get("last_pass")),
        ))
    return out


def household(main: NukiLocationCoordinator, prop: dict[str, Any]) -> dict[str, Any]:
    """Vue complète d'une maison principale : famille, groupes de visiteurs, dernière ouverture."""
    now, tz = dt_util.utcnow(), dt_util.get_default_time_zone()
    entries = [build_entry(now=now, tz=tz, **src) for src in _sources(main, prop, now, tz)]
    family = family_view(main, prop)
    represented = {e["person"] for e in entries if e["person"]}
    for person in family["persons"]:
        if person["entity"] in represented:
            continue
        st = main.hass.states.get(person["entity"])
        entries.append(build_entry(
            entry_id=f"person:{person['entity']}", source="person", kind="family", label=person["name"],
            person=person["entity"], person_name=person["name"], person_state=st.state if st else None,
            enabled=True, status=None, sched=None, times=[], now=now, tz=tz,
        ))
    return {
        "family": family, "groups": group_entries(entries), "last_opening": last_opening(main, prop),
        "notify": sorted(notify_set(prop)), "can_manage": bool(main.manage_existing),
        "missed": sum(1 for e in entries if e["missed"]), "outside_today": sum(e["outside_today"] for e in entries),
    }


def access_plan(main: NukiLocationCoordinator, prop: dict[str, Any], start: datetime, end: datetime) -> dict[str, Any]:
    """Planning des accès sur [start, end[ : créneaux récurrents des profils de cette maison, passages réels, manqués et hors créneau."""
    now, tz = dt_util.utcnow(), dt_util.get_default_time_zone()
    local_now = now.astimezone(tz)
    slots: list[dict[str, Any]] = []
    visits: list[dict[str, Any]] = []
    for src in _sources(main, prop, now, tz):
        sched, kind = src["sched"], src["kind"]
        full_day = sched is not None and len(sched.weekdays) == 7 and sched.t_from == 0 and sched.t_until >= 1439
        base = {"entry_id": src["entry_id"], "kind": kind, "group": group_of(kind), "label": src["label"]}
        day = start.astimezone(tz).date()
        last = (end.astimezone(tz) - timedelta(seconds=1)).date()
        merged = [v.astimezone(tz) for v in sorted(src["times"])]
        while day <= last:
            if src["enabled"] and sched is not None and not full_day:
                for a, b in slots_on(sched, day):
                    over = day < local_now.date() or (day == local_now.date() and local_now.hour * 60 + local_now.minute > b)
                    seen = any(v.date() == day and v.hour * 60 + v.minute >= a - EARLY_VISIT_MIN for v in merged)
                    slots.append({**base, "date": day.isoformat(), "from": min_to_hhmm(a), "until": min_to_hhmm(b),
                                  "missed": bool(kind in EXPECTED_KINDS and over and not seen)})
            day += timedelta(days=1)
        for v in merge_visits(src["times"]):
            if start <= v < end:
                visits.append({**base, "at": v.isoformat(), "date": v.astimezone(tz).date().isoformat(),
                               "outside": is_outside(None if full_day else sched, v, tz)})
    slots.sort(key=lambda x: (x["date"], x["from"], x["label"]))
    visits.sort(key=lambda x: x["at"])
    return {"slots": slots, "visits": visits}


async def async_extend_profile(main: NukiLocationCoordinator, property_id: str, profile_id: str, days: int) -> str:
    """Prolonge de ``days`` jours la date de fin d'un profil (à partir d'aujourd'hui si elle est passée ou absente)."""
    prop = main.prop_by_id(property_id)
    if prop is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
    profile = next((p for p in main.profiles_of(prop) if p.id == profile_id), None)
    if profile is None:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="profile_not_found")
    if profile.calendar_driven:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="invalid_input",
                                 translation_placeholders={"reason": "calendar-driven profile"})
    today = dt_util.now().date()
    new_end = max(profile.date_to or today, today) + timedelta(days=days)
    await main.async_upsert_profile(property_id, {"date_to": new_end.isoformat()}, profile_id)
    return new_end.isoformat()


def note_pass(main: NukiLocationCoordinator, prop: dict[str, Any], profile: Any, when: datetime, who: str) -> bool:
    """Passage d'un code de profil : vrai (et alerte facultative) s'il est hors du créneau prévu."""
    sched = None if profile.calendar_driven else sched_from_dict(profile_to_dict(profile))
    outside = is_outside(sched, when, dt_util.get_default_time_zone())
    if outside:
        main.hass.bus.async_fire(EVENT_HOUSEHOLD_ALERT, {
            "type": "out_of_hours", "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME],
            "profile_id": profile.id, "kind": profile.kind, "label": profile.label, "date": when.isoformat(),
        })
        if "out_of_hours" in notify_set(prop):
            main._notify(tr(main.lang, "out_of_hours", who=who, time=f"{dt_util.as_local(when):%H:%M}", name=prop[CONF_PROP_NAME]))
    return outside


async def async_check_missed(main: NukiLocationCoordinator, now: datetime | None = None) -> None:
    """Visite attendue (créneau du jour terminé, aucun passage) : événement et alerte facultative, une fois par jour."""
    now = now or dt_util.utcnow()
    if not main._stored.get("init"):
        return
    tz = dt_util.get_default_time_zone()
    local = now.astimezone(tz)
    fired: dict[str, str] = main._stored.setdefault("household_fired", {})
    today = local.date().isoformat()
    changed = False
    for key in [k for k, d in fired.items() if d != today]:
        del fired[key]
        changed = True
    for prop in main.properties:
        if not is_primary(main, prop):
            continue
        view = household(main, prop)
        for group in view["groups"]:
            for e in group["entries"]:
                if not e["missed"] or e["kind"] not in EXPECTED_KINDS or not e["slots_today"]:
                    continue
                slot = e["slots_today"][0]
                end = local.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(minutes=hhmm_to_min(slot["until"]))
                key = f"{prop[CONF_PROP_ID]}:{e['id']}"
                if now - end > MISSED_WINDOW or fired.get(key) == today:
                    continue
                fired[key] = today
                changed = True
                main.hass.bus.async_fire(EVENT_HOUSEHOLD_ALERT, {
                    "type": "missed_visit", "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME],
                    "profile_id": e["id"].split(":")[0], "kind": e["kind"], "label": e["label"],
                    "slot_from": slot["from"], "slot_until": slot["until"],
                })
                if "missed_visit" in notify_set(prop):
                    main._notify(tr(main.lang, "missed_visit", who=e["label"], start=slot["from"], end=slot["until"], name=prop[CONF_PROP_NAME]))
    if changed:
        await main.async_save()
        main.async_update_listeners()


@callback
def async_start_family_watch(main: NukiLocationCoordinator) -> None:
    """Suit les entités ``person`` : rafraîchit les entités et annonce les arrivées / départs de la famille."""
    hass: HomeAssistant = main.hass

    @callback
    def _changed(event: Event[EventStateChangedData]) -> None:
        entity = event.data["entity_id"]
        old, new = event.data.get("old_state"), event.data.get("new_state")
        hit = False
        for prop in main.properties:
            if not is_primary(main, prop) or entity not in family_entities(main, prop):
                continue
            hit = True
            trans = person_transition(old.state if old else None, new.state if new else None)
            if trans is None:
                continue
            fam = family_view(main, prop)
            name = main.person_name(entity) or entity
            hass.bus.async_fire(EVENT_FAMILY_PRESENCE, {
                "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME], "person": entity,
                "person_name": name, "state": trans, "count": fam["count"], "someone_home": fam["someone_home"],
            })
            if "family_presence" in notify_set(prop):
                main._notify(tr(main.lang, "family_arrived" if trans == "arrived" else "family_left", who=name, name=prop[CONF_PROP_NAME]))
                if trans == "left" and fam["someone_home"] is False:
                    main._notify(tr(main.lang, "family_empty", name=prop[CONF_PROP_NAME]))
        if hit:
            main.async_update_listeners()

    tracker = async_track_state_change_filtered(hass, TrackStates(False, set(), {"person"}), _changed)
    main.entry.async_on_unload(tracker.async_remove)
