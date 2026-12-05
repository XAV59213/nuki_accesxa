"""Entité de base : un appareil HA par logement."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME
from .coordinator import NukiLocationCoordinator, PropertyState


class NukiLocationEntity(CoordinatorEntity[NukiLocationCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str) -> None:
        super().__init__(coordinator)
        self._property_id = property_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, property_id)}, name=name, manufacturer=NAME, model="Logement",
        )

    @property
    def prop(self) -> PropertyState | None:
        return (self.coordinator.data or {}).get(self._property_id)
