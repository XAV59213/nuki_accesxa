"""Autorisations Nuki : résumé sans PIN, garde-fou « non géré », validation (module pur)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .codes import NAME_MAX, is_valid_code, parse_managed
from .nuki_map import AUTH_TYPE_KEYPAD_CODE, AUTH_TYPES, name_of
from .rotation import parse_nuki_date


class AuthzError(ValueError):
    """Requête d'autorisation invalide."""


class UnmanagedAuthError(AuthzError):
    """Modification d'une autorisation non gérée sans confirmation explicite."""


def is_managed(prefix: str, auth: dict[str, Any]) -> bool:
    return auth.get("type") == AUTH_TYPE_KEYPAD_CODE and parse_managed(prefix, auth.get("name")) is not None


# Catégories d'affichage (cartes, capteurs). Les empreintes ne sont pas des autorisations : l'API
# les expose uniquement comme propriété ``fingerprints`` d'un code Keypad (type 13) — on les compte à part.
CATEGORIES = ("app", "keypad_code", "fingerprint", "fob", "badge", "other")
AUTH_CATEGORY = {0: "app", 13: "keypad_code", 2: "fob", 5: "badge"}  # 5 : observé (NFC Keypad 2), absent du Swagger
WEEKDAY_ORDER = (("mon", 64), ("tue", 32), ("wed", 16), ("thu", 8), ("fri", 4), ("sat", 2), ("sun", 1))
STATUSES = ("active", "disabled", "scheduled", "expired")


def category_of(auth: dict[str, Any]) -> str:
    """Catégorie d'une autorisation brute : app | keypad_code | fob | badge | other."""
    return AUTH_CATEGORY.get(auth.get("type", -1), "other")


def weekdays_list(mask: Any) -> list[str] | None:
    """Masque Nuki -> jours (mon..sun) ; None si absent (= tous les jours) ou complet."""
    if not isinstance(mask, int) or isinstance(mask, bool) or mask in (0, 127):
        return None
    return [d for d, bit in WEEKDAY_ORDER if mask & bit]


def minutes_to_hhmm(value: Any) -> str | None:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 1439:
        return None
    return f"{value // 60:02d}:{value % 60:02d}"


def auth_status(item: dict[str, Any], now: datetime | None = None) -> str:
    """État d'une entrée de résumé : disabled | scheduled | expired | active (fenêtre de dates)."""
    if not item.get("enabled"):
        return "disabled"
    now = now or datetime.now(timezone.utc)
    start = parse_nuki_date(item.get("allowed_from"))
    end = parse_nuki_date(item.get("allowed_until"))
    if start is not None and now < start:
        return "scheduled"
    if end is not None and now > end:
        return "expired"
    return "active"


def mask_email(email: Any) -> str | None:
    """``jean@exemple.fr`` -> ``j***@e***.fr`` (jamais l'adresse complète)."""
    if not isinstance(email, str) or "@" not in email:
        return None
    local, _, domain = email.partition("@")
    host, dot, tld = domain.rpartition(".")
    return f"{local[:1]}***@{host[:1]}***{dot}{tld}" if host else f"{local[:1]}***@***"


