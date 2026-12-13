"""Petits utilitaires de typage pour le JSON renvoyé par l'API Nuki (module pur, sans Home Assistant)."""

from __future__ import annotations

from typing import Any


def as_dict(value: Any) -> dict[str, Any]:
    """``value`` si c'est un dictionnaire, sinon un dictionnaire vide (champ absent ou mal formé)."""
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    """``value`` si c'est une liste, sinon une liste vide."""
    return value if isinstance(value, list) else []
