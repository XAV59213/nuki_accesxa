"""Maison principale : retour des enfants (événement, notification, alerte de retard, capteurs).

Un retour est détecté par un passage de la personne (code Keypad d'un profil, empreinte, télécommande ou appli d'un
accès adopté et rattaché à elle) ; à défaut, par l'arrivée de son entité ``person`` à la maison. Les horaires attendus
sont communs aux enfants de la maison (limite assumée). Aucun code, aucun nom Nuki.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import Event, EventStateChangedData, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import TrackStates, async_track_state_change_filtered
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CHILD_MEMBERS, CONF_CHILD_NOTIFY_HOME, CONF_CHILD_NOTIFY_LATE, CONF_PROP_ID, CONF_PROP_NAME, CONF_RETURN_GRACE,
    CONF_RETURN_SCHEDULE, CONF_RETURN_SKIP, CONF_RETURN_WORKDAY, DEFAULT_RETURN_GRACE, DOMAIN, EVENT_CHILD_HOME,
    EVENT_CHILD_LATE, RESIDENCE_PRIMARY,
)
from .homecare import child_day_status, counts_as_return, parse_schedule
from .household import person_home, person_transition
from .messages import tr
from .notify_ha import actions, notify_home

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator

STALE_AFTER = timedelta(hours=3)  # un passage plus ancien est enregistré mais n'est plus annoncé
_METHODS = ("keypad_code", "fingerprint", "fob", "app", "badge", "presence", "manual", "unknown")


def slug_of(person: str) -> str:
    return person.split(".", 1)[-1]


def child_entities(prop: dict[str, Any]) -> list[str]:
    return list(dict.fromkeys(str(x) for x in (prop.get(CONF_CHILD_MEMBERS) or []) if str(x).startswith("person.")))


def person_by_slug(prop: dict[str, Any], slug: str) -> str | None:
    return next((p for p in child_entities(prop) if slug_of(p) == slug), None)


def _record(main: NukiLocationCoordinator, pid: str, person: str, today: str) -> dict[str, Any]:
    """Enregistrement persistant d'un enfant ; les champs « du jour » sont remis à zéro à minuit."""
    rec = main._stored.setdefault("children", {}).setdefault(pid, {}).setdefault(slug_of(person), {})
    if rec.get("day") != today:
        rec.update({"day": today, "returned_at": None, "method": None, "alerted": False, "acked": False})
    result: dict[str, Any] = rec
    return result


def skipped_today(main: NukiLocationCoordinator, prop: dict[str, Any]) -> bool:
    """Jour sans retour attendu : entité « ignorer » active, ou entité « jour travaillé » inactive."""
    skip = prop.get(CONF_RETURN_SKIP)
    if skip and (st := main.hass.states.get(skip)) and st.state == "on":
        return True
    work = prop.get(CONF_RETURN_WORKDAY)
    return bool(work and (st := main.hass.states.get(work)) and st.state == "off")


def _grace(prop: dict[str, Any]) -> int:
    try:
        return max(0, int(prop.get(CONF_RETURN_GRACE, DEFAULT_RETURN_GRACE)))
    except (TypeError, ValueError):
        return DEFAULT_RETURN_GRACE


def child_view(main: NukiLocationCoordinator, prop: dict[str, Any], person: str, now: datetime | None = None) -> dict[str, Any]:
    """Vue d'un enfant : état du jour, heure prévue, retour, dernier retour. Aucun code."""
    now = now or dt_util.utcnow()
    local = dt_util.as_local(now)
    rec = _record(main, prop[CONF_PROP_ID], person, local.date().isoformat())
    st = child_day_status(
        now_local=local, schedule=parse_schedule(prop.get(CONF_RETURN_SCHEDULE)), grace_min=_grace(prop),
        skipped=skipped_today(main, prop), returned_today=bool(rec.get("returned_at")), acked=bool(rec.get("acked")),
        alerted=bool(rec.get("alerted")),
    )
    state = main.hass.states.get(person)
    return {
        "entity": person, "slug": slug_of(person), "name": main.person_name(person) or person,
        "state": st["state"], "expected": st["expected"], "returned_today": bool(rec.get("returned_at")),
        "returned_at": rec.get("returned_at"), "method": rec.get("method"),
        "last_return": rec.get("last_return"), "last_method": rec.get("last_method"),
        "home": person_home(state.state if state else None), "alerted": bool(rec.get("alerted")),
    }


def children_view(main: NukiLocationCoordinator, prop: dict[str, Any]) -> list[dict[str, Any]]:
    now = dt_util.utcnow()
    return [child_view(main, prop, p, now) for p in child_entities(prop)]


