"""Réglages des fonctions de la maison principale (étapes des options) : formulaires et conversions, sans effet de bord.

Quatre fonctions, un formulaire chacune (+ un pour les notifications) : retour des enfants, verrouillage automatique,
codes temporaires, mode vacances. Les valeurs sont enregistrées dans le logement (jamais de code, jamais de nom Nuki).
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.helpers import selector

from .const import (
    CONF_AUTOLOCK_DELAY, CONF_AUTOLOCK_NOTIFY, CONF_AUTOLOCK_VISITORS, CONF_CHILD_MEMBERS, CONF_CHILD_NOTIFY_HOME,
    CONF_CHILD_NOTIFY_LATE, CONF_NOTIFY_TARGETS, CONF_RETURN_GRACE, CONF_RETURN_SCHEDULE, CONF_RETURN_SKIP,
    CONF_RETURN_WORKDAY, CONF_TEMP_NOTIFY_USE, CONF_VACATION_FAMILY, CONF_VACATION_KEEP, CONF_VACATION_NOTIFY,
    DEFAULT_AUTOLOCK_DELAY, DEFAULT_RETURN_GRACE,
)
from .homecare import DAYS, parse_schedule, schedule_to_dict

# Clés enregistrées par formulaire : toute clé absente de la saisie est retirée (champ vidé = réglage supprimé).
CHILDREN_KEYS = (CONF_CHILD_MEMBERS, CONF_RETURN_SCHEDULE, CONF_RETURN_GRACE, CONF_RETURN_SKIP, CONF_RETURN_WORKDAY,
                 CONF_CHILD_NOTIFY_HOME, CONF_CHILD_NOTIFY_LATE)
AUTOLOCK_KEYS = (CONF_AUTOLOCK_DELAY, CONF_AUTOLOCK_VISITORS, CONF_AUTOLOCK_NOTIFY)
TEMP_KEYS = (CONF_TEMP_NOTIFY_USE,)
VACATION_KEYS = (CONF_VACATION_KEEP, CONF_VACATION_FAMILY, CONF_VACATION_NOTIFY)
NOTIFY_KEYS = (CONF_NOTIFY_TARGETS,)
CARE_KEYS = CHILDREN_KEYS + AUTOLOCK_KEYS + TEMP_KEYS + VACATION_KEYS + NOTIFY_KEYS
DAY_FIELDS = {d: f"return_{d}" for d in DAYS}
SKIP_DOMAINS = ["calendar", "binary_sensor", "input_boolean", "schedule", "switch"]


def children_schema(d: dict[str, Any]) -> vol.Schema:
    sched = schedule_to_dict(parse_schedule(d.get(CONF_RETURN_SCHEDULE)))
    fields: dict[Any, Any] = {
        vol.Optional(CONF_CHILD_MEMBERS, description={"suggested_value": d.get(CONF_CHILD_MEMBERS) or []}): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="person", multiple=True)),
    }
    for day, field in DAY_FIELDS.items():
        fields[vol.Optional(field, description={"suggested_value": sched.get(day)})] = selector.TimeSelector()
    fields.update({
        vol.Required(CONF_RETURN_GRACE, default=d.get(CONF_RETURN_GRACE, DEFAULT_RETURN_GRACE)): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=240)),
        vol.Optional(CONF_RETURN_SKIP, description={"suggested_value": d.get(CONF_RETURN_SKIP)}): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=SKIP_DOMAINS)),
        vol.Optional(CONF_RETURN_WORKDAY, description={"suggested_value": d.get(CONF_RETURN_WORKDAY)}): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["binary_sensor", "input_boolean", "schedule", "calendar"])),
        vol.Required(CONF_CHILD_NOTIFY_HOME, default=d.get(CONF_CHILD_NOTIFY_HOME, True)): bool,
        vol.Required(CONF_CHILD_NOTIFY_LATE, default=d.get(CONF_CHILD_NOTIFY_LATE, True)): bool,
    })
    return vol.Schema(fields)


def children_to_prop(user_input: dict[str, Any]) -> dict[str, Any]:
    """Saisie du formulaire → clés du logement (horaires en ``HH:MM``, champs vides ignorés)."""
    out: dict[str, Any] = {}
    members = [str(x) for x in (user_input.get(CONF_CHILD_MEMBERS) or [])]
    if members:
        out[CONF_CHILD_MEMBERS] = members
    raw = {d: str(user_input[f])[:5] for d, f in DAY_FIELDS.items() if user_input.get(f)}
    sched = schedule_to_dict(parse_schedule(raw))
    if sched:
        out[CONF_RETURN_SCHEDULE] = sched
    out[CONF_RETURN_GRACE] = int(user_input.get(CONF_RETURN_GRACE, DEFAULT_RETURN_GRACE))
    for key in (CONF_RETURN_SKIP, CONF_RETURN_WORKDAY):
        if user_input.get(key):
            out[key] = user_input[key]
    out[CONF_CHILD_NOTIFY_HOME] = bool(user_input.get(CONF_CHILD_NOTIFY_HOME, True))
    out[CONF_CHILD_NOTIFY_LATE] = bool(user_input.get(CONF_CHILD_NOTIFY_LATE, True))
    return out


def autolock_schema(d: dict[str, Any]) -> vol.Schema:
    return vol.Schema({
        vol.Required(CONF_AUTOLOCK_DELAY, default=d.get(CONF_AUTOLOCK_DELAY, DEFAULT_AUTOLOCK_DELAY)): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=120)),
        vol.Required(CONF_AUTOLOCK_VISITORS, default=d.get(CONF_AUTOLOCK_VISITORS, True)): bool,
        vol.Required(CONF_AUTOLOCK_NOTIFY, default=d.get(CONF_AUTOLOCK_NOTIFY, True)): bool,
    })


def temp_schema(d: dict[str, Any]) -> vol.Schema:
    return vol.Schema({vol.Required(CONF_TEMP_NOTIFY_USE, default=d.get(CONF_TEMP_NOTIFY_USE, True)): bool})


def vacation_schema(d: dict[str, Any], keep_options: list[dict[str, str]]) -> vol.Schema:
    """``keep_options`` : ``{"id", "label"}`` des profils et accès adoptés ; les identifiants déjà choisis restent proposés."""
    known = {o["id"] for o in keep_options}
    options = [selector.SelectOptionDict(value=o["id"], label=o["label"]) for o in keep_options]
    options += [selector.SelectOptionDict(value=k, label=f"…{k[-4:]}") for k in (d.get(CONF_VACATION_KEEP) or []) if k not in known]
    return vol.Schema({
        vol.Optional(CONF_VACATION_KEEP, description={"suggested_value": d.get(CONF_VACATION_KEEP) or []}): selector.SelectSelector(
            selector.SelectSelectorConfig(options=options, multiple=True, mode=selector.SelectSelectorMode.LIST)),
        vol.Required(CONF_VACATION_FAMILY, default=d.get(CONF_VACATION_FAMILY, False)): bool,
        vol.Required(CONF_VACATION_NOTIFY, default=d.get(CONF_VACATION_NOTIFY, True)): bool,
    })


def notify_schema(d: dict[str, Any], services: list[str]) -> vol.Schema:
    chosen = [str(x) for x in (d.get(CONF_NOTIFY_TARGETS) or [])]
    options = sorted(set(services) | set(chosen))
    return vol.Schema({
        vol.Optional(CONF_NOTIFY_TARGETS, description={"suggested_value": chosen}): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=options, multiple=True, custom_value=True, mode=selector.SelectSelectorMode.DROPDOWN)),
    })


def clean_targets(values: Any) -> list[str]:
    """Garde seulement des services ``notify.<nom>`` bien formés (valeurs libres acceptées par le sélecteur)."""
    out = []
    for v in values or []:
        text = str(v).strip()
        if text.startswith("notify.") and len(text) > 7 and all(c.isalnum() or c == "_" for c in text[7:]):
            out.append(text)
    return list(dict.fromkeys(out))


def apply(prop: dict[str, Any], keys: tuple[str, ...], values: dict[str, Any]) -> dict[str, Any]:
    """Nouveau logement : les clés du formulaire sont remplacées (absentes de ``values`` = supprimées)."""
    out = {k: v for k, v in prop.items() if k not in keys}
    out.update(values)
    return out
