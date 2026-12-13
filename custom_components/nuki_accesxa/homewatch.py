"""Surveillance de la maison : sécurité de nuit, bilan de la semaine, batterie anticipée et photos (module pur).

Aucune dépendance à Home Assistant. Aucun code, aucun nom Nuki : le bilan ne manipule que des libellés de profils
locaux, des groupes et des compteurs. Les modules ``entries_ha``, ``photos_ha``, ``night_ha``, ``report_ha`` et
``battery_ha`` branchent ces règles sur Home Assistant.
"""

from __future__ import annotations

import re
import secrets
from datetime import date, datetime, timedelta, timezone, tzinfo
from typing import Any
from collections.abc import Iterable

from .const import (
    BATTERY_JUMP_PCT, BATTERY_MAX_DAYS, BATTERY_MIN_POINTS, BATTERY_MIN_SPAN_DAYS, BATTERY_POINTS_MAX,
    BATTERY_REPLACE_PCT,
)
from .household import (
    ALL_DAYS, EARLY_VISIT_MIN, EXPECTED_KINDS, GROUP_ORDER, SLOT_END_GRACE_MIN, Sched, group_of, hhmm_to_min, slots_on,
)

PHOTO_ID_RE = re.compile(r"^[0-9a-f]{20}$")
REPORT_GROUPS: tuple[str, ...] = (*GROUP_ORDER, "temp", "unknown")
REPORT_TOP = 8  # profils listés dans le bilan


# --------------------------------------------------------------------------- horaires
def parse_dt(value: Any) -> datetime | None:
    """Date ISO → datetime avec fuseau (UTC si absent) ; invalide → None."""
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        out = datetime.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None
    return out if out.tzinfo else out.replace(tzinfo=timezone.utc)


def in_night(minutes: int, start: int, end: int) -> bool:
    """``minutes`` (depuis minuit) est dans la fenêtre de nuit ; la fenêtre peut passer minuit (23:00 → 06:00).

    Début = fin : pas de nuit (fenêtre vide).
    """
    if start == end:
        return False
    if start < end:
        return start <= minutes < end
    return minutes >= start or minutes < end


def night_window(start: Any, end: Any, default_start: int = 23 * 60, default_end: int = 6 * 60) -> tuple[int, int]:
    return hhmm_to_min(start, default_start), hhmm_to_min(end, default_end)


def night_id(when_local: datetime, start: int, end: int) -> str | None:
    """Identifiant de la nuit (date de son début, au format ISO) ; None si l'instant n'est pas de nuit."""
    minutes = when_local.hour * 60 + when_local.minute
    if not in_night(minutes, start, end):
        return None
    day = when_local.date()
    if start > end and minutes < end:  # après minuit : la nuit a commencé la veille
        day -= timedelta(days=1)
    return day.isoformat()


def is_night_at(when: datetime, tz: tzinfo, start: int, end: int) -> bool:
    local = when.astimezone(tz)
    return in_night(local.hour * 60 + local.minute, start, end)


def night_should_alert(entry: dict[str, Any], *, alert_family: bool, silent_persons: Iterable[str]) -> bool:
    """Une entrée de nuit déclenche une alerte, sauf famille non demandée ou personne rendue silencieuse."""
    if entry.get("person") and entry["person"] in set(silent_persons):
        return False
    if entry.get("family") and not alert_family:
        return False
    return True


def door_open_critical(opened_at: datetime | None, now: datetime, minutes: int, already: bool) -> bool:
    """Porte restée ouverte plus de ``minutes`` minutes (une seule fois par ouverture)."""
    if opened_at is None or already:
        return False
    return now - opened_at >= timedelta(minutes=max(1, minutes))


def report_due(now_local: datetime, day: str, hhmm: Any, last_sent: Any) -> bool:
    """Le bilan est dû : bon jour, heure atteinte, pas déjà envoyé aujourd'hui (rattrapage le jour même après un redémarrage)."""
    if ALL_DAYS[now_local.weekday()] != day:
        return False
    if now_local.hour * 60 + now_local.minute < hhmm_to_min(hhmm, 19 * 60):
        return False
    last = parse_dt(last_sent)
    return last is None or last.astimezone(now_local.tzinfo).date() != now_local.date()


# --------------------------------------------------------------------------- photos
def new_photo_id() -> str:
    return secrets.token_hex(10)


def valid_photo_id(value: Any) -> bool:
    return isinstance(value, str) and bool(PHOTO_ID_RE.match(value))


def expired(created: Any, now: datetime, days: int) -> bool:
    """La photo dépasse la durée de conservation."""
    dt = parse_dt(created)
    return dt is None or now - dt >= timedelta(days=max(1, days))


def photos_to_purge(entries: list[dict[str, Any]], now: datetime, days: int) -> list[str]:
    """Identifiants de photos expirées (les entrées gardent leur trace, sans photo)."""
    return [e["photo"] for e in entries if e.get("photo") and expired(e.get("at"), now, days)]


