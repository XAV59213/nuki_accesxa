"""Profils « importés » : autorisations déjà présentes chez Nuki, présentées comme des profils (module pur).

Un profil importé n'est **jamais** créé, renommé ni supprimé dans Nuki par l'intégration : c'est une
vue locale d'une autorisation existante (code Keypad type 13 avec ses empreintes, compte de l'appli,
télécommande, badge NFC). L'« adoption » (type de profil, personne HA) reste dans le stockage local de
Home Assistant. Aucun PIN n'est jamais manipulé ici.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from .authz import AuthzError

IMPORTED_PREFIX = "ext:"
# Libellés de repli (sans nom visible) ; la carte les traduit, la valeur sert aux noms d'entités.
CATEGORY_FALLBACK = {
    "keypad_code": "Keypad code", "app": "App account", "fob": "Fob", "badge": "NFC badge", "other": "Access",
}
# Ordre d'affichage : codes Keypad (avec empreintes), badges, télécommandes, comptes de l'appli.
CATEGORY_ORDER = ("keypad_code", "badge", "fob", "app", "other")
DEDUP_SECONDS = 120


def imported_id(auth_id: Any) -> str:
    return f"{IMPORTED_PREFIX}{auth_id}"


def is_imported_id(profile_id: Any) -> bool:
    return isinstance(profile_id, str) and profile_id.startswith(IMPORTED_PREFIX)


def auth_id_of(profile_id: str) -> str:
    return profile_id[len(IMPORTED_PREFIX):] if is_imported_id(profile_id) else profile_id


def normalize_adoption(kind: str | None, person: str | None, property_id: str | None, kinds: tuple[str, ...]) -> dict[str, Any] | None:
    """Valide une adoption. Retourne ``None`` pour « libérer » (ni type ni personne)."""
    kind = (kind or "").strip() or None
    person = (person or "").strip() or None
    if kind is None and person is None:
        return None
    if kind is not None and kind not in kinds:
        raise AuthzError(f"unknown profile kind: {kind}")
    if person is not None and not person.startswith("person."):
        raise AuthzError("person must be a person.* entity")
    rec: dict[str, Any] = {"kind": kind, "person": person}
    if property_id:
        rec["property_id"] = property_id
    return rec


def protected_ids(adoptions: dict[str, Any]) -> set[str]:
    """Identifiants d'autorisations adoptées : jamais supprimées par une rotation."""
    return {str(k) for k in adoptions}


def drop_protected(deletes: list[Any], protected: set[str]) -> list[Any]:
    """Retire d'un plan de suppressions toute autorisation adoptée (ceinture et bretelles)."""
    return [d for d in deletes if str(getattr(d, "auth_id", "")) not in protected]


def _fallback_label(category: str, index: int) -> str:
    return f"{CATEGORY_FALLBACK.get(category, CATEGORY_FALLBACK['other'])} {index}"


def build_imported(
    items_by_lock: dict[str, list[dict[str, Any]]], adoptions: dict[str, Any], *,
    stats: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Vues « profil » des autorisations existantes (non gérées) d'un ensemble de serrures.

    ``items_by_lock`` : éléments de ``summarize_auths`` (sans PIN). Le nom n'y figure que si
    l'option « afficher les noms » est active ; sinon un libellé générique est utilisé.
    """
    stats = stats or {}
    counters: dict[str, int] = {}
    rows: list[dict[str, Any]] = []
    for lock_id, items in items_by_lock.items():
        for item in items:
            if item.get("managed") or not item.get("id"):
                continue
            aid = str(item["id"])
            cat = item.get("category") or "other"
            counters[cat] = counters.get(cat, 0) + 1
            adopt = adoptions.get(aid) or {}
            st = stats.get(aid) or {}
            names = item.get("fingerprint_names")
            rows.append({
                "id": imported_id(aid), "auth_id": aid, "lock_id": str(lock_id), "imported": True,
                "category": cat, "type": item.get("type"),
                "label": item.get("name") or _fallback_label(cat, counters[cat]),
                "named": bool(item.get("name")),
                "kind": adopt.get("kind"), "person": adopt.get("person"),
                "adopted": aid in adoptions, "adopt_property_id": adopt.get("property_id"),
                "enabled": bool(item.get("enabled")), "status": item.get("status"),
                "has_code": bool(item.get("has_code")),
                "fingerprints": int(item.get("fingerprints") or 0),
                "fingerprint_names": list(names) if names else [],
                "weekdays": item.get("weekdays") or ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
                "time_from": item.get("time_from") or "00:00", "time_until": item.get("time_until") or "23:59",
                "date_from": item.get("allowed_from"), "date_to": item.get("allowed_until"),
                "last_pass": st.get("last_pass") or item.get("last_active"),
                "passes": int(st.get("passes") or 0),
                "lock_count": item.get("lock_count"), "remote_allowed": item.get("remote_allowed"),
                "created": item.get("created"),
            })
    rows.sort(key=lambda r: (CATEGORY_ORDER.index(r["category"]) if r["category"] in CATEGORY_ORDER else 99,
                             not r["adopted"], str(r["label"]).casefold()))
    return rows


def imported_uses(previous: dict[str, str], auths: list[dict[str, Any]], prefix_check: Any) -> tuple[list[dict[str, Any]], dict[str, str], bool]:
    """Autorisations existantes (hors télécommandes, déjà suivies à part) dont ``lastActiveDate`` a avancé.

    ``prefix_check(auth) -> bool`` indique un code géré (exclu). Premier cycle : on mémorise sans signaler.
    """
    current: dict[str, str] = {}
    uses: list[dict[str, Any]] = []
    for a in auths:
        if not a.get("id") or a.get("type") == 2 or prefix_check(a):
            continue
        aid = str(a["id"])
        last = a.get("lastActiveDate")
        if isinstance(last, str) and last:
            current[aid] = last
            prev = previous.get(aid)
            if prev and last > prev:
                uses.append(a)
    first = not previous
    return (uses if not first else []), current, first


def _parse(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def is_duplicate(history: list[dict[str, Any]], auth_id: str, when: str, window: int = DEDUP_SECONDS) -> bool:
    """Vrai si un passage de la même autorisation est déjà noté à ± ``window`` secondes."""
    t = _parse(when)
    if t is None:
        return True
    for h in reversed(history):
        if h.get("auth_id") != auth_id:
            continue
        o = _parse(h.get("date", ""))
        if o is not None and abs((t - o).total_seconds()) <= window:
            return True
        if o is not None and (t - o) > timedelta(hours=6):
            break
    return False
