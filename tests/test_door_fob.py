"""Détecteur de porte et télécommande (Fob) : helpers, catégories, événements, sans identifiants réels."""

from datetime import datetime, timedelta, timezone

from custom_components.nuki_accesxa.activity import classify
from custom_components.nuki_accesxa.authz import category_of, summarize_auths
from custom_components.nuki_accesxa.const import (
    EVENT_DOOR_LEFT_OPEN, EVENT_DOOR_LOCKED_OPEN, EVENT_FOB_USED, SERVICE_LINK_FOB,
)
from custom_components.nuki_accesxa.door import (
    door_sensor_paired, fob_uses, infer_opened_at, is_door_open, is_locked_open,
    left_open_due, unmatched_door_opens,
)
from custom_components.nuki_accesxa.nuki_map import FOB_ACTIONS, lock_snapshot

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
PREFIX = "NA-"


def test_door_states_and_pairing():
    assert is_door_open("opened") is True and is_door_open("closed") is False and is_door_open("unknown") is None
    assert door_sensor_paired("closed", 2) and door_sensor_paired("deactivated", 1)
    assert not door_sensor_paired("unavailable", 0) and not door_sensor_paired("removed", 240)
    assert not door_sensor_paired(None, 255)
    assert is_locked_open("locked", "opened") and not is_locked_open("unlocked", "opened")
    assert not is_locked_open("locked", "closed")


def test_snapshot_exposes_door_and_fob_fields():
    raw = {
        "type": 4,
        "state": {"state": 1, "doorState": 2, "doorsensorBatteryCritical": False},
        "config": {"fobPaired": True, "fobAction1": 4, "fobAction2": 1, "fobAction3": 2},
        "advancedConfig": {"autoLock": True, "autoLockTimeout": 30},
    }
    s = lock_snapshot(raw)
    assert s["door_state"] == "closed" and s["door_sensor_paired"] is True
    assert s["doorsensor_battery_critical"] is False
    assert s["fob_paired"] is True
    assert s["fob_action_1"] == FOB_ACTIONS[4] and s["fob_action_2"] == "unlock" and s["fob_action_3"] == "lock"
    assert s["auto_lock"] is True and s["auto_lock_timeout"] == 30
    assert lock_snapshot({"state": {"doorState": 0}})["door_sensor_paired"] is False


def test_infer_opened_at_and_left_open():
    ev = type("E", (), {"action": "door_opened", "date": NOW - timedelta(minutes=8)})()
    assert infer_opened_at("closed", NOW, [ev], None) is None
    start = infer_opened_at("opened", NOW, [ev], None)
    assert start == ev.date
    assert infer_opened_at("opened", NOW, [], (NOW - timedelta(minutes=3)).isoformat()) == NOW - timedelta(minutes=3)
    fresh = infer_opened_at("opened", NOW, [], None)
    assert fresh == NOW
    assert left_open_due(NOW - timedelta(minutes=5), NOW, timedelta(minutes=5), False)
    assert not left_open_due(NOW - timedelta(minutes=5), NOW, timedelta(minutes=5), True)
    assert not left_open_due(NOW - timedelta(minutes=2), NOW, timedelta(minutes=5), False)


def test_unmatched_door_open_is_optional_signal():
    evs = [
        {"action": "unlock", "date": (NOW - timedelta(seconds=20)).isoformat()},
        {"action": "door_opened", "date": NOW.isoformat()},
    ]
    assert len(unmatched_door_opens(evs, gap=timedelta(seconds=15))) == 1
    evs[0]["date"] = (NOW - timedelta(seconds=5)).isoformat()
    assert unmatched_door_opens(evs, gap=timedelta(seconds=15)) == []


def test_fob_uses_seeds_then_detects_advance():
    auths = [{"id": "a" * 24, "type": 2, "lastActiveDate": "2026-12-06T10:00:00+00:00", "name": "Fob fictif"}]
    uses, current, first = fob_uses({}, auths)
    assert first and uses == [] and current["a" * 24] == "2026-12-06T10:00:00+00:00"
    later = [{**auths[0], "lastActiveDate": "2026-12-06T11:00:00+00:00"}]
    uses, current, first = fob_uses(current, later)
    assert not first and len(uses) == 1 and uses[0]["id"] == "a" * 24
    uses, _, _ = fob_uses(current, later)
    assert uses == []
    # une autorisation qui n'est pas un Fob est ignorée
    uses, current, _ = fob_uses({}, [{"id": "b" * 24, "type": 0, "lastActiveDate": "2026-12-06T12:00:00+00:00"}])
    assert uses == [] and current == {}


def test_fob_category_is_distinct_from_badge():
    auths = [
        {"id": "f" * 24, "type": 2, "name": "Télécommande fictive", "enabled": True},
        {"id": "e" * 24, "type": 5, "name": "Badge fictif", "enabled": True},
    ]
    s = summarize_auths(auths, PREFIX, now=NOW)
    assert category_of({"type": 2}) == "fob" and category_of({"type": 5}) == "badge"
    assert s["by_category"]["fob"] == 1 and s["by_category"]["badge"] == 1
    assert "fob" in s["by_category"]


def test_button_trigger_without_auth_is_not_a_fob():
    ev = classify({"id": "1", "date": "2026-12-06T12:00:00.000Z", "action": 1, "trigger": 2, "state": 0}, {}, PREFIX)
    assert ev is not None and ev.actor_type == "button" and ev.trigger == "button" and ev.auth_id is None
    ev = classify(
        {"id": "2", "date": "2026-12-06T12:00:00.000Z", "action": 1, "trigger": 5, "state": 0, "authId": "f" * 24},
        {"f" * 24: {"type": 2, "name": "Télécommande fictive"}},
        PREFIX, show_names=True,
    )
    assert ev.actor_type == "fob" and ev.auth_id == "f" * 24 and ev.actor_name == "Télécommande fictive"
    hidden = classify(
        {"id": "3", "date": "2026-12-06T12:00:00.000Z", "action": 1, "trigger": 5, "state": 0, "authId": "f" * 24},
        {"f" * 24: {"type": 2, "name": "Télécommande fictive"}},
        PREFIX, show_names=False,
    )
    assert hidden.actor_type == "fob" and hidden.actor_name is None


def test_event_and_service_names():
    assert EVENT_DOOR_LEFT_OPEN == "nuki_accesxa_door_left_open"
    assert EVENT_DOOR_LOCKED_OPEN == "nuki_accesxa_door_locked_open"
    assert EVENT_FOB_USED == "nuki_accesxa_fob_used"
    assert SERVICE_LINK_FOB == "link_fob"
