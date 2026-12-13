"""M4 : marges bornées entre deux séjours consécutifs (rotation le même jour), sans chevauchement de codes."""

from datetime import datetime, timedelta, timezone

from custom_components.nuki_accesxa.activity import code_status, find_arrivals
from custom_components.nuki_accesxa.codes import reservation_key
from custom_components.nuki_accesxa.ical import Reservation
from custom_components.nuki_accesxa.rotation import Settings, build_plan, code_windows, to_nuki_date

UTC = timezone.utc
H = timedelta(hours=1)
S = Settings(property_id="gite", prefix="NA-", margin_before=2 * H, margin_after=2 * H, create_days_before=2)
DAY = datetime(2026, 12, 20, tzinfo=UTC)


def res(uid, start, end):
    return Reservation(uid, start, end)


def key(uid):
    return reservation_key("gite", uid)


def windows(*stays, s=S):
    w = code_windows(list(stays), s)
    return [w[key(r.uid)] for r in stays]


def test_far_apart_stays_keep_their_full_margins():
    a = res("a", DAY - 3 * 24 * H, DAY + 10 * H)
    b = res("b", DAY + 24 * H + 16 * H, DAY + 3 * 24 * H)
    (af, au), (bf, bu) = windows(a, b)
    assert (af, au) == (a.start - 2 * H, a.end + 2 * H) and (bf, bu) == (b.start - 2 * H, b.end + 2 * H)


def test_same_day_turnover_splits_the_gap_in_the_middle():
    a = res("a", DAY - 3 * 24 * H, DAY + 11 * H)  # départ 11 h
    b = res("b", DAY + 12 * H, DAY + 3 * 24 * H)  # arrivée 12 h
    (af, au), (bf, bu) = windows(a, b)
    assert au == DAY + 11 * H + timedelta(minutes=30) == bf  # milieu de l'intervalle
    assert af == a.start - 2 * H and bu == b.end + 2 * H  # marges extérieures intactes
    assert au <= bf


def test_small_margins_inside_the_gap_are_untouched():
    s = Settings(property_id="gite", margin_before=timedelta(minutes=15), margin_after=timedelta(minutes=15))
    a = res("a", DAY - 24 * H, DAY + 10 * H)
    b = res("b", DAY + 16 * H, DAY + 48 * H)
    (_, au), (bf, _) = windows(a, b, s=s)
    assert au == a.end + timedelta(minutes=15) and bf == b.start - timedelta(minutes=15)


def test_zero_gap_ends_a_and_starts_b_at_the_same_time():
    a = res("a", DAY - 24 * H, DAY + 12 * H)
    b = res("b", DAY + 12 * H, DAY + 48 * H)
    (_, au), (bf, _) = windows(a, b)
    assert au == bf == DAY + 12 * H


def test_overlap_in_the_source_drops_margins_but_never_shortens_stays():
    a = res("a", DAY - 24 * H, DAY + 14 * H)
    b = res("b", DAY + 12 * H, DAY + 48 * H)  # arrivée avant le départ de A (double réservation)
    (bf, bu), (af, au) = windows(b, a)  # ordre d'entrée sans importance
    assert (af, au) == (a.start - 2 * H, a.end)  # A s'arrête à son départ réservé (pas avant)
    assert (bf, bu) == (b.start, b.end + 2 * H)  # B commence à son arrivée réservée (pas avant)


def test_three_stays_in_a_row():
    a = res("a", DAY - 24 * H, DAY + 10 * H)
    b = res("b", DAY + 11 * H, DAY + 24 * H + 10 * H)
    c = res("c", DAY + 24 * H + 10 * H, DAY + 72 * H)
    (_, au), (bf, bu), (cf, _) = windows(a, b, c)
    assert au == bf == DAY + 10 * H + timedelta(minutes=30)
    assert bu == cf == DAY + 24 * H + 10 * H


def test_build_plan_uses_bounded_windows_and_updates_existing_codes():
    a = res("a", DAY - 24 * H, DAY + 11 * H)
    b = res("b", DAY + 12 * H, DAY + 72 * H)
    now = DAY
    plan = build_plan(now, [a, b], [], S)
    by_key = {c.key: c for c in plan.creates}
    assert by_key[key("a")].allowed_until == by_key[key("b")].allowed_from == DAY + 11 * H + timedelta(minutes=30)
    # un code existant créé avec les anciennes marges est raccourci (mise à jour, pas de recréation)
    old = {"id": "x1", "type": 13, "name": f"NA-{key('a')}", "code": 252525,
           "allowedFromDate": to_nuki_date(a.start - 2 * H), "allowedUntilDate": to_nuki_date(a.end + 2 * H)}
    plan = build_plan(now, [a, b], [old], S)
    assert [(u.key, u.allowed_until) for u in plan.updates] == [(key("a"), DAY + 11 * H + timedelta(minutes=30))]
    assert key("a") not in {c.key for c in plan.creates}


def test_code_status_and_arrivals_follow_the_bounded_window():
    a = res("a", DAY - 24 * H, DAY + 11 * H)
    b = res("b", DAY + 12 * H, DAY + 72 * H)
    w = code_windows([a, b], S)
    name = f"NA-{key('a')}"
    late = DAY + 12 * H  # dans l'ancienne marge de A, mais après le milieu de l'intervalle
    assert code_status(late, a, S, {name}, set(), name, w[key("a")]) == "pending"  # présent après la fin : à supprimer
    assert code_status(late, a, S, {name}, set(), name) == "active"  # sans borne : ancienne fenêtre
    assert find_arrivals([], [a, b], S, set()) == {}
