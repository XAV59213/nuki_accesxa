from datetime import datetime, timedelta, timezone
from custom_components.nuki_accesxa.codes import reservation_key
from custom_components.nuki_accesxa.ical import Reservation
from custom_components.nuki_accesxa.rotation import (
    Settings, build_plan, limit_destructive, occupancy, to_nuki_date, parse_nuki_date,
)

UTC = timezone.utc
NOW = datetime(2026, 12, 18, 15, 0, tzinfo=UTC)
S = Settings(property_id="gite", prefix="NA-", margin_before=timedelta(minutes=30),
             margin_after=timedelta(minutes=30), create_days_before=2)


def res(uid, start, end):
    return Reservation(uid, start, end)


R1 = res("r1", datetime(2026, 12, 20, 15, 0, tzinfo=UTC), datetime(2026, 12, 25, 10, 0, tzinfo=UTC))


def auth(uid_or_key, frm, until, i="a1", type_=13, name=None):
    key = uid_or_key if len(uid_or_key) == 8 else reservation_key("gite", uid_or_key)
    return {"id": i, "type": type_, "name": name or f"NA-{key}",
            "allowedFromDate": to_nuki_date(frm), "allowedUntilDate": to_nuki_date(until), "code": 252525}


def test_create_at_j_minus_2_with_margins():
    plan = build_plan(NOW, [R1], [], S)
    assert len(plan.creates) == 1
    c = plan.creates[0]
    assert c.allowed_from == R1.start - timedelta(minutes=30)
    assert c.allowed_until == R1.end + timedelta(minutes=30)
    assert c.name == f"NA-VOY-{reservation_key('gite', 'r1')}" and len(c.name) <= 32


def test_no_create_too_early_or_after_end():
    assert build_plan(NOW - timedelta(days=3), [R1], [], S).creates == []
    assert build_plan(R1.end + timedelta(hours=1), [R1], [], S).creates == []


def test_idempotent_when_code_exists():
    a = auth("r1", R1.start - timedelta(minutes=30), R1.end + timedelta(minutes=30))
    plan = build_plan(NOW, [R1], [a], S)
    assert not plan.creates and not plan.updates and not plan.deletes


def test_update_when_dates_change():
    a = auth("r1", R1.start - timedelta(hours=2), R1.end + timedelta(minutes=30))
    plan = build_plan(NOW, [R1], [a], S)
    assert [u.auth_id for u in plan.updates] == ["a1"] and not plan.creates


def test_delete_after_departure():
    a = auth("r1", R1.start, R1.end + timedelta(minutes=30))
    plan = build_plan(R1.end + timedelta(hours=2), [R1], [a], S)
    assert [(d.auth_id, d.reason) for d in plan.deletes] == [("a1", "ended")]


def test_orphan_and_cancelled_deleted_unmanaged_untouched():
    cancelled = auth("gone", NOW, NOW + timedelta(days=3), i="a2")
    orphan = auth("old", NOW - timedelta(days=9), NOW - timedelta(days=5), i="a3")
    manual = {"id": "a4", "type": 13, "name": "Femme de ménage", "allowedUntilDate": None}
    app_user = {"id": "a5", "type": 0, "name": "NA-deadbeef"}
    plan = build_plan(NOW, [], [cancelled, orphan, manual, app_user], S)
    assert {(d.auth_id, d.reason) for d in plan.deletes} == {("a2", "cancelled"), ("a3", "orphan")}


def test_duplicate_managed_code_deduplicated():
    a = auth("r1", R1.start - timedelta(minutes=30), R1.end + timedelta(minutes=30))
    b = dict(a, id="a9")
    plan = build_plan(NOW, [R1], [a, b], S)
    assert [d.auth_id for d in plan.deletes] == ["a9"]


def test_guard_blocks_creation_at_soft_limit():
    s = Settings(property_id="gite", soft_limit=5)
    filler = [{"id": f"m{i}", "type": 13, "name": f"manuel {i}"} for i in range(4)]
    r2 = res("r2", R1.start + timedelta(days=10), R1.end + timedelta(days=10))
    r3 = res("r3", datetime(2026, 12, 19, 15, 0, tzinfo=UTC), datetime(2026, 12, 21, 10, 0, tzinfo=UTC))
    plan = build_plan(NOW, [R1, r3], filler, s)
    assert len(plan.creates) == 1 and len(plan.blocked_by_guard) == 1
    # le séjour le plus proche passe en priorité
    assert plan.creates[0].key == reservation_key("gite", "r3")
    assert plan.keypad_count_after == 5
    assert r2  # (séjour hors fenêtre J-2 : jamais compté)


def test_guard_counts_deletions_before_creations():
    s = Settings(property_id="gite", soft_limit=2)
    old = auth("old", NOW - timedelta(days=9), NOW - timedelta(days=5), i="o1")
    filler = {"id": "m", "type": 13, "name": "manuel"}
    plan = build_plan(NOW, [R1], [old, filler], s)
    assert len(plan.creates) == 1 and not plan.blocked_by_guard


def test_mass_delete_guard_on_empty_feed():
    auths = [auth(f"x{i}", NOW, NOW + timedelta(days=3), i=f"a{i}") for i in range(6)]
    plan = build_plan(NOW, [], auths, S)
    assert len(plan.deletes) == 6
    assert limit_destructive(plan, managed_total=6) is True
    assert plan.deletes == []


def test_mass_delete_guard_lets_normal_cleanup_through():
    a = auth("r1", R1.start, R1.end)
    plan = build_plan(R1.end + timedelta(days=1), [R1], [a], S)
    assert limit_destructive(plan, managed_total=1) is False and len(plan.deletes) == 1


def test_nuki_date_format_roundtrip():
    d = datetime(2026, 12, 20, 16, 0, tzinfo=timezone(timedelta(hours=1)))
    assert to_nuki_date(d) == "2026-12-20T15:00:00.000Z"
    assert parse_nuki_date("2026-12-20T15:00:00.000Z") == d
    assert parse_nuki_date("n'importe quoi") is None


def test_occupancy():
    inside = R1.start + timedelta(hours=1)
    assert occupancy(inside, [R1])["occupied"] is True
    info = occupancy(NOW, [R1])
    assert info["occupied"] is False and info["next"] is R1
