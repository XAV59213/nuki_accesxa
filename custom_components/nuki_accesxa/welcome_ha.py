"""Message d'accueil prêt (locations) : rendu d'un modèle pour un séjour, réponse de service et notification persistante.

* Rien n'est jamais envoyé au voyageur : le message est **rendu** pour l'administrateur, qui le copie / l'envoie lui-même.
* Le code n'est inclus que si l'administrateur connecté le demande explicitement (``include_code``, comme ``reveal_code``) :
  appel refusé sans utilisateur administrateur ni si l'option « afficher les codes » est désactivée. Le message contenant le
  code n'est ni un état, ni un attribut, ni un événement, ni une ligne de journal, ni une notification persistante.
* La notification persistante (facultative, créée seulement pour un appel d'administrateur) ne contient **jamais** le code.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.components import persistent_notification
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .codes import reservation_key
from .const import (
    CONF_ADDRESS, CONF_IGNORE_PATTERNS, CONF_PROP_ID, CONF_PROP_NAME, CONF_WELCOME_GUESS_NAME, CONF_WELCOME_INSTRUCTIONS,
    CONF_WELCOME_TEMPLATE, CONF_WELCOME_WIFI, DEFAULT_IGNORE_PATTERNS, DOMAIN, RESIDENCE_RENTAL,
)
from .welcome import clean_text, first_name, fmt_date, fmt_time, has_code_field, lang_of, render
from .welcome_texts import CODE_MASK, CODE_MISSING, DEFAULT_TEMPLATES, FALLBACK_NAME

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator


def _error(key: str, **placeholders: str) -> HomeAssistantError:
    return HomeAssistantError(translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders)


def configured(prop: dict[str, Any]) -> bool:
    return bool(clean_text(prop.get(CONF_WELCOME_TEMPLATE), 2000) or prop.get(CONF_WELCOME_INSTRUCTIONS) or prop.get(CONF_WELCOME_WIFI))


def status(main: NukiLocationCoordinator, prop: dict[str, Any]) -> dict[str, Any]:
    """Vue exposable (cartes) : configuré ou non et présence d'un séjour ; jamais le texte du modèle ni le Wi-Fi."""
    info = main.current_occupancy(prop[CONF_PROP_ID])
    return {"configured": configured(prop), "has_template": bool(clean_text(prop.get(CONF_WELCOME_TEMPLATE), 2000)),
            "has_stay": bool(info["current"] or info["next"]), "reveal_allowed": main.reveal_allowed}


def _pick_stay(main: NukiLocationCoordinator, pid: str, stay_key: str | None) -> tuple[Any, str]:
    state = (main.data or {}).get(pid)
    stays = list(state.reservations) if state else []
    if stay_key:
        res = next((r for r in stays if reservation_key(pid, r.uid) == stay_key), None)
        if res is None:
            raise _error("welcome_unknown_stay")
        return res, stay_key
    info = main.current_occupancy(pid)
    res = info["current"] or info["next"]
    if res is None:
        raise _error("welcome_no_stay")
    return res, str(info["current_key"] if info["current"] else info["next_key"])


async def async_render(
    main: NukiLocationCoordinator, pid: str, stay_key: str | None = None, *, include_code: bool = False,
    guest_name: str | None = None, language: str | None = None, notify: bool = True, caller_admin: bool = False,
) -> dict[str, Any]:
    """Rend le message d'accueil d'un séjour (courant ou prochain par défaut). Aucun envoi."""
    prop = main.prop_by_id(pid)
    if prop is None:
        raise _error("unknown_property")
    if main.residence_type(prop) != RESIDENCE_RENTAL:
        raise _error("welcome_not_rental")
    if include_code:
        if not caller_admin:
            raise _error("admin_required")
        if not main.reveal_allowed:
            raise _error("reveal_disabled")
    res, key = _pick_stay(main, pid, stay_key)
    lang = lang_of(language or main.lang)
    tz = dt_util.get_default_time_zone()
    start, end = res.start.astimezone(tz), res.end.astimezone(tz)
    name = clean_text(guest_name, 40)
    if not name and prop.get(CONF_WELCOME_GUESS_NAME, True):
        name = first_name(res.summary, tuple(prop.get(CONF_IGNORE_PATTERNS) or DEFAULT_IGNORE_PATTERNS)) or ""
    code = main.get_code(pid, key) if include_code else None
    template = clean_text(prop.get(CONF_WELCOME_TEMPLATE), 2000) or DEFAULT_TEMPLATES[lang]
    values = {
        "prenom": name or FALLBACK_NAME[lang], "logement": prop[CONF_PROP_NAME],
        "arrivee_date": fmt_date(lang, start), "arrivee_heure": fmt_time(lang, start),
        "depart_date": fmt_date(lang, end), "depart_heure": fmt_time(lang, end),
        "nuits": str(max(1, (end.date() - start.date()).days)), "adresse": clean_text(prop.get(CONF_ADDRESS), 300),
        "instructions": clean_text(prop.get(CONF_WELCOME_INSTRUCTIONS)), "wifi": clean_text(prop.get(CONF_WELCOME_WIFI)),
        "code": str(code) if code is not None else (CODE_MISSING[lang] if include_code else CODE_MASK[lang]),
    }
    message, unknown = render(template, values)
    notified = False
    if notify and caller_admin:
        safe, _ = render(template, {**values, "code": CODE_MASK[lang]})  # la notification persistante n'a jamais le code
        persistent_notification.async_create(
            main.hass, safe, title=prop[CONF_PROP_NAME], notification_id=f"{DOMAIN}_welcome_{pid}_{key}")
        notified = True
    return {
        "property_id": pid, "reservation_key": key, "language": lang, "message": message,
        "code_included": bool(include_code and code is not None), "code_requested": bool(include_code),
        "template_has_code": has_code_field(template), "unknown_placeholders": unknown, "notified": notified,
        "arrival": start.isoformat(), "departure": end.isoformat(),
    }
