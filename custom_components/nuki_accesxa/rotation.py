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
# Réservation disparue du flux : nombre de synchronisations réussies consécutives avant suppression du code
MISSING_SYNCS_DEFAULT = 3
# Séjour en cours ou qui commence dans moins de 24 h : jamais supprimé sur une simple disparition
IMMINENT_PROTECTION = timedelta(hours=24)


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
    """Fenêtre de validité du code = séjour élargi des marges (sans tenir compte des séjours voisins)."""
    return res.start - s.margin_before, res.end + s.margin_after


def code_windows(reservations: list[Reservation], s: Settings) -> dict[str, tuple[datetime, datetime]]:
    """Fenêtres des codes d'un logement, marges bornées entre deux séjours consécutifs.

    Règle (rotation le même jour) : pour deux séjours consécutifs A puis B, si la marge après A et la marge
    avant B se chevauchent, on partage l'intervalle entre le départ de A et l'arrivée de B **en son milieu** :
    le code de A expire au plus tard au milieu, celui de B commence au plus tôt au milieu. Les deux codes ne
    sont donc jamais valables en même temps. Départ et arrivée à la même heure : le code de A s'arrête et
    celui de B commence à cette heure. Séjours qui se chevauchent dans la source (double réservation,
    modification) : les marges tombent (A s'arrête à son départ, B commence à son arrivée), mais les heures
    réservées ne sont jamais raccourcies ; le chevauchement restant est celui de la source.
    """
    ordered = sorted(reservations, key=lambda r: (r.start, r.end, r.uid))
    out: dict[str, tuple[datetime, datetime]] = {}
    for res in ordered:
        out[reservation_key(s.property_id, res.uid)] = compute_window(res, s)
    for a, b in zip(ordered, ordered[1:], strict=False):
        ka, kb = reservation_key(s.property_id, a.uid), reservation_key(s.property_id, b.uid)
        a_from, a_until = out[ka]
        b_from, b_until = out[kb]
        if a_until <= b_from:
            continue  # les marges tiennent dans l'intervalle
        if b.start <= a.end:  # aucun intervalle (ou chevauchement dans la source) : pas de marge entre les deux
            out[ka] = (a_from, min(a_until, max(a.end, a_from)))
            out[kb] = (max(b_from, min(b.start, b_until)), b_until)
            continue
        middle = a.end + (b.start - a.end) / 2
        out[ka] = (a_from, min(a_until, middle))
        out[kb] = (max(b_from, middle), b_until)
    return out


def build_plan(
    now: datetime,
    reservations: list[Reservation],
    auths: list[dict[str, Any]],
    s: Settings,
    checked_out: set[str] | frozenset[str] = frozenset(),
) -> Plan:
    """Calcule les actions à mener pour une serrure.

    - Fenêtre du code : séjour élargi des marges, bornées entre deux séjours consécutifs (``code_windows``).
    - Création à J-``create_days_before`` de l'arrivée, tant que le séjour n'est pas fini.
    - Départ anticipé (``checked_out``) : le code n'est jamais (re)créé et un code encore présent est supprimé.
    - Mise à jour si les dates de la réservation ont changé (±2 min).
    - Suppression au départ (fin de fenêtre dépassée) ou si la réservation a disparu
      (annulation) ; suppression des orphelins (code préfixé sans réservation connue).
    - Garde-fou : on ne dépasse jamais ``soft_limit`` codes Keypad ; les créations
      excédentaires sont différées (``blocked_by_guard``), les plus proches d'abord.
    """
    plan = Plan()
    kp = keypad_auths(auths)

    desired: dict[str, tuple[Reservation, datetime, datetime]] = {}
    windows = code_windows(reservations, s)
    for res in sorted(reservations, key=lambda r: r.start):
        key = reservation_key(s.property_id, res.uid)
        frm, until = windows[key]
        if now >= until or key in checked_out:
            continue
        if now >= frm - timedelta(days=s.create_days_before):
            desired[key] = (res, frm, until)

    known_keys = {reservation_key(s.property_id, r.uid) for r in reservations}
    existing: dict[str, dict[str, Any]] = {}
    deleted_ids: set[str] = set()
    for auth in kp:
        parsed = parse_managed_name(s.prefix, auth.get("name"))
        if parsed is None:
            continue  # code non géré : on n'y touche jamais
        key = parsed
        auth_id = str(auth.get("id"))
        if key in existing:  # doublon : on supprime le surplus
            plan.deletes.append(Delete(auth_id, key, "orphan"))
            deleted_ids.add(auth_id)
            continue
        if key in checked_out:  # départ anticipé : le code du séjour s'arrête maintenant
            plan.deletes.append(Delete(auth_id, key, "ended"))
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

    for key, (_res, frm, until) in desired.items():
        current = existing.get(key)
        if current is None:
            continue
        cur_from = parse_nuki_date(current.get("allowedFromDate"))
        cur_until = parse_nuki_date(current.get("allowedUntilDate"))
        if (
            cur_from is None or cur_until is None
            or abs(cur_from - frm) > _DATE_TOLERANCE
            or abs(cur_until - until) > _DATE_TOLERANCE
        ):
            plan.updates.append(Update(str(current.get("id")), key, frm, until))

    count = len(kp) - len(deleted_ids)
    for key, (_res, frm, until) in sorted(desired.items(), key=lambda kv: kv[1][0].start):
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


