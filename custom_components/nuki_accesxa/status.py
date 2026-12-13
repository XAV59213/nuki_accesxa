"""Page « Statut » des cartes : niveau de santé, codes Keypad contre la limite, erreurs (module pur).

Aucune donnée personnelle : pas de jeton, de code, de nom de voyageur ni d'URL.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .const import KEYPAD_CODE_LIMIT, KEYPAD_CODE_SOFT_LIMIT, KEYPAD_CODE_WARN


def codes_level(count: int, *, warn: int = KEYPAD_CODE_WARN, soft: int = KEYPAD_CODE_SOFT_LIMIT) -> str:
    """``ok`` ; ``near`` dès le seuil d'alerte (180) ; ``blocked`` à la limite logicielle (190) : plus de nouveau code."""
    if count >= soft:
        return "blocked"
    if count >= warn:
        return "near"
    return "ok"


def error_kind(text: str | None) -> str | None:
    """Réduit une erreur de synchronisation à une catégorie sûre à afficher à tous les utilisateurs."""
    if not text:
        return None
    if text == "rate_limited":
        return "rate_limited"
    if text.startswith("nuki_"):
        return "api_error"  # ex. « nuki_500 » : le code HTTP reste dans les journaux
    return "calendar"


def build_status(
    now: datetime, *, last_sync_main: datetime | None, last_sync_locks: datetime | None,
    interval_main_s: int, interval_locks_s: int, api: dict[str, Any], locks: list[dict[str, Any]],
    webhook: dict[str, Any] | None, pending: int, errors: list[dict[str, Any]], issues: list[dict[str, Any]],
    update_ok: bool,
) -> dict[str, Any]:
    """Assemble la vue de statut et son niveau global (``ok`` / ``warning`` / ``error``)."""
    lock_rows = []
    worst = "ok"
    for lock in locks:
        limit = int(lock.get("limit") or KEYPAD_CODE_LIMIT)
        soft = int(lock.get("soft_limit") or KEYPAD_CODE_SOFT_LIMIT)
        warn = int(lock.get("warn") or KEYPAD_CODE_WARN)
        level = codes_level(int(lock.get("codes", 0)), warn=warn, soft=soft)
        if level == "blocked":
            worst = "blocked"
        elif level == "near" and worst == "ok":
            worst = "near"
        lock_rows.append({**lock, "level": level, "limit": limit, "soft_limit": soft})
    stale = False
    if last_sync_main is not None:
        stale = (now - last_sync_main).total_seconds() > max(3 * interval_main_s, 600)
    level = "ok"
    if issues or errors or worst == "near" or stale or (api.get("rate_limited_count") or 0) > 0 and api.get("last_status") == 429:
        level = "warning"
    if not update_ok or worst == "blocked":
        level = "error"
    return {
        "level": level, "stale": stale, "update_ok": update_ok,
        "last_sync": last_sync_main.isoformat() if last_sync_main else None,
        "last_sync_locks": last_sync_locks.isoformat() if last_sync_locks else None,
        "interval_s": interval_main_s, "interval_locks_s": interval_locks_s,
        "api": api, "locks": lock_rows, "webhook": webhook, "pending": pending,
        "errors": errors, "issues": issues,
    }
