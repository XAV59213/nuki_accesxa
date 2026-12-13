"""Entités de base : un appareil par logement et un appareil par serrure."""

from __future__ import annotations

from collections.abc import Callable, Iterable

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME, RESIDENCE_PRIMARY
from .devices import home_model, lock_model
from .coordinator import NukiLocationCoordinator, PropertyState
from .data import NukiConfigEntry
from .lock_coordinator import LockState, NukiLockCoordinator


@callback
def async_add_lock_entities(
    entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback,
    factory: Callable[[str, LockState], Iterable[Entity]],
) -> None:
    """Ajoute les entités d'une serrure dès que Nuki l'a renvoyée (``dynamic-devices``).

    Toute serrure ou Opener du compte Nuki reçoit ses entités au premier rafraîchissement qui la renvoie, qu'elle soit
    déjà rattachée à un logement ou non, sans recharger l'intégration. Rattacher plus tard une serrure à un logement
    garde les mêmes identifiants uniques : aucun doublon.
    """
    main, locks = entry.runtime_data.main, entry.runtime_data.locks
    known: set[str] = set()

    @callback
    def _discover() -> None:
        new: list[Entity] = []
        for lock_id in main.all_lock_ids():
            state = (locks.data or {}).get(lock_id)
            if lock_id in known or state is None:
                continue
            known.add(lock_id)
            new.extend(factory(lock_id, state))
        if new:
            async_add_entities(new)

    _discover()
    entry.async_on_unload(locks.async_add_listener(_discover))


class PropertyEntity(CoordinatorEntity[NukiLocationCoordinator]):
    """Entité rattachée à un logement (appareil « Logement »)."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str) -> None:
        super().__init__(coordinator)
        self._property_id = property_id
        prop = coordinator.prop_by_id(property_id)
        primary = prop is not None and coordinator.residence_type(prop) == RESIDENCE_PRIMARY
        model, model_id = home_model(coordinator.lang, primary)  # « Maison principale » / « Location » : appareils logement seulement
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, property_id)}, name=name, manufacturer=NAME, model=model, model_id=model_id,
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
        model, model_id = lock_model(coordinator.hass.config.language, snap)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"lock_{lock_id}")},
            name=snap.get("name") or f"Nuki {lock_id}",
            manufacturer="Nuki Home Solutions",
            model=model,
            model_id=model_id,
            sw_version=snap.get("firmware"),
            hw_version=snap.get("hardware"),
        )

    @property
    def lock_state(self) -> LockState | None:
        return (self.coordinator.data or {}).get(self._lock_id)

    @property
    def available(self) -> bool:
        return super().available and self.lock_state is not None
