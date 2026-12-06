"""Ménage automatique entre deux séjours (module pur) : créneau du code du profil ménage.

Le créneau commence au départ du voyageur (+ délai) et finit à la prochaine arrivée, bornée par
une heure de fin au plus tard et une durée maximale. Sans séjour suivant : rien (option « ignorer »)
ou une durée par défaut. Le code reste un code de profil géré (``NA-MEN-…``) : mêmes garde-fous.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta, tzinfo
from typing import Any

from .ical import Reservation

DEFAULT_DELAY_MIN = 0
DEFAULT_LENGTH_H = 4
DEFAULT_MAX_H = 12


@dataclass(frozen=True, slots=True)
class TurnoverSettings:
    enabled: bool = False
    profile_id: str | None = None
    delay_min: int = DEFAULT_DELAY_MIN
    latest_end: time | None = None
    skip_if_no_next: bool = True
    default_hours: int = DEFAULT_LENGTH_H
    max_hours: int = DEFAULT_MAX_H


def parse_settings(raw: dict[str, Any] | None) -> TurnoverSettings:
    raw = raw or {}
    latest = raw.get("latest_end")
    lt: time | None = None
    if isinstance(latest, str) and latest:
        try:
            hh, mm = latest.split(":")[:2]
            lt = time(int(hh), int(mm))
        except ValueError:
            lt = None
    return TurnoverSettings(
        enabled=bool(raw.get("enabled")),
        profile_id=raw.get("profile_id") or None,
        delay_min=max(0, min(720, int(raw.get("delay_min", DEFAULT_DELAY_MIN) or 0))),
        latest_end=lt,
        skip_if_no_next=bool(raw.get("skip_if_no_next", True)),
        default_hours=max(1, min(24, int(raw.get("default_hours", DEFAULT_LENGTH_H) or DEFAULT_LENGTH_H))),
        max_hours=max(1, min(48, int(raw.get("max_hours", DEFAULT_MAX_H) or DEFAULT_MAX_H))),
    )


def settings_to_dict(s: TurnoverSettings) -> dict[str, Any]:
    return {
        "enabled": s.enabled, "profile_id": s.profile_id, "delay_min": s.delay_min,
        "latest_end": s.latest_end.strftime("%H:%M") if s.latest_end else None,
        "skip_if_no_next": s.skip_if_no_next, "default_hours": s.default_hours, "max_hours": s.max_hours,
    }


def _window_after(i: int, ordered: list[Reservation], s: TurnoverSettings, tz: tzinfo) -> tuple[datetime, datetime] | None:
    res = ordered[i]
    start = res.end + timedelta(minutes=s.delay_min)
    nxt = next((r for r in ordered[i + 1:] if r.start >= res.end), None)
    if nxt is not None:
        end = nxt.start
    elif s.skip_if_no_next:
        return None
    else:
        end = start + timedelta(hours=s.default_hours)
    end = min(end, start + timedelta(hours=s.max_hours))
    if s.latest_end is not None:
        local = start.astimezone(tz)
        cap = datetime.combine(local.date(), s.latest_end, tz)
        if cap <= local:
            cap += timedelta(days=1)
        end = min(end, cap)
    if end <= start:
        return None
    return start, end


def turnover_windows(reservations: list[Reservation], s: TurnoverSettings, tz: tzinfo) -> list[tuple[datetime, datetime]]:
    """Tous les créneaux de ménage (un après chaque séjour), triés."""
    if not s.enabled:
        return []
    ordered = sorted(reservations, key=lambda r: (r.start, r.end))
    out = [w for i in range(len(ordered)) if (w := _window_after(i, ordered, s, tz)) is not None]
    return sorted(out)


def current_window(reservations: list[Reservation], s: TurnoverSettings, tz: tzinfo, now: datetime) -> tuple[datetime, datetime] | None:
    """Créneau en cours ou prochain (celui qui pilote le code du profil ménage)."""
    for w in turnover_windows(reservations, s, tz):
        if w[1] > now:
            return w
    return None


def slots_between(windows: list[tuple[datetime, datetime]], start: datetime, end: datetime, tz: tzinfo) -> list[dict[str, Any]]:
    """Créneaux pour la carte calendrier (un par jour couvert, heures locales)."""
    out: list[dict[str, Any]] = []
    for ws, we in windows:
        if we <= start or ws >= end:
            continue
        a, b = ws.astimezone(tz), we.astimezone(tz)
        day = a.date()
        while day <= b.date():
            frm = a.strftime("%H:%M") if day == a.date() else "00:00"
            until = b.strftime("%H:%M") if day == b.date() else "23:59"
            if frm != until:
                out.append({"date": day.isoformat(), "from": frm, "until": until, "turnover": True})
            day += timedelta(days=1)
    return out
