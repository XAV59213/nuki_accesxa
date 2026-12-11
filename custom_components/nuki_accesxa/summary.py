"""Phrases courtes pour Assist / la voix (module pur, sans dépendance Home Assistant).

Aucun code, aucun nom : état de la serrure, occupation, nombre d'accès par catégorie.
Langues : français, anglais, allemand, italien, néerlandais (repli : anglais).
"""

from __future__ import annotations

from typing import Any

LANGS = ("fr", "en", "de", "it", "nl")

_LS = {
    "fr": {"locked": "verrouillée", "unlocked": "déverrouillée", "unlatched": "ouverte", "unlocking": "en cours de déverrouillage",
           "locking": "en cours de verrouillage", "motor_blocked": "bloquée", "uncalibrated": "non calibrée"},
    "en": {"locked": "locked", "unlocked": "unlocked", "unlatched": "open", "unlocking": "unlocking",
           "locking": "locking", "motor_blocked": "blocked", "uncalibrated": "not calibrated"},
    "de": {"locked": "verriegelt", "unlocked": "entriegelt", "unlatched": "offen", "unlocking": "wird entriegelt",
           "locking": "wird verriegelt", "motor_blocked": "blockiert", "uncalibrated": "nicht kalibriert"},
    "it": {"locked": "bloccata", "unlocked": "sbloccata", "unlatched": "aperta", "unlocking": "sblocco in corso",
           "locking": "blocco in corso", "motor_blocked": "bloccata dal motore", "uncalibrated": "non calibrata"},
    "nl": {"locked": "vergrendeld", "unlocked": "ontgrendeld", "unlatched": "open", "unlocking": "wordt ontgrendeld",
           "locking": "wordt vergrendeld", "motor_blocked": "motor geblokkeerd", "uncalibrated": "niet gekalibreerd"},
}
_DOOR = {
    "fr": {"closed": "porte fermée", "opened": "porte ouverte"},
    "en": {"closed": "door closed", "opened": "door open"},
    "de": {"closed": "Tür geschlossen", "opened": "Tür offen"},
    "it": {"closed": "porta chiusa", "opened": "porta aperta"},
    "nl": {"closed": "deur dicht", "opened": "deur open"},
}
# Gabarits : {ls} état de la serrure, {door} état de la porte, {battery} libellé « batterie ».
_HEAD = {
    "fr": ("Serrure {ls}", "Serrure d'état inconnu", "batterie", "batterie critique", "Serrure hors ligne.", "Batterie du Keypad critique."),
    "en": ("Lock {ls}", "Lock state unknown", "battery", "battery critical", "Lock offline.", "Keypad battery critical."),
    "de": ("Schloss {ls}", "Schlosszustand unbekannt", "Batterie", "Batterie kritisch", "Schloss offline.", "Keypad-Batterie kritisch."),
    "it": ("Serratura {ls}", "Stato della serratura sconosciuto", "batteria", "batteria critica", "Serratura offline.",
           "Batteria del Keypad critica."),
    "nl": ("Slot {ls}", "Slotstatus onbekend", "batterij", "batterij kritiek", "Slot offline.", "Keypad-batterij kritiek."),
}
_OCC = {
    "fr": {"occupied": "Logement occupé.", "vacant": "Logement vide.", "arrival_today": "Arrivée aujourd'hui.",
           "departure_today": "Départ aujourd'hui."},
    "en": {"occupied": "Property occupied.", "vacant": "Property vacant.", "arrival_today": "Arrival today.",
           "departure_today": "Departure today."},
    "de": {"occupied": "Unterkunft belegt.", "vacant": "Unterkunft frei.", "arrival_today": "Anreise heute.",
           "departure_today": "Abreise heute."},
    "it": {"occupied": "Alloggio occupato.", "vacant": "Alloggio libero.", "arrival_today": "Arrivo oggi.",
           "departure_today": "Partenza oggi."},
    "nl": {"occupied": "Accommodatie bezet.", "vacant": "Accommodatie vrij.", "arrival_today": "Aankomst vandaag.",
           "departure_today": "Vertrek vandaag."},
}
_COUNTS = {
    "fr": {"app": ("compte de l'appli", "comptes de l'appli"), "keypad_code": ("code Keypad", "codes Keypad"),
           "fingerprint": ("empreinte", "empreintes")},
    "en": {"app": ("app account", "app accounts"), "keypad_code": ("Keypad code", "Keypad codes"),
           "fingerprint": ("fingerprint", "fingerprints")},
    "de": {"app": ("App-Konto", "App-Konten"), "keypad_code": ("Keypad-Code", "Keypad-Codes"),
           "fingerprint": ("Fingerabdruck", "Fingerabdrücke")},
    "it": {"app": ("account dell'app", "account dell'app"), "keypad_code": ("codice Keypad", "codici Keypad"),
           "fingerprint": ("impronta digitale", "impronte digitali")},
    "nl": {"app": ("app-account", "app-accounts"), "keypad_code": ("Keypad-code", "Keypad-codes"),
           "fingerprint": ("vingerafdruk", "vingerafdrukken")},
}


def _plural(lang: str, n: int, forms: tuple[str, str]) -> str:
    one, many = forms
    # français et anglais (comportement historique) : 0 et 1 au singulier ; allemand, italien et néerlandais : seul 1 au singulier
    singular = n <= 1 if lang in ("fr", "en") else n == 1
    return f"{n} {one if singular else many}"


def lock_sentence(lang: str, snapshot: dict[str, Any], occupancy: str | None, counts: dict[str, int] | None) -> str:
    """Ex. « Serrure verrouillée, porte fermée, batterie 82 %. Logement occupé. 5 comptes de l'appli, 6 codes Keypad. »"""
    lang = lang if lang in LANGS else "en"
    head_tpl, unknown, battery, critical, offline, keypad_critical = _HEAD[lang]
    ls = _LS[lang].get(snapshot.get("lock_state") or "", None)
    parts: list[str] = []
    head = head_tpl.format(ls=ls) if ls else unknown
    door = _DOOR[lang].get(snapshot.get("door_state") or "")
    if door:
        head += f", {door}"
    pct = snapshot.get("battery_pct")
    if pct is not None:
        head += f", {battery} {pct} %"
    if snapshot.get("battery_critical"):
        head += f" ({critical})"
    parts.append(head + ".")
    if snapshot.get("online") is False:
        parts.append(offline)
    if snapshot.get("keypad_paired") and snapshot.get("keypad_battery_critical"):
        parts.append(keypad_critical)
    occ = _OCC[lang].get(occupancy or "")
    if occ:
        parts.append(occ)
    if counts:
        bits = [_plural(lang, counts.get(key, 0), _COUNTS[lang][key]) for key in ("app", "keypad_code", "fingerprint")]
        parts.append(", ".join(bits) + ".")
    return " ".join(parts)
