"""Réglages des fonctions de la maison principale (étapes des options) : formulaires et conversions, sans effet de bord.

Quatre fonctions, un formulaire chacune (+ un pour les notifications) : retour des enfants, verrouillage automatique,
codes temporaires, mode vacances. Les valeurs sont enregistrées dans le logement (jamais de code, jamais de nom Nuki).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # Home Assistant ≥ 2026.9 valide avec probatio (même API) ; « voluptuous » y est un alias
    import probatio as vol
else:
    import voluptuous as vol
from homeassistant.helpers import selector

from .const import (
    CONF_BATTERY_REMIND_DAYS, CONF_BATTERY_WINDOW, CONF_NIGHT_END, CONF_NIGHT_FAMILY, CONF_NIGHT_NOTIFY, CONF_NIGHT_OPEN_MIN,
    CONF_NIGHT_SILENT, CONF_NIGHT_START, CONF_PHOTO_CAMERA, CONF_PHOTO_DELAY, CONF_PHOTO_ENABLED, CONF_PHOTO_FAMILY,
    CONF_PHOTO_NOTIFY, CONF_PHOTO_RETENTION, CONF_PHOTO_SOURCE, CONF_PHOTO_STORAGE, CONF_REPORT_DAY, CONF_REPORT_ENABLED,
    CONF_REPORT_PERSISTENT, CONF_REPORT_TIME, DEFAULT_BATTERY_REMIND_DAYS, DEFAULT_BATTERY_WINDOW, DEFAULT_NIGHT_END,
    DEFAULT_NIGHT_OPEN_MIN, DEFAULT_NIGHT_START, DEFAULT_PHOTO_DELAY, DEFAULT_PHOTO_RETENTION, DEFAULT_REPORT_DAY,
    DEFAULT_REPORT_TIME, PHOTO_RETENTIONS, PHOTO_SOURCES, PHOTO_STORAGES,
    CONF_AUTOLOCK_DELAY, CONF_AUTOLOCK_NOTIFY, CONF_AUTOLOCK_VISITORS, CONF_CHILD_MEMBERS, CONF_CHILD_NOTIFY_HOME,
    CONF_CHILD_NOTIFY_LATE, CONF_NOTIFY_TARGETS, CONF_RETURN_GRACE, CONF_RETURN_SCHEDULE, CONF_RETURN_SKIP,
    CONF_RETURN_WORKDAY, CONF_TEMP_NOTIFY_USE, CONF_VACATION_FAMILY, CONF_VACATION_KEEP, CONF_VACATION_NOTIFY,
    DEFAULT_AUTOLOCK_DELAY, DEFAULT_RETURN_GRACE,
    CONF_CLEANER_AFTER, CONF_CLEANER_BEFORE, CONF_CLEANER_DEFAULT_HOURS, CONF_CLEANER_ENABLED, CONF_CLEANER_MAX_HOURS,
    CONF_CLEANER_NOTIFY, CONF_DOOR_DELAY, CONF_DOOR_NOTIFY, CONF_DOOR_REMIND, CONF_DOOR_REMIND_MAX, CONF_DOOR_SNOOZE,
    CONF_DOOR_STRONG, CONF_DOOR_STRONG_DELAY, CONF_WELCOME_GUESS_NAME, CONF_WELCOME_INSTRUCTIONS, CONF_WELCOME_TEMPLATE,
    CONF_WELCOME_WIFI, DEFAULT_CLEANER_AFTER, DEFAULT_CLEANER_BEFORE, DEFAULT_CLEANER_DEFAULT_HOURS, DEFAULT_CLEANER_MAX_HOURS,
    DEFAULT_DOOR_REMIND, DEFAULT_DOOR_REMIND_MAX, DEFAULT_DOOR_SNOOZE, DEFAULT_DOOR_STRONG_DELAY, WELCOME_TEMPLATE_MAX,
    WELCOME_TEXT_MAX,
)
from .welcome import FIELDS, clean_text, render
from .welcome_texts import DEFAULT_TEMPLATES
from .homecare import DAYS, parse_schedule, schedule_to_dict

# Clés enregistrées par formulaire : toute clé absente de la saisie est retirée (champ vidé = réglage supprimé).
CHILDREN_KEYS = (CONF_CHILD_MEMBERS, CONF_RETURN_SCHEDULE, CONF_RETURN_GRACE, CONF_RETURN_SKIP, CONF_RETURN_WORKDAY,
                 CONF_CHILD_NOTIFY_HOME, CONF_CHILD_NOTIFY_LATE)
AUTOLOCK_KEYS = (CONF_AUTOLOCK_DELAY, CONF_AUTOLOCK_VISITORS, CONF_AUTOLOCK_NOTIFY)
TEMP_KEYS = (CONF_TEMP_NOTIFY_USE,)
VACATION_KEYS = (CONF_VACATION_KEEP, CONF_VACATION_FAMILY, CONF_VACATION_NOTIFY)
NOTIFY_KEYS = (CONF_NOTIFY_TARGETS,)
PHOTO_KEYS = (CONF_PHOTO_ENABLED, CONF_PHOTO_CAMERA, CONF_PHOTO_DELAY, CONF_PHOTO_RETENTION, CONF_PHOTO_SOURCE,
              CONF_PHOTO_STORAGE, CONF_PHOTO_FAMILY, CONF_PHOTO_NOTIFY)
NIGHT_KEYS = (CONF_NIGHT_START, CONF_NIGHT_END, CONF_NIGHT_FAMILY, CONF_NIGHT_SILENT, CONF_NIGHT_OPEN_MIN, CONF_NIGHT_NOTIFY)
REPORT_KEYS = (CONF_REPORT_ENABLED, CONF_REPORT_DAY, CONF_REPORT_TIME, CONF_REPORT_PERSISTENT)
BATTERY_KEYS = (CONF_BATTERY_REMIND_DAYS, CONF_BATTERY_WINDOW)
DOOR_KEYS = (CONF_DOOR_DELAY, CONF_DOOR_REMIND, CONF_DOOR_REMIND_MAX, CONF_DOOR_SNOOZE, CONF_DOOR_STRONG, CONF_DOOR_STRONG_DELAY,
             CONF_DOOR_NOTIFY)
CLEANER_KEYS = (CONF_CLEANER_ENABLED, CONF_CLEANER_AFTER, CONF_CLEANER_BEFORE, CONF_CLEANER_DEFAULT_HOURS, CONF_CLEANER_MAX_HOURS,
                CONF_CLEANER_NOTIFY)
WELCOME_KEYS = (CONF_WELCOME_TEMPLATE, CONF_WELCOME_INSTRUCTIONS, CONF_WELCOME_WIFI, CONF_WELCOME_GUESS_NAME)
CARE_KEYS = (CHILDREN_KEYS + AUTOLOCK_KEYS + TEMP_KEYS + VACATION_KEYS + NOTIFY_KEYS + PHOTO_KEYS + NIGHT_KEYS + REPORT_KEYS
             + BATTERY_KEYS + DOOR_KEYS + CLEANER_KEYS + WELCOME_KEYS)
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


def _hhmm(value: Any, default: str) -> str:
    """``HH:MM`` ou ``HH:MM:SS`` → ``HH:MM:SS`` (format du sélecteur d'heure)."""
    text = str(value or default)
    return text if text.count(":") == 2 else f"{text}:00"


def photo_schema(d: dict[str, Any]) -> vol.Schema:
    """Photo à chaque entrée : désactivée par défaut ; n'importe quelle caméra de Home Assistant."""
    retention = d.get(CONF_PHOTO_RETENTION, DEFAULT_PHOTO_RETENTION)
    return vol.Schema({
        vol.Required(CONF_PHOTO_ENABLED, default=d.get(CONF_PHOTO_ENABLED, False)): bool,
        vol.Optional(CONF_PHOTO_CAMERA, description={"suggested_value": d.get(CONF_PHOTO_CAMERA)}): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="camera")),
        vol.Required(CONF_PHOTO_DELAY, default=d.get(CONF_PHOTO_DELAY, DEFAULT_PHOTO_DELAY)): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=30)),
        vol.Required(CONF_PHOTO_RETENTION, default=str(retention)): selector.SelectSelector(selector.SelectSelectorConfig(
            options=[str(x) for x in PHOTO_RETENTIONS], translation_key="photo_retention", mode=selector.SelectSelectorMode.DROPDOWN)),
        vol.Required(CONF_PHOTO_SOURCE, default=d.get(CONF_PHOTO_SOURCE, "camera")): selector.SelectSelector(
            selector.SelectSelectorConfig(options=list(PHOTO_SOURCES), translation_key="photo_source",
                                          mode=selector.SelectSelectorMode.LIST)),
        vol.Required(CONF_PHOTO_STORAGE, default=d.get(CONF_PHOTO_STORAGE, "config")): selector.SelectSelector(
            selector.SelectSelectorConfig(options=list(PHOTO_STORAGES), translation_key="photo_storage",
                                          mode=selector.SelectSelectorMode.LIST)),
        vol.Required(CONF_PHOTO_FAMILY, default=d.get(CONF_PHOTO_FAMILY, True)): bool,
        vol.Required(CONF_PHOTO_NOTIFY, default=d.get(CONF_PHOTO_NOTIFY, True)): bool,
    })