def summarize_auths(
    auths: list[dict[str, Any]], prefix: str, *, show_names: bool = True, now: datetime | None = None,
) -> dict[str, Any]:
    """Résumé exposable : **jamais de ``code``** (seulement ``has_code``).

    Les noms des codes gérés (``NA-…``) sont toujours masqués ; ceux des autorisations existantes
    (comptes de l'appli, télécommandes, codes et empreintes posés à la main) ne sortent que si
    ``show_names`` (données locales à Home Assistant, jamais envoyées ailleurs).
    """
    by_type: dict[str, int] = {}
    by_category = dict.fromkeys(CATEGORIES, 0)
    items: list[dict[str, Any]] = []
    for a in auths:
        tname = name_of(AUTH_TYPES, a.get("type"), f"type_{a.get('type')}")
        by_type[tname] = by_type.get(tname, 0) + 1
        managed = is_managed(prefix, a)
        fps = a.get("fingerprints")
        fingerprints = fps if isinstance(fps, dict) else {}
        category = category_of(a)
        by_category[category] += 1
        by_category["fingerprint"] += len(fingerprints)
        item: dict[str, Any] = {
            "id": a.get("id"),
            "type": tname,
            "category": category,
            "origin": "managed" if managed else "existing",
            "enabled": bool(a.get("enabled")),
            "managed": managed,
            "has_code": a.get("code") is not None,
            "fingerprints": len(fingerprints),
            "remote_allowed": a.get("remoteAllowed"),
            "lock_count": a.get("lockCount"),
            "allowed_from": a.get("allowedFromDate"),
            "allowed_until": a.get("allowedUntilDate"),
            "allowed_weekdays": a.get("allowedWeekDays"),
            "weekdays": weekdays_list(a.get("allowedWeekDays")),
            "time_from": minutes_to_hhmm(a.get("allowedFromTime")),
            "time_until": minutes_to_hhmm(a.get("allowedUntilTime")),
            "last_active": a.get("lastActiveDate"),
            "created": a.get("creationDate"),
            "account_user_id": a.get("accountUserId"),
        }
        item["status"] = auth_status(item, now)
        if managed:
            kind, key = parse_managed(prefix, a.get("name")) or ("guest", None)
            item["kind"] = kind
            item["reservation_key" if kind == "guest" else "profile_key"] = key
        elif show_names:
            item["name"] = a.get("name")
            if fingerprints:
                item["fingerprint_names"] = sorted(str(v) for v in fingerprints.values())
        items.append(item)
    return {
        "total": len(auths),
        "by_type": by_type,
        "by_category": by_category,
        "keypad_codes": by_type.get("keypad_code", 0),
        "managed": sum(1 for i in items if i["managed"]),
        "existing": sum(1 for i in items if not i["managed"]),
        "items": items,
    }


def summarize_users(users: list[dict[str, Any]], auths: list[dict[str, Any]], *, show_names: bool = True) -> list[dict[str, Any]]:
    """Utilisateurs du compte Nuki Web (``GET /account/user``) : nom (local), e-mail masqué, nombre d'accès liés."""
    linked: dict[Any, int] = {}
    for a in auths:
        if a.get("accountUserId") is not None:
            linked[a["accountUserId"]] = linked.get(a["accountUserId"], 0) + 1
    out: list[dict[str, Any]] = []
    for i, u in enumerate(users, start=1):
        uid = u.get("accountUserId")
        row: dict[str, Any] = {
            "id": uid, "kind": "company" if u.get("type") == 1 else "user",
            "email_masked": mask_email(u.get("email")) if show_names else None,
            "auths": linked.get(uid, 0), "language": u.get("language"),
        }
        row["name"] = u.get("name") if show_names else f"#{i}"
        out.append(row)
    return out


def require_confirmation(prefix: str, auth: dict[str, Any], confirm_unmanaged: bool) -> None:
    """Refuse de toucher une autorisation non ``NA-`` sans ``confirm_unmanaged: true``."""
    if not is_managed(prefix, auth) and not confirm_unmanaged:
        raise UnmanagedAuthError(
            "Authorization not managed by the integration: pass confirm_unmanaged=true to confirm explicitly."
        )


