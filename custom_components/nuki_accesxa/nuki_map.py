"""Tables de correspondance Nuki Web (module pur, sans dépendance HA).

Source : Swagger officiel 4.27.1 (``/static/swagger/swagger.json``). Les valeurs
observées en réel mais absentes du Swagger sont signalées « observé ».
"""

from __future__ import annotations

from typing import Any, overload

from .jsonutil import as_dict

# --- Types d'appareil (Smartlock.type) --------------------------------------
DEVICE_TYPES = {0: "smartlock_1_2", 1: "box", 2: "opener", 3: "smartdoor", 4: "smartlock_3_4", 5: "smartlock_5"}
OPENER_TYPE = 2
LOCK_TYPES = frozenset({0, 3, 4, 5})  # accepte lock / unlock / unlatch / lock'n'go
PRODUCT_VARIANTS = {1: "go", 2: "pro", 3: "ultra"}  # config.productVariant (Smart Lock 5)

# --- Smartlock.State.state (type 0/3/4/5) -----------------------------------
LOCK_STATES = {
    0: "uncalibrated", 1: "locked", 2: "unlocking", 3: "unlocked", 4: "locking",
    5: "unlatched", 6: "unlocked_lock_n_go", 7: "unlatching",
    224: "error_wrong_code", 225: "error_wrong_fingerprint", 254: "motor_blocked", 255: "undefined",
}
OPENER_STATES = {0: "untrained", 1: "online", 3: "ring_to_open_active", 5: "open", 7: "opening", 253: "boot_run", 255: "undefined"}
DOOR_STATES = {
    0: "unavailable", 1: "deactivated", 2: "closed", 3: "opened", 4: "unknown",
    5: "calibrating", 16: "uncalibrated", 240: "removed", 255: "unknown",
}
MODES = {0: "uninitialized", 1: "pairing", 2: "door", 3: "continuous", 4: "maintenance", 5: "off_door_charging"}
SERVER_STATES = {0: "ok", 1: "unregistered", 2: "auth_uuid_invalid", 3: "auth_invalid", 4: "offline"}
ADMIN_PIN_STATES = {0: "ok", 1: "missing", 2: "invalid"}
KEYPAD_MOUNTING = {0: "unknown", 1: "mounted", 2: "moved", 4: "theft_detection_disabled", 255: "error"}
STATE_TRIGGERS = {0: "system", 1: "manual", 2: "button", 3: "automatic", 4: "web", 5: "app", 6: "continuous_mode", 7: "accessory"}

# --- Journal (SmartlockLog) --------------------------------------------------
LOG_ACTIONS = {
    1: "unlock", 2: "lock", 3: "unlatch", 4: "lock_n_go", 5: "lock_n_go_unlatch", 11: "restore_defaults",
    208: "door_ajar", 209: "door_status_mismatch", 224: "doorbell", 240: "door_opened", 241: "door_closed",
    242: "door_sensor_jammed", 243: "firmware_update", 250: "door_log_enabled", 251: "door_log_disabled",
    252: "initialization", 253: "calibration", 254: "log_enabled", 255: "log_disabled",
}
LOG_TRIGGERS = {
    0: "system", 1: "manual", 2: "button", 3: "automatic", 4: "web", 5: "app", 6: "auto_lock",
    7: "accessory", 253: "keypad_error", 254: "nuki_mode", 255: "keypad",
}
LOG_STATES = {
    0: "success", 1: "motor_blocked", 2: "canceled", 3: "too_recent", 4: "busy", 5: "low_motor_voltage",
    6: "clutch_failure", 7: "motor_power_failure", 8: "incomplete", 9: "rejected", 10: "rejected_night_mode",
    224: "invalid_code", 225: "invalid_fingerprint", 226: "invalid_nfc_tag", 254: "other_error", 255: "unknown_error",
}
LOG_SOURCES = {0: "default", 1: "keypad_code", 2: "fingerprint", 3: "tap_to_unlock"}
LOCK_ACTION_CODES = frozenset({1, 2, 3, 4, 5})
DOOR_ACTION_CODES = frozenset({208, 209, 240, 241, 242})
UNLOCKING_ACTIONS = frozenset({1, 3, 4, 5})  # ouvrent la porte

