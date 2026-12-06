"""Compteurs d'appels à l'API Nuki Web (module pur, en mémoire, jamais de jeton ni de corps de réponse).

Limites annoncées par Nuki : ≈ 4 requêtes/s, 100/min, 1000/h. Ces compteurs alimentent la page « Statut » des cartes.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta
from typing import Any

LIMIT_PER_MINUTE = 100
LIMIT_PER_HOUR = 1000


class ApiStats:
    """Fenêtre glissante des appels récents, dernier statut HTTP et refus 429."""

    def __init__(self) -> None:
        self._calls: deque[datetime] = deque(maxlen=2000)
        self.last_status: int | None = None
        self.last_ok: datetime | None = None
        self.last_error: str | None = None  # type d'erreur uniquement (ex. « NukiApiRateLimitError »)
        self.rate_limited_count = 0
        self.rate_limited_at: datetime | None = None

    def record(self, now: datetime, status: int | None, *, error: str | None = None) -> None:
        self._calls.append(now)
        self.last_status = status
        if status is not None and status < 400:
            self.last_ok = now
            self.last_error = None
        else:
            self.last_error = error or (f"HTTP {status}" if status else "connection")
        if status == 429:
            self.rate_limited_count += 1
            self.rate_limited_at = now

    def count_since(self, now: datetime, window: timedelta) -> int:
        start = now - window
        return sum(1 for c in self._calls if c >= start)

    def snapshot(self, now: datetime) -> dict[str, Any]:
        per_min = self.count_since(now, timedelta(minutes=1))
        per_hour = self.count_since(now, timedelta(hours=1))
        return {
            "per_minute": per_min, "limit_per_minute": LIMIT_PER_MINUTE,
            "per_hour": per_hour, "limit_per_hour": LIMIT_PER_HOUR,
            "last_status": self.last_status,
            "last_ok": self.last_ok.isoformat() if self.last_ok else None,
            "last_error": self.last_error,
            "rate_limited_count": self.rate_limited_count,
            "rate_limited_at": self.rate_limited_at.isoformat() if self.rate_limited_at else None,
        }
