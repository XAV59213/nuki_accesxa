import pytest

from custom_components.nuki_accesxa.lockcfg import ADVANCED_FIELDS, CONFIG_FIELDS, ConfigValidationError, readable, validate
from custom_components.nuki_accesxa.nuki_map import (
    ACTION_CODES, LOG_ACTIONS, UNLOCKING_ACTIONS, firmware_version, format_version, lock_snapshot, lock_state_name,
)


def test_action_codes_cover_documented_actions():
    assert ACTION_CODES == {"unlock": 1, "lock": 2, "unlatch": 3, "lock_n_go": 4, "lock_n_go_unlatch": 5}
    assert {LOG_ACTIONS[c] for c in UNLOCKING_ACTIONS} == {"unlock", "unlatch", "lock_n_go", "lock_n_go_unlatch"}


def test_lock_state_names():
    assert lock_state_name(5, 1) == "locked"
    assert lock_state_name(5, 3) == "unlocked"
    assert lock_state_name(2, 1) == "online"  # Opener


def test_snapshot_has_no_personal_fields_and_is_defensive():
    raw = {"smartlockId": 1, "name": "Porte", "type": 5, "serverState": 0,
           "state": {"state": 1, "batteryCharge": 80, "batteryCritical": False, "doorState": 2},
           "config": {"keypad2Paired": True, "latitude": 1.0, "longitude": 2.0}}
    s = lock_snapshot(raw)
    assert s["lock_state"] == "locked" and s["battery_pct"] == 80 and s["online"] and s["keypad_paired"] and s["keypad2_paired"]
    assert s["door_state"] == "closed" and s["door_sensor_paired"] is True
    assert s["fob_paired"] is False
    assert "latitude" not in s and "longitude" not in s
    assert lock_snapshot({})["lock_state"] in ("unknown", "undefined", "uncalibrated")


def test_versions_format():
    assert format_version(None) is None
    assert firmware_version({}) is None or isinstance(firmware_version({}), str)


def test_validate_config_fields():
    assert validate({"ledEnabled": True}, CONFIG_FIELDS) == {"ledEnabled": True}
    with pytest.raises(ConfigValidationError):
        validate({}, CONFIG_FIELDS)
    with pytest.raises(ConfigValidationError):
        validate({"inconnu": 1}, CONFIG_FIELDS)
    with pytest.raises(ConfigValidationError):
        validate({"ledEnabled": 1}, CONFIG_FIELDS)
    assert ADVANCED_FIELDS


def test_readable_filters_nested_and_excluded():
    out = readable({"a": 1, "b": {"c": 1}, "name": "x"}, frozenset({"name"}))
    assert out == {"a": 1}
    assert readable(None, frozenset()) == {}
