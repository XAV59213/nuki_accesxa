"""Génération et validation des codes Keypad Nuki (module pur, sans dépendance HA).

Règles Nuki Web API (doc officielle « Create a keypad code ») :
- 6 chiffres ;
- aucun « 0 » ;
- ne doit pas commencer par « 12 » ;
- unique par appareil.
"""

from __future__ import annotations

from collections.abc import Collection
import hashlib
import re
import secrets

CODE_LENGTH = 6
NAME_MAX = 32
_VALID_RE = re.compile(r"^[1-9]{6}$")
_DIGITS = "123456789"


def is_valid_code(code: int | str) -> bool:
    """Retourne True si le code respecte les règles Nuki."""
    text = str(code)
    if not _VALID_RE.match(text):
        return False
    return not text.startswith("12")


def _is_weak(code: str) -> bool:
    """Refuse les codes triviaux (111111, 123456, 654321, suite répétée…)."""
    if len(set(code)) == 1:
        return True
    if code in "123456789" or code in "987654321":
        return True
    if code[:3] * 2 == code or code[:2] * 3 == code:
        return True
    return False


def generate_code(
    used: Collection[int | str] = (), *, rng: secrets.SystemRandom | None = None
) -> int:
    """Génère un code valide, non trivial et absent de ``used``.

    Utilise ``secrets`` (CSPRNG). Retourne un entier (format attendu par l'API).
    """
    chooser = rng or secrets.SystemRandom()
    taken = {str(c) for c in used}
    for _ in range(10_000):
        candidate = "".join(chooser.choice(_DIGITS) for _ in range(CODE_LENGTH))
        if is_valid_code(candidate) and not _is_weak(candidate) and candidate not in taken:
            return int(candidate)
    raise RuntimeError("Impossible de générer un code Keypad libre")


def reservation_key(property_id: str, uid: str) -> str:
    """Clé courte et stable d'une réservation (8 hex), sans donnée personnelle."""
    digest = hashlib.sha256(f"{property_id}\x00{uid}".encode()).hexdigest()
    return digest[:8]


def managed_name(prefix: str, key: str) -> str:
    """Nom du code dans Nuki : préfixe + clé (jamais le nom du voyageur)."""
    name = f"{prefix}{key}"
    if len(name) > NAME_MAX:
        raise ValueError("Le préfixe est trop long pour un nom Nuki (32 caractères max)")
    return name


def parse_managed_name(prefix: str, name: str | None) -> str | None:
    """Retourne la clé si ``name`` est un code géré par l'intégration, sinon None."""
    if not name or not name.startswith(prefix):
        return None
    key = name[len(prefix):]
    return key if re.fullmatch(r"[0-9a-f]{8}", key) else None
