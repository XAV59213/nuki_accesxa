"""Bouton Opener « Ouvrir (gâche électrique) » — seulement avec l'option « Actions Opener »."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import NukiApiError
from .const import CONF_ENABLE_OPENER, DOMAIN
from .data import NukiConfigEntry
from .entity import LockEntityBase
from .lock_coordinator import NukiLockCoordinator

PARALLEL_UPDATES = 1


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    if not entry.options.get(CONF_ENABLE_OPENER, False):
        return
    locks = entry.runtime_data.locks
    async_add_entities(
        OpenerStrikeButton(locks, lock_id)
        for lock_id in entry.runtime_data.main.lock_ids()
        if (locks.data or {}).get(lock_id) and locks.data[lock_id].snapshot.get("is_opener")
    )


class OpenerStrikeButton(LockEntityBase, ButtonEntity):
    _attr_translation_key = "opener_electric_strike"

    def __init__(self, coordinator: NukiLockCoordinator, lock_id: str) -> None:
        super().__init__(coordinator, lock_id)
        self._attr_unique_id = f"lock_{lock_id}_opener_electric_strike"

    async def async_press(self) -> None:
        try:
            await self.coordinator.async_opener_action(self._lock_id, "electric_strike")
        except NukiApiError as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="api_error",
                                     translation_placeholders={"status": str(err.status)}) from err
