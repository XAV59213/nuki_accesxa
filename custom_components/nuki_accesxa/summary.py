"""Phrases courtes pour Assist / la voix (module pur, sans dépendance Home Assistant).

Aucun code, aucun nom : état de la serrure, occupation, nombre d'accès par catégorie.
"""

from __future__ import annotations

from typing import Any

_LS = {
    "fr": {"locked": "verrouillée", "unlocked": "déverrouillée", "unlatched": "ouverte", "unlocking": "en cours de déverrouillage",
           "locking": "en cours de verrouillage", "motor_blocked": "bloquée", "uncalibrated": "non calibrée"},
    "en": {"locked": "locked", "unlocked": "unlocked", "unlatched": "open", "unlocking": "unlocking",
           "locking": "locking", "motor_blocked": "blocked", "uncalibrated": "not calibrated"},
}
_DOOR = {
    "fr": {"closed": "porte fermée", "opened": "porte ouverte"},
    "en": {"closed": "door closed", "opened": "door open"},
}


def _plural(lang: str, n: int, fr: tuple[str, str], en: tuple[str, str]) -> str:
    one, many = fr if lang == "fr" else en
    return f"{n} {one if n <= 1 else many}"


def lock_sentence(lang: str, snapshot: dict[str, Any], occupancy: str | None, counts: dict[str, int] | None) -> str:
    """Ex. « Serrure verrouillée, porte fermée, batterie 82 %. Logement occupé. 5 comptes de l'appli, 6 codes Keypad. »"""
    fr = lang == "fr"
    ls = _LS["fr" if fr else "en"].get(snapshot.get("lock_state") or "", None)
    parts: list[str] = []
    head = (f"Serrure {ls}" if fr else f"Lock {ls}") if ls else ("Serrure d'état inconnu" if fr else "Lock state unknown")
    door = _DOOR["fr" if fr else "en"].get(snapshot.get("door_state") or "")
    if door:
        head += f", {door}"
    pct = snapshot.get("battery_pct")
    if pct is not None:
        head += f", {'batterie' if fr else 'battery'} {pct} %"
    if snapshot.get("battery_critical"):
        head += " (" + ("batterie critique" if fr else "battery critical") + ")"
    parts.append(head + ".")
    if snapshot.get("online") is False:
        parts.append("Serrure hors ligne." if fr else "Lock offline.")
    if snapshot.get("keypad_paired") and snapshot.get("keypad_battery_critical"):
        parts.append("Batterie du Keypad critique." if fr else "Keypad battery critical.")
    occ = {
        "fr": {"occupied": "Logement occupé.", "vacant": "Logement vide.", "arrival_today": "Arrivée aujourd'hui.",
               "departure_today": "Départ aujourd'hui."},
        "en": {"occupied": "Property occupied.", "vacant": "Property vacant.", "arrival_today": "Arrival today.",
               "departure_today": "Departure today."},
    }["fr" if fr else "en"].get(occupancy or "")
    if occ:
        parts.append(occ)
    if counts:
        bits = [
            _plural(lang, counts.get("app", 0), ("compte de l'appli", "comptes de l'appli"), ("app account", "app accounts")),
            _plural(lang, counts.get("keypad_code", 0), ("code Keypad", "codes Keypad"), ("Keypad code", "Keypad codes")),
            _plural(lang, counts.get("fingerprint", 0), ("empreinte", "empreintes"), ("fingerprint", "fingerprints")),
        ]
        parts.append(", ".join(bits) + ".")
    return " ".join(parts)