# --- Autorisations (SmartlockAuth.type) ---------------------------------------
# Observé : type 5 (accessoire Keypad 2 NFC / clé NFC), absent du Swagger.
AUTH_TYPES = {0: "app", 1: "bridge", 2: "fob", 3: "keypad", 5: "keypad_nfc", 13: "keypad_code", 14: "z_key", 15: "virtual"}
AUTH_TYPE_KEYPAD_CODE = 13
AUTH_TYPE_FOB = 2
FOB_ACTIONS = {0: "none", 1: "unlock", 2: "lock", 3: "lock_n_go", 4: "intelligent"}


# --- Actions (POST /smartlock/{id}/action) ---------------------------------
ACTION_CODES = {"unlock": 1, "lock": 2, "unlatch": 3, "lock_n_go": 4, "lock_n_go_unlatch": 5}
# Opener (type 2) : SmartlockAction.action
OPENER_ACTION_CODES = {
    "activate_rto": 1, "deactivate_rto": 2, "electric_strike": 3, "activate_cm": 6, "deactivate_cm": 7,
}
# Journal d'un Opener : mêmes codes, autre sens (Swagger SmartlockLog / OpenerLog)
OPENER_LOG_ACTIONS = {1: "rto_activated", 2: "rto_deactivated", 3: "opener_open", 6: "cm_activated", 7: "cm_deactivated", 224: "ring"}
OPENER_SOURCES = {0: "doorbell", 1: "timecontrol", 2: "app", 3: "button", 4: "fob", 5: "bridge", 6: "keypad"}

# --- Réglages (Smartlock.AdvancedConfig) ------------------------------------
BATTERY_TYPES = {0: "alkaline", 1: "accumulator", 2: "lithium", 4: "unknown_observed"}  # 4 : observé
MOTOR_SPEEDS = {0: "standard", 1: "fast", 2: "slow"}
BUTTON_ACTIONS = {0: "none", 1: "intelligent", 2: "unlock", 3: "lock", 4: "unlatch", 5: "lock_n_go", 6: "show_status"}
ADVERTISING_MODES = {0: "automatic", 1: "normal", 2: "slow", 3: "slowest"}


@overload
def name_of(table: dict[int, str], value: Any, default: str = "unknown") -> str: ...
@overload
def name_of(table: dict[int, str], value: Any, default: None) -> str | None: ...
def name_of(table: dict[int, str], value: Any, default: str | None = "unknown") -> str | None:
    """Nom symbolique d'une valeur numérique (``default`` si inconnue)."""
    try:
        return table.get(int(value), default)
    except (TypeError, ValueError):
        return default


def lock_state_name(device_type: int | None, state: Any) -> str:
    """Nom de l'état d'un verrou ou d'un Opener selon le type d'appareil."""
    table = OPENER_STATES if device_type == OPENER_TYPE else LOCK_STATES
    return name_of(table, state, "undefined")


def format_version(value: Any) -> str | None:
    """Convertit un entier de version Nuki (ex. ``0x050A06``) en ``5.10.6``.

    majeur = bits 16+, mineur = bits 8-15, correctif = bits 0-7 (méthode observée
    sur Smart Lock 5 ; pas documentée dans le Swagger).
    """
    try:
        v = int(value)
    except (TypeError, ValueError):
        return None
    if v <= 0:
        return None
    return f"{v >> 16}.{(v >> 8) & 255}.{v & 255}"


def firmware_version(lock: dict[str, Any]) -> str | None:
    return format_version(lock.get("firmwareVersion"))


