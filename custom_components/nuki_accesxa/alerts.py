"""Alertes pures : codes Keypad refusés (fenêtre / seuil) et nouvelles autorisations non gérées.

Aucun PIN, aucun identifiant de serrure n'est inventé ici : on ne fait que compter et comparer.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .authz import category_of, is_managed
from .nuki_map import AUTH_TYPES, name_of
from .rotation import parse_nuki_date

# SmartlockLog.state (Swagger) : 224 code invalide, 225 empreinte, 226 badge NFC.
INVALID_STATE_METHODS = {
    "invalid_code": "code",
    "invalid_fingerprint": "fingerprint",
    "invalid_nfc_tag": "nfc",
    224: "code",
    225: "fingerprint",
    226: "nfc",
}
ATTEMPT_MAX = 50
ATTEMPT_KEEP = timedelta(hours=1)  # tampon pour que le blueprint puisse choisir sa propre fenêtre (≤ 60 min)


def invalid_method(event: Any) -> str | None:
    """``code`` / ``fingerprint`` / ``nfc`` si l'entrée est un refus Keypad, sinon ``None``.

    Observé dans le Swagger (aucune entrée de ce type n'était présente sur le journal réel consulté
    en lecture seule le 06/12/2026, 400 entrées). On s'appuie sur ``state`` 224/225/226, pas sur
    ``trigger`` 253 seul (ce déclencheur sert aussi à d'autres erreurs, notamment NFC source=3).
    """
    state = event.state if hasattr(event, "state") else (event or {}).get("state")
    return INVALID_STATE_METHODS.get(state)


def attempt_record(event: Any) -> dict[str, Any] | None:
    method = invalid_method(event)
    date = event.date if hasattr(event, "date") else parse_nuki_date((event or {}).get("date"))
    if method is None or date is None:
        return None
    if date.tzinfo is None:
        date = date.replace(tzinfo=timezone.utc)
    return {"date": date.isoformat(), "ts": int(date.timestamp()), "method": method}


def merge_attempts(
    previous: list[dict[str, Any]], new_events: list[Any], now: datetime, *, keep: timedelta = ATTEMPT_KEEP,
) -> list[dict[str, Any]]:
    """Ajoute les nouvelles tentatives, déduplique par ``(ts, method)``, ignore ce qui est trop ancien."""
    now = now if now.tzinfo else now.replace(tzinfo=timezone.utc)
    cutoff = now - keep
    out: list[dict[str, Any]] = []
    seen: set[tuple[int, str]] = set()
    for raw in list(previous) + [r for e in new_events if (r := attempt_record(e))]:
        ts, method = raw.get("ts"), raw.get("method")
        if not isinstance(ts, int) or method not in ("code", "fingerprint", "nfc"):
            continue
        if datetime.fromtimestamp(ts, timezone.utc) < cutoff:
            continue
        key = (ts, method)
        if key in seen:
            continue
        seen.add(key)
        out.append({"date": raw.get("date") or datetime.fromtimestamp(ts, timezone.utc).isoformat(), "ts": ts, "method": method})
    out.sort(key=lambda a: (a["ts"], a["method"]))
    return out[-ATTEMPT_MAX:]


def count_in_window(attempts: list[dict[str, Any]], now: datetime, window: timedelta) -> tuple[int, dict[str, int]]:
    now = now if now.tzinfo else now.replace(tzinfo=timezone.utc)
    cutoff = int((now - window).timestamp())
    methods = {"code": 0, "fingerprint": 0, "nfc": 0}
    total = 0
    for a in attempts:
        if a["ts"] >= cutoff:
            methods[a["method"]] = methods.get(a["method"], 0) + 1
            total += 1
    return total, methods


def last_method(events: list[Any]) -> str | None:
    """Méthode de la tentative la plus récente parmi ``events``."""
    records = [r for e in events if (r := attempt_record(e))]
    return records[-1]["method"] if records else None


def crossed_threshold(previous_count: int, count: int, threshold: int) -> bool:
    """Vrai uniquement au franchissement du seuil (évite un événement d'alerte à chaque tentative suivante)."""
    return count >= threshold > 0 and previous_count < threshold


def new_unmanaged_auths(
    known_ids: list[str] | None, auths: list[dict[str, Any]], prefix: str,
) -> tuple[list[dict[str, Any]], list[str], bool]:
    """Nouvelles autorisations non ``NA-`` depuis le dernier cycle.

    Si ``known_ids`` est ``None`` (premier cycle / nouvelle serrure), on ne signale rien : on se
    contente d'initialiser la liste connue. Les codes gérés par l'intégration sont ignorés.
    """
    current = [str(a["id"]) for a in auths if a.get("id")]
    if known_ids is None:
        return [], current, True
    known = set(known_ids)
    fresh = [a for a in auths if a.get("id") and str(a["id"]) not in known and not is_managed(prefix, a)]
    return fresh, current, False


def unmanaged_event_payload(auth: dict[str, Any], *, show_name: bool) -> dict[str, Any]:
    """Charge d'événement : type, catégorie, id ; nom seulement si l'option d'affichage est active. Jamais de code."""
    payload: dict[str, Any] = {
        "auth_id": auth.get("id"),
        "type": name_of(AUTH_TYPES, auth.get("type"), f"type_{auth.get('type')}"),
        "category": category_of(auth),
    }
    if show_name:
        payload["name"] = auth.get("name")
    return payload
