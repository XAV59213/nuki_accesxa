"""Code ménage automatique, un par séjour (module pur, sans I/O ni Home Assistant).

Après le départ de chaque voyageur, un code Keypad ``NA-MSJ-<clé>`` est créé, valable du départ (+ décalage) jusqu'à la
prochaine arrivée (− marge) ou, sans séjour suivant, pendant une durée par défaut ; il est supprimé quand le créneau est
terminé. Mêmes garde-fous que les codes voyageurs : jamais plus de ``soft_limit`` codes Keypad, suppressions massives
bloquées, nombre d'écritures Nuki limité par heure. Aucun nom, aucun code dans ce module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .codes import managed_name, parse_managed, reservation_key
from .const import (
    CLEANER_MIN_MINUTES, CONF_CLEANER_AFTER, CONF_CLEANER_BEFORE, CONF_CLEANER_DEFAULT_HOURS, CONF_CLEANER_ENABLED,
    CONF_CLEANER_MAX_HOURS, CONF_CLEANER_NOTIFY, DEFAULT_CLEANER_AFTER, DEFAULT_CLEANER_BEFORE,
    DEFAULT_CLEANER_DEFAULT_HOURS, DEFAULT_CLEANER_MAX_HOURS,
)
from .ical import Reservation
from .rotation import Create, Delete, Update, keypad_auths, parse_nuki_date

KIND = "stay_cleaning"
_TOLERANCE = timedelta(minutes=2)
SAFE_DELETE_REASONS = frozenset({"ended", "skipped", "disabled", "duplicate"})
MASS_DELETE_MAX = 2


def _int(value: Any, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True, slots=True)
class CleanerSettings:
    enabled: bool = False
    after_min: int = DEFAULT_CLEANER_AFTER
    before_min: int = DEFAULT_CLEANER_BEFORE
    default_hours: int = DEFAULT_CLEANER_DEFAULT_HOURS
    max_hours: int = DEFAULT_CLEANER_MAX_HOURS
    notify: bool = True


def parse_settings(prop: dict[str, Any]) -> CleanerSettings:
    return CleanerSettings(
        enabled=bool(prop.get(CONF_CLEANER_ENABLED, False)),
        after_min=_int(prop.get(CONF_CLEANER_AFTER), DEFAULT_CLEANER_AFTER, 0, 720),
        before_min=_int(prop.get(CONF_CLEANER_BEFORE), DEFAULT_CLEANER_BEFORE, 0, 720),
        default_hours=_int(prop.get(CONF_CLEANER_DEFAULT_HOURS), DEFAULT_CLEANER_DEFAULT_HOURS, 1, 24),
        max_hours=_int(prop.get(CONF_CLEANER_MAX_HOURS), DEFAULT_CLEANER_MAX_HOURS, 1, 48),
        notify=bool(prop.get(CONF_CLEANER_NOTIFY, True)),
    )


def cleaner_key(property_id: str, uid: str) -> str:
    """Clé (8 hex) du code ménage d'un séjour : distincte de celle du code voyageur du même séjour."""
    return reservation_key(property_id, f"clean:{uid}")


@dataclass(frozen=True, slots=True)
class CleanWindow:
    """Créneau de ménage d'un séjour (``start``/``end`` ``None`` si aucun créneau exploitable : ``reason``)."""

    stay_key: str
    key: str
    departure: datetime
    start: datetime | None
    end: datetime | None
    has_next: bool
    reason: str | None = None  # too_short | overlap


def windows(property_id: str, reservations: list[Reservation], s: CleanerSettings) -> list[CleanWindow]:
    """Un créneau par séjour : départ + décalage → prochaine arrivée − marge (ou durée par défaut), plafonné."""
    ordered = sorted(reservations, key=lambda r: (r.start, r.end, r.uid))
    out: list[CleanWindow] = []
    for i, res in enumerate(ordered):
        stay_key, key = reservation_key(property_id, res.uid), cleaner_key(property_id, res.uid)
        others = ordered[:i] + ordered[i + 1:]
        if any(o.start <= res.end < o.end for o in others):  # un autre séjour est déjà en cours au départ : pas de ménage
            out.append(CleanWindow(stay_key, key, res.end, None, None, True, "overlap"))
            continue
        start = res.end + timedelta(minutes=s.after_min)
        following = next((o for o in others if o.start >= res.end), None)
        if following is not None:
            end = following.start - timedelta(minutes=s.before_min)
        else:
            end = start + timedelta(hours=s.default_hours)
        end = min(end, start + timedelta(hours=s.max_hours))
        if end - start < timedelta(minutes=CLEANER_MIN_MINUTES):
            out.append(CleanWindow(stay_key, key, res.end, None, None, following is not None, "too_short"))
            continue
        out.append(CleanWindow(stay_key, key, res.end, start, end, following is not None))
    return out


@dataclass(slots=True)
class CleanPlan:
    creates: list[Create] = field(default_factory=list)
    updates: list[Update] = field(default_factory=list)
    deletes: list[Delete] = field(default_factory=list)
    blocked_by_guard: list[str] = field(default_factory=list)  # clés (séjour) non créées : limite de codes
    deferred: int = 0  # écritures reportées par le garde-fou horaire
    keypad_count_after: int = 0