def orphan_files(names: Iterable[str], known: Iterable[str]) -> list[str]:
    """Fichiers du dossier de photos qu'aucune entrée ne référence (``<id>.jpg``)."""
    keep = set(known)
    out = []
    for name in names:
        stem, _, ext = name.rpartition(".")
        if ext == "jpg" and valid_photo_id(stem) and stem not in keep:
            out.append(name)
    return out


# --------------------------------------------------------------------------- entrées d'accès
def make_entry(
    *, when: datetime, pid: str, lock: str, kind: str | None, profile_id: str | None, label: str | None,
    person: str | None, family: bool, method: str | None, temp: bool, outside: bool, night: bool,
) -> dict[str, Any]:
    """Enregistrement d'une entrée identifiée : libellés locaux seulement, ni code ni nom Nuki."""
    group = "temp" if temp else ("unknown" if not kind else group_of(kind))
    return {
        "id": secrets.token_hex(4), "at": when.isoformat(), "pid": pid, "lock": str(lock)[-4:], "kind": kind,
        "group": group, "profile_id": profile_id, "label": label, "person": person, "family": bool(family),
        "method": method, "temp": bool(temp), "outside": bool(outside), "night": bool(night), "photo": None,
    }


def trim_entries(entries: list[dict[str, Any]], limit: int, now: datetime, keep_days: int = 100) -> list[dict[str, Any]]:
    """Garde les entrées récentes (au plus ``limit``) ; les plus anciennes que ``keep_days`` jours disparaissent."""
    cutoff = now - timedelta(days=keep_days)
    kept = [e for e in entries if (parse_dt(e.get("at")) or now) >= cutoff]
    return kept[-limit:]


# --------------------------------------------------------------------------- bilan de la semaine
def week_days(now_local: datetime, days: int = 7) -> list[date]:
    today = now_local.date()
    return [today - timedelta(days=i) for i in range(days - 1, -1, -1)]


def care_summary(
    profiles: list[dict[str, Any]], entries: list[dict[str, Any]], now_local: datetime, tz: tzinfo, days: int = 7,
) -> list[dict[str, Any]]:
    """Visites de soins prévues / faites / manquées par profil attendu (médecin, infirmier, ménage, gardien).

    Un créneau du jour n'est jugé qu'une fois terminé (+ tolérance). Un passage jusqu'à 1 h avant le créneau compte.
    """
    by_profile: dict[str, list[datetime]] = {}
    for e in entries:
        dt = parse_dt(e.get("at"))
        if dt and e.get("profile_id"):
            by_profile.setdefault(e["profile_id"], []).append(dt.astimezone(tz))
    out: list[dict[str, Any]] = []
    for prof in profiles:
        sched: Sched | None = prof.get("sched")
        if prof.get("kind") not in EXPECTED_KINDS or sched is None:
            continue
        planned = done = 0
        for day in week_days(now_local, days):
            for a, b in slots_on(sched, day):
                start = datetime(day.year, day.month, day.day, tzinfo=tz) + timedelta(minutes=a)
                end = datetime(day.year, day.month, day.day, tzinfo=tz) + timedelta(minutes=b + SLOT_END_GRACE_MIN)
                if end > now_local:
                    continue  # créneau pas encore terminé
                planned += 1
                lo = start - timedelta(minutes=EARLY_VISIT_MIN)
                if any(lo <= t <= end for t in by_profile.get(prof["id"], [])):
                    done += 1
        if planned:
            out.append({"id": prof["id"], "label": prof["label"], "kind": prof["kind"],
                        "planned": planned, "done": done, "missed": planned - done})
    return out


def build_report(
    now: datetime, tz: tzinfo, entries: list[dict[str, Any]], profiles: list[dict[str, Any]], *,
    temp_created: int = 0, batteries: list[dict[str, Any]] | None = None, days: int = 7,
) -> dict[str, Any]:
    """Bilan des ``days`` derniers jours (jour courant inclus) : compteurs, groupes, soins, hors créneau, nuit, batterie."""
    now_local = now.astimezone(tz)
    first = week_days(now_local, days)[0]
    start = datetime(first.year, first.month, first.day, tzinfo=tz)
    mine = [e for e in entries if (dt := parse_dt(e.get("at"))) and start <= dt.astimezone(tz) <= now_local]
    groups = dict.fromkeys(REPORT_GROUPS, 0)
    per_profile: dict[str, dict[str, Any]] = {}
    labels = {p["id"]: p["label"] for p in profiles}
    for e in mine:
        group = e.get("group")
        groups[group if isinstance(group, str) and group in groups else "unknown"] += 1
        key = e.get("profile_id") or f"{e.get('group')}:{e.get('label') or ''}"
        slot = per_profile.setdefault(key, {
            "id": e.get("profile_id"), "label": labels.get(e.get("profile_id")) or e.get("label"),
            "group": e.get("group"), "count": 0})
        slot["count"] += 1
    top = sorted(per_profile.values(), key=lambda x: (-x["count"], str(x["label"])))[:REPORT_TOP]
    care = care_summary(profiles, entries, now_local, tz, days)
    return {
        "from": start.isoformat(), "to": now_local.isoformat(), "days": days, "total": len(mine), "groups": groups,
        "profiles": top, "care": care,
        "care_totals": {k: sum(c[k] for c in care) for k in ("planned", "done", "missed")},
        "outside": sum(1 for e in mine if e.get("outside")), "night": sum(1 for e in mine if e.get("night")),
        "temp": {"created": int(temp_created), "used": sum(1 for e in mine if e.get("temp"))},
        "batteries": batteries or [],
    }


