"""Aperçu des prochains séjours d'une source (assistant « rattacher un calendrier »).

Ne montre que des dates et des nombres de nuits : ni nom de voyageur, ni titre d'événement, ni URL. Module pur.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from collections.abc import Iterable

from .messages import short_date, tr

PREVIEW_MAX = 5


def summarize(reservations: Iterable[Any], now: datetime, *, limit: int = PREVIEW_MAX) -> dict[str, Any]:
    """Compte les séjours et liste les prochains (en cours inclus) ; ``reservations`` : objets ``start`` / ``end`` (datetime)."""
    everything = list(reservations)
    stays = sorted((r for r in everything if r.end > now), key=lambda r: r.start)
    items = [
        {"start": r.start, "end": r.end, "nights": max(1, (r.end.date() - r.start.date()).days),
         "current": r.start <= now < r.end}
        for r in stays[:limit]
    ]
    return {"total": len(everything), "upcoming": len(stays), "current": any(i["current"] for i in items), "items": items,
            "more": max(0, len(stays) - limit)}


def render(summary: dict[str, Any], lang: Any) -> str:
    """Texte multi-lignes (dates courtes localisées) pour le formulaire de confirmation."""
    if not summary["items"]:
        return tr(lang, "preview_none")
    lines = [
        tr(lang, "preview_item", start=short_date(lang, i["start"]), end=short_date(lang, i["end"]), nights=i["nights"])
        for i in summary["items"]
    ]
    if summary["more"]:
        lines.append(tr(lang, "preview_more", more=summary["more"]))
    return "\n".join(lines)
