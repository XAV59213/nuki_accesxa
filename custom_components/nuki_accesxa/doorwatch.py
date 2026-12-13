"""Porte restée ouverte (module pur) : réglages par maison, décision d'alerte, rappels, report.

La décision ne dépend que de l'heure d'ouverture (``doorState`` du détecteur), des réglages de la maison et du contexte
(nuit, tout le monde parti, vacances, logement vide). Aucune action sur la serrure : l'intégration ne verrouille jamais
toute seule une porte ouverte. Aucune donnée personnelle n'y circule.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, overload

from .const import (
    CONF_DOOR_DELAY, CONF_DOOR_NOTIFY, CONF_DOOR_REMIND, CONF_DOOR_REMIND_MAX, CONF_DOOR_SNOOZE, CONF_DOOR_STRONG,
    CONF_DOOR_STRONG_DELAY, DEFAULT_DOOR_OPEN_MINUTES, DEFAULT_DOOR_REMIND, DEFAULT_DOOR_REMIND_MAX,
    DEFAULT_DOOR_SNOOZE, DEFAULT_DOOR_STRONG_DELAY, DOOR_REASONS,
)

DELAY_RANGE = (1, 240)
REMIND_RANGE = (0, 240)  # 0 = aucun rappel
REMIND_MAX_RANGE = (0, 20)
SNOOZE_RANGE = (5, 720)
STRONG_DELAY_RANGE = (1, 60)


def _int(value: Any, default: int, low: int, high: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, number))


@dataclass(frozen=True, slots=True)
class DoorSettings:
    delay_min: int
    remind_min: int
    remind_max: int
    snooze_min: int
    strong: bool
    strong_delay_min: int
    notify: bool


def parse_settings(prop: dict[str, Any], global_delay: int = DEFAULT_DOOR_OPEN_MINUTES) -> DoorSettings:
    """Réglages de la maison ; le délai par défaut est le réglage général « porte ouverte (minutes) »."""
    delay = _int(prop.get(CONF_DOOR_DELAY), _int(global_delay, DEFAULT_DOOR_OPEN_MINUTES, *DELAY_RANGE), *DELAY_RANGE)
    return DoorSettings(
        delay_min=delay,
        remind_min=_int(prop.get(CONF_DOOR_REMIND), DEFAULT_DOOR_REMIND, *REMIND_RANGE),
        remind_max=_int(prop.get(CONF_DOOR_REMIND_MAX), DEFAULT_DOOR_REMIND_MAX, *REMIND_MAX_RANGE),
        snooze_min=_int(prop.get(CONF_DOOR_SNOOZE), DEFAULT_DOOR_SNOOZE, *SNOOZE_RANGE),
        strong=bool(prop.get(CONF_DOOR_STRONG, True)),
        strong_delay_min=_int(prop.get(CONF_DOOR_STRONG_DELAY), DEFAULT_DOOR_STRONG_DELAY, *STRONG_DELAY_RANGE),
        notify=bool(prop.get(CONF_DOOR_NOTIFY, True)),
    )


@overload
def aware(value: datetime) -> datetime: ...
@overload
def aware(value: None) -> None: ...
@overload
def aware(value: datetime | None) -> datetime | None: ...
def aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def parse_iso(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return aware(value)
    if not isinstance(value, str) or not value:
        return None
    try:
        return aware(datetime.fromisoformat(value.replace("Z", "+00:00")))
    except ValueError:
        return None


def clean_reasons(reasons: Any) -> list[str]:
    """Raisons connues seulement, dans un ordre stable (jamais de texte libre dans un événement)."""
    given = set(reasons or [])
    return [r for r in DOOR_REASONS if r in given]


def threshold(s: DoorSettings, strong: bool) -> timedelta:
    """Délai avant l'alerte : raccourci quand le contexte est à risque (jamais plus long que le délai normal)."""
    minutes = min(s.delay_min, s.strong_delay_min) if (strong and s.strong) else s.delay_min
    return timedelta(minutes=minutes)


def remind_interval(s: DoorSettings, strong: bool) -> timedelta | None:
    """Intervalle entre deux rappels (moitié moins en alerte renforcée) ; ``None`` = aucun rappel."""
    if s.remind_min <= 0 or s.remind_max <= 0:
        return None
    return timedelta(minutes=max(1, s.remind_min // 2) if (strong and s.strong) else s.remind_min)


def is_left_open(opened_at: datetime | None, now: datetime, s: DoorSettings, strong: bool) -> bool:
    """Vrai tant que la porte est ouverte depuis plus que le délai (l'acquittement n'y change rien : la porte est ouverte)."""
    opened = aware(opened_at)
    return opened is not None and aware(now) - opened >= threshold(s, strong)


@dataclass(frozen=True, slots=True)
class Decision:
    kind: str  # alert | escalation | reminder
    level: str  # alert | strong


def decide(opened_at: datetime | None, now: datetime, s: DoorSettings, strong: bool, rec: dict[str, Any]) -> Decision | None:
    """Que faire à cet instant pour cette ouverture ? ``rec`` : état de l'ouverture (voir ``fresh_record``).

    * rien tant que le délai n'est pas atteint, après un acquittement ou pendant un report ;
    * ``alert`` : première alerte de l'ouverture ;
    * ``escalation`` : le contexte devient à risque (nuit, tout le monde parti…) alors qu'une alerte normale a déjà été envoyée ;
    * ``reminder`` : rappel à l'intervalle choisi, au plus ``remind_max`` fois.
    """
    opened, current = aware(opened_at), aware(now)
    if opened is None or not is_left_open(opened, current, s, strong):
        return None
    if rec.get("ack"):
        return None
    snooze = parse_iso(rec.get("snooze_until"))
    if snooze is not None and current < snooze:
        return None
    level = "strong" if (strong and s.strong) else "alert"
    last = parse_iso(rec.get("last_at"))
    if last is None:
        return Decision("alert", level)
    if level == "strong" and rec.get("level") != "strong":
        return Decision("escalation", level)
    interval = remind_interval(s, level == "strong")
    if interval is not None and int(rec.get("reminders", 0)) < s.remind_max and current - last >= interval:
        return Decision("reminder", level)
    return None


def fresh_record() -> dict[str, Any]:
    return {"alerted_at": None, "last_at": None, "level": None, "reminders": 0, "ack": False, "snooze_until": None}


def apply_decision(rec: dict[str, Any], decision: Decision, now: datetime) -> dict[str, Any]:
    out = dict(rec)
    stamp = aware(now).isoformat()
    out["last_at"] = stamp
    out["level"] = decision.level
    if decision.kind == "alert":
        out["alerted_at"] = stamp
    elif decision.kind == "reminder":
        out["reminders"] = int(out.get("reminders", 0)) + 1
    return out


def acknowledge(rec: dict[str, Any], now: datetime, *, snooze_minutes: int | None = None) -> dict[str, Any]:
    """Acquitte l'ouverture (plus de rappel jusqu'à la fermeture) ou la reporte de ``snooze_minutes`` minutes."""
    out = dict(rec)
    if snooze_minutes and snooze_minutes > 0:
        out["ack"] = False
        out["snooze_until"] = (aware(now) + timedelta(minutes=snooze_minutes)).isoformat()
    else:
        out["ack"] = True
        out["snooze_until"] = None
    return out
