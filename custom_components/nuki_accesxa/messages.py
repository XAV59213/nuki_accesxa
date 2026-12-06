"""Textes des notifications envoyées par l'intégration (français / anglais), module pur.

La langue suit celle de Home Assistant (``hass.config.language``) ; tout ce qui n'est pas français retombe sur
l'anglais. Les noms de logement, de profil et de personne sont insérés tels quels (données locales).
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

PRODUCT = "Nuki Accès XA"

MESSAGES: dict[str, dict[str, str]] = {
    "fr": {
        "real_arrival": "Arrivée réelle détectée au logement {name}.",
        "code_created": "Code Keypad créé pour {name} (séjour du {date}).",
        "profile_pass": "{who} : passage à {time} ({name}).",
        "profile_pass_member": "Accès {name} : passage enregistré à {time}.",
        "door_left_open": "Porte ouverte depuis {minutes} min sur la serrure …{lock}.",
        "door_locked_open": "Porte ouverte alors que la serrure …{lock} est verrouillée.",
        "arrival": "Arrivée au logement {name}.",
        "departure": "Départ du logement {name}.",
        "unmanaged": "Nouvelle autorisation ({category}) détectée sur la serrure …{lock}, créée hors de Nuki Accès XA.",
        "unmanaged_persistent": "Nouvelle autorisation ({category}) sur la serrure …{lock}, créée hors de Nuki Accès XA.",
        "invalid_attempts": "{count} tentatives d'accès refusées sur la serrure …{lock} en {minutes} min.",
        "stay": "Séjour",
        "preview_item": "• {start} → {end} ({nights} nuit(s))",
        "preview_none": "Aucun séjour à venir dans cette source.",
        "preview_more": "… et {more} autre(s)",
        "no_keypad": "pas de Keypad",
        "ref": "Réf. {key}",
        "cat_app": "compte de l'appli", "cat_keypad_code": "code Keypad", "cat_fob": "télécommande",
        "cat_badge": "badge NFC", "cat_other": "autre", "cat_fingerprint": "empreinte",
    },
    "en": {
        "real_arrival": "Actual arrival detected at {name}.",
        "code_created": "Keypad code created for {name} (stay starting {date}).",
        "profile_pass": "{who}: passage at {time} ({name}).",
        "profile_pass_member": "Access {name}: passage recorded at {time}.",
        "door_left_open": "Door open for {minutes} min on lock …{lock}.",
        "door_locked_open": "Door opened while lock …{lock} is locked.",
        "arrival": "Arrival at {name}.",
        "departure": "Departure from {name}.",
        "unmanaged": "New authorization ({category}) detected on lock …{lock}, created outside Nuki Accès XA.",
        "unmanaged_persistent": "New authorization ({category}) on lock …{lock}, created outside Nuki Accès XA.",
        "invalid_attempts": "{count} refused access attempts on lock …{lock} within {minutes} min.",
        "stay": "Stay",
        "preview_item": "• {start} → {end} ({nights} night(s))",
        "preview_none": "No upcoming stay in this source.",
        "preview_more": "… and {more} more",
        "no_keypad": "no Keypad",
        "ref": "Ref. {key}",
        "cat_app": "app account", "cat_keypad_code": "Keypad code", "cat_fob": "fob",
        "cat_badge": "NFC badge", "cat_other": "other", "cat_fingerprint": "fingerprint",
    },
}


def norm_lang(lang: Any) -> str:
    return "fr" if str(lang or "").lower().startswith("fr") else "en"


def tr(lang: Any, msg_id: str, /, **kwargs: Any) -> str:
    """Texte traduit ; une clé inconnue retourne la clé (jamais d'exception dans une notification).

    ``msg_id`` est positionnel seulement : un champ ``{key}`` (référence du séjour) peut donc être passé en argument nommé.
    """
    text = MESSAGES[norm_lang(lang)].get(msg_id) or MESSAGES["en"].get(msg_id)
    if text is None:
        return msg_id
    try:
        return text.format(**kwargs)
    except (KeyError, IndexError):
        return text


def category_label(lang: Any, category: str) -> str:
    return MESSAGES[norm_lang(lang)].get(f"cat_{category}") or category


def short_date(lang: Any, value: date | datetime) -> str:
    """``20/12`` en français, ``12/20`` → ``20 Dec`` en anglais (mois en lettres : pas d'ambiguïté jour/mois)."""
    if norm_lang(lang) == "fr":
        return f"{value:%d/%m}"
    return f"{value.day} {value:%b}"
