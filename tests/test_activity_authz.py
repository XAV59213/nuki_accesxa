from datetime import datetime, timezone

from custom_components.nuki_accesxa.activity import classify, is_relevant, parse_log
from custom_components.nuki_accesxa.authz import (
    AuthzError, UnmanagedAuthError, build_update_payload, is_managed, require_confirmation, summarize_auths,
    validate_new_keypad_code, weekdays_mask,
)
from custom_components.nuki_accesxa.codes import KIND_CODES, managed_name, parse_managed
import pytest

PREFIX = "NA-"


def entry(name=None, auth_id=None, action=1, trigger=255, state=0, i="l1"):
    e = {"id": i, "date": "2026-12-07T09:00:00.000Z", "smartlockId": 1, "action": action, "trigger": trigger, "state": state}
    if name:
        e["name"] = name
    if auth_id:
        e["authId"] = auth_id
    return e


def test_kind_codes_roundtrip():
    for kind, short in KIND_CODES.items():
        name = managed_name(PREFIX, "0a1b2c3d", kind)
        assert name == f"NA-{short}-0a1b2c3d" and len(name) <= 32
        assert parse_managed(PREFIX, name) == (kind, "0a1b2c3d")
    assert parse_managed(PREFIX, "NA-0a1b2c3d") == ("guest", "0a1b2c3d")  # ancien format
    assert parse_managed(PREFIX, "NA-XXX-0a1b2c3d") is None
    assert parse_managed(PREFIX, "Famille") is None


def test_classify_profile_code():
    ev = classify(entry("NA-MEN-0a1b2c3d"), {}, PREFIX)
    assert ev.actor_type == "profile_code" and ev.profile_key == "0a1b2c3d" and ev.profile_kind == "cleaning"
    assert ev.reservation_key is None and ev.category == "lock" and ev.success
    assert ev.as_dict()["profile_kind"] == "cleaning"


def test_classify_temp_from_auth_name_when_log_name_is_missing():
    """Le journal n'a parfois pas de ``name`` : on relit le nom de l'autorisation (NA-TMP-…)."""
    auth = {"id": "ab", "type": 13, "name": "NA-TMP-0a1b2c3d"}
    ev = classify(entry(name=None, auth_id="42"), {"42": auth}, PREFIX)
    assert ev.actor_type == "profile_code" and ev.profile_key == "0a1b2c3d" and ev.profile_kind == "temp"
    assert ev.reservation_key is None and ev.auth_id == "42"


def test_classify_guest_and_others():
    guest = classify(entry("NA-VOY-0a1b2c3d"), {}, PREFIX)
    assert guest.actor_type == "managed_code" and guest.reservation_key == "0a1b2c3d" and guest.profile_key is None
    assert classify(entry(), {}, PREFIX).actor_type == "keypad_code"
    app = classify(entry(trigger=5, auth_id="9"), {"9": {"type": 0}}, PREFIX)
    assert app.actor_type == "app"
    bad = classify(entry(state=224, trigger=253, action=1), {}, PREFIX)
    assert not bad.success and bad.category == "lock"


def test_parse_log_sorted_and_relevance():
    events = parse_log([entry(i="b", action=240, trigger=0), entry(i="a")], [], PREFIX)
    assert [e.log_id for e in events] == ["a", "b"] or [e.log_id for e in events] == ["b", "a"]
    assert is_relevant(events[0]) and any(e.category == "door" for e in events)
    assert not is_relevant(classify(entry(action=243, trigger=0), {}, PREFIX))


def test_is_managed_includes_profiles():
    assert is_managed(PREFIX, {"type": 13, "name": "NA-MED-0a1b2c3d"})
    assert is_managed(PREFIX, {"type": 13, "name": "NA-VOY-0a1b2c3d"})
    assert not is_managed(PREFIX, {"type": 13, "name": "Code du voisin"})
    assert not is_managed(PREFIX, {"type": 0, "name": "NA-MED-0a1b2c3d"})


def test_summary_hides_names_of_managed_and_never_code():
    auths = [
        {"id": "1", "type": 13, "name": "NA-INF-0a1b2c3d", "enabled": True, "code": 123456},
        {"id": "2", "type": 13, "name": "NA-VOY-0a1b2c3d", "enabled": True},
        {"id": "3", "type": 0, "name": "Téléphone", "enabled": True},
    ]
    s = summarize_auths(auths, PREFIX)
    items = {i["id"]: i for i in s["items"]}
    assert items["1"]["kind"] == "nurse" and items["1"]["profile_key"] == "0a1b2c3d" and "name" not in items["1"]
    assert items["2"]["kind"] == "guest" and items["2"]["reservation_key"] == "0a1b2c3d"
    assert items["3"]["name"] == "Téléphone"
    assert "123456" not in repr(s) and s["managed"] == 2 and s["keypad_codes"] == 2
    assert "name" not in summarize_auths(auths, PREFIX, show_names=False)["items"][2]


def test_confirmation_required_for_unmanaged():
    with pytest.raises(UnmanagedAuthError):
        require_confirmation(PREFIX, {"type": 13, "name": "Code du voisin"}, False)
    require_confirmation(PREFIX, {"type": 13, "name": "Code du voisin"}, True)
    require_confirmation(PREFIX, {"type": 13, "name": "NA-MEN-0a1b2c3d"}, False)


def test_update_payload_validation_and_mask():
    assert weekdays_mask(["mon", "sun"]) == 65
    assert weekdays_mask(None) == 127
    p = build_update_payload({"name": "NA-X", "enabled": False, "allowedFromTime": 60, "allowedUntilTime": 120})
    assert p["enabled"] is False and p["allowedFromTime"] == 60
    with pytest.raises(AuthzError):
        build_update_payload({"allowedFromTime": 2000})
    with pytest.raises(AuthzError):
        validate_new_keypad_code("NA-X", 120000)  # commence par 12
    with pytest.raises(AuthzError):
        validate_new_keypad_code("NA-X", 100000)  # contient un 0
    validate_new_keypad_code("NA-X", 135791)


def test_utc_dates_parse():
    ev = classify(entry(), {}, PREFIX)
    assert ev.date == datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