def photo_to_prop(user_input: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {CONF_PHOTO_ENABLED: bool(user_input.get(CONF_PHOTO_ENABLED, False))}
    if user_input.get(CONF_PHOTO_CAMERA):
        out[CONF_PHOTO_CAMERA] = user_input[CONF_PHOTO_CAMERA]
    out[CONF_PHOTO_DELAY] = int(user_input.get(CONF_PHOTO_DELAY, DEFAULT_PHOTO_DELAY))
    days = int(user_input.get(CONF_PHOTO_RETENTION, DEFAULT_PHOTO_RETENTION))
    out[CONF_PHOTO_RETENTION] = days if days in PHOTO_RETENTIONS else DEFAULT_PHOTO_RETENTION
    out[CONF_PHOTO_SOURCE] = user_input.get(CONF_PHOTO_SOURCE) if user_input.get(CONF_PHOTO_SOURCE) in PHOTO_SOURCES else "camera"
    out[CONF_PHOTO_STORAGE] = user_input.get(CONF_PHOTO_STORAGE) if user_input.get(CONF_PHOTO_STORAGE) in PHOTO_STORAGES else "config"
    out[CONF_PHOTO_FAMILY] = bool(user_input.get(CONF_PHOTO_FAMILY, True))
    out[CONF_PHOTO_NOTIFY] = bool(user_input.get(CONF_PHOTO_NOTIFY, True))
    return out


def night_schema(d: dict[str, Any]) -> vol.Schema:
    return vol.Schema({
        vol.Required(CONF_NIGHT_START, default=_hhmm(d.get(CONF_NIGHT_START), DEFAULT_NIGHT_START)): selector.TimeSelector(),
        vol.Required(CONF_NIGHT_END, default=_hhmm(d.get(CONF_NIGHT_END), DEFAULT_NIGHT_END)): selector.TimeSelector(),
        vol.Required(CONF_NIGHT_OPEN_MIN, default=d.get(CONF_NIGHT_OPEN_MIN, DEFAULT_NIGHT_OPEN_MIN)): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=240)),
        vol.Required(CONF_NIGHT_FAMILY, default=d.get(CONF_NIGHT_FAMILY, False)): bool,
        vol.Optional(CONF_NIGHT_SILENT, description={"suggested_value": d.get(CONF_NIGHT_SILENT) or []}): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="person", multiple=True)),
        vol.Required(CONF_NIGHT_NOTIFY, default=d.get(CONF_NIGHT_NOTIFY, True)): bool,
    })


