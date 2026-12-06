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
        "family_arrived": "{who} est arrivé(e) à {name}.",
        "family_left": "{who} est parti(e) de {name}.",
        "family_empty": "Plus personne à la maison ({name}).",
        "out_of_hours": "{who} : passage à {time} hors du créneau prévu ({name}).",
        "missed_visit": "Visite non constatée : {who} était attendu(e) de {start} à {end} ({name}).",
        "who_existing": "Accès existant",
        "type_effects_primary": (
            "Les entités de séjours (Arrivée réelle, Prochaine arrivée, Réservations, Séjour en cours, Occupation et Occupé) "
            "seront retirées ; vous obtiendrez la présence de la famille, la dernière ouverture et la vue des visiteurs. "
            "Le calendrier et l'URL iCal sont conservés (inutilisés) pour pouvoir revenir en arrière. "
            "{guests} Les profils d'accès et les accès existants ne changent pas."),
        "type_effects_rental": (
            "Les entités de présence de la famille seront retirées ; vous obtiendrez les séjours, l'occupation voyageur et "
            "les codes par réservation. Ajoutez ensuite un calendrier ou une URL iCal (Options → Rattacher un calendrier). "
            "Les profils d'accès et les accès existants ne changent pas."),
        "type_rental": "Location (séjours de voyageurs)",
        "type_primary": "Maison principale (famille et visiteurs)",
        "type_guests": "{count} code(s) de séjour géré(s) seront supprimés au prochain cycle.",
        "type_no_guests": "Aucun code de séjour géré n'est en cours.",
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
        "model_home_primary": "Maison principale",
        "model_home_rental": "Location",
        "model_account": "Compte Nuki Web",
        "model_lock_smartlock_1_2": "Smart Lock (1re / 2e gén.)",
        "model_lock_smartlock_3_4": "Smart Lock (3e / 4e gén.)",
        "model_lock_smartlock_5": "Smart Lock (5e gén.)",
        "model_lock_smartlock_5_go": "Smart Lock Go (5e gén.)",
        "model_lock_smartlock_5_pro": "Smart Lock Pro (5e gén.)",
        "model_lock_smartlock_5_ultra": "Smart Lock Ultra (5e gén.)",
        "model_lock_opener": "Nuki Opener",
        "model_lock_box": "Nuki Bridge",
        "model_lock_smartdoor": "Nuki Smart Door (porte connectée)",
        "child_home": "{who} est rentré(e) à {name} ({time}).",
        "child_home_late": "{who} est rentré(e) à {name} ({time}), après l'alerte de retard.",
        "child_home_presence": "{who} est arrivé(e) à {name} ({time}, d'après sa présence).",
        "child_late": "{who} n'est pas encore rentré(e) à {name} (retour prévu à {expected}).",
        "act_ack": "J'ai vu",
        "act_mark_home": "Marquer rentré(e)",
        "act_temp": "Créer un code {duration}",
        "act_lock_now": "Verrouiller maintenant",
        "act_autolock_off": "Désactiver le verrouillage auto",
        "auto_locked": "{name} : verrouillée automatiquement, plus personne à la maison.",
        "auto_door_open": "{name} : plus personne à la maison mais la porte est restée ouverte, je ne verrouille pas.",
        "auto_visitor": "{name} : plus personne de la famille, mais une personne de passage est sans doute encore là (estimation) : pas de verrouillage.",
        "auto_failed": "{name} : le verrouillage automatique a échoué (erreur Nuki).",
        "temp_created": "Code temporaire créé pour {name} ({label}), valable jusqu'à {until}. Affichez-le dans la carte.",
        "temp_used": "Code temporaire « {label} » utilisé à {time} ({name}).",
        "temp_used_single": "Code temporaire « {label} » utilisé à {time} ({name}) : usage unique, il est supprimé.",
        "vacation_started": "{name} : mode vacances activé, {count} accès suspendus.",
        "vacation_ended": "{name} : mode vacances terminé, les accès sont rétablis.",
        "vacation_waiting": "{name} : {count} accès existants attendent (garde-fou : {limit} modifications par heure).",
        "vacation_skipped": "{name} : {count} accès existants non suspendus (option « gérer les accès existants » désactivée).",
    },
    "en": {
        "real_arrival": "Actual arrival detected at {name}.",
        "code_created": "Keypad code created for {name} (stay starting {date}).",
        "profile_pass": "{who}: passage at {time} ({name}).",
        "profile_pass_member": "Access {name}: passage recorded at {time}.",
        "family_arrived": "{who} arrived at {name}.",
        "family_left": "{who} left {name}.",
        "family_empty": "Nobody is home any more ({name}).",
        "out_of_hours": "{who}: passage at {time} outside the planned slot ({name}).",
        "missed_visit": "No visit seen: {who} was expected from {start} to {end} ({name}).",
        "who_existing": "Existing access",
        "type_effects_primary": (
            "The stay entities (Actual arrival, Next arrival, Reservations, Current stay, Occupancy and Occupied) "
            "will be removed; you get family presence, the last opening and the visitors view instead. "
            "The calendar and the iCal URL are kept (unused) so you can switch back. "
            "{guests} Access profiles and existing access are unchanged."),
        "type_effects_rental": (
            "The family presence entities will be removed; you get stays, guest occupancy and per-reservation codes. "
            "Then add a calendar or an iCal URL (Options → Attach a calendar). "
            "Access profiles and existing access are unchanged."),
        "type_rental": "Rental (guest stays)",
        "type_primary": "Primary home (family and visitors)",
        "type_guests": "{count} managed stay code(s) will be deleted on the next cycle.",
        "type_no_guests": "No managed stay code is active.",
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
        "model_home_primary": "Primary home",
        "model_home_rental": "Rental",
        "model_account": "Nuki Web account",
        "model_lock_smartlock_1_2": "Smart Lock (1st / 2nd gen)",
        "model_lock_smartlock_3_4": "Smart Lock (3rd / 4th gen)",
        "model_lock_smartlock_5": "Smart Lock (5th gen)",
        "model_lock_smartlock_5_go": "Smart Lock Go (5th gen)",
        "model_lock_smartlock_5_pro": "Smart Lock Pro (5th gen)",
        "model_lock_smartlock_5_ultra": "Smart Lock Ultra (5th gen)",
        "model_lock_opener": "Nuki Opener",
        "model_lock_box": "Nuki Bridge",
        "model_lock_smartdoor": "Nuki Smart Door",
        "child_home": "{who} is home at {name} ({time}).",
        "child_home_late": "{who} came home at {name} ({time}), after the late alert.",
        "child_home_presence": "{who} arrived at {name} ({time}, based on presence).",
        "child_late": "{who} is not home yet at {name} (expected back at {expected}).",
        "act_ack": "Got it",
        "act_mark_home": "Mark as home",
        "act_temp": "Create a {duration} code",
        "act_lock_now": "Lock now",
        "act_autolock_off": "Turn auto-lock off",
        "auto_locked": "{name}: locked automatically, nobody is home.",
        "auto_door_open": "{name}: nobody is home but the door was left open, not locking.",
        "auto_visitor": "{name}: no family left, but a visitor is probably still inside (estimate): not locking.",
        "auto_failed": "{name}: automatic locking failed (Nuki error).",
        "temp_created": "Temporary code created for {name} ({label}), valid until {until}. Show it in the card.",
        "temp_used": "Temporary code \"{label}\" used at {time} ({name}).",
        "temp_used_single": "Temporary code \"{label}\" used at {time} ({name}): single use, it is being deleted.",
        "vacation_started": "{name}: vacation mode on, {count} accesses suspended.",
        "vacation_ended": "{name}: vacation mode over, accesses restored.",
        "vacation_waiting": "{name}: {count} existing accesses are waiting (guard: {limit} changes per hour).",
        "vacation_skipped": "{name}: {count} existing accesses not suspended (\"manage existing accesses\" option is off).",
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
