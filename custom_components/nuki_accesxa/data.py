"""Données d'exécution typées (``ConfigEntry.runtime_data``)."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry

from .coordinator import NukiLocationCoordinator
from .lock_coordinator import NukiLockCoordinator


@dataclass
class NukiRuntimeData:
    """Coordinateurs de l'entrée : réservations/codes et serrures."""

    main: NukiLocationCoordinator
    locks: NukiLockCoordinator


type NukiConfigEntry = ConfigEntry[NukiRuntimeData]
