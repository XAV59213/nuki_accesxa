"""Journal d'activité Nuki : classification, arrivée réelle, cadence de sondage.

Module pur (sans dépendance HA, sans I/O). **Aucun PIN** ne sort de ce module. Le ``name`` d'une
entrée de journal sert à reconnaître un code géré (``<préfixe><clé 8 hex>``, jamais exposé) ; pour
une autorisation existante (compte de l'appli, empreinte, code posé à la main), il n'est repris
dans ``actor_name`` que si ``show_names`` est vrai (donnée locale à Home Assistant).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

from .jsonutil import as_dict
from .codes import parse_managed, reservation_key
from .ical import Reservation
from .nuki_map import (
    AUTH_TYPES, DOOR_ACTION_CODES, LOCK_ACTION_CODES, LOG_ACTIONS, LOG_SOURCES, LOG_STATES,
    LOG_TRIGGERS, OPENER_LOG_ACTIONS, OPENER_SOURCES, OPENER_TYPE, UNLOCKING_ACTIONS, name_of,
)
from .rotation import Settings, code_windows, compute_window, parse_nuki_date

KEYPAD_TRIGGER = 255
SEEN_IDS_MAX = 200
MAX_BACKOFF = timedelta(minutes=30)


@dataclass(frozen=True, slots=True)
class ActivityEvent:
    """Entrée de journal pertinente, anonymisée."""

    log_id: str
    date: datetime
    smartlock_id: int | None
    category: str  # lock | door | keypad_error | ring | opener | other
    action: str
    trigger: str
    state: str
    source: str
    actor_type: str  # managed_code | profile_code | keypad_code | fingerprint | app | fob | keypad_nfc | button | unknown | none
    reservation_key: str | None
    success: bool
    profile_key: str | None = None  # clé du code d'un profil (jamais un nom)
    profile_kind: str | None = None
    actor_name: str | None = None  # nom de l'autorisation existante (local) ; jamais pour un code géré
    auth_id: str | None = None  # identifiant d'autorisation (présent seulement si le journal Nuki le fournit)
    device_type: int | None = None
    ring_suppressed: bool | None = None  # Opener : suppression de sonnerie active
    opener_source: str | None = None  # Opener : doorbell | timecontrol | app | button | fob | bridge | keypad

    def as_dict(self) -> dict[str, Any]:
        return {
            "log_id": self.log_id,
            "date": self.date.isoformat(),
            "smartlock_id": self.smartlock_id,
            "category": self.category,
            "action": self.action,
            "trigger": self.trigger,
            "state": self.state,
            "source": self.source,
            "actor_type": self.actor_type,
            "reservation_key": self.reservation_key,
            "success": self.success,
            "profile_key": self.profile_key,
            "profile_kind": self.profile_kind,
            "actor_name": self.actor_name,
            "auth_id": self.auth_id,
            "device_type": self.device_type,
            "ring_suppressed": self.ring_suppressed,
            "opener_source": self.opener_source,
        }

    def __repr__(self) -> str:
        return f"ActivityEvent({self.category}/{self.action} @ {self.date.isoformat()})"


def classify(
    entry: dict[str, Any], auths_by_id: dict[str, dict[str, Any]], prefix: str, *, show_names: bool = False,
) -> ActivityEvent | None:
    """Convertit une entrée brute en ``ActivityEvent`` ; None si illisible."""
    date = parse_nuki_date(entry.get("date"))
    log_id = entry.get("id")
    if date is None or not log_id:
        return None
    action_code = entry.get("action")
    trigger_code = entry.get("trigger")
    state_code = entry.get("state")
    device_type = entry.get("deviceType")
    opener = device_type == OPENER_TYPE
    olog = as_dict(entry.get("openerLog"))
    if opener and action_code == 224:
        category = "ring"
    elif opener and action_code in OPENER_LOG_ACTIONS:
        category = "opener"
    elif action_code in LOCK_ACTION_CODES:
        category = "lock"
    elif action_code in DOOR_ACTION_CODES:
        category = "door"
    elif trigger_code == 253 or state_code in (224, 225, 226):
        category = "keypad_error"
    else:
        category = "other"
    auth = auths_by_id.get(str(entry.get("authId"))) if entry.get("authId") else None
    parsed = parse_managed(prefix, entry.get("name")) or parse_managed(prefix, (auth or {}).get("name"))
    key = parsed[1] if parsed and parsed[0] == "guest" else None
    pkey, pkind = (parsed[1], parsed[0]) if parsed and parsed[0] != "guest" else (None, None)
    if key is not None:
        actor = "managed_code"
    elif pkey is not None:
        actor = "profile_code"
    elif auth is not None:
        t = name_of(AUTH_TYPES, auth.get("type"), "unknown")
        actor = t if t in ("app", "fob", "keypad_code", "keypad_nfc") else "unknown"
    elif trigger_code == KEYPAD_TRIGGER or trigger_code == 253:
        actor = "keypad_code"
    elif trigger_code == 2:
        actor = "button"  # bouton du corps de serrure ou Fob : le journal n'a souvent pas d'authId
    elif entry.get("authId"):
        actor = "unknown"
    else:
        actor = "none"
    if entry.get("source") == 2 and actor in ("keypad_code", "keypad_nfc", "unknown", "none"):
        actor = "fingerprint"  # empreinte du Keypad 2 (source = 2 dans le journal)
    actor_name = None
    if show_names and key is None and pkey is None:
        raw_name = (auth or {}).get("name") or entry.get("name")
        actor_name = str(raw_name)[:64] if raw_name else None
    auth_id = str(entry["authId"]) if entry.get("authId") else None
    return ActivityEvent(
        log_id=str(log_id),
        date=date,
        smartlock_id=entry.get("smartlockId"),
        category=category,
        action=name_of(OPENER_LOG_ACTIONS if opener else LOG_ACTIONS, action_code, f"action_{action_code}"),
        trigger=name_of(LOG_TRIGGERS, trigger_code, f"trigger_{trigger_code}"),
        state=name_of(LOG_STATES, state_code, f"state_{state_code}"),
        source=name_of(LOG_SOURCES, entry.get("source"), "default"),
        actor_type=actor,
        reservation_key=key,
        success=state_code == 0,
        profile_key=pkey,
        profile_kind=pkind,
        actor_name=actor_name,
        auth_id=auth_id,
        device_type=device_type,
        ring_suppressed=bool(olog.get("flagDoorbellSuppression")) if opener and olog else None,
        opener_source=name_of(OPENER_SOURCES, olog.get("source"), "unknown") if opener and olog.get("source") is not None else None,
    )


def parse_log(
    entries: list[dict[str, Any]], auths: list[dict[str, Any]], prefix: str, *, show_names: bool = False,
) -> list[ActivityEvent]:
    """Entrées brutes -> événements, triés du plus ancien au plus récent."""
    by_id = {str(a.get("id")): a for a in auths if a.get("id")}
    events = [e for e in (classify(x, by_id, prefix, show_names=show_names) for x in entries) if e is not None]
    events.sort(key=lambda e: (e.date, e.log_id))
    return events


def is_relevant(event: ActivityEvent, *, include_door: bool = True) -> bool:
    """Événements publiés sur le bus HA : actions de verrou, codes refusés, portes."""
    if event.category in ("lock", "keypad_error", "ring", "opener"):
        return True
    return include_door and event.category == "door"


@dataclass(slots=True)
class LogCursor:
    """Curseur de lecture du journal (dernière date vue + ids déjà traités)."""

    date: str | None = None
    ids: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> LogCursor:
        data = data or {}
        return cls(date=data.get("date"), ids=list(data.get("ids", []))[-SEEN_IDS_MAX:])

    def as_dict(self) -> dict[str, Any]:
        return {"date": self.date, "ids": self.ids[-SEEN_IDS_MAX:]}


def select_new(entries: list[dict[str, Any]], cursor: LogCursor) -> list[dict[str, Any]]:
    """Garde les entrées jamais vues et avance le curseur (``fromDate`` inclusif)."""
    seen = set(cursor.ids)
    fresh = [e for e in entries if e.get("id") and str(e["id"]) not in seen]
    for e in sorted(fresh, key=lambda x: x.get("date", "")):
        cursor.ids.append(str(e["id"]))
        if e.get("date") and (cursor.date is None or e["date"] > cursor.date):
            cursor.date = e["date"]
    cursor.ids = cursor.ids[-SEEN_IDS_MAX:]
    return fresh


def find_arrivals(
    events: list[ActivityEvent],
    reservations: list[Reservation],
    settings: Settings,
    already: set[str],
) -> dict[str, datetime]:
    """Première ouverture réussie par un code géré pendant le séjour.

    Retourne ``{clé de réservation: date}`` pour les séjours sans arrivée déjà
    enregistrée (``already`` contient des clés). Le code (ou l'empreinte liée au
    code) doit être celui du séjour, et l'ouverture dans la fenêtre du code.
    """
    windows = code_windows(reservations, settings)
    found: dict[str, datetime] = {}
    for ev in events:  # ordre chronologique
        key = ev.reservation_key
        if (
            key is None or key in already or key in found or key not in windows
            or ev.category not in ("lock", "opener") or not ev.success or ev.trigger != "keypad"
            or ev.action not in ({LOG_ACTIONS[c] for c in UNLOCKING_ACTIONS} | {"opener_open"})
        ):
            continue
        start, end = windows[key]
        if start <= ev.date <= end:
            found[key] = ev.date
    return found


@dataclass(frozen=True, slots=True)
class PollSettings:
    base: timedelta = timedelta(minutes=5)
    arrival: timedelta = timedelta(minutes=1)
    before: timedelta = timedelta(hours=1)  # fenêtre « autour de l'arrivée »
    after: timedelta = timedelta(hours=3)


def near_arrival(now: datetime, reservations: list[Reservation], arrived: set[str], property_id: str, p: PollSettings) -> bool:
    """Vrai si une arrivée attendue (sans arrivée réelle) est proche."""
    for r in reservations:
        if reservation_key(property_id, r.uid) in arrived:
            continue
        if r.start - p.before <= now <= r.start + p.after:
            return True
    return False


def next_interval(base_or_arrival: timedelta, backoff_level: int) -> timedelta:
    """Applique le backoff exponentiel (429) : ×2 par niveau, plafonné à 30 min."""
    if backoff_level <= 0:
        return base_or_arrival
    capped: timedelta = min(base_or_arrival * (2 ** backoff_level), max(MAX_BACKOFF, base_or_arrival))
    return capped


def code_status(
    now: datetime,
    res: Reservation,
    settings: Settings,
    present_names: set[str],
    pending_names: set[str],
    name: str,
    window: tuple[datetime, datetime] | None = None,
) -> str:
    """État du code d'un séjour : planned | active | pending | deleted (``window`` : fenêtre bornée par ``code_windows``)."""
    frm, until = window or compute_window(res, settings)
    present = name in present_names
    pending = name in pending_names
    if now >= until:
        return "pending" if present else "deleted"
    if present:
        return "active" if now >= frm else "planned"
    if pending:
        return "pending"
    if now >= frm - timedelta(days=settings.create_days_before):
        return "pending"  # devrait exister : création en cours / à venir au prochain cycle
    return "planned"


def utc(dt: datetime) -> datetime:
    return dt.astimezone(timezone.utc)
