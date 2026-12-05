"""Entité ``lock`` (optionnelle) : verrouiller / déverrouiller / ouvrir via l'API Nuki Web.

Désactivée par défaut : la serrure est en général déjà pilotée par Matter. Activez-la dans
les options (« Entité serrure »). L'état est optimiste puis confirmé par relecture.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.lock import LockEntity, LockEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import NukiApiError
from .const import CONF_ENABLE_LOCK, DOMAIN
from .data import NukiConfigEntry
from .entity import LockEntityBase
from .lock_coordinator import NukiLockCoordinator

PARALLEL_UPDATES = 1  # une commande à la fois (limites de débit Nuki)


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    if not entry.options.get(CONF_ENABLE_LOCK, False):
        return
    locks = entry.runtime_data.locks
    async_add_entities(
        NukiAccesLock(locks, lock_id)
        for lock_id in entry.runtime_data.main.lock_ids()
        if (locks.data or {}).get(lock_id) and not (locks.data[lock_id].snapshot.get("is_opener"))
    )


class NukiAccesLock(LockEntityBase, LockEntity):
    _attr_name = None
    _attr_supported_features = LockEntityFeature.OPEN

    def __init__(self, coordinator: NukiLockCoordinator, lock_id: str) -> None:
        super().__init__(coordinator, lock_id)
        self._attr_unique_id = f"lock_{lock_id}_lock"

    def _state(self) -> str | None:
        st = self.lock_state
        return st.snapshot.get("lock_state") if st else None

    @property
    def is_locked(self) -> bool | None:
        s = self._state()
        if s in ("locked",):
            return True
        if s in ("unlocked", "unlatched", "unlocked_lock_n_go"):
            return False
        return None

    @property
    def is_locking(self) -> bool:
        return self._state() == "locking"

    @property
    def is_unlocking(self) -> bool:
        return self._state() in ("unlocking", "unlatching")

    @property
    def is_open(self) -> bool:
        return self._state() == "unlatched"

    @property
    def is_jammed(self) -> bool:
        return self._state() == "motor_blocked"

    async def _run(self, action: str) -> None:
        try:
            await self.coordinator.async_action(self._lock_id, action)
        except NukiApiError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="action_failed",
                translation_placeholders={"action": action, "status": str(err.status)},
            ) from err

    async def async_lock(self, **kwargs: Any) -> None:
        await self._run("lock")

    async def async_unlock(self, **kwargs: Any) -> None:
        await self._run("unlock")

    async def async_open(self, **kwargs: Any) -> None:
        await self._run("unlatch")
