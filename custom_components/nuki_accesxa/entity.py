"""Entités de base : un appareil par logement et un appareil par serrure."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME, RESIDENCE_PRIMARY
from .messages import tr
from .coordinator import NukiLocationCoordinator, PropertyState
from .lock_coordinator import LockState, NukiLockCoordinator


class PropertyEntity(CoordinatorEntity[NukiLocationCoordinator]):
    """Entité rattachée à un logement (appareil « Logement »)."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str) -> None:
        super().__init__(coordinator)
        self._property_id = property_id
        prop = coordinator.prop_by_id(property_id)
        primary = bool(prop) and coordinator.residence_type(prop) == RESIDENCE_PRIMARY
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, property_id)}, name=name, manufacturer=NAME,
            model=tr(coordinator.lang, "model_primary" if primary else "model_rental"),
        )

    @property
    def prop(self) -> PropertyState | None:
        return (self.coordinator.data or {}).get(self._property_id)


# Compatibilité avec les anciens imports
NukiLocationEntity = PropertyEntity


class LockEntityBase(CoordinatorEntity[NukiLockCoordinator]):
    """Entité rattachée à une serrure Nuki (appareil « Serrure »)."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: NukiLockCoordinator, lock_id: str) -> None:
        super().__init__(coordinator)
        self._lock_id = lock_id
        snap = self.lock_state.snapshot if self.lock_state else {}
        model = snap.get("type_name") or "smartlock"
        if snap.get("variant"):
            model = f"{model} ({snap['variant']})"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"lock_{lock_id}")},
            name=snap.get("name") or f"Nuki {lock_id}",
            manufacturer="Nuki Home Solutions",
            model=model,
            sw_version=snap.get("firmware"),
            hw_version=snap.get("hardware"),
        )

    @property
    def lock_state(self) -> LockState | None:
        return (self.coordinator.data or {}).get(self._lock_id)

    @property
    def available(self) -> bool:
        return super().available and self.lock_state is not None
