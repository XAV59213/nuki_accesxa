"""Analyse minimale d'un flux iCal de réservations (module pur, sans dépendance HA).

Gère : dépliage des lignes, DTSTART/DTEND en DATE ou DATE-TIME (UTC, flottant,
TZID), SUMMARY, UID, DESCRIPTION, STATUS:CANCELLED. Pas de RRULE (les flux
Airbnb/Booking n'en contiennent pas).

Les fuseaux nommés (TZID) sont lus dans la base de fuseaux du système (ZoneInfo) : cette lecture touche
le disque. Depuis une coroutine, appeler parse_ics dans l'exécuteur
(await hass.async_add_executor_job(partial(parse_ics, ...))), jamais directement dans la boucle d'événements.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, tzinfo
import re
from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True)
class Reservation:
    """Une réservation normalisée (dates/heures avec fuseau)."""

    uid: str
    start: datetime
    end: datetime
    summary: str = ""
    description: str = ""

    def __repr__(self) -> str:  # ne jamais exposer summary/description dans les logs
        return f"Reservation(start={self.start.isoformat()}, end={self.end.isoformat()})"


def unfold(text: str) -> list[str]:
    """Déplie les lignes iCal (RFC 5545 §3.1)."""
    lines: list[str] = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if raw[:1] in (" ", "\t") and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw)
    return lines


def _unescape(value: str) -> str:
    return (
        value.replace("\\n", "\n").replace("\\N", "\n").replace("\\,", ",")
        .replace("\\;", ";").replace("\\\\", "\\")
    )


def _parse_dt(
    value: str, params: dict[str, str], default_tz: tzinfo
) -> tuple[datetime | date, bool]:
    """Retourne (valeur, est_date_seule)."""
    value = value.strip()
    if params.get("VALUE") == "DATE" or re.fullmatch(r"\d{8}", value):
        return datetime.strptime(value, "%Y%m%d").date(), True
    if value.endswith("Z"):
        return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(
            tzinfo=UTC
        ), False
    naive = datetime.strptime(value, "%Y%m%dT%H%M%S")
    tzid = params.get("TZID")
    tz: tzinfo = default_tz
    if tzid:
        try:
            tz = ZoneInfo(tzid)
        except Exception:  # fuseau inconnu : on retombe sur le fuseau par défaut
            tz = default_tz
    return naive.replace(tzinfo=tz), False


def parse_ics(
    text: str,
    *,
    default_tz: tzinfo,
    checkin: time,
    checkout: time,
    ignore_patterns: tuple[str, ...] = (),
) -> list[Reservation]:
    """Transforme un flux iCal en liste triée de réservations.

    Les événements en dates seules (cas Airbnb/Booking) reçoivent l'heure
    d'arrivée / de départ par défaut. Les événements dont le SUMMARY contient un
    motif ignoré (« Not available »…) sont écartés, ainsi que STATUS:CANCELLED.
    """
    events: list[dict[str, tuple[str, dict[str, str]]]] = []
    current: dict[str, tuple[str, dict[str, str]]] | None = None
    for line in unfold(text):
        if line == "BEGIN:VEVENT":
            current = {}
        elif line == "END:VEVENT":
            if current is not None:
                events.append(current)
            current = None
        elif current is not None and ":" in line:
            head, _, value = line.partition(":")
            name, *plist = head.split(";")
            params = {}
            for p in plist:
                k, _, v = p.partition("=")
                params[k.upper()] = v.strip('"')
            current[name.upper()] = (value, params)

    result: list[Reservation] = []
    patterns = tuple(p.lower() for p in ignore_patterns)
    for ev in events:
        if "DTSTART" not in ev:
            continue
        summary = _unescape(ev.get("SUMMARY", ("", {}))[0])
        if ev.get("STATUS", ("", {}))[0].upper() == "CANCELLED":
            continue
        if any(p in summary.lower() for p in patterns):
            continue
        try:
            start, start_is_date = _parse_dt(*ev["DTSTART"], default_tz)
            if "DTEND" in ev:
                end, _ = _parse_dt(*ev["DTEND"], default_tz)
            else:
                end = start
        except ValueError:
            continue
        if isinstance(start, datetime):
            start_dt = start
        else:
            start_dt = datetime.combine(start, checkin, tzinfo=default_tz)
        if isinstance(end, datetime):
            end_dt = end
        else:
            end_dt = datetime.combine(end, checkout, tzinfo=default_tz)
        if end_dt <= start_dt:
            end_dt = start_dt + timedelta(hours=1)
        uid = ev.get("UID", ("",))[0] or f"{start_dt.isoformat()}|{end_dt.isoformat()}"
        result.append(
            Reservation(
                uid=uid.strip(),
                start=start_dt,
                end=end_dt,
                summary=summary,
                description=_unescape(ev.get("DESCRIPTION", ("", {}))[0]),
            )
        )
    result.sort(key=lambda r: (r.start, r.uid))
    return result