def night_to_prop(user_input: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {
        CONF_NIGHT_START: str(user_input.get(CONF_NIGHT_START) or DEFAULT_NIGHT_START)[:5],
        CONF_NIGHT_END: str(user_input.get(CONF_NIGHT_END) or DEFAULT_NIGHT_END)[:5],
        CONF_NIGHT_OPEN_MIN: int(user_input.get(CONF_NIGHT_OPEN_MIN, DEFAULT_NIGHT_OPEN_MIN)),
        CONF_NIGHT_FAMILY: bool(user_input.get(CONF_NIGHT_FAMILY, False)),
        CONF_NIGHT_NOTIFY: bool(user_input.get(CONF_NIGHT_NOTIFY, True)),
    }
    silent = [str(x) for x in (user_input.get(CONF_NIGHT_SILENT) or [])]
    if silent:
        out[CONF_NIGHT_SILENT] = silent
    return out


def report_schema(d: dict[str, Any]) -> vol.Schema:
    return vol.Schema({
        vol.Required(CONF_REPORT_ENABLED, default=d.get(CONF_REPORT_ENABLED, False)): bool,
        vol.Required(CONF_REPORT_DAY, default=d.get(CONF_REPORT_DAY, DEFAULT_REPORT_DAY)): selector.SelectSelector(
            selector.SelectSelectorConfig(options=list(DAYS), translation_key="weekday", mode=selector.SelectSelectorMode.DROPDOWN)),
        vol.Required(CONF_REPORT_TIME, default=_hhmm(d.get(CONF_REPORT_TIME), DEFAULT_REPORT_TIME)): selector.TimeSelector(),
        vol.Required(CONF_REPORT_PERSISTENT, default=d.get(CONF_REPORT_PERSISTENT, True)): bool,
    })


def report_to_prop(user_input: dict[str, Any]) -> dict[str, Any]:
    day = user_input.get(CONF_REPORT_DAY)
    return {
        CONF_REPORT_ENABLED: bool(user_input.get(CONF_REPORT_ENABLED, False)),
        CONF_REPORT_DAY: day if day in DAYS else DEFAULT_REPORT_DAY,
        CONF_REPORT_TIME: str(user_input.get(CONF_REPORT_TIME) or DEFAULT_REPORT_TIME)[:5],
        CONF_REPORT_PERSISTENT: bool(user_input.get(CONF_REPORT_PERSISTENT, True)),
    }


def battery_schema(d: dict[str, Any]) -> vol.Schema:
    return vol.Schema({
        vol.Required(CONF_BATTERY_REMIND_DAYS, default=d.get(CONF_BATTERY_REMIND_DAYS, DEFAULT_BATTERY_REMIND_DAYS)): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=60)),
        vol.Required(CONF_BATTERY_WINDOW, default=d.get(CONF_BATTERY_WINDOW, DEFAULT_BATTERY_WINDOW)): vol.All(
            vol.Coerce(int), vol.Range(min=30, max=90)),
    })


