"""Maison principale : règles pures du retour des enfants, du verrouillage automatique, des codes temporaires
et du mode vacances (aucune dépendance à Home Assistant, aucun code, aucun nom).

Les modules ``children_ha``, ``autolock_ha``, ``tempcodes_ha`` et ``vacation_ha`` branchent ces règles sur Home Assistant.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any

from .const import (
    DEFAULT_RETURN_EARLIEST, RETURN_EARLY_MIN, RETURN_LATE_WINDOW_MIN, TEMP_DURATIONS, TEMP_LABEL_MAX,
    TEMP_PURGE_GRACE_MIN, TEMP_SINGLE_USE_MAX_MIN,
)

DAYS: tuple[str, ...] = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


# --------------------------------------------------------------------------- 1) retour des enfants
def hhmm_to_min(value: Any) -> int | None:
    """``"17:30"`` → 1050 ; valeur invalide ou vide → None."""
    try:
        hh, mm = str(value).split(":")[:2]
        h, m = int(hh), int(mm)
    except (ValueError, TypeError):
        return None
    return h * 60 + m if 0 <= h <= 23 and 0 <= m <= 59 else None


def min_to_hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def parse_schedule(raw: Any) -> dict[str, int]:
    """Horaires de retour par jour de semaine : ``{"mon": 1050, ...}`` ; les jours absents ou invalides sont ignorés."""
    if not isinstance(raw, dict):
        return {}
    out: dict[str, int] = {}
    for day in DAYS:
        minutes = hhmm_to_min(raw.get(day))
        if minutes is not None:
            out[day] = minutes
    return out


def schedule_to_dict(schedule: dict[str, int]) -> dict[str, str]:
    return {d: min_to_hhmm(schedule[d]) for d in DAYS if d in schedule}


def expected_return(schedule: dict[str, int], day: date) -> int | None:
    """Heure de retour prévue (minutes depuis minuit) ce jour-là, ou None si aucun retour n'est attendu."""
    return schedule.get(DAYS[day.weekday()])


def earliest_return(schedule: dict[str, int], day: date) -> int:
    """Avant cette heure, un passage est un départ (ou une sortie), pas un retour."""
    expected = expected_return(schedule, day)
    if expected is None:
        return hhmm_to_min(DEFAULT_RETURN_EARLIEST) or 720
    return max(0, expected - RETURN_EARLY_MIN)


def counts_as_return(when_local: datetime, schedule: dict[str, int]) -> bool:
    """Un passage est un retour s'il a lieu à partir de l'heure la plus tôt acceptée du jour."""
    return when_local.hour * 60 + when_local.minute >= earliest_return(schedule, when_local.date())


def child_day_status(
    *, now_local: datetime, schedule: dict[str, int], grace_min: int, skipped: bool,
    returned_today: bool, acked: bool, alerted: bool,
) -> dict[str, Any]:
    """État du jour d'un enfant : ``skipped`` | ``none`` | ``returned`` | ``waiting`` | ``late`` | ``acked``.

    ``alert_due`` : l'alerte « pas encore rentré » doit partir (une seule fois par jour, et pas plus de 3 h après la
    fin de la tolérance, pour ne pas alerter à retardement après un redémarrage).
    """
    expected = expected_return(schedule, now_local.date())
    base: dict[str, Any] = {"expected": min_to_hhmm(expected) if expected is not None else None, "alert_due": False}
    if returned_today:
        return {**base, "state": "returned"}
    if skipped:
        return {**base, "state": "skipped"}
    if expected is None:
        return {**base, "state": "none"}
    minutes = now_local.hour * 60 + now_local.minute
    limit = expected + max(0, grace_min)
    if minutes < limit:
        return {**base, "state": "waiting"}
    if acked:
        return {**base, "state": "acked"}
    due = not alerted and minutes <= limit + RETURN_LATE_WINDOW_MIN
    return {**base, "state": "late", "alert_due": due}


# --------------------------------------------------------------------------- 2) verrouillage automatique
UNLOCKED_STATES = frozenset({"unlocked", "unlatched", "unlocked_lock_n_go"})


def autolock_decision(
    *, enabled: bool, someone_home: bool | None, away_minutes: float, delay_min: int, visitors_inside: bool,
    skip_visitors: bool, lock_state: str | None, door_state: str | None, is_opener: bool,
) -> str:
    """Décision pour une serrure : ``off`` | ``unknown`` | ``occupied`` | ``wait`` | ``unsupported`` | ``already``
    | ``visitor`` | ``door_open`` | ``lock``. Jamais de déverrouillage : la seule action possible est ``lock``."""
    if not enabled:
        return "off"
    if someone_home is None:
        return "unknown"  # présence inconnue : on ne verrouille jamais à l'aveugle
    if someone_home:
        return "occupied"
    if away_minutes < delay_min:
        return "wait"
    if is_opener:
        return "unsupported"
    if lock_state not in UNLOCKED_STATES:
        return "already"
    if skip_visitors and visitors_inside:
        return "visitor"
    if door_state == "opened":
        return "door_open"
    return "lock"


# --------------------------------------------------------------------------- 3) codes temporaires
def parse_duration(value: Any) -> int:
    """Durée en minutes : ``30m`` / ``1h`` / ``2h`` / ``4h`` / ``day`` ou un nombre de minutes (5 à 1440)."""
    if isinstance(value, str) and value in TEMP_DURATIONS:
        return TEMP_DURATIONS[value]
    try:
        minutes = int(value)
    except (TypeError, ValueError):
        raise ValueError("duration") from None
    if not 5 <= minutes <= 1440:
        raise ValueError("duration")
    return minutes


