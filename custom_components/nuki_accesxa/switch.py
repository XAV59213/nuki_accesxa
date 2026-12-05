"""Un interrupteur par profil d'accès : activer / suspendre (``enabled`` côté Nuki, code conservé)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_PROP_ID, CONF_PROP_NAME
from .coordinator import NukiLocationCoordinator
from .data import NukiConfigEntry
from .entity import PropertyEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    main = entry.runtime_data.main
    async_add_entities(
        ProfileSwitch(main, p[CONF_PROP_ID], p[CONF_PROP_NAME], prof.id, prof.label)
        for p in main.properties for prof in main.profiles_of(p)
    )


class ProfileSwitch(PropertyEntity, SwitchEntity):
    """Actif = code utilisable ; désactivé = suspendu (le même code reprend à la réactivation)."""

    _attr_translation_key = "profile_enabled"

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str, profile_id: str, label: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._profile_id = profile_id
        self._attr_unique_id = f"{property_id}_profile_{profile_id}_enabled"
        self._attr_translation_placeholders = {"label": label}

    def _view(self) -> dict[str, Any] | None:
        return next((v for v in (self.prop.profiles if self.prop else []) if v["id"] == self._profile_id), None)

    @property
    def available(self) -> bool:
        return super().available and self._view() is not None

    @property
    def is_on(self) -> bool | None:
        v = self._view()
        return v["enabled"] if v else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_profile_enabled(self._property_id, self._profile_id, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_profile_enabled(self._property_id, self._profile_id, False)
