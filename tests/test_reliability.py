"""Fiabilité (audit du 13/12/2026) : flux iCal vide/tronqué, corps de mise à jour complet, limite par appareil."""

from datetime import datetime, timedelta, timezone

from custom_components.nuki_accesxa.authz import full_update_payload
from custom_components.nuki_accesxa.codes import reservation_key
from custom_components.nuki_accesxa.keypad_limits import (
    DEFAULT_LIMITS, device_code_limit, limits_for_limit, limits_for_type,
)
from custom_components.nuki_accesxa.rotation import (
    Create, Delete, Plan, Settings, build_plan, hold_missing, limit_destructive, rebalance_creates, to_nuki_date,
)
from custom_components.nuki_accesxa.status import build_status

UTC = timezone.utc
NOW = datetime(2026, 12, 18, 15, 0, tzinfo=UTC)
S = Settings(property_id="gite", prefix="NA-")


def guest(uid, frm, until, i):
    return {"id": i, "type": 13, "name": f"NA-VOY-{reservation_key('gite', uid)}",
            "allowedFromDate": to_nuki_date(frm), "allowedUntilDate": to_nuki_date(until), "code": 252525}


FUTURE = guest("future", NOW + timedelta(days=2), NOW + timedelta(days=5), "a1")   # arrivée dans 48 h
CURRENT = guest("current", NOW - timedelta(days=1), NOW + timedelta(days=2), "a2")  # séjour en cours
SOON = guest("soon", NOW + timedelta(hours=10), NOW + timedelta(days=3), "a3")      # arrivée imminente
ENDED = guest("old", NOW - timedelta(days=6), NOW - timedelta(days=1), "a4")        # fenêtre terminée


# ---------------------------------------------------------------------------- hold_missing
def test_cancelled_code_needs_three_consecutive_missing_syncs():
    counters: dict[str, int] = {}
    for expected_deletes in ([], [], ["a1"]):
        plan = build_plan(NOW, [], [FUTURE], S)
        assert [d.reason for d in plan.deletes] == ["cancelled"]
        hold = hold_missing(plan, [FUTURE], NOW, counters, threshold=3)
        assert [d.auth_id for d in plan.deletes] == expected_deletes
        assert len(hold.held) == (0 if expected_deletes else 1) and not hold.protected
    assert counters == {"a1": 3}


def test_reappearance_resets_the_counter():
    counters = {"a1": 2}
    plan = build_plan(NOW, [], [], S)  # la réservation est revenue : plus de suppression prévue pour a1
    hold_missing(plan, [FUTURE], NOW, counters)
    assert counters == {}
    plan = build_plan(NOW, [], [FUTURE], S)
    hold_missing(plan, [FUTURE], NOW, counters)
    assert plan.deletes == [] and counters == {"a1": 1}


def test_threshold_one_deletes_immediately():
    plan = build_plan(NOW, [], [FUTURE], S)
    hold_missing(plan, [FUTURE], NOW, {}, threshold=1)
    assert [d.auth_id for d in plan.deletes] == ["a1"]


def test_in_progress_and_imminent_stays_are_protected_even_when_forced():
    auths = [CURRENT, SOON]
    counters: dict[str, int] = {}
    for _ in range(5):
        plan = build_plan(NOW, [], auths, S)
        hold = hold_missing(plan, auths, NOW, counters, threshold=3, force=True)
        assert plan.deletes == []
        assert sorted(d.auth_id for d in hold.protected) == ["a2", "a3"]


def test_missing_start_date_is_treated_as_in_progress():
    auth = {**FUTURE, "allowedFromDate": None}
    plan = Plan(deletes=[Delete("a1", "k", "cancelled")])
    hold = hold_missing(plan, [auth], NOW, {}, force=True)
    assert plan.deletes == [] and len(hold.protected) == 1


def test_ended_and_orphan_deletes_are_untouched():
    plan = build_plan(NOW, [], [ENDED], S)
    assert [d.reason for d in plan.deletes] == ["orphan"]
    hold_missing(plan, [ENDED], NOW, {}, threshold=3)
    assert [d.auth_id for d in plan.deletes] == ["a4"]
    plan = Plan(deletes=[Delete("x", "k", "ended")])
    hold_missing(plan, [], NOW, {}, threshold=10)
    assert [d.auth_id for d in plan.deletes] == ["x"]


def test_force_skips_the_threshold_but_not_the_protection():
    auths = [FUTURE, CURRENT]
    plan = build_plan(NOW, [], auths, S)
    hold = hold_missing(plan, auths, NOW, {}, threshold=3, force=True)
    assert [d.auth_id for d in plan.deletes] == ["a1"] and [d.auth_id for d in hold.protected] == ["a2"]


