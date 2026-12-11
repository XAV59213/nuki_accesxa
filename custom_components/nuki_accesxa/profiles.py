"""Profils d'accès récurrents (résidence principale, intervenants) — module pur.

Un profil = un code Keypad créé automatiquement sur chaque serrure du logement, limité à des
jours de la semaine, à une plage horaire et à des dates optionnelles (``allowedWeekDays``,
``allowedFromTime`` / ``allowedUntilTime``, ``allowedFromDate`` / ``allowedUntilDate``).
Le nom envoyé à Nuki est ``NA-<TYPE>-<id>`` (ex. ``NA-MEN-1a2b3c4d``) : aucun nom de
personne ne quitte Home Assistant, le libellé lisible reste local.

Cycle de vie : création (à ``create_days_before`` jours d'une date de début), mise à jour des
horaires/dates, suspension (``enabled=false``, le code est conservé pour la reprise),
suppression à l'expiration ou quand le profil est retiré (code orphelin).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, tzinfo
import re
import secrets
import hashlib
from typing import Any

from .authz import AuthzError, WEEKDAY_BITS, build_update_payload, weekdays_mask
from .codes import KIND_CODES, managed_name, parse_managed
from .rotation import keypad_auths, parse_nuki_date, to_nuki_date

NON_PROFILE_KINDS = ("guest", "temp", "stay_cleaning")  # codes gérés qui ne sont pas des profils
PROFILE_KINDS: tuple[str, ...] = tuple(k for k in KIND_CODES if k not in NON_PROFILE_KINDS)
DAYS: tuple[str, ...] = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
LABEL_MAX = 40
TITLE_FILTER_MAX = 40
_PERSON_RE = re.compile(r"person\.[a-z0-9_]+")
DAY_END = 1439  # minutes depuis minuit
_TOLERANCE = timedelta(minutes=2)


class ProfileError(ValueError):
    """Profil invalide."""


@dataclass(frozen=True, slots=True)
class Profile:
    id: str
    kind: str
    label: str  # libellé lisible : reste local, jamais envoyé à Nuki
    weekdays: tuple[str, ...]
    time_from: int
    time_until: int
    date_from: date | None = None
    date_to: date | None = None
    enabled: bool = True
    notify: bool = True
    calendar_entity: str | None = None
    members: tuple[str, ...] = ()  # profil Famille : entités person liées (un code par membre)
    notify_member: bool = False  # prévenir le membre sur son téléphone HA (jamais le code)
    turnover: bool = False  # profil « ménage entre deux séjours » (calculé, jamais enregistré)
    keep_code: bool = False  # profil lié à un calendrier : même code d'un événement à l'autre (désactivé entre deux)
    title_filter: str = ""  # profil lié à un calendrier : seuls les événements dont le titre contient ce texte comptent

    @property
    def keeps_code(self) -> bool:
        """Code fixe : désactivé (jamais supprimé) entre deux événements du calendrier."""
        return self.keep_code and bool(self.calendar_entity) and not self.turnover

    @property
    def mask(self) -> int:
        return weekdays_mask(list(self.weekdays))

    @property
    def calendar_driven(self) -> bool:
        """Code piloté par une fenêtre (événement de calendrier ou créneau de ménage entre séjours)."""
        return bool(self.calendar_entity) or self.turnover


@dataclass(frozen=True, slots=True)
class Slot:
    """Un code Keypad : un profil, ou un membre d'un profil Famille."""

    key: str  # 8 hex, suffixe du nom Nuki
    profile: Profile
    person: str | None = None


def member_key(profile_id: str, person: str) -> str:
    return hashlib.sha256(f"{profile_id}\x00{person}".encode()).hexdigest()[:8]


def expand(profile: Profile) -> list[Slot]:
    """Un code par membre lié (Famille) ; sinon un seul code pour le profil."""
    if profile.kind == "family" and profile.members:
        return [Slot(member_key(profile.id, m), profile, m) for m in profile.members]
    return [Slot(profile.id, profile)]


def new_profile_id() -> str:
    return secrets.token_hex(4)


def _minutes(value: Any, name: str) -> int:
    if isinstance(value, bool):
        raise ProfileError(f"{name} is invalid")
    if isinstance(value, int):
        minutes = value
    elif isinstance(value, str):
        try:
            t = time.fromisoformat(value)
        except ValueError as err:
            raise ProfileError(f"{name} must be a time HH:MM") from err
        minutes = t.hour * 60 + t.minute
    else:
        raise ProfileError(f"{name} must be a time HH:MM")
    if not 0 <= minutes <= DAY_END:
        raise ProfileError(f"{name} is out of range")
    return minutes