def plan_cleaner(
    now: datetime, property_id: str, reservations: list[Reservation], auths: list[dict[str, Any]], s: CleanerSettings, *,
    prefix: str, skipped: set[str], foreign: set[str], soft_limit: int, count: int | None = None,
) -> CleanPlan:
    """Actions à mener sur une serrure pour les codes ménage de ce logement.

    ``skipped`` : séjours (clé de séjour) sans code ménage ; ``foreign`` : clés ménage des autres logements (jamais touchées) ;
    ``count`` : nombre de codes Keypad après le plan des codes voyageurs (par défaut : nombre actuel).
    """
    plan = CleanPlan()
    kp = keypad_auths(auths)
    wins = windows(property_id, reservations, s)
    by_key = {w.key: w for w in wins}
    desired: dict[str, CleanWindow] = {}
    if s.enabled:
        for w in wins:
            if w.start is None or w.end is None or w.stay_key in skipped:
                continue
            if now >= w.departure and now < w.end:
                desired[w.key] = w
    existing: dict[str, dict[str, Any]] = {}
    removed: set[str] = set()
    for auth in kp:
        parsed = parse_managed(prefix, auth.get("name"))
        if parsed is None or parsed[0] != KIND:
            continue
        key, auth_id = parsed[1], str(auth.get("id"))
        if key in foreign:
            continue  # code ménage d'un autre logement qui partage la serrure
        if key in existing:
            plan.deletes.append(Delete(auth_id, key, "duplicate"))
            removed.add(auth_id)
            continue
        until = parse_nuki_date(auth.get("allowedUntilDate"))
        win = by_key.get(key)
        if key in desired:
            existing[key] = auth
        elif win is None:
            plan.deletes.append(Delete(auth_id, key, "cancelled" if until is not None and until > now else "orphan"))
            removed.add(auth_id)
        elif not s.enabled:
            plan.deletes.append(Delete(auth_id, key, "disabled"))
            removed.add(auth_id)
        elif win.stay_key in skipped:
            plan.deletes.append(Delete(auth_id, key, "skipped"))
            removed.add(auth_id)
        elif win.start is None or win.end is None:
            plan.deletes.append(Delete(auth_id, key, "cancelled"))
            removed.add(auth_id)
        elif now >= win.end:
            plan.deletes.append(Delete(auth_id, key, "ended"))
            removed.add(auth_id)
        else:  # séjour pas encore terminé (départ futur) : un code créé trop tôt est conservé tel quel
            existing[key] = auth
    for key, win in desired.items():
        current = existing.get(key)
        if current is None or win.start is None or win.end is None:
            continue
        cur_from, cur_until = parse_nuki_date(current.get("allowedFromDate")), parse_nuki_date(current.get("allowedUntilDate"))
        if cur_from is None or cur_until is None or abs(cur_from - win.start) > _TOLERANCE or abs(cur_until - win.end) > _TOLERANCE:
            plan.updates.append(Update(str(current.get("id")), key, win.start, win.end))
    total = (len(kp) if count is None else count) - len(removed)
    for key, win in sorted(desired.items(), key=lambda kv: kv[1].start or kv[1].departure):
        if key in existing or win.start is None or win.end is None:
            continue
        if total >= soft_limit:
            plan.blocked_by_guard.append(win.stay_key)
            continue
        plan.creates.append(Create(key, managed_name(prefix, key, KIND), win.start, win.end))
        total += 1
    plan.keypad_count_after = total
    return plan


def guard_mass_delete(plan: CleanPlan) -> bool:
    """Annule les suppressions « à risque » (annulation, orphelin) au-delà de ``MASS_DELETE_MAX`` : flux de calendrier vide ou corrompu."""
    risky = [d for d in plan.deletes if d.reason not in SAFE_DELETE_REASONS]
    if len(risky) > MASS_DELETE_MAX:
        plan.deletes = [d for d in plan.deletes if d.reason in SAFE_DELETE_REASONS]
        return True
    return False


def apply_budget(plan: CleanPlan, budget: int) -> None:
    """Garde-fou horaire : au plus ``budget`` écritures (suppressions d'abord, puis mises à jour, puis créations)."""
    budget = max(0, budget)
    total = len(plan.deletes) + len(plan.updates) + len(plan.creates)
    if total <= budget:
        return
    plan.deletes = plan.deletes[:budget]
    budget -= len(plan.deletes)
    plan.updates = plan.updates[:budget]
    budget -= len(plan.updates)
    plan.creates = plan.creates[:budget]
    plan.deferred = total - (len(plan.deletes) + len(plan.updates) + len(plan.creates))


def stay_status(
    now: datetime, win: CleanWindow, *, enabled: bool, skipped: bool, present: bool, pending: bool, blocked: bool,
) -> str:
    """État affiché d'un séjour : off | skipped | too_short | overlap | waiting | blocked | pending | scheduled | active | ended."""
    if not enabled:
        return "off"
    if skipped:
        return "skipped"
    if win.reason:
        return win.reason
    assert win.start is not None and win.end is not None
    if now >= win.end:
        return "ended"
    if present:
        return "active" if now >= win.start else "scheduled"
    if now < win.departure:
        return "waiting"
    if pending:
        return "pending"
    return "blocked" if blocked else "pending"
