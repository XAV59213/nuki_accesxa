"""Notifications de la maison principale : cibles configurables et boutons d'action (applis mobiles).

Jamais de code, jamais de nom de personne envoyé à Nuki ; le texte reste local à Home Assistant.
Les actions interactives utilisent des identifiants ``NAX|<opération>|<maison>|<argument>`` : un événement
``mobile_app_notification_action`` qui ne les respecte pas est ignoré.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .const import (
    ACTION_PREFIX, CONF_NOTIFY_SERVICE, CONF_NOTIFY_TARGETS, MOBILE_ACTION_EVENT, RESIDENCE_PRIMARY, TEMP_DURATIONS,
)
from .messages import tr

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator

_LOGGER = logging.getLogger(__name__)


def is_companion(hass: HomeAssistant, service: str) -> bool:
    """Vrai si la cible est une appli compagnon, même après un renommage (ex. ``notify.iphone_papa``)."""
    _, _, name = service.partition(".")
    if name.startswith("mobile_app_"):
        return True
    from homeassistant.helpers import entity_registry as er
    ent = er.async_get(hass).async_get(service if service.startswith("notify.") else f"notify.{name}")
    return bool(ent and ent.platform == "mobile_app")


def targets_of(main: NukiLocationCoordinator, prop: dict[str, Any]) -> list[str]:
    """Services ``notify.*`` de la maison ; à défaut, le service global de l'intégration."""
    own = [str(x) for x in (prop.get(CONF_NOTIFY_TARGETS) or []) if isinstance(x, str) and x.startswith("notify.") and "." in x]
    if own:
        return list(dict.fromkeys(own))
    glob = main.entry.options.get(CONF_NOTIFY_SERVICE)
    return [glob] if isinstance(glob, str) and "." in glob else []


def action_id(op: str, property_id: str, arg: str = "") -> str:
    return f"{ACTION_PREFIX}{op}|{property_id}|{arg}"


def actions(lang: str, *items: tuple[str, str, str, str]) -> list[dict[str, str]]:
    """Boutons : ``(opération, maison, argument, clé du texte)`` → ``{"action", "title"}`` (champs de l'appli mobile)."""
    out = []
    for op, pid, arg, key in items:
        title = tr(lang, key, duration=_duration_label(lang, arg), minutes=arg)
        out.append({"action": action_id(op, pid, arg), "title": title})
    return out


def _duration_label(lang: str, minutes: str) -> str:
    try:
        n = int(minutes)
    except ValueError:
        return minutes
    return f"{n // 60} h" if n % 60 == 0 and n >= 60 else f"{n} min"


def notify_home(
    main: NukiLocationCoordinator, prop: dict[str, Any], message: str, *, buttons: list[dict[str, str]] | None = None,
    tag: str | None = None, image: str | None = None, critical: bool = False, title: str | None = None,
) -> None:
    """Envoie ``message`` aux cibles de la maison ; boutons, image et alerte critique : services ``mobile_app_*`` seulement.

    ``image`` est un chemin Home Assistant signé et à durée courte (jamais une URL publique) ; ``critical`` demande
    une alerte prioritaire (iOS : alerte critique ; Android : canal d'alarme, remise immédiate).
    """
    hass = main.hass
    for service in targets_of(main, prop):
        domain, _, name = service.partition(".")
        payload: dict[str, Any] = {"title": title or "Nuki Accès XA", "message": message}
        # L'image est toujours jointe (groupe, service renommé, appli) : sans cela, un
        # ``notify.iphone_papa`` (appli mobile dont l'entité n'est plus mobile_app_*)
        # partait en texte seul, sans cliché.
        mobile = is_companion(hass, service)
        if image or (mobile and (buttons or tag or critical)):
            data: dict[str, Any] = {}
            if image:
                data["image"] = image
                data["attachment"] = {"url": image, "content-type": "jpeg"}
            if mobile:
                if buttons:
                    data["actions"] = buttons
                if tag:
                    data["tag"] = tag
                if critical:
                    data["push"] = {"interruption-level": "critical", "sound": {"name": "default", "critical": 1, "volume": 1.0}}
                    data["ttl"] = 0
                    data["priority"] = "high"
                    data["channel"] = "alarm_stream"
            payload["data"] = data
        hass.async_create_task(_call(hass, domain, name, payload))


async def _call(hass: HomeAssistant, domain: str, name: str, payload: dict[str, Any]) -> None:
    try:
        await hass.services.async_call(domain, name, payload)
    except HomeAssistantError:
        _LOGGER.warning("Notification service %s.%s failed", domain, name)


@callback
def async_start_actions(main: NukiLocationCoordinator) -> None:
    """Écoute les boutons des notifications interactives (``mobile_app_notification_action``)."""
    hass = main.hass

    async def _handle(event: Event) -> None:
        raw = event.data.get("action")
        if not isinstance(raw, str) or not raw.startswith(ACTION_PREFIX):
            return
        parts = raw[len(ACTION_PREFIX):].split("|")
        if len(parts) < 3:
            return
        op, pid, arg = parts[0], parts[1], parts[2]
        prop = main.prop_by_id(pid)
        if prop is None:
            return
        from . import autolock_ha, children_ha, doorwatch_ha, tempcodes_ha  # import local : évite un cycle au chargement

        try:
            if op in ("door_ack", "door_snooze"):  # porte restée ouverte : location comme maison principale
                snooze = int(arg) if op == "door_snooze" and arg.isdigit() else None
                await doorwatch_ha.async_acknowledge(main, pid, snooze_minutes=snooze)
                return
            if main.residence_type(prop) != RESIDENCE_PRIMARY:
                return
            if op in ("ack", "home") and arg:
                person = children_ha.person_by_slug(prop, arg)
                if person:
                    await (children_ha.async_ack if op == "ack" else children_ha.async_mark_home)(main, pid, person)
            elif op == "temp" and arg.isdigit() and int(arg) in TEMP_DURATIONS.values():
                await tempcodes_ha.async_create(main, pid, int(arg), label="", single_use=False, source="notification")
            elif op == "lock":
                await autolock_ha.async_lock_now(main, pid)
            elif op == "autolock_off":
                await autolock_ha.async_set_enabled(main, pid, False)
        except HomeAssistantError:
            _LOGGER.warning("Notification action %s failed", op)

    main.entry.async_on_unload(hass.bus.async_listen(MOBILE_ACTION_EVENT, _handle))