def _check_time(name: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 1439:
        raise AuthzError(f"{name} must be an integer from 0 to 1439 (minutes since midnight)")
    return value


def _check_date(name: str, value: Any) -> str:
    if not isinstance(value, str):
        raise AuthzError(f"{name} must be an ISO 8601 date")
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as err:
        raise AuthzError(f"{name} must be an ISO 8601 date") from err
    return value


# Champs de restriction d'une autorisation : Nuki recommande de les renvoyer TOUS à chaque mise à jour
# (forum développeurs Nuki, réponse de l'équipe API du 01/06/2026 : une mise à jour partielle peut effacer
# silencieusement les restrictions de date, de jour et d'heure).
ALLOWED_FIELDS = ("allowedFromDate", "allowedUntilDate", "allowedWeekDays", "allowedFromTime", "allowedUntilTime")
# Champs existants recopiés tels quels pour qu'une mise à jour ne change que ce qui est demandé
PRESERVED_FIELDS = ("name", "enabled", "remoteAllowed")
_ALLOWED_DEFAULTS: dict[str, int] = {"allowedWeekDays": 127, "allowedFromTime": 0, "allowedUntilTime": 0}


def full_update_payload(current: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
    """Corps complet d'un ``POST /smartlock/{id}/auth/{id}`` : valeurs actuelles + changements.

    Les cinq champs ``allowed*`` sont toujours présents (valeurs actuelles, sinon 127 / 0 / 0 pour les
    jours et heures ; une date absente reste absente, l'API ne sachant pas effacer une date). ``name``,
    ``enabled`` et ``remoteAllowed`` actuels sont recopiés. Le code PIN n'est jamais renvoyé sauf s'il
    fait partie des changements.
    """
    payload: dict[str, Any] = {}
    for key in PRESERVED_FIELDS:
        if current.get(key) is not None:
            payload[key] = current[key]
    for key in ALLOWED_FIELDS:
        value = current.get(key)
        if value is None:
            value = _ALLOWED_DEFAULTS.get(key)
        if value is not None:
            payload[key] = value
    payload.update({k: v for k, v in changes.items() if v is not None})
    return payload


def build_update_payload(changes: dict[str, Any]) -> dict[str, Any]:
    """Valide les champs modifiables d'une autorisation (``SmartlockAuthUpdate``)."""
    payload: dict[str, Any] = {}
    for key, value in changes.items():
        if value is None:
            continue
        if key == "name":
            if not isinstance(value, str) or not 1 <= len(value) <= NAME_MAX:
                raise AuthzError(f"name must be 1 to {NAME_MAX} characters long")
            payload["name"] = value
        elif key in ("enabled", "remoteAllowed"):
            if not isinstance(value, bool):
                raise AuthzError(f"{key} must be a boolean")
            payload[key] = value
        elif key in ("allowedFromDate", "allowedUntilDate"):
            payload[key] = _check_date(key, value)
        elif key == "allowedWeekDays":
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 127:
                raise AuthzError("allowedWeekDays must be an integer from 0 to 127")
            payload[key] = value
        elif key in ("allowedFromTime", "allowedUntilTime"):
            payload[key] = _check_time(key, value)
        else:
            raise AuthzError(f"champ non modifiable : {key}")
    if not payload:
        raise AuthzError("nothing to change")
    return payload


WEEKDAY_BITS = {"mon": 64, "tue": 32, "wed": 16, "thu": 8, "fri": 4, "sat": 2, "sun": 1}


def weekdays_mask(days: list[str] | None) -> int:
    """Liste de jours (mon..sun) -> masque Nuki (64 = lundi … 1 = dimanche)."""
    if not days:
        return 127
    mask = 0
    for d in days:
        if d not in WEEKDAY_BITS:
            raise AuthzError(f"unknown weekday: {d}")
        mask |= WEEKDAY_BITS[d]
    return mask


def validate_new_keypad_code(name: str, code: int | None) -> None:
    """Vérifie nom (≤ 32) et code (6 chiffres sans 0, pas « 12… »)."""
    if not isinstance(name, str) or not 1 <= len(name) <= NAME_MAX:
        raise AuthzError(f"name must be 1 to {NAME_MAX} characters long")
    if code is not None and not is_valid_code(code):
        raise AuthzError("invalid code: 6 digits 1-9, not starting with 12")