def hardware_version(lock: dict[str, Any]) -> str | None:
    """Version matérielle : 2 octets (``0x0A18`` -> ``10.24``)."""
    try:
        v = int(lock.get("hardwareVersion"))  # type: ignore[arg-type]  # None -> TypeError, intercepté
    except (TypeError, ValueError):
        return None
    return f"{v >> 8}.{v & 255}" if v > 0 else None


def door_sensor_paired_state(code: Any) -> bool:
    """Détecteur présent (accessoire ou intégré) : ``doorState`` n'est ni 0 (absent) ni 240 (retiré) ni 255."""
    return code not in (None, 0, 240, 255)


def lock_snapshot(lock: dict[str, Any]) -> dict[str, Any]:
    """Résumé normalisé et sans donnée personnelle d'un ``GET /smartlock/{id}``."""
    st = as_dict(lock.get("state"))
    cfg = as_dict(lock.get("config"))
    dtype = lock.get("type")
    return {
        "smartlock_id": lock.get("smartlockId"),
        "name": lock.get("name"),
        "type": dtype,
        "type_name": name_of(DEVICE_TYPES, dtype),
        "variant": name_of(PRODUCT_VARIANTS, cfg.get("productVariant"), "") or None,
        "is_opener": dtype == OPENER_TYPE,
        "lock_state": lock_state_name(dtype, st.get("state")),
        "lock_state_code": st.get("state"),
        "mode": name_of(MODES, st.get("mode")),
        "trigger": name_of(STATE_TRIGGERS, st.get("trigger")),
        "last_action": name_of(LOG_ACTIONS, st.get("lastAction"), "none"),
        "door_state": name_of(DOOR_STATES, st.get("doorState"), "unavailable"),
        "door_state_code": st.get("doorState"),
        "battery_pct": st.get("batteryCharge") if dtype != OPENER_TYPE else None,
        "battery_critical": st.get("batteryCritical"),
        "battery_charging": st.get("batteryCharging"),
        "keypad_battery_critical": st.get("keypadBatteryCritical"),
        "doorsensor_battery_critical": st.get("doorsensorBatteryCritical"),
        "keypad_mounting": name_of(KEYPAD_MOUNTING, st.get("keypadMountingState")),
        "night_mode": st.get("nightMode"),
        "server_state": name_of(SERVER_STATES, lock.get("serverState")),
        "online": lock.get("serverState") == 0,
        "admin_pin_state": name_of(ADMIN_PIN_STATES, lock.get("adminPinState")),
        "firmware": firmware_version(lock),
        "hardware": hardware_version(lock),
        "keypad_paired": bool(cfg.get("keypadPaired") or cfg.get("keypad2Paired")),
        "keypad2_paired": bool(cfg.get("keypad2Paired")),
        "fob_paired": bool(cfg.get("fobPaired")),
        "fob_action_1": name_of(FOB_ACTIONS, cfg.get("fobAction1"), None),
        "fob_action_2": name_of(FOB_ACTIONS, cfg.get("fobAction2"), None),
        "fob_action_3": name_of(FOB_ACTIONS, cfg.get("fobAction3"), None),
        "auto_lock": (lock.get("advancedConfig") or {}).get("autoLock") if isinstance(lock.get("advancedConfig"), dict) else None,
        "auto_lock_timeout": (lock.get("advancedConfig") or {}).get("autoLockTimeout") if isinstance(lock.get("advancedConfig"), dict) else None,
        "matter_state": cfg.get("matterState"),
        "updated": lock.get("updateDate"),
        "door_sensor_paired": door_sensor_paired_state(st.get("doorState")) if dtype != OPENER_TYPE else False,
        "ring_to_open": (st.get("state") == 3 or bool(st.get("ringToOpenEnd"))) if dtype == OPENER_TYPE else None,
        "ring_to_open_end": st.get("ringToOpenEnd") if dtype == OPENER_TYPE else None,
        "continuous_mode": (st.get("mode") == 3) if dtype == OPENER_TYPE else None,
    }
