"""M6 : état du séjour (calcul pur) et départ anticipé dans le plan de rotation."""

from datetime import datetime, timedelta, timezone

from custom_components.nuki_accesxa.codes import managed_name, reservation_key
from custom_components.nuki_accesxa.ical import Reservation
from custom_components.nuki_accesxa.rotation import Settings, build_plan, code_windows
from custom_components.nuki_accesxa.stay_state import STAY_SOURCES, STAY_STATES, stay_state

UTC = timezone.utc
H = timedelta(hours=1)
S = Settings(property_id="gite", prefix="NA-", margin_before=2 * H, margin_after=2 * H, create_days_before=2)
DAY = datetime(2026, 12, 20, tzinfo=UTC)
A = Reservation("a", DAY - 2 * 24 * H, DAY + 10 * H)  # parti à 10 h
B = Reservation("b", DAY + 2 * 24 * H + 16 * H, DAY + 5 * 24 * H)


def key(r):
    return reservation_key("gite", r.uid)


def state(now, stays=(A, B), arrivals=None, checked_out=None):
    return stay_state(now, list(stays), "gite", windows=code_windows(list(stays), S),
                      arrivals=arrivals or {}, checked_out=checked_out or {})


def test_lists_are_stable():
    assert STAY_STATES == ["no_reservation", "awaiting_checkin", "checked_in", "checked_out"]
    assert STAY_SOURCES == ["automatic", "door_code", "early_checkout"]


def test_no_reservation_when_empty():
    view = state(DAY, stays=())
    assert view["state"] == "no_reservation" and view["source"] is None and view["reservation_key"] is None


def test_checked_in_automatic_and_door_code():
    now = DAY
    view = state(now)
    assert view["state"] == "checked_in" and view["source"] == "automatic" and view["reservation_key"] == key(A)
    assert view["checked_in_at"] == A.start.isoformat() and view["departure"] == A.end.isoformat()
    seen = (A.start + H).isoformat()
    view = state(now, arrivals={key(A): seen})
    assert view["source"] == "door_code" and view["checked_in_at"] == seen


def test_awaiting_checkin_once_the_code_window_opens():
    assert state(B.start - 3 * H)["state"] == "no_reservation"
    view = state(B.start - H)  # marge de 2 h avant l'arrivée
    assert view["state"] == "awaiting_checkin" and view["reservation_key"] == key(B) and view["source"] is None


def test_door_code_during_margin_counts_as_checked_in():
    seen = (B.start - H).isoformat()
    view = state(B.start - 30 * timedelta(minutes=1), arrivals={key(B): seen})
    assert view["state"] == "checked_in" and view["source"] == "door_code"


def test_checked_out_for_24_hours_then_no_reservation():
    view = state(A.end + 3 * H)
    assert view["state"] == "checked_out" and view["source"] == "automatic"
    assert view["checked_out_at"] == A.end.isoformat()
    assert state(A.end + 25 * H)["state"] == "no_reservation"


def test_early_checkout_state():
    left = DAY - 20 * H
    view = state(DAY, checked_out={key(A): left.isoformat()}, arrivals={key(A): A.start.isoformat()})
    assert view["state"] == "checked_out" and view["source"] == "early_checkout"
    assert view["checked_out_at"] == left.isoformat() and view["checked_in_at"] == A.start.isoformat()
    assert state(DAY + 5 * H, checked_out={key(A): left.isoformat()})["state"] == "no_reservation"


def test_bad_checkout_date_falls_back_to_end():
    view = state(A.end + H, checked_out={key(A): "pas une date"})
    assert view["state"] == "checked_out" and view["source"] == "automatic"
    assert state(DAY, checked_out={key(A): 12})["state"] == "no_reservation"  # type: ignore[dict-item]


def test_view_never_carries_names():
    view = state(DAY)
    assert set(view) == {"state", "source", "reservation_key", "arrival", "departure", "checked_in_at", "checked_out_at"}


def test_build_plan_never_creates_and_deletes_checked_out_code():
    auth = {"id": "x1", "type": 13, "name": managed_name("NA-", key(A)), "code": 0}
    plan = build_plan(DAY, [A, B], [auth], S, checked_out={key(A)})
    assert [(d.auth_id, d.reason) for d in plan.deletes] == [("x1", "ended")]
    assert all(c.key != key(A) for c in plan.creates)
    plan = build_plan(DAY, [A], [], S, checked_out={key(A)})
    assert not plan.creates and not plan.deletes
    plan = build_plan(DAY, [A], [], S)
    assert [c.key for c in plan.creates] == [key(A)]
