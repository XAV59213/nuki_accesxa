"""Maison principale : présence de la famille, passages et visites par type de profil (module pur).

Aucun code, aucun nom Nuki : les libellés et les noms de personnes sont locaux à Home Assistant.

* Famille liée à des entités ``person`` : présence = état de la personne (``home``).
* Les autres profils (médecin, infirmier, ménage, amis, gardien, personnalisé) n'ont pas de présence mesurée :
  « sur place » est une **estimation** déduite du dernier passage au Keypad ou à l'empreinte (le Keypad ne signale
  pas la sortie), bornée par la fin du créneau prévu.
* Visites : passages rapprochés (moins de 10 min) comptés comme une seule visite.
* Visite manquée : créneau du jour terminé sans aucun passage (médecin, infirmier, ménage, gardien).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, tzinfo
from typing import Any

# Groupes affichés dans la carte : Famille / Soignants / Amis / Services / Autres
GROUPS: dict[str, tuple[str, ...]] = {
    "family": ("family",),
    "carers": ("doctor", "nurse"),
    "friends": ("friends",),
    "services": ("cleaning", "guardian"),
    "other": ("custom",),
}
GROUP_ORDER: tuple[str, ...] = tuple(GROUPS)
KIND_GROUP: dict[str, str] = {k: g for g, kinds in GROUPS.items() for k in kinds}

EXPECTED_KINDS = frozenset({"doctor", "nurse", "cleaning", "guardian"})  # une visite est attendue pendant le créneau
ON_SITE_HOURS: dict[str, float] = {
    "doctor": 1.5, "nurse": 1.5, "cleaning": 4.0, "guardian": 2.0, "friends": 8.0, "family": 8.0, "custom": 3.0,
}
VISIT_GAP = timedelta(minutes=10)
OUTSIDE_TOLERANCE_MIN = 5
EARLY_VISIT_MIN = 60  # un passage jusqu'à 1 h avant le créneau compte pour la visite du créneau
SLOT_END_GRACE_MIN = 30  # « sur place » reste vrai jusqu'à 30 min après la fin du créneau
ALL_DAYS: tuple[str, ...] = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def group_of(kind: str | None) -> str:
    return KIND_GROUP.get(kind or "", "other")


@dataclass(frozen=True, slots=True)
class Sched:
    """Créneau récurrent : jours, heures (minutes depuis minuit) et dates facultatives."""

    weekdays: tuple[str, ...]
    t_from: int
    t_until: int
    date_from: date | None = None
    date_to: date | None = None


def hhmm_to_min(value: Any, default: int = 0) -> int:
    try:
        h, m = str(value).split(":")[:2]
        return max(0, min(1439, int(h) * 60 + int(m)))
    except (ValueError, TypeError):
        return default


def min_to_hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _to_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str) and value:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
        except ValueError:
            return None
    return None


def sched_from_dict(d: dict[str, Any]) -> Sched:
    """Créneau d'un profil ou d'une autorisation importée (clés ``weekdays``, ``time_from``, ``time_until``, ``date_from``, ``date_to``)."""
    days = tuple(x for x in (d.get("weekdays") or ALL_DAYS) if x in ALL_DAYS) or ALL_DAYS
    return Sched(days, hhmm_to_min(d.get("time_from"), 0), hhmm_to_min(d.get("time_until"), 1439),
                 _to_date(d.get("date_from")), _to_date(d.get("date_to")))


def slots_on(sched: Sched | None, day: date) -> list[tuple[int, int]]:
    """Créneaux du jour (liste vide : aucun, ou profil piloté par un calendrier)."""
    if sched is None:
        return []
    if ALL_DAYS[day.weekday()] not in sched.weekdays:
        return []
    if sched.date_from is not None and day < sched.date_from:
        return []
    if sched.date_to is not None and day > sched.date_to:
        return []
    return [(sched.t_from, sched.t_until)]


def is_outside(sched: Sched | None, when: datetime, tz: tzinfo) -> bool:
    """Vrai si ``when`` tombe hors du créneau prévu (tolérance de 5 min) ; sans créneau connu : jamais."""
    if sched is None:
        return False
    local = when.astimezone(tz)
    slots = slots_on(sched, local.date())
    if not slots:
        return True
    minutes = local.hour * 60 + local.minute
    return not any(a - OUTSIDE_TOLERANCE_MIN <= minutes <= b + OUTSIDE_TOLERANCE_MIN for a, b in slots)


def merge_visits(times: list[datetime], gap: timedelta = VISIT_GAP) -> list[datetime]:
    """Début de chaque visite : les passages à moins de ``gap`` du précédent n'en font qu'une."""
    out: list[datetime] = []
    last: datetime | None = None
    for t in sorted(times):
        if last is None or t - last > gap:
            out.append(t)
        last = t
    return out


def visit_counts(times: list[datetime], now: datetime, tz: tzinfo) -> tuple[int, int]:
    """(visites aujourd'hui, visites sur les 7 derniers jours jour courant inclus)."""
    today = now.astimezone(tz).date()
    week_start = today - timedelta(days=6)
    visits = [v.astimezone(tz).date() for v in merge_visits(times)]
    return sum(1 for d in visits if d == today), sum(1 for d in visits if week_start <= d <= today)


def person_home(state: str | None) -> bool | None:
    """Présence d'une personne HA : ``home`` / autre zone ou ``not_home`` / inconnue."""
    if state is None or state in ("unknown", "unavailable", ""):
        return None
    return state == "home"


def on_site_estimate(kind: str, last: datetime | None, now: datetime, tz: tzinfo, slots_today: list[tuple[int, int]]) -> bool:
    """Estimation « sur place » d'après le dernier passage (aucune mesure de sortie)."""
    if last is None:
        return False
    if now - last > timedelta(hours=ON_SITE_HOURS.get(kind, 3.0)) or last > now + timedelta(minutes=1):
        return False
    local = now.astimezone(tz)
    if slots_today and last.astimezone(tz).date() == local.date():
        end = max(b for _, b in slots_today) + SLOT_END_GRACE_MIN
        if local.hour * 60 + local.minute > end:
            return False
    return True


def build_entry(
    *, entry_id: str, source: str, kind: str | None, label: str, person: str | None, person_name: str | None,
    person_state: str | None, enabled: bool, status: str | None, sched: Sched | None,
    times: list[datetime], now: datetime, tz: tzinfo, last_pass: datetime | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Vue d'un profil (ou d'un membre de la famille) : présence, visites, créneaux du jour, alertes. Aucun code."""
    kind = kind or "custom"
    local = now.astimezone(tz)
    day_slots = slots_on(sched, local.date())
    visits = merge_visits(times)
    last = max([*times, *([last_pass] if last_pass else [])], default=None)
    today_n, week_n = visit_counts(times, now, tz)
    home = person_home(person_state) if person else None
    if person and home is not None:
        present, presence = home, "person"
    else:
        present, presence = on_site_estimate(kind, last, now, tz, day_slots), "log"
    minutes = local.hour * 60 + local.minute
    missed = False
    if kind in EXPECTED_KINDS and enabled and status in ("active", "pending") and day_slots:
        start, end = day_slots[0]
        seen = any(
            v.astimezone(tz).date() == local.date() and v.astimezone(tz).hour * 60 + v.astimezone(tz).minute >= start - EARLY_VISIT_MIN
            for v in visits)
        missed = minutes > end and not seen
    outside_today = sum(1 for t in times if t.astimezone(tz).date() == local.date() and is_outside(sched, t, tz))
    return {
        **(extra or {}),
        "id": entry_id, "source": source, "kind": kind, "group": group_of(kind), "label": label,
        "person": person, "person_name": person_name, "enabled": enabled, "status": status,
        "present": present, "presence": presence if present is not None else None,
        "last_visit": last.isoformat() if last else None,
        "visits_today": today_n, "visits_week": week_n,
        "slots_today": [{"from": min_to_hhmm(a), "until": min_to_hhmm(b)} for a, b in day_slots],
        "missed": missed, "outside_today": outside_today,
        "date_to": sched.date_to.isoformat() if sched and sched.date_to else None,
    }


def group_entries(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Regroupe les entrées par groupe (ordre fixe) ; les groupes vides sont omis."""
    out = []
    for g in GROUP_ORDER:
        rows = sorted((e for e in entries if e["group"] == g), key=lambda e: (not e["present"], str(e["label"]).casefold()))
        if rows:
            out.append({
                "id": g, "entries": rows, "present": sum(1 for e in rows if e["present"]),
                "missed": sum(1 for e in rows if e["missed"]), "total": len(rows),
            })
    return out


def family_summary(persons: list[dict[str, Any]]) -> dict[str, Any]:
    """Famille : nombre à la maison, liste, et indicateur « quelqu'un »."""
    known = [p for p in persons if p.get("home") is not None]
    home = [p for p in persons if p.get("home")]
    return {
        "persons": persons, "count": len(home), "names": [p["name"] for p in home],
        "someone_home": (len(home) > 0) if known else None,
    }


def person_transition(old: str | None, new: str | None) -> str | None:
    """``arrived`` / ``left`` quand une personne passe de ou vers ``home`` ; ``None`` sinon (y compris démarrage)."""
    a, b = person_home(old), person_home(new)
    if a is None or b is None or a == b:
        return None
    return "arrived" if b else "left"
