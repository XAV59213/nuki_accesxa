"""État du séjour d'une location (capteur « État du séjour ») : calcul pur, sans nom ni code.

États : ``no_reservation`` · ``awaiting_checkin`` · ``checked_in`` · ``checked_out``.

- ``checked_in`` : un séjour est en cours (et n'a pas fait l'objet d'un départ anticipé), ou le voyageur a déjà ouvert
  avec son code pendant la marge avant l'arrivée. Source ``door_code`` si une ouverture par le code du séjour a été
  vue dans le journal Nuki, sinon ``automatic`` (heure d'arrivée atteinte).
- ``awaiting_checkin`` : le code du prochain séjour est valable (fenêtre du code ouverte, marges bornées entre deux
  séjours) mais personne n'est encore arrivé.
- ``checked_out`` : un départ a eu lieu dans les dernières ``CHECKED_OUT_HOLD`` (24 h) et le code du séjour suivant
  n'est pas encore valable. Source ``early_checkout`` après un départ anticipé, sinon ``automatic``.
- ``no_reservation`` : sinon.

Les données sources (arrivées réelles, départs anticipés) sont mémorisées (``.storage``) : l'état est le même
après un redémarrage.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from .codes import reservation_key
from .ical import Reservation

STAY_STATES = ["no_reservation", "awaiting_checkin", "checked_in", "checked_out"]
STAY_SOURCES = ["automatic", "door_code", "early_checkout"]
CHECKED_OUT_HOLD = timedelta(hours=24)


def _parse(raw: Any) -> datetime | None:
    if not isinstance(raw, str):
        return None
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def _view(state: str, source: str | None, key: str | None, res: Reservation | None, **extra: Any) -> dict[str, Any]:
    return {
        "state": state, "source": source, "reservation_key": key,
        "arrival": res.start.isoformat() if res else None, "departure": res.end.isoformat() if res else None,
        "checked_in_at": None, "checked_out_at": None, **extra,
    }


def stay_state(
    now: datetime,
    reservations: list[Reservation],
    property_id: str,
    *,
    windows: dict[str, tuple[datetime, datetime]],
    arrivals: dict[str, str],
    checked_out: dict[str, str],
) -> dict[str, Any]:
    """Vue exposable de l'état du séjour (clés de réservation, dates ; jamais de nom, d'e-mail ni de code)."""
    ordered = sorted(reservations, key=lambda r: (r.start, r.end, r.uid))
    keyed = [(reservation_key(property_id, r.uid), r) for r in ordered]
    for key, res in keyed:  # séjour en cours, ou voyageur déjà entré avec son code pendant la marge avant l'arrivée
        if key in checked_out:
            continue
        frm = windows.get(key, (res.start, res.end))[0]
        arrived = arrivals.get(key)
        if res.start <= now < res.end or (arrived and frm <= now < res.end):
            return _view("checked_in", "door_code" if arrived else "automatic", key, res,
                         checked_in_at=arrived or res.start.isoformat())
    upcoming = next(((k, r) for k, r in keyed if r.start > now and k not in checked_out), None)
    if upcoming is not None and windows.get(upcoming[0], (upcoming[1].start, upcoming[1].end))[0] <= now:
        return _view("awaiting_checkin", None, upcoming[0], upcoming[1])
    last: tuple[datetime, str, Reservation, bool] | None = None
    for key, res in keyed:
        early = _parse(checked_out.get(key))
        left = early if early is not None else (res.end if res.end <= now else None)
        if left is not None and left <= now and (last is None or left > last[0]):
            last = (left, key, res, early is not None)
    if last is not None and now - last[0] < CHECKED_OUT_HOLD:
        left, key, res, was_early = last
        return _view("checked_out", "early_checkout" if was_early else "automatic", key, res,
                     checked_in_at=arrivals.get(key), checked_out_at=left.isoformat())
    return _view("no_reservation", None, None, None)
