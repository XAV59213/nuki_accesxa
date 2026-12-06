"""Libellés des appareils (module pur) : modèle du logement, du compte Nuki Web et de la serrure, traduits (textes dans ``messages.py``).

« Maison principale » / « Location » ne qualifie que les appareils **logement** ; le compte et la serrure ont leur propre modèle.
"""

from __future__ import annotations

from typing import Any

from .messages import MESSAGES, norm_lang, tr

ACCOUNT_MODEL_ID = "nuki_web_api"


def home_model(lang: Any, primary: bool) -> tuple[str, str]:
    """(modèle traduit, model_id) d'un appareil logement."""
    kind = "primary" if primary else "rental"
    return tr(lang, f"model_home_{kind}"), f"{kind}_home"


def account_model(lang: Any) -> tuple[str, str]:
    """(modèle traduit, model_id) de l'appareil « compte Nuki Web »."""
    return tr(lang, "model_account"), ACCOUNT_MODEL_ID


def lock_model(lang: Any, snapshot: dict[str, Any] | None) -> tuple[str, str]:
    """(modèle traduit, model_id) d'une serrure d'après son type Nuki et sa variante (ex. « Smart Lock Pro (5e gén.) », ``smartlock_5``)."""
    snap = snapshot or {}
    type_name = snap.get("type_name") or "smartlock"
    variant = snap.get("variant") or None
    texts = MESSAGES[norm_lang(lang)]
    if variant and f"model_lock_{type_name}_{variant}" in texts:
        return texts[f"model_lock_{type_name}_{variant}"], type_name
    base = texts.get(f"model_lock_{type_name}")
    if base is None:
        base = type_name
    return (f"{base} ({variant})" if variant else base), type_name
