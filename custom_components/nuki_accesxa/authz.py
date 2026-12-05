"""Autorisations Nuki : résumé sans PIN, garde-fou « non géré », validation (module pur)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .codes import NAME_MAX, is_valid_code, parse_managed
from .nuki_map import AUTH_TYPE_KEYPAD_CODE, AUTH_TYPES, name_of


class AuthzError(ValueError):
    """Requête d'autorisation invalide."""


class UnmanagedAuthError(AuthzError):
    """Modification d'une autorisation non gérée sans confirmation explicite."""


def is_managed(prefix: str, auth: dict[str, Any]) -> bool:
    return auth.get("type") == AUTH_TYPE_KEYPAD_CODE and parse_managed(prefix, auth.get("name")) is not None


def summarize_auths(auths: list[dict[str, Any]], prefix: str, *, show_names: bool = True) -> dict[str, Any]:
    """Résumé exposable (jamais de ``code``). Noms masqués pour les codes gérés."""
    by_type: dict[str, int] = {}
    items: list[dict[str, Any]] = []
    for a in auths:
        tname = name_of(AUTH_TYPES, a.get("type"), f"type_{a.get('type')}")
        by_type[tname] = by_type.get(tname, 0) + 1
        managed = is_managed(prefix, a)
        fps = a.get("fingerprints")
        item = {
            "id": a.get("id"),
            "type": tname,
            "enabled": bool(a.get("enabled")),
            "managed": managed,
            "fingerprints": len(fps) if isinstance(fps, dict) else 0,
            "remote_allowed": a.get("remoteAllowed"),
            "allowed_from": a.get("allowedFromDate"),
            "allowed_until": a.get("allowedUntilDate"),
            "allowed_weekdays": a.get("allowedWeekDays"),
            "last_active": a.get("lastActiveDate"),
        }
        if managed:
            kind, key = parse_managed(prefix, a.get("name")) or ("guest", None)
            item["kind"] = kind
            item["reservation_key" if kind == "guest" else "profile_key"] = key
        elif show_names:
            item["name"] = a.get("name")
        items.append(item)
    return {
        "total": len(auths),
        "by_type": by_type,
        "keypad_codes": by_type.get("keypad_code", 0),
        "managed": sum(1 for i in items if i["managed"]),
        "items": items,
    }


def require_confirmation(prefix: str, auth: dict[str, Any], confirm_unmanaged: bool) -> None:
    """Refuse de toucher une autorisation non ``NA-`` sans ``confirm_unmanaged: true``."""
    if not is_managed(prefix, auth) and not confirm_unmanaged:
        raise UnmanagedAuthError(
            "Autorisation non gérée par l'intégration : passez confirm_unmanaged=true pour confirmer explicitement."
        )


def _check_time(name: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 1439:
        raise AuthzError(f"{name} doit être un entier de 0 à 1439 (minutes depuis minuit)")
    return value


def _check_date(name: str, value: Any) -> str:
    if not isinstance(value, str):
        raise AuthzError(f"{name} doit être une date ISO 8601")
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as err:
        raise AuthzError(f"{name} doit être une date ISO 8601") from err
    return value


def build_update_payload(changes: dict[str, Any]) -> dict[str, Any]:
    """Valide les champs modifiables d'une autorisation (``SmartlockAuthUpdate``)."""
    payload: dict[str, Any] = {}
    for key, value in changes.items():
        if value is None:
            continue
        if key == "name":
            if not isinstance(value, str) or not 1 <= len(value) <= NAME_MAX:
                raise AuthzError(f"name doit faire 1 à {NAME_MAX} caractères")
            payload["name"] = value
        elif key in ("enabled", "remoteAllowed"):
            if not isinstance(value, bool):
                raise AuthzError(f"{key} doit être un booléen")
            payload[key] = value
        elif key in ("allowedFromDate", "allowedUntilDate"):
            payload[key] = _check_date(key, value)
        elif key == "allowedWeekDays":
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 127:
                raise AuthzError("allowedWeekDays doit être un entier de 0 à 127")
            payload[key] = value
        elif key in ("allowedFromTime", "allowedUntilTime"):
            payload[key] = _check_time(key, value)
        else:
            raise AuthzError(f"champ non modifiable : {key}")
    if not payload:
        raise AuthzError("aucun champ à modifier")
    return payload


WEEKDAY_BITS = {"mon": 64, "tue": 32, "wed": 16, "thu": 8, "fri": 4, "sat": 2, "sun": 1}


def weekdays_mask(days: list[str] | None) -> int:
    """Liste de jours (mon..sun) -> masque Nuki (64 = lundi … 1 = dimanche)."""
    if not days:
        return 127
    mask = 0
    for d in days:
        if d not in WEEKDAY_BITS:
            raise AuthzError(f"jour inconnu : {d}")
        mask |= WEEKDAY_BITS[d]
    return mask


def validate_new_keypad_code(name: str, code: int | None) -> None:
    """Vérifie nom (≤ 32) et code (6 chiffres sans 0, pas « 12… »)."""
    if not isinstance(name, str) or not 1 <= len(name) <= NAME_MAX:
        raise AuthzError(f"name doit faire 1 à {NAME_MAX} caractères")
    if code is not None and not is_valid_code(code):
        raise AuthzError("code invalide : 6 chiffres 1-9, ne commençant pas par 12")