def _date(value: Any, name: str) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError as err:
        raise ProfileError(f"{name} must be a date YYYY-MM-DD") from err


def clean_title_filter(value: Any) -> str:
    """Texte du filtre de titre : espaces normalisés, longueur bornée (jamais envoyé à Nuki)."""
    return " ".join(str(value or "").split())[:TITLE_FILTER_MAX]


def title_matches(title_filter: str, summary: Any) -> bool:
    """Vrai si le titre de l'événement contient le texte du filtre (sans tenir compte de la casse). Filtre vide : tout passe."""
    needle = clean_title_filter(title_filter).casefold()
    return not needle or needle in str(summary or "").casefold()


def parse_profile(data: dict[str, Any], *, profile_id: str | None = None) -> Profile:
    """Valide un profil (forme stockée ou saisie de formulaire) ; lève ``ProfileError``."""
    kind = data.get("kind")
    if kind not in PROFILE_KINDS:
        raise ProfileError("unknown profile type")
    label = str(data.get("label") or "").strip()
    if not 1 <= len(label) <= LABEL_MAX:
        raise ProfileError(f"label must be 1 to {LABEL_MAX} characters long")
    days = data.get("weekdays")
    if days is None:
        days = list(DAYS)
    if not isinstance(days, (list, tuple)) or not days or any(d not in WEEKDAY_BITS for d in days):
        raise ProfileError("invalid weekdays")
    ordered = tuple(d for d in DAYS if d in days)
    t_from = _minutes(data.get("time_from", "00:00"), "start time")
    t_until = _minutes(data.get("time_until", "23:59"), "end time")
    if t_from >= t_until:
        raise ProfileError("end time must be after start time")
    d_from, d_to = _date(data.get("date_from"), "start date"), _date(data.get("date_to"), "end date")
    if d_from and d_to and d_from > d_to:
        raise ProfileError("end date is before start date")
    pid = profile_id or data.get("id")
    if not isinstance(pid, str) or len(pid) != 8:
        raise ProfileError("invalid profile id")
    members = data.get("members") or []
    if not isinstance(members, (list, tuple)) or any(
        not isinstance(m, str) or not _PERSON_RE.fullmatch(m) for m in members
    ):
        raise ProfileError("members: person.* entities expected")
    if members and kind != "family":
        raise ProfileError("only the Family profile accepts members")
    calendar = data.get("calendar_entity") or None
    keep_code = bool(data.get("keep_code", False))
    title_filter = clean_title_filter(data.get("title_filter"))
    if (keep_code or title_filter) and not calendar:
        raise ProfileError("a calendar is required for « keep the same code » and the title filter")
    return Profile(
        id=pid, kind=kind, label=label, weekdays=ordered, time_from=t_from, time_until=t_until,
        date_from=d_from, date_to=d_to, enabled=bool(data.get("enabled", True)),
        notify=bool(data.get("notify", True)), calendar_entity=calendar,
        members=tuple(dict.fromkeys(members)), notify_member=bool(data.get("notify_member", False)),
        keep_code=keep_code, title_filter=title_filter,
    )


def _hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def profile_to_dict(p: Profile) -> dict[str, Any]:
    """Forme stockée dans les options (JSON)."""
    return {
        "id": p.id, "kind": p.kind, "label": p.label, "weekdays": list(p.weekdays),
        "time_from": _hhmm(p.time_from), "time_until": _hhmm(p.time_until),
        "date_from": p.date_from.isoformat() if p.date_from else None,
        "date_to": p.date_to.isoformat() if p.date_to else None,
        "enabled": p.enabled, "notify": p.notify, "calendar_entity": p.calendar_entity,
        "members": list(p.members), "notify_member": p.notify_member,
        "keep_code": p.keep_code, "title_filter": p.title_filter,
    }


def load_profiles(raw: list[dict[str, Any]] | None) -> list[Profile]:
    """Profils valides d'un logement (les entrées invalides sont ignorées)."""
    out: list[Profile] = []
    for item in raw or []:
        try:
            out.append(parse_profile(item))
        except ProfileError:
            continue
    return out


