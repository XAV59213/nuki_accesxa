"""Détecteur de porte et télécommande (Fob) : helpers purs, sans I/O ni Home Assistant.

L'API Nuki Web n'a pas de ressource « door sensor » ni d'appairage de Fob (l'appairage se fait
sur la serrure). On s'appuie sur ``state.doorState``, ``doorsensorBatteryCritical``, le journal
(actions 240/241/208) et les autorisations de type 2 (dernier usage, pas de batterie).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .nuki_map import DOOR_STATES, name_of

# 0 indisponible / non appairé, 240 retiré, 255 inconnu matériel
UNPAIRED_DOOR_CODES = frozenset({0, 240, 255})
UNPAIRED_DOOR_STATES = frozenset({"unavailable", "removed"})
OPEN_STATE = "opened"
LOCKED_STATE = "locked"
UNLOCKING_ACTIONS = frozenset({"unlock", "unlatch", "lock_n_go", "lock_n_go_unlatch"})
DOOR_LOG_ACTIONS = frozenset({"door_opened", "door_closed", "door_ajar", "door_status_mismatch"})
DEFAULT_UNMATCHED_GAP = timedelta(seconds=15)
FOB_HISTORY_MAX = 200
DOOR_HISTORY_MAX = 200


def door_state_name(code: Any) -> str:
    return name_of(DOOR_STATES, code, "unavailable")


def door_sensor_paired(door_state: str | None, code: Any = None) -> bool:
    """Vrai si un détecteur (accessoire ou intégré) est signalé par l'API (pas « absent » / « retiré »)."""
    if isinstance(code, int) and not isinstance(code, bool) and code in UNPAIRED_DOOR_CODES:
        return False
    return door_state not in (None, *UNPAIRED_DOOR_STATES)


def is_door_open(door_state: str | None) -> bool | None:
    if door_state == "opened":
        return True
    if door_state == "closed":
        return False
    return None


def is_locked_open(lock_state: str | None, door_state: str | None) -> bool:
    """Porte ouverte alors que la serrure est verrouillée (état inhabituel)."""
    return door_state == OPEN_STATE and lock_state == LOCKED_STATE


def _as_dt(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def infer_opened_at(
    door_state: str | None,
    now: datetime,
    recent: list[Any],
    stored: str | None,
) -> datetime | None:
    """Début de la période d'ouverture courante (journal, sinon valeur mémorisée, sinon ``now``)."""
    if door_state != OPEN_STATE:
        return None
    for ev in reversed(list(recent or [])):
        action = ev.action if hasattr(ev, "action") else (ev or {}).get("action")
        if action == "door_opened":
            date = ev.date if hasattr(ev, "date") else (ev or {}).get("date")
            dt = _as_dt(date)
            if dt is not None:
                return dt
    return _as_dt(stored) or (now if now.tzinfo else now.replace(tzinfo=timezone.utc))


def left_open_due(opened_at: datetime | None, now: datetime, threshold: timedelta, already: bool) -> bool:
    """Alerte « porte ouverte depuis trop longtemps » : une fois par période d'ouverture."""
    if opened_at is None or already or threshold.total_seconds() <= 0:
        return False
    now = now if now.tzinfo else now.replace(tzinfo=timezone.utc)
    opened_at = opened_at if opened_at.tzinfo else opened_at.replace(tzinfo=timezone.utc)
    return now - opened_at >= threshold


def unmatched_door_opens(events: list[Any], *, gap: timedelta = DEFAULT_UNMATCHED_GAP) -> list[Any]:
    """Ouvertures de porte sans déverrouillage dans les ``gap`` secondes qui précèdent.

    Utile surtout si la serrure était encore verrouillée : une ouverture alors que la porte
    était déjà déverrouillée (sortie normale) n'a souvent pas d'événement ``unlock`` juste avant.
    """
    out: list[Any] = []
    dated: list[tuple[datetime, Any]] = []
    for ev in events:
        action = ev.action if hasattr(ev, "action") else (ev or {}).get("action")
        date = ev.date if hasattr(ev, "date") else (ev or {}).get("date")
        dt = _as_dt(date)
        if dt is None or not action:
            continue
        dated.append((dt, ev))
    dated.sort(key=lambda x: x[0])
    for i, (dt, ev) in enumerate(dated):
        action = ev.action if hasattr(ev, "action") else ev.get("action")
        if action != "door_opened":
            continue
        start = dt - gap
        matched = False
        for prev_dt, prev in dated[:i]:
            if prev_dt < start:
                continue
            pa = prev.action if hasattr(prev, "action") else prev.get("action")
            if pa in UNLOCKING_ACTIONS:
                matched = True
                break
        if not matched:
            out.append(ev)
    return out


def fob_uses(previous: dict[str, str], auths: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str], bool]:
    """Télécommandes (type 2) dont ``lastActiveDate`` a avancé depuis le dernier cycle.

    Si ``previous`` est vide / premier cycle : on mémorise sans signaler. L'API n'expose pas
    la batterie du Fob ; l'appairage ne se fait pas par l'API.
    """
    current: dict[str, str] = {}
    uses: list[dict[str, Any]] = []
    fobs = [a for a in auths if a.get("type") == 2 and a.get("id")]
    for a in fobs:
        aid = str(a["id"])
        last = a.get("lastActiveDate")
        if isinstance(last, str) and last:
            current[aid] = last
            prev = previous.get(aid)
            if prev and last > prev:
                uses.append(a)
    first = not previous
    return (uses if not first else []), current, first