def clean_label(text: Any) -> str:
    """Libellé local (jamais envoyé à Nuki) : espaces normalisés, longueur bornée."""
    return " ".join(str(text or "").split())[:TEMP_LABEL_MAX]


def temp_window(now: datetime, minutes: int, single_use: bool) -> tuple[datetime, datetime]:
    """Fenêtre de validité : de la minute courante (Nuki travaille à la minute) à ``minutes`` plus tard.

    « Usage unique » : Nuki n'a pas de code à usage unique ; la fenêtre est raccourcie (2 h au plus) et le code est
    supprimé dès le premier passage détecté dans le journal.
    """
    start = now.replace(second=0, microsecond=0)
    length = min(minutes, TEMP_SINGLE_USE_MAX_MIN) if single_use else minutes
    return start, start + timedelta(minutes=length)


def temp_status(now: datetime, rec: dict[str, Any], synced: bool | None = True) -> str:
    """``pending`` | ``active`` | ``used`` (usage unique consommé) | ``expired`` | ``error`` (absent de Nuki).

    ``synced`` : le code existe-t-il réellement chez Nuki ? ``True`` oui, ``False`` non (``error``), ``None`` pas encore
    vérifié (``pending``). Un code n'est « actif » que s'il est vérifié : jamais d'après les seules dates locales.
    """
    until = _dt(rec.get("valid_until"))
    start = _dt(rec.get("valid_from"))
    if rec.get("single_use") and rec.get("used_at"):
        return "used"
    if until is not None and now >= until:
        return "expired"
    if synced is False:
        return "error"
    if synced is None or (start is not None and now < start):
        return "pending"
    return "active"


def temp_purge_reason(now: datetime, rec: dict[str, Any]) -> str | None:
    """Raison de supprimer le code chez Nuki : ``used`` (usage unique consommé) ou ``expired`` (fin + 2 min)."""
    if rec.get("single_use") and rec.get("used_at"):
        return "used"
    until = _dt(rec.get("valid_until"))
    if until is not None and now >= until + timedelta(minutes=TEMP_PURGE_GRACE_MIN):
        return "expired"
    return None


def temp_view(now: datetime, key: str, rec: dict[str, Any], synced: bool | None = True) -> dict[str, Any]:
    """Vue exposable d'un code temporaire : libellé local, fenêtre, état. Jamais le code."""
    return {
        "key": key, "label": rec.get("label") or "", "status": temp_status(now, rec, synced), "synced": synced,
        "valid_from": rec.get("valid_from"), "valid_until": rec.get("valid_until"),
        "single_use": bool(rec.get("single_use")), "used_at": rec.get("used_at"),
    }


def _dt(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        out = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return out if out.tzinfo else out.replace(tzinfo=timezone.utc)


# --------------------------------------------------------------------------- 4) mode vacances
@dataclass(slots=True)
class VacationTargets:
    """Ce que le mode vacances suspend : profils (codes gérés) et autorisations adoptées (Keypad)."""

    profiles: list[str]
    auths: list[dict[str, str]]  # {"lock": ..., "auth": ...}


def vacation_targets(
    profiles: list[dict[str, Any]], adopted: list[dict[str, Any]], *, keep: set[str], include_family: bool,
) -> VacationTargets:
    """Choix des cibles à partir d'un instantané.

    ``profiles`` : ``{"id", "kind", "enabled"}`` ; ``adopted`` : ``{"auth", "lock", "kind", "enabled", "type"}``.
    Sont suspendus : les profils actifs et les accès adoptés (codes Keypad) actifs qui ne sont pas de la famille
    (famille incluse si ``include_family``) et pas dans la liste « à garder ». Ce qui est déjà suspendu reste
    comme il est (il ne sera donc pas « rétabli » à la fin).
    """
    out = VacationTargets([], [])
    for p in profiles:
        if not p.get("enabled") or p["id"] in keep:
            continue
        if p.get("kind") == "family" and not include_family:
            continue
        out.profiles.append(p["id"])
    for a in adopted:
        if a.get("type") != "keypad_code" or not a.get("enabled") or a["auth"] in keep:
            continue
        if (a.get("kind") in (None, "", "family")) and not include_family:
            continue
        out.auths.append({"lock": str(a["lock"]), "auth": str(a["auth"])})
    return out


def vacation_phase(today: date, rec: dict[str, Any]) -> str:
    """``off`` | ``scheduled`` | ``active`` | ``ending`` d'après l'état enregistré et la date du jour."""
    mode = rec.get("mode", "off")
    if mode == "ending":
        return "ending"
    start, end = _d(rec.get("start")), _d(rec.get("end"))
    if mode == "scheduled":
        if end is not None and today >= end:
            return "off"  # la période est déjà passée : rien à suspendre
        return "active" if start is None or today >= start else "scheduled"
    if mode == "active":
        return "ending" if end is not None and today >= end else "active"
    return "off"


def _d(value: Any) -> date | None:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, str) and value:
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


def parse_vacation_dates(start: Any, end: Any, today: date) -> tuple[date | None, date | None]:
    """Valide les dates : la fin (jour de retour) doit être après le début et après aujourd'hui."""
    s, e = _d(start), _d(end)
    if (start and s is None) or (end and e is None):
        raise ValueError("dates")
    if e is not None and e <= today:
        raise ValueError("end_in_past")
    if s is not None and e is not None and e <= s:
        raise ValueError("end_before_start")
    return s, e


def take(items: list[Any], count: int) -> tuple[list[Any], list[Any]]:
    """(``count`` premiers éléments, reste) : traitement par lots pour ménager le débit de l'API Nuki."""
    return items[:count], items[count:]