def date_window(p: Profile, tz: tzinfo) -> tuple[datetime | None, datetime | None]:
    """Bornes de validité (jour de début 00:00 → jour de fin 23:59, heure locale)."""
    frm = datetime.combine(p.date_from, time(0, 0), tz) if p.date_from else None
    until = datetime.combine(p.date_to, time(23, 59), tz) if p.date_to else None
    return frm, until


@dataclass(frozen=True, slots=True)
class Desired:
    name: str
    weekdays: int
    time_from: int
    time_until: int
    frm: datetime | None
    until: datetime | None


def desired(
    p: Profile, prefix: str, tz: tzinfo, window: tuple[datetime, datetime] | None = None, key: str | None = None,
) -> Desired:
    """Code attendu. Avec une fenêtre de calendrier : dates de l'événement, tous jours, toute la journée."""
    name = managed_name(prefix, key or p.id, p.kind)
    if window is not None:
        return Desired(name, 127, 0, DAY_END, window[0], window[1])
    frm, until = date_window(p, tz)
    return Desired(name, p.mask, p.time_from, p.time_until, frm, until)


def status(
    now: datetime, p: Profile, tz: tzinfo, *, present: bool,
    window: tuple[datetime, datetime] | None = None, create_days: int = 2,
) -> str:
    """suspended | expired | scheduled | pending | active."""
    if not p.enabled:
        return "suspended"
    if p.calendar_driven:
        if window is None or now < window[0] - timedelta(days=create_days):
            return "scheduled"
        if now > window[1]:
            return "expired"
        if now < window[0]:
            return "scheduled"
        return "active" if present else "pending"
    frm, until = date_window(p, tz)
    if until is not None and now > until:
        return "expired"
    if frm is not None and now < frm:
        return "scheduled"
    return "active" if present else "pending"


def display_status(
    now: datetime, p: Profile, tz: tzinfo, *, present: bool, disabled: bool = False,
    window: tuple[datetime, datetime] | None = None, create_days: int = 2,
) -> str:
    """Statut affiché. Profil à code fixe : ``waiting`` (en attente du prochain événement, pas de code chez Nuki),
    ``between`` (code gardé mais désactivé entre deux événements), ``active`` pendant l'événement, ``pending`` tant
    que Nuki n'a pas réactivé le code. Sinon : le statut de ``status``."""
    st = status(now, p, tz, present=present, window=window, create_days=create_days)
    if not p.keeps_code:
        return st
    if st in ("scheduled", "expired"):
        return "between" if present and disabled else "waiting"
    if st == "active" and disabled:
        return "pending"
    return st


@dataclass(slots=True)
class PCreate:
    key: str
    kind: str
    want: Desired
    profile_id: str = ""
    person: str | None = None


@dataclass(slots=True)
class PUpdate:
    auth_id: str
    key: str
    payload: dict[str, Any]


@dataclass(slots=True)
class PDelete:
    auth_id: str
    key: str
    reason: str  # orphan | expired | not_due | no_window | rebuild | duplicate


@dataclass(slots=True)
class ProfilePlan:
    creates: list[PCreate] = field(default_factory=list)
    updates: list[PUpdate] = field(default_factory=list)
    deletes: list[PDelete] = field(default_factory=list)
    blocked: list[str] = field(default_factory=list)  # clés différées par la limite
    keypad_count_after: int = 0


def _diff(auth: dict[str, Any], want: Desired, enabled: bool) -> tuple[dict[str, Any], bool]:
    """Champs à mettre à jour ; second résultat : True s'il faut reconstruire (date à retirer)."""
    changes: dict[str, Any] = {}
    if int(auth.get("allowedWeekDays", 127)) != want.weekdays:
        changes["allowedWeekDays"] = want.weekdays
    if int(auth.get("allowedFromTime", 0) or 0) != want.time_from:
        changes["allowedFromTime"] = want.time_from
    if int(auth.get("allowedUntilTime", DAY_END) if auth.get("allowedUntilTime") is not None else DAY_END) != want.time_until:
        changes["allowedUntilTime"] = want.time_until
    rebuild = False
    for key, target, current in (
        ("allowedFromDate", want.frm, parse_nuki_date(auth.get("allowedFromDate"))),
        ("allowedUntilDate", want.until, parse_nuki_date(auth.get("allowedUntilDate"))),
    ):
        if target is None:
            rebuild = rebuild or current is not None
        elif current is None or abs(current - target) > _TOLERANCE:
            changes[key] = to_nuki_date(target)
    if bool(auth.get("enabled", True)) != enabled:
        changes["enabled"] = enabled
    return changes, rebuild


