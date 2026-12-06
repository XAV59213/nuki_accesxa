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
    raise RuntimeError("Unable to generate a free Keypad code")


def reservation_key(property_id: str, uid: str) -> str:
    """Clé courte et stable d'une réservation (8 hex), sans donnée personnelle."""
    digest = hashlib.sha256(f"{property_id}\x00{uid}".encode()).hexdigest()
    return digest[:8]


# Types de codes gérés : segment court du nom Nuki (aucun nom de personne n'est envoyé à Nuki)
KIND_CODES: dict[str, str] = {
    "guest": "VOY", "cleaning": "MEN", "doctor": "MED", "nurse": "INF",
    "guardian": "GAR", "friends": "AMI", "family": "FAM", "custom": "PER",
    "temp": "TMP",  # code temporaire (service create_temporary_code) : jamais un profil
    "stay_cleaning": "MSJ",  # code ménage d'un séjour (créé après le départ, supprimé à la fin du créneau) : jamais un profil
}
_CODE_TO_KIND = {v: k for k, v in KIND_CODES.items()}
_KEY_RE = re.compile(r"[0-9a-f]{8}")


def managed_name(prefix: str, key: str, kind: str = "guest") -> str:
    """Nom du code dans Nuki : préfixe + type court + clé (ex. ``NA-VOY-1a2b3c4d``).

    Jamais le nom ni le libellé d'une personne : le libellé lisible reste dans Home Assistant.
    """
    name = f"{prefix}{KIND_CODES[kind]}-{key}"
    if len(name) > NAME_MAX:
        raise ValueError("The prefix is too long for a Nuki name (32 characters max)")
    return name


def parse_managed(prefix: str, name: str | None) -> tuple[str, str] | None:
    """``(type, clé)`` si ``name`` est un code géré par l'intégration, sinon None.

    Accepte aussi l'ancien format voyageur sans type (``NA-1a2b3c4d``).
    """
    if not name or not name.startswith(prefix):
        return None
    rest = name[len(prefix):]
    if _KEY_RE.fullmatch(rest):
        return "guest", rest
    code, sep, key = rest.partition("-")
    if sep and code in _CODE_TO_KIND and _KEY_RE.fullmatch(key):
        return _CODE_TO_KIND[code], key
    return None


def parse_managed_name(prefix: str, name: str | None) -> str | None:
    """Clé de séjour si ``name`` est un code **voyageur** géré, sinon None (profils exclus)."""
    parsed = parse_managed(prefix, name)
    return parsed[1] if parsed and parsed[0] == "guest" else None


def new_temp_key() -> str:
    """Clé aléatoire (8 hex) d'un code temporaire : aucune donnée personnelle, aucun libellé."""
    return secrets.token_hex(4)