def battery_to_prop(user_input: dict[str, Any]) -> dict[str, Any]:
    return {CONF_BATTERY_REMIND_DAYS: int(user_input.get(CONF_BATTERY_REMIND_DAYS, DEFAULT_BATTERY_REMIND_DAYS)),
            CONF_BATTERY_WINDOW: int(user_input.get(CONF_BATTERY_WINDOW, DEFAULT_BATTERY_WINDOW))}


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



# ------------------------------------------------------------------ porte restée ouverte (location et maison principale)
def door_schema(d: dict[str, Any], global_delay: int) -> vol.Schema:
    return vol.Schema({
        vol.Required(CONF_DOOR_DELAY, default=d.get(CONF_DOOR_DELAY, global_delay)): vol.All(vol.Coerce(int), vol.Range(min=1, max=240)),
        vol.Required(CONF_DOOR_REMIND, default=d.get(CONF_DOOR_REMIND, DEFAULT_DOOR_REMIND)): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=240)),
        vol.Required(CONF_DOOR_REMIND_MAX, default=d.get(CONF_DOOR_REMIND_MAX, DEFAULT_DOOR_REMIND_MAX)): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=20)),
        vol.Required(CONF_DOOR_SNOOZE, default=d.get(CONF_DOOR_SNOOZE, DEFAULT_DOOR_SNOOZE)): vol.All(
            vol.Coerce(int), vol.Range(min=5, max=720)),
        vol.Required(CONF_DOOR_STRONG, default=d.get(CONF_DOOR_STRONG, True)): bool,
        vol.Required(CONF_DOOR_STRONG_DELAY, default=d.get(CONF_DOOR_STRONG_DELAY, DEFAULT_DOOR_STRONG_DELAY)): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=60)),
        vol.Required(CONF_DOOR_NOTIFY, default=d.get(CONF_DOOR_NOTIFY, True)): bool,
    })


def door_to_prop(user_input: dict[str, Any]) -> dict[str, Any]:
    return {
        CONF_DOOR_DELAY: int(user_input[CONF_DOOR_DELAY]), CONF_DOOR_REMIND: int(user_input[CONF_DOOR_REMIND]),
        CONF_DOOR_REMIND_MAX: int(user_input[CONF_DOOR_REMIND_MAX]), CONF_DOOR_SNOOZE: int(user_input[CONF_DOOR_SNOOZE]),
        CONF_DOOR_STRONG: bool(user_input[CONF_DOOR_STRONG]), CONF_DOOR_STRONG_DELAY: int(user_input[CONF_DOOR_STRONG_DELAY]),
        CONF_DOOR_NOTIFY: bool(user_input[CONF_DOOR_NOTIFY]),
    }