# --------------------------------------------------------------------------- batterie anticipée
def add_battery_point(
    points: list[list[Any]], now: datetime, pct: Any, charging: Any = False, *, min_gap_h: float = 6.0,
) -> bool:
    """Ajoute un relevé ``[date, pct]`` (pas pendant la charge, pas plus d'un toutes les 6 h sauf changement ≥ 2 points).

    Retourne True si la liste a changé. Conserve au plus ``BATTERY_POINTS_MAX`` relevés sur 120 jours.
    """
    if charging or not isinstance(pct, (int, float)) or isinstance(pct, bool) or not 0 <= pct <= 100:
        return False
    if points:
        last_dt, last_pct = parse_dt(points[-1][0]), points[-1][1]
        if last_dt and now - last_dt < timedelta(hours=min_gap_h) and abs(pct - last_pct) < 2:
            return False
    points.append([now.isoformat(), int(round(pct))])
    cutoff = now - timedelta(days=120)
    points[:] = [p for p in points if (parse_dt(p[0]) or now) >= cutoff][-BATTERY_POINTS_MAX:]
    return True


def _fit(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """Régression linéaire (moindres carrés) : (pente, ordonnée à l'origine)."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return 0.0, my
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return slope, my - slope * mx


def estimate_battery(
    points: list[list[Any]], now: datetime, *, window_days: int = 60, replace_pct: int = BATTERY_REPLACE_PCT,
) -> dict[str, Any]:
    """Estime les jours restants avant ``replace_pct`` %, par régression linéaire sur la fenêtre (30 à 90 jours).

    ``reason`` : ``ok`` (estimation), ``low`` (déjà sous le seuil), ``few_points``, ``short_span`` (trop peu de recul),
    ``flat`` (pas de baisse mesurable) ou ``no_data``. Une remontée d'au moins ``BATTERY_JUMP_PCT`` points
    (pile changée, recharge) repart d'une tendance neuve.
    """
    parsed = sorted(
        ((dt, float(p[1])) for p in points if (dt := parse_dt(p[0])) and dt <= now and isinstance(p[1], (int, float))),
        key=lambda x: x[0],
    )
    parsed = [x for x in parsed if x[0] >= now - timedelta(days=max(1, window_days))]
    if not parsed:
        return {"reason": "no_data", "days": None, "date": None, "pct": None, "points": 0, "slope_per_day": None,
                "swap": False}
    swap_at = None
    for i in range(1, len(parsed)):
        if parsed[i][1] - parsed[i - 1][1] >= BATTERY_JUMP_PCT:
            swap_at = i
    swapped = swap_at is not None
    if swap_at is not None:
        parsed = parsed[swap_at:]
    current = parsed[-1][1]
    base: dict[str, Any] = {"pct": int(current), "points": len(parsed), "swap": swapped, "slope_per_day": None}
    if current <= replace_pct:
        return {**base, "reason": "low", "days": 0.0, "date": now.isoformat()}
    if len(parsed) < BATTERY_MIN_POINTS:
        return {**base, "reason": "few_points", "days": None, "date": None}
    t0 = parsed[0][0]
    xs = [(dt - t0).total_seconds() / 86400 for dt, _ in parsed]
    if xs[-1] < BATTERY_MIN_SPAN_DAYS:
        return {**base, "reason": "short_span", "days": None, "date": None}
    slope, intercept = _fit(xs, [v for _, v in parsed])
    base["slope_per_day"] = round(slope, 3)
    if slope > -0.02:
        return {**base, "reason": "flat", "days": None, "date": None}
    fitted_now = intercept + slope * xs[-1]
    level = min(current, fitted_now) if fitted_now > replace_pct else current  # prudence : on part du plus bas
    days = max(0.0, (level - replace_pct) / -slope)
    if days > BATTERY_MAX_DAYS:
        return {**base, "reason": "flat", "days": None, "date": None}
    return {**base, "reason": "ok", "days": round(days, 1), "date": (now + timedelta(days=days)).isoformat()}


def battery_reminder_due(est: dict[str, Any], remind_days: int, last_reminded: Any, now: datetime) -> bool:
    """Rappel à ``remind_days`` jours (ou moins) de l'échéance, une fois par période de 3 jours."""
    days = est.get("days")
    if days is None or days > remind_days:
        return False
    last = parse_dt(last_reminded)
    return last is None or now - last >= timedelta(days=3)
