"""Problèmes (Repairs) : jeton, Keypad absent, limite de codes, suppression massive.

Les problèmes sont rattachés à l'entrée (``config_entry_id``, HA ≥ 2026.11) quand c'est
possible ; sur une version plus ancienne le paramètre est ignoré. Aucun nom de voyageur,
aucun code dans les textes.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN


@callback
def async_raise_issue(
    hass: HomeAssistant, entry: ConfigEntry, issue_id: str, translation_key: str,
    placeholders: dict[str, str] | None = None, *, severity: ir.IssueSeverity = ir.IssueSeverity.WARNING,
) -> None:
    """Crée (ou met à jour) un problème non réparable automatiquement."""
    kwargs: dict[str, Any] = {
        "is_fixable": False, "severity": severity, "translation_key": translation_key,
        "translation_placeholders": placeholders or {},
    }
    full_id = f"{entry.entry_id}_{issue_id}"
    try:
        ir.async_create_issue(hass, DOMAIN, full_id, config_entry_id=entry.entry_id, **kwargs)
    except TypeError:  # HA < 2026.11 : pas de config_entry_id
        ir.async_create_issue(hass, DOMAIN, full_id, **kwargs)


@callback
def async_clear_issue(hass: HomeAssistant, entry: ConfigEntry, issue_id: str) -> None:
    ir.async_delete_issue(hass, DOMAIN, f"{entry.entry_id}_{issue_id}")