def test_empty_feed_with_one_active_code_deletes_nothing():
    """Le cas qui passait sous limit_destructive (1 seul code, sous min_allowed=2)."""
    plan = build_plan(NOW, [], [CURRENT], S)
    assert not limit_destructive(plan, 1)  # l'ancien garde-fou ne jouait pas…
    hold_missing(plan, [CURRENT], NOW, {}, threshold=3)
    assert plan.deletes == []  # …le nouveau, si


def test_limit_destructive_still_applies_after_the_threshold():
    auths = [guest(f"r{i}", NOW + timedelta(days=3), NOW + timedelta(days=6), f"b{i}") for i in range(5)]
    counters = {a["id"]: 2 for a in auths}
    plan = build_plan(NOW, [], auths, S)
    hold_missing(plan, auths, NOW, counters, threshold=3)
    assert len(plan.deletes) == 5
    assert limit_destructive(plan, 5) and plan.deletes == []


# ---------------------------------------------------------------------------- rebalance_creates
def test_rebalance_moves_farthest_creates_to_the_guard():
    c = [Create(f"k{i}", f"NA-VOY-k{i}", NOW, NOW) for i in range(3)]
    plan = Plan(creates=list(c), keypad_count_after=189)
    rebalance_creates(plan, kept=2, soft_limit=190)
    assert [x.key for x in plan.creates] == ["k0", "k1"] and plan.blocked_by_guard == ["k2"]
    assert plan.keypad_count_after == 190


def test_rebalance_without_kept_codes_changes_nothing():
    plan = Plan(creates=[Create("k", "n", NOW, NOW)], keypad_count_after=190)
    rebalance_creates(plan, kept=0, soft_limit=190)
    assert len(plan.creates) == 1


# ---------------------------------------------------------------------------- full_update_payload
def test_full_payload_fills_defaults_and_keeps_current_values():
    body = full_update_payload({"name": "NA-VOY-x", "enabled": True, "code": 345678,
                                "allowedFromDate": "2026-12-20T15:00:00.000Z"}, {"enabled": False})
    assert body == {"name": "NA-VOY-x", "enabled": False, "allowedFromDate": "2026-12-20T15:00:00.000Z",
                    "allowedWeekDays": 127, "allowedFromTime": 0, "allowedUntilTime": 0}
    assert "code" not in body and "allowedUntilDate" not in body  # date absente : reste absente


def test_full_payload_keeps_restrictions_and_applies_changes():
    current = {"name": "Ménage", "enabled": True, "remoteAllowed": False, "allowedWeekDays": 96,
               "allowedFromTime": 480, "allowedUntilTime": 720,
               "allowedFromDate": "2026-01-01T00:00:00.000Z", "allowedUntilDate": "2026-12-31T00:00:00.000Z"}
    body = full_update_payload(current, {"allowedUntilDate": "2027-06-30T00:00:00.000Z", "code": 456789})
    assert body["allowedWeekDays"] == 96 and body["allowedFromTime"] == 480 and body["allowedUntilTime"] == 720
    assert body["allowedUntilDate"] == "2027-06-30T00:00:00.000Z" and body["code"] == 456789
    assert body["remoteAllowed"] is False


# ---------------------------------------------------------------------------- limite par appareil
def test_small_devices_have_100_codes():
    for device_type in (0, 2, "0"):
        lim = limits_for_type(device_type)
        assert device_code_limit(device_type) == 100 and (lim.limit, lim.soft, lim.warn) == (100, 95, 90)


def test_recent_and_unknown_devices_have_200_codes():
    for device_type in (3, 4, 5, None, "x"):
        lim = limits_for_type(device_type)
        assert (lim.limit, lim.soft, lim.warn) == (200, 190, 180)
    assert DEFAULT_LIMITS == limits_for_limit(200)


def test_status_uses_the_per_lock_limits():
    base = dict(last_sync_main=NOW, last_sync_locks=NOW, interval_main_s=300, interval_locks_s=60, api={},
                webhook=None, pending=0, errors=[], issues=[], update_ok=True)
    small = {"id": "1", "codes": 95, "limit": 100, "soft_limit": 95, "warn": 90}
    st = build_status(NOW, locks=[small], **base)
    assert st["level"] == "error" and st["locks"][0]["level"] == "blocked" and st["locks"][0]["limit"] == 100
    st = build_status(NOW, locks=[{"id": "2", "codes": 95}], **base)  # sans limite fournie : 200
    assert st["level"] == "ok" and st["locks"][0]["limit"] == 200
