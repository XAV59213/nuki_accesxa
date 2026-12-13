"""Limite de codes Keypad selon l'appareil Nuki (module pur, sans I/O).

Source : aide Nuki « Add & manage Keypad entry codes & fingerprints », tableau « Maximum number of users »
(https://help.nuki.io/hc/en-001/articles/5543038254353, relevé le 13/12/2026) :

- Smart Lock 4e / 5e génération (Pro, Ultra, Go), Smart Module, Smart Lock 3.0 : **200** codes Keypad ;
- Smart Lock 2.0, Smart Lock 1.0 et Opener : **100** codes Keypad.

Le champ ``type`` de ``GET /smartlock`` vaut 0 (Smart Lock 1.0 / 2.0), 1 (Box), 2 (Opener), 3 (Smart Door),
4 (Smart Lock 3.0 / 4e génération) ou 5 (Smart Lock 5e génération / Pro). Un type inconnu garde la limite
historique de 200. La marge reste celle de 0.1 : seuil logiciel à 95 % (190 / 200), alerte à 90 % (180 / 200),
soit 95 / 90 pour un appareil limité à 100 codes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

KEYPAD_LIMIT_DEFAULT = 200
KEYPAD_LIMIT_SMALL = 100
# Smart Lock 1.0 / 2.0 (0) et Opener (2) : 100 codes Keypad
SMALL_LIMIT_TYPES = frozenset({0, 2})
SOFT_RATIO = 0.95
WARN_RATIO = 0.90


@dataclass(frozen=True, slots=True)
class CodeLimits:
    """Limite matérielle, seuil logiciel (plus de création au-delà) et seuil d'alerte."""

    limit: int
    soft: int
    warn: int


def limits_for_limit(limit: int) -> CodeLimits:
    return CodeLimits(limit, int(limit * SOFT_RATIO), int(limit * WARN_RATIO))


def device_code_limit(device_type: Any) -> int:
    """Limite Keypad d'un appareil d'après son ``type`` Nuki (200 si inconnu)."""
    try:
        kind = int(device_type)
    except (TypeError, ValueError):
        return KEYPAD_LIMIT_DEFAULT
    return KEYPAD_LIMIT_SMALL if kind in SMALL_LIMIT_TYPES else KEYPAD_LIMIT_DEFAULT


def limits_for_type(device_type: Any) -> CodeLimits:
    return limits_for_limit(device_code_limit(device_type))


DEFAULT_LIMITS = limits_for_limit(KEYPAD_LIMIT_DEFAULT)
