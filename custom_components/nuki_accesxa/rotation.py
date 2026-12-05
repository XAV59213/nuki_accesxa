"""Logique de rotation des codes Keypad (module pur, sans I/O, sans dépendance HA).

Entrées : réservations d'un logement + autorisations Keypad existantes d'une
serrure. Sortie : un ``Plan`` (créations, mises à jour, suppressions) que le
coordinateur exécute ensuite via l'API Nuki Web.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

from .codes import managed_name, parse_managed_name, reservation_key
from .ical import Reservation

AUTH_TYPE_KEYPAD_CODE = 13
KEYPAD_CODE_SOFT_LIMIT = 190
_DATE_TOLERANCE = timedelta(minutes=2)


@dataclass(frozen=True, slots=True)
class Settings:
    """Réglages de rotation d'un logement."""

    property_id: str
    prefix: str = "NA-"
    margin_before: timedelta = timedelta(minutes=30)
    margin_after: timedelta = timedelta(minutes=30)
    create_days_before: int = 2
    soft_limit: int = KEYPAD_CODE_SOFT_LIMIT


@dataclass(frozen=True, slots=True)
class Create:
    key: str
    name: str
    allowed_from: datetime
    allowed_until: datetime


@dataclass(frozen=True, slots=True)
class Update:
    auth_id: str
    key: str
    allowed_from: datetime
    allowed_until: datetime


@dataclass(frozen=True, slots=True)
class Delete:
    auth_id: str
    key: str | None
    reason: str  # "ended" | "orphan" | "cancelled"


@dataclass(slots=True)
class Plan:
    creates: list[Create] = field(default_factory=list)
    updates: list[Update] = field(default_factory=list)
    deletes: list[Delete] = field(default_factory=list)
    blocked_by_guard: list[str] = field(default_factory=list)  # clés non créées
    keypad_count_after: int = 0


def parse_nuki_date(value: str | None) -> datetime | None:
    """Parse une date ISO 8601 renvoyée par Nuki (suffixe Z ou offset)."""
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def to_nuki_date(dt: datetime) -> str:
    """Formate en UTC ISO 8601 avec millisecondes, comme attendu par l'API."""
    utc = dt.astimezone(timezone.utc)
    return utc.strftime("%Y-%m-%dT%H:%M:%S.") + f"{utc.microsecond // 1000:03d}Z"



def used_keypad_codes(auths: list[dict[str, Any]]) -> set[int | str]:
    """Codes Keypad déjà présents (le champ ``code`` est parfois un entier, parfois une liste)."""
    used: set[int | str] = set()
    for auth in keypad_auths(auths):
        raw = auth.get("code")
        if isinstance(raw, list):
            used.update(c for c in raw if c is not None)
        elif raw is not None:
            used.add(raw)
    return used


def keypad_auths(auths: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Filtre les codes Keypad (type 13) d'une liste d'autorisations."""
    return [a for a in auths if a.get("type") == AUTH_TYPE_KEYPAD_CODE]


def compute_window(res: Reservation, s: Settings) -> tuple[datetime, datetime]:
    """Fenêtre de validité du code = séjour élargi des marges."""
    return res.start - s.margin_before, res.end + s.margin_after


def build_plan(
    now: datetime,
    reservations: list[Reservation],
    auths: list[dict[str, Any]],
    s: Settings,
) -> Plan:
    """Calcule les actions à mener pour une serrure.

    - Création à J-``create_days_before`` de l'arrivée, tant que le séjour n'est pas fini.
    - Mise à jour si les dates de la réservation ont changé (±2 min).
    - Suppression au départ (fin de fenêtre dépassée) ou si la réservation a disparu
      (annulation) ; suppression des orphelins (code préfixé sans réservation connue).
    - Garde-fou : on ne dépasse jamais ``soft_limit`` codes Keypad ; les créations
      excédentaires sont différées (``blocked_by_guard``), les plus proches d'abord.
    """
    plan = Plan()
    kp = keypad_auths(auths)

    desired: dict[str, tuple[Reservation, datetime, datetime]] = {}
    for res in sorted(reservations, key=lambda r: r.start):
        key = reservation_key(s.property_id, res.uid)
        frm, until = compute_window(res, s)
        if now >= until:
            continue
        if now >= frm - timedelta(days=s.create_days_before):
            desired[key] = (res, frm, until)

    known_keys = {reservation_key(s.property_id, r.uid) for r in reservations}
    existing: dict[str, dict[str, Any]] = {}
    deleted_ids: set[str] = set()
    for auth in kp:
        key = parse_managed_name(s.prefix, auth.get("name"))
        if key is None:
            continue  # code non géré : on n'y touche jamais
        auth_id = str(auth.get("id"))
        if key in existing:  # doublon : on supprime le surplus
            plan.deletes.append(Delete(auth_id, key, "orphan"))
            deleted_ids.add(auth_id)
            continue
        if key in desired:
            existing[key] = auth
        else:
            until_dt = parse_nuki_date(auth.get("allowedUntilDate"))
            if key in known_keys and until_dt is not None and until_dt > now:
                # Réservation connue mais hors fenêtre de création : on garde
                # (sera réévaluée) sauf si l'arrivée est lointaine -> orphelin
                existing[key] = auth
                continue
            reason = "ended" if key in known_keys else "orphan"
            if key not in known_keys and until_dt is not None and until_dt > now:
                reason = "cancelled"
            plan.deletes.append(Delete(auth_id, key, reason))
            deleted_ids.add(auth_id)

    for key, (res, frm, until) in desired.items():
        auth = existing.get(key)
        if auth is None:
            continue
        cur_from = parse_nuki_date(auth.get("allowedFromDate"))
        cur_until = parse_nuki_date(auth.get("allowedUntilDate"))
        if (
            cur_from is None or cur_until is None
            or abs(cur_from - frm) > _DATE_TOLERANCE
            or abs(cur_until - until) > _DATE_TOLERANCE
        ):
            plan.updates.append(Update(str(auth.get("id")), key, frm, until))

    count = len(kp) - len(deleted_ids)
    for key, (res, frm, until) in sorted(desired.items(), key=lambda kv: kv[1][0].start):
        if key in existing:
            continue
        if count >= s.soft_limit:
            plan.blocked_by_guard.append(key)
            continue
        plan.creates.append(Create(key, managed_name(s.prefix, key, "guest"), frm, until))
        count += 1
    plan.keypad_count_after = count
    return plan


def occupancy(now: datetime, reservations: list[Reservation]) -> dict[str, Any]:
    """État d'occupation d'un logement à l'instant ``now``."""
    current = next((r for r in reservations if r.start <= now < r.end), None)
    upcoming = next((r for r in sorted(reservations, key=lambda r: r.start) if r.start > now), None)
    return {"current": current, "next": upcoming, "occupied": current is not None}


def limit_destructive(
    plan: Plan, managed_total: int, *, max_ratio: float = 0.5, min_allowed: int = 2
) -> bool:
    """Garde-fou anti-suppression massive (flux vide/corrompu).

    Les suppressions « ended » (séjour terminé) sont toujours permises. Les autres
    (« cancelled », « orphan ») sont annulées si elles dépassent ``min_allowed`` ET
    plus de ``max_ratio`` des codes gérés. Retourne True si le garde-fou a joué
    (le plan est alors modifié en place : seules les suppressions « ended » restent).
    """
    risky = [d for d in plan.deletes if d.reason != "ended"]
    if len(risky) > min_allowed and managed_total and len(risky) / managed_total > max_ratio:
        plan.deletes = [d for d in plan.deletes if d.reason == "ended"]
        return True
    return False