# ------------------------------------------------------------------ code ménage automatique (locations)
def cleaner_schema(d: dict[str, Any]) -> vol.Schema:
    return vol.Schema({
        vol.Required(CONF_CLEANER_ENABLED, default=d.get(CONF_CLEANER_ENABLED, False)): bool,
        vol.Required(CONF_CLEANER_AFTER, default=d.get(CONF_CLEANER_AFTER, DEFAULT_CLEANER_AFTER)): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=720)),
        vol.Required(CONF_CLEANER_BEFORE, default=d.get(CONF_CLEANER_BEFORE, DEFAULT_CLEANER_BEFORE)): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=720)),
        vol.Required(CONF_CLEANER_DEFAULT_HOURS, default=d.get(CONF_CLEANER_DEFAULT_HOURS, DEFAULT_CLEANER_DEFAULT_HOURS)): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=24)),
        vol.Required(CONF_CLEANER_MAX_HOURS, default=d.get(CONF_CLEANER_MAX_HOURS, DEFAULT_CLEANER_MAX_HOURS)): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=48)),
        vol.Required(CONF_CLEANER_NOTIFY, default=d.get(CONF_CLEANER_NOTIFY, True)): bool,
    })


def cleaner_to_prop(user_input: dict[str, Any]) -> dict[str, Any]:
    return {
        CONF_CLEANER_ENABLED: bool(user_input[CONF_CLEANER_ENABLED]), CONF_CLEANER_AFTER: int(user_input[CONF_CLEANER_AFTER]),
        CONF_CLEANER_BEFORE: int(user_input[CONF_CLEANER_BEFORE]),
        CONF_CLEANER_DEFAULT_HOURS: int(user_input[CONF_CLEANER_DEFAULT_HOURS]),
        CONF_CLEANER_MAX_HOURS: int(user_input[CONF_CLEANER_MAX_HOURS]), CONF_CLEANER_NOTIFY: bool(user_input[CONF_CLEANER_NOTIFY]),
    }


# ------------------------------------------------------------------ message d'accueil prêt (locations)
def welcome_schema(d: dict[str, Any]) -> vol.Schema:
    template = d.get(CONF_WELCOME_TEMPLATE) or DEFAULT_TEMPLATES["fr"]
    return vol.Schema({
        vol.Required(CONF_WELCOME_TEMPLATE, description={"suggested_value": template}): vol.All(
            selector.TextSelector(selector.TextSelectorConfig(multiline=True)), vol.Length(max=WELCOME_TEMPLATE_MAX)),
        vol.Optional(CONF_WELCOME_INSTRUCTIONS, description={"suggested_value": d.get(CONF_WELCOME_INSTRUCTIONS) or ""}): vol.All(
            selector.TextSelector(selector.TextSelectorConfig(multiline=True)), vol.Length(max=WELCOME_TEXT_MAX)),
        vol.Optional(CONF_WELCOME_WIFI, description={"suggested_value": d.get(CONF_WELCOME_WIFI) or ""}): vol.All(
            selector.TextSelector(selector.TextSelectorConfig(multiline=True)), vol.Length(max=WELCOME_TEXT_MAX)),
        vol.Required(CONF_WELCOME_GUESS_NAME, default=d.get(CONF_WELCOME_GUESS_NAME, True)): bool,
    })


def welcome_unknown_fields(template: str) -> list[str]:
    """Marqueurs ``{…}`` du modèle qui ne sont pas reconnus (faute de frappe) : la saisie est refusée."""
    return render(template, dict.fromkeys(FIELDS, ""))[1]


def welcome_to_prop(user_input: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {CONF_WELCOME_GUESS_NAME: bool(user_input.get(CONF_WELCOME_GUESS_NAME, True))}
    for key, limit in ((CONF_WELCOME_TEMPLATE, WELCOME_TEMPLATE_MAX), (CONF_WELCOME_INSTRUCTIONS, WELCOME_TEXT_MAX),
                       (CONF_WELCOME_WIFI, WELCOME_TEXT_MAX)):
        text = clean_text(user_input.get(key), limit)
        if text:
            out[key] = text
    return out


def welcome_fields_text() -> str:
    return ", ".join("{" + k + "}" for k in FIELDS)


def apply(prop: dict[str, Any], keys: tuple[str, ...], values: dict[str, Any]) -> dict[str, Any]:
    """Nouveau logement : les clés du formulaire sont remplacées (absentes de ``values`` = supprimées)."""
    out = {k: v for k, v in prop.items() if k not in keys}
    out.update(values)
    return out