@dataclass(slots=True)
class MissingHold:
    """Résultat du garde-fou « réservation disparue » pour une serrure."""

    held: list[Delete] = field(default_factory=list)  # disparition pas encore confirmée (compteur < seuil)
    protected: list[Delete] = field(default_factory=list)  # séjour en cours / imminent : jamais supprimé, problème levé


def hold_missing(
    plan: Plan,
    auths: list[dict[str, Any]],
    now: datetime,
    counters: dict[str, int],
    *,
    threshold: int = MISSING_SYNCS_DEFAULT,
    imminent: timedelta = IMMINENT_PROTECTION,
    force: bool = False,
) -> MissingHold:
    """Garde-fou « flux iCal vide ou tronqué » (modifie ``plan`` et ``counters`` en place).

    Seules les suppressions ``cancelled`` (code encore valable dont la réservation a disparu du flux)
    sont concernées ; ``ended`` et ``orphan`` (fenêtre déjà terminée, doublon) passent telles quelles.

    - ``counters`` : id d'autorisation -> nombre de synchronisations réussies consécutives où la
      réservation manquait. Une réservation qui réapparaît remet son compteur à zéro (entrée retirée).
    - Code dont la fenêtre a commencé ou commence avant ``now + imminent`` : jamais supprimé ici
      (``protected``) ; le code expire seul à la fin prévue, ou l'utilisateur le supprime.
    - Sinon la suppression n'a lieu qu'à partir de ``threshold`` disparitions consécutives
      (``force`` = action explicite ``cleanup_orphans`` : seuil ignoré, protection maintenue).
    """
    by_id = {str(a.get("id")): a for a in auths}
    seen: set[str] = set()
    keep: list[Delete] = []
    out = MissingHold()
    for d in plan.deletes:
        if d.reason != "cancelled":
            keep.append(d)
            continue
        seen.add(d.auth_id)
        count = counters.get(d.auth_id, 0) + 1
        counters[d.auth_id] = count
        start = parse_nuki_date(by_id.get(d.auth_id, {}).get("allowedFromDate"))
        if start is None or start <= now + imminent:
            out.protected.append(d)
        elif force or count >= max(1, threshold):
            keep.append(d)
        else:
            out.held.append(d)
    for auth_id in [k for k in counters if k not in seen]:
        counters.pop(auth_id, None)
    plan.deletes = keep
    return out


def rebalance_creates(plan: Plan, kept: int, soft_limit: int) -> None:
    """Après des suppressions retenues (``kept`` codes qui restent), respecte encore ``soft_limit``.

    Les créations les plus lointaines passent en ``blocked_by_guard`` si la place manque.
    """
    if kept <= 0:
        return
    plan.keypad_count_after += kept
    while plan.creates and plan.keypad_count_after > soft_limit:
        plan.blocked_by_guard.append(plan.creates.pop().key)
        plan.keypad_count_after -= 1
