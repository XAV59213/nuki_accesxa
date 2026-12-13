"""Hygiène de configuration : serrures partagées entre logements et entités orphelines.

Module pur (sans Home Assistant) pour rester testable.
"""

from __future__ import annotations

import re
from typing import Any
from collections.abc import Iterable

# Identifiants uniques des entités liées à un logement : ``<id_logement>_<suffixe>``.
_PROPERTY_UID = re.compile(
    r"^(?!lock_)(?P<pid>.+?)_(?:occupied|calendar|occupancy|next_arrival|actual_arrival|current_stay"
    r"|family_presence|someone_home|last_opened_by|last_opened_at|access_plan|auto_lock|vacation_mode|night_mode|weekly_report|entries_week|temp_codes"
    r"|door_left_open|door_last_opening|door_ack|door_snooze|cleaning_code_active|next_cleaning|welcome_message"
    r"|member_[a-z0-9_]+|child_[a-z0-9_]+"
    r"|\d+_keypad_codes|profile_(?P<prof>[0-9a-f]{8})_(?:status|enabled))$"
)
# Entités liées à une serrure : ``lock_<id_serrure>_<suffixe>``.
_LOCK_UID = re.compile(r"^lock_(?P<lock>\d+)_")


def shared_locks(
    properties: Iterable[dict[str, Any]], selected: Iterable[Any], *, exclude_id: str | None = None,
) -> dict[str, list[str]]:
    """Serrures sélectionnées déjà utilisées par un autre logement : ``{id_serrure: [noms des logements]}``."""
    chosen = {str(x) for x in selected}
    found: dict[str, list[str]] = {}
    for prop in properties:
        if exclude_id is not None and prop.get("id") == exclude_id:
            continue
        for lock in prop.get("smartlock_ids", []) or []:
            if str(lock) in chosen:
                found.setdefault(str(lock), []).append(str(prop.get("name", prop.get("id", ""))))
    return found


def stale_unique_ids(
    unique_ids: Iterable[str], property_ids: set[str], lock_ids: set[str],
) -> list[str]:
    """Identifiants uniques à retirer du registre : logement ou serrure qui n'existent plus dans la configuration."""
    stale: list[str] = []
    for uid in unique_ids:
        match = _PROPERTY_UID.match(uid or "")
        if match and match.group("pid") not in property_ids:
            stale.append(uid)
            continue
        match = _LOCK_UID.match(uid or "")
        if match and match.group("lock") not in lock_ids:
            stale.append(uid)
    return stale


# Entités d'une serrure qui n'existent que si la serrure est rattachée à un logement (autorisations, prévisions de batterie).
_ATTACHED_ONLY = re.compile(
    r"^lock_(?P<lock>\d+)_(?:authorizations|auth_.+|assist_summary|door_opened_at|battery_days_left|battery_replace_date"
    r"|imported_.+|fob_.+)$")


def detached_lock_unique_ids(unique_ids: Iterable[str], attached: set[str]) -> list[str]:
    """Entités d'une serrure qui ne dépendent d'un logement et dont la serrure n'est (ou n'est plus) dans aucun logement."""
    stale: list[str] = []
    for uid in unique_ids:
        match = _ATTACHED_ONLY.match(uid or "")
        if match and match.group("lock") not in attached:
            stale.append(uid)
    return stale


# Entités propres au type de logement : ``<id_logement>_<suffixe>`` (location) ou ``<id_logement>_<suffixe>`` (principale).
RENTAL_ONLY: tuple[str, ...] = (
    "occupied", "calendar", "occupancy", "next_arrival", "actual_arrival", "current_stay", "cleaning_code_active", "next_cleaning",
    "welcome_message")
PRIMARY_ONLY: tuple[str, ...] = (
    "family_presence", "someone_home", "last_opened_by", "last_opened_at", "access_plan", "auto_lock", "vacation_mode", "night_mode", "weekly_report", "entries_week",
    "temp_codes")


def mode_stale_unique_ids(unique_ids: Iterable[str], residences: dict[str, str]) -> list[str]:
    """Entités à retirer du registre selon le type de chaque logement (``{id: "primary" | "rental"}``).

    Une résidence principale n'a ni séjours ni occupation voyageur ; une location n'a pas de présence familiale.
    """
    stale: list[str] = []
    for uid in unique_ids:
        for pid, kind in residences.items():
            if not (uid or "").startswith(f"{pid}_"):
                continue
            suffix = uid[len(pid) + 1:]
            if kind == "primary" and suffix in RENTAL_ONLY:
                stale.append(uid)
            elif kind != "primary" and (suffix in PRIMARY_ONLY or suffix.startswith(("member_", "child_"))):
                stale.append(uid)
    return stale


def device_is_current(
    identifiers: Iterable[tuple[str, str]], domain: str, entry_id: str, property_ids: set[str], lock_ids: set[str],
) -> bool:
    """Vrai si l'appareil correspond encore à la configuration : logement, serrure ou compte de cette entrée."""
    for dom, ident in identifiers:
        if dom != domain:
            continue
        if ident in property_ids or ident == f"account_{entry_id}":
            return True
        if ident.startswith("lock_") and ident[len("lock_"):] in lock_ids:
            return True
    return False


def apply_calendar_fix(
    properties: Iterable[dict[str, Any]], property_id: str, entities: list[str], urls: list[str],
) -> list[dict[str, Any]]:
    """Remplace les sources de calendrier d'un logement (réparation « calendrier injoignable »).

    Lève ``ValueError`` si aucune source n'est fournie ou si le logement n'existe plus.
    """
    entities = [e for e in entities if e]
    urls = [u.strip() for u in urls if u and u.strip()]
    if not entities and not urls:
        raise ValueError("no_source")
    result: list[dict[str, Any]] = []
    found = False
    for prop in properties:
        if prop.get("id") == property_id:
            found = True
            prop = {**prop, "calendar_entities": entities, "ical_urls": urls}
        result.append(prop)
    if not found:
        raise ValueError("unknown_property")
    return result
