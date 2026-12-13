"""Réglages modifiables d'une serrure (liste blanche + validation, module pur).

Seuls les champs listés ici peuvent être envoyés à ``POST /smartlock/{id}/config``
et ``/advanced/config``. Les champs sensibles ou d'étalonnage (position, degrés,
coordonnées GPS, fuseau, code PIN admin) sont volontairement exclus.
"""

from __future__ import annotations

from typing import Any

# nom -> (type, min, max)
CONFIG_FIELDS: dict[str, tuple[type, int | None, int | None]] = {
    "name": (str, 1, 32),
    "buttonEnabled": (bool, None, None),
    "ledEnabled": (bool, None, None),
    "ledBrightness": (int, 0, 5),
    "pairingEnabled": (bool, None, None),
    "advertisingMode": (int, 0, 3),
    "fobAction1": (int, 0, 8),
    "fobAction2": (int, 0, 8),
    "fobAction3": (int, 0, 8),
    "singleLock": (bool, None, None),
    "autoUnlatch": (bool, None, None),
    "liftUpHandle": (bool, None, None),
}
ADVANCED_FIELDS: dict[str, tuple[type, int | None, int | None]] = {
    "autoLock": (bool, None, None),
    "autoLockTimeout": (int, 2, 1800),
    "lngTimeout": (int, 5, 60),
    "unlatchDuration": (int, 1, 30),
    "singleButtonPressAction": (int, 0, 6),
    "doubleButtonPressAction": (int, 0, 6),
    "motorSpeed": (int, 0, 2),
    "enableSlowSpeedDuringNightmode": (bool, None, None),
    "autoUpdateEnabled": (bool, None, None),
    "automaticBatteryTypeDetection": (bool, None, None),
    "batteryType": (int, 0, 2),
    "detachedCylinder": (bool, None, None),
}
# Lecture (attributs) : tout sauf données de localisation / étalonnage fin
CONFIG_READ_EXCLUDE = frozenset({"name", "latitude", "longitude", "timezoneId", "timezoneOffset", "capabilities", "operationId"})
ADVANCED_READ_EXCLUDE = frozenset({"operationId"})


class ConfigValidationError(ValueError):
    """Champ inconnu, type ou plage invalide."""


def validate(values: dict[str, Any], fields: dict[str, tuple[type, int | None, int | None]]) -> dict[str, Any]:
    """Valide et normalise ``values`` ; lève ``ConfigValidationError``."""
    if not values:
        raise ConfigValidationError("nothing to change")
    out: dict[str, Any] = {}
    for key, value in values.items():
        if key not in fields:
            raise ConfigValidationError(f"champ non modifiable : {key}")
        typ, lo, hi = fields[key]
        if typ is bool:
            if not isinstance(value, bool):
                raise ConfigValidationError(f"{key} must be a boolean")
        elif typ is int:
            if isinstance(value, bool) or not isinstance(value, int):
                raise ConfigValidationError(f"{key} must be an integer")
            if (lo is not None and value < lo) or (hi is not None and value > hi):
                raise ConfigValidationError(f"{key} hors plage ({lo}..{hi})")
        else:
            if not isinstance(value, str) or (lo is not None and len(value) < lo) or (hi is not None and len(value) > hi):
                raise ConfigValidationError(f"{key} must be text of {lo} to {hi} characters")
        out[key] = value
    return out


def readable(section: dict[str, Any] | None, exclude: frozenset[str]) -> dict[str, Any]:
    """Copie des réglages exposables (scalaires uniquement)."""
    if not isinstance(section, dict):
        return {}
    return {k: v for k, v in section.items() if k not in exclude and isinstance(v, (bool, int, float, str))}