async def async_note_return(
    main: NukiLocationCoordinator, prop: dict[str, Any], person: str, when: datetime, method: str, *, force: bool = False,
) -> bool:
    """Enregistre un retour (passage, présence ou saisie manuelle). Vrai si c'est le premier retour du jour."""
    if person not in child_entities(prop):
        return False
    pid = prop[CONF_PROP_ID]
    local = dt_util.as_local(when)
    now_local = dt_util.as_local(dt_util.utcnow())
    schedule = parse_schedule(prop.get(CONF_RETURN_SCHEDULE))
    if not force and not counts_as_return(local, schedule):
        return False  # départ du matin ou passage trop tôt : ce n'est pas un retour
    method = method if method in _METHODS else "unknown"
    rec = _record(main, pid, person, now_local.date().isoformat())
    iso = when.isoformat()
    if not rec.get("last_return") or str(rec["last_return"]) < iso:
        rec["last_return"], rec["last_method"] = iso, method
    first = False
    if local.date() == now_local.date() and not rec.get("returned_at"):
        was_late = bool(rec.get("alerted"))
        rec.update({"returned_at": iso, "method": method})
        first = True
        name = main.person_name(person) or person
        payload = {
            "property_id": pid, "property_name": prop[CONF_PROP_NAME], "person": person, "person_name": name,
            "method": method, "date": iso, "late": was_late,
        }
        main.hass.bus.async_fire(EVENT_CHILD_HOME, payload)
        stale = dt_util.utcnow() - when > STALE_AFTER
        if prop.get(CONF_CHILD_NOTIFY_HOME, True) and not stale:
            key = "child_home_presence" if method == "presence" else ("child_home_late" if was_late else "child_home")
            notify_home(main, prop, tr(main.lang, key, who=name, name=prop[CONF_PROP_NAME], time=f"{local:%H:%M}"),
                        tag=f"nax_child_{pid}_{slug_of(person)}")
    await main.async_save()
    main.async_update_listeners()
    return first


async def async_pass(
    main: NukiLocationCoordinator, prop: dict[str, Any], person: str | None, when: datetime, method: str,
) -> None:
    """Passage d'une personne rattachée à un accès : retour si c'est un enfant de cette maison."""
    if person and person in child_entities(prop):
        await async_note_return(main, prop, person, when, method)


async def async_mark_home(main: NukiLocationCoordinator, property_id: str, person: str) -> None:
    prop = main.prop_by_id(property_id)
    if prop is None or person not in child_entities(prop):
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_child")
    await async_note_return(main, prop, person, dt_util.utcnow(), "manual", force=True)


async def async_ack(main: NukiLocationCoordinator, property_id: str, person: str) -> None:
    """« J'ai vu » : l'alerte de retard est prise en compte (aucune nouvelle alerte aujourd'hui)."""
    prop = main.prop_by_id(property_id)
    if prop is None or person not in child_entities(prop):
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_child")
    _record(main, property_id, person, dt_util.as_local(dt_util.utcnow()).date().isoformat())["acked"] = True
    await main.async_save()
    main.async_update_listeners()


async def async_check_children(main: NukiLocationCoordinator, now: datetime | None = None) -> None:
    """Chaque minute : alerte « pas encore rentré » (une fois par jour) ; la présence tient lieu de repli."""
    now = now or dt_util.utcnow()
    if not main._stored.get("init"):
        return
    for prop in main.properties:
        if main.residence_type(prop) != RESIDENCE_PRIMARY or not child_entities(prop):
            continue
        for person in child_entities(prop):
            view = child_view(main, prop, person, now)
            if view["state"] == "late" and view["home"] and not view["returned_today"]:
                await async_note_return(main, prop, person, now, "presence", force=True)  # rentré sans passage détecté
                continue
            if view["state"] != "late":
                continue
            local = dt_util.as_local(now)
            status = child_day_status(
                now_local=local, schedule=parse_schedule(prop.get(CONF_RETURN_SCHEDULE)), grace_min=_grace(prop),
                skipped=skipped_today(main, prop), returned_today=False, acked=False,
                alerted=bool(view["alerted"]))
            if not status["alert_due"]:
                continue
            rec = _record(main, prop[CONF_PROP_ID], person, local.date().isoformat())
            rec["alerted"] = True
            await main.async_save()
            main.hass.bus.async_fire(EVENT_CHILD_LATE, {
                "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME], "person": person,
                "person_name": view["name"], "expected": view["expected"],
            })
            if prop.get(CONF_CHILD_NOTIFY_LATE, True):
                notify_home(
                    main, prop,
                    tr(main.lang, "child_late", who=view["name"], name=prop[CONF_PROP_NAME], expected=view["expected"]),
                    buttons=actions(
                        main.lang, ("ack", prop[CONF_PROP_ID], slug_of(person), "act_ack"),
                        ("home", prop[CONF_PROP_ID], slug_of(person), "act_mark_home")),
                    tag=f"nax_child_{prop[CONF_PROP_ID]}_{slug_of(person)}")
            main.async_update_listeners()


@callback
def async_start_children_watch(main: NukiLocationCoordinator) -> None:
    """Repli par présence : l'arrivée de l'entité ``person`` d'un enfant compte comme retour si aucun passage n'est vu."""

    @callback
    def _changed(event: Event[EventStateChangedData]) -> None:
        entity = event.data["entity_id"]
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if person_transition(old.state if old else None, new.state if new else None) != "arrived":
            return
        for prop in main.properties:
            if main.residence_type(prop) == RESIDENCE_PRIMARY and entity in child_entities(prop):
                main.hass.async_create_task(async_note_return(main, prop, entity, dt_util.utcnow(), "presence"))

    tracker = async_track_state_change_filtered(main.hass, TrackStates(False, set(), {"person"}), _changed)
    main.entry.async_on_unload(tracker.async_remove)
