"""Message d'accueil prêt (module pur) : modèle par maison, remplacement de ``{marqueurs}``, jamais d'envoi.

Le rendu n'utilise ni ``str.format`` ni Jinja : seuls les marqueurs connus (``{prenom}``, ``{code}``…) sont remplacés, le reste
du texte est conservé tel quel (un modèle saisi par l'utilisateur ne peut donc rien exécuter ni lire d'autre).
Le code n'apparaît que si l'appelant le demande explicitement ; sinon ``{code}`` est remplacé par une mention neutre.
"""

from __future__ import annotations

from datetime import datetime
import re
from typing import Any

from .const import WELCOME_TEMPLATE_MAX, WELCOME_TEXT_MAX
from .welcome_texts import DAYS as _DAYS, GENERIC as _GENERIC, MONTHS as _MONTHS

_FIELD_RE = re.compile(r"\{([A-Za-z_]+)\}")
# Marqueurs : nom français → alias anglais (les deux fonctionnent dans tous les modèles)
FIELDS: dict[str, str] = {
    "prenom": "first_name", "logement": "property", "arrivee_date": "arrival_date", "arrivee_heure": "arrival_time",
    "depart_date": "departure_date", "depart_heure": "departure_time", "nuits": "nights", "adresse": "address",
    "instructions": "instructions", "wifi": "wifi", "code": "code",
}
_ALIASES = {en: fr for fr, en in FIELDS.items() if en != fr}
_NAME_RE = re.compile(r"^[^\W\d_]+(?:[-'’][^\W\d_]+)*$", re.UNICODE)


def lang_of(lang: Any) -> str:
    """``fr``, ``de``, ``it``, ``nl`` ou ``en`` (repli)."""
    code = str(lang or "").lower()[:2]
    return code if code in ("fr", "de", "it", "nl") else "en"


def fmt_date(lang: str, value: datetime) -> str:
    lang = lang_of(lang)
    day, month = _DAYS[lang][value.weekday()], _MONTHS[lang][value.month - 1]
    if lang == "de":
        return f"{day}, {value.day}. {month}"
    if lang in ("fr", "it", "nl"):
        return f"{day} {value.day} {month}"
    return f"{day}, {month} {value.day}"


def fmt_time(lang: str, value: datetime) -> str:
    code = lang_of(lang)
    if code == "fr":
        return f"{value:%H}h{value:%M}" if value.minute else f"{value:%H}h"
    if code == "de":
        return f"{value:%H:%M} Uhr"
    if code in ("it", "nl"):
        return f"{value:%H:%M}"
    hour = value.hour % 12 or 12
    return f"{hour}:{value:%M} {'AM' if value.hour < 12 else 'PM'}"


def first_name(summary: str | None, ignore: tuple[str, ...] = ()) -> str | None:
    """Prénom probable depuis le titre d'un événement de calendrier ; ``None`` si le titre est générique (Airbnb : « Reserved »)."""
    text = (summary or "").strip()
    if not text or any(p and p.lower() in text.lower() for p in ignore):
        return None
    for token in re.split(r"[\s,;:/()|+–—]+", text):
        word = token.strip(" .,;:!?()[]{}\"'-")
        if not word or word.lower() in _GENERIC or not _NAME_RE.match(word) or not 2 <= len(word) <= 30:
            continue
        return "-".join(part[:1].upper() + part[1:] for part in word.split("-"))
    return None


def clean_text(value: Any, limit: int = WELCOME_TEXT_MAX) -> str:
    return str(value or "").replace("\r\n", "\n").replace("\r", "\n").strip()[:limit]


def render(template: str, values: dict[str, str]) -> tuple[str, list[str]]:
    """Remplace les marqueurs connus (français ou anglais) ; renvoie le texte et les marqueurs inconnus (laissés tels quels)."""
    unknown: list[str] = []

    def repl(match: re.Match[str]) -> str:
        name = match.group(1)
        canon = _ALIASES.get(name, name)
        if canon in FIELDS:
            return values.get(canon, "")
        if name not in unknown:
            unknown.append(name)
        return match.group(0)

    text = _FIELD_RE.sub(repl, template[:WELCOME_TEMPLATE_MAX])
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip(), unknown


def has_code_field(template: str) -> bool:
    return any(_ALIASES.get(m, m) == "code" for m in _FIELD_RE.findall(template))