def plan_profiles(
    now: datetime,
    slots: list[Slot],
    auths: list[dict[str, Any]],
    *,
    prefix: str,
    tz: tzinfo,
    soft_limit: int,
    known_keys: set[str],
    create_days: int = 2,
    windows: dict[str, tuple[datetime, datetime] | None] | None = None,
) -> ProfilePlan:
    """Actions à mener pour les codes de profils sur une serrure.

    ``known_keys`` : clés de tous les codes de profils configurés (tous logements) ; un code
    géré de type profil absent de cet ensemble est un orphelin et sera supprimé.
    ``windows`` : par identifiant de profil piloté par calendrier, fenêtre courante/prochaine (ou None).
    """
    windows = windows or {}
    plan = ProfilePlan()
    kp = keypad_auths(auths)
    by_key: dict[str, dict[str, Any]] = {}
    removed: set[str] = set()
    for auth in kp:
        parsed = parse_managed(prefix, auth.get("name"))
        if parsed is None or parsed[0] in NON_PROFILE_KINDS:
            continue  # code voyageur, code temporaire ou non géré : jamais touché ici
        key = parsed[1]
        aid = str(auth.get("id"))
        if key not in known_keys:
            plan.deletes.append(PDelete(aid, key, "orphan"))
            removed.add(aid)
        elif key in by_key:
            plan.deletes.append(PDelete(aid, key, "duplicate"))
            removed.add(aid)
        else:
            by_key[key] = auth

    pending_creates: list[tuple[Slot, Desired]] = []
    horizon = timedelta(days=create_days)
    for slot in slots:
        p = slot.profile
        auth = by_key.get(slot.key)
        window = windows.get(p.id) if p.calendar_driven else None
        if p.keeps_code and p.enabled and p.id not in windows:
            continue  # calendrier injoignable (fenêtre inconnue) : le code fixe reste tel quel, jamais désactivé « au cas où »
        st = status(now, p, tz, present=auth is not None, window=window, create_days=create_days)
        want = desired(p, prefix, tz, window, slot.key)
        if p.calendar_driven:
            due = p.enabled and window is not None and st != "expired" and now >= window[0] - horizon
        else:
            due = p.enabled and st != "expired" and (want.frm is None or now >= want.frm - horizon)
        if due:
            if auth is None:
                pending_creates.append((slot, want))
                continue
            changes, rebuild = _diff(auth, want, True)
            if rebuild:
                plan.deletes.append(PDelete(str(auth.get("id")), slot.key, "rebuild"))
                removed.add(str(auth.get("id")))
            elif changes:
                try:
                    plan.updates.append(PUpdate(str(auth.get("id")), slot.key, build_update_payload(changes)))
                except AuthzError:
                    continue
        elif auth is not None:
            if st == "suspended" or p.keeps_code:
                # profil suspendu, ou code fixe entre deux événements : désactivé chez Nuki, jamais supprimé (le code est gardé)
                if bool(auth.get("enabled", True)):
                    plan.updates.append(PUpdate(str(auth.get("id")), slot.key, {"enabled": False}))
            else:
                reason = "expired" if st == "expired" else ("no_window" if p.calendar_driven and window is None else "not_due")
                plan.deletes.append(PDelete(str(auth.get("id")), slot.key, reason))
                removed.add(str(auth.get("id")))

    count = len(kp) - len(removed)
    for slot, want in sorted(pending_creates, key=lambda x: x[1].frm or now):
        if count >= soft_limit:
            plan.blocked.append(slot.key)
            continue
        plan.creates.append(PCreate(slot.key, slot.profile.kind, want, slot.profile.id, slot.person))
        count += 1
    plan.keypad_count_after = count
    return plan


def occurrences(p: Profile, start: date, end: date) -> list[dict[str, Any]]:
    """Créneaux récurrents d'un profil sur ``[start, end)`` (pour la carte calendrier)."""
    out: list[dict[str, Any]] = []
    day = start
    while day < end:
        if (
            DAYS[day.weekday()] in p.weekdays
            and (p.date_from is None or day >= p.date_from)
            and (p.date_to is None or day <= p.date_to)
        ):
            out.append({"date": day.isoformat(), "from": _hhmm(p.time_from), "until": _hhmm(p.time_until)})
        day += timedelta(days=1)
    return out
