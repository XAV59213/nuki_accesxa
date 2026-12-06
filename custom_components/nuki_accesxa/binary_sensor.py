"""Binary sensors : logement occupé ; serrure en ligne, batteries, charge, porte."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass, BinarySensorEntity, BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_OCCUPIED_MODE, CONF_PROP_ID, CONF_PROP_NAME, OCCUPIED_REAL
from .coordinator import NukiLocationCoordinator
from .data import NukiConfigEntry
from .entity import LockEntityBase, PropertyEntity
from .lock_coordinator import LockState, NukiLockCoordinator

PARALLEL_UPDATES = 0


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    main, locks = entry.runtime_data.main, entry.runtime_data.locks
    entities: list[BinarySensorEntity] = [
        OccupiedBinarySensor(main, p[CONF_PROP_ID], p[CONF_PROP_NAME]) for p in main.properties
    ]
    for lock_id in main.lock_ids():
        opener = bool(((locks.data or {}).get(lock_id) or LockState()).snapshot.get("is_opener"))
        entities += [LockBinarySensor(locks, lock_id, d) for d in LOCK_BINARY_SENSORS
                     if opener or d.key not in _OPENER_KEYS]
    async_add_entities(entities)


class OccupiedBinarySensor(PropertyEntity, BinarySensorEntity):
    """Occupé : séjour en cours (calendrier), ou arrivée réelle détectée (option « real »)."""

    _attr_translation_key = "occupied"
    _attr_device_class = BinarySensorDeviceClass.OCCUPANCY

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_occupied"

    @property
    def is_on(self) -> bool:
        info = self.coordinator.current_occupancy(self._property_id)
        if not info["occupied"]:
            return False
        if self.coordinator.entry.options.get(CONF_OCCUPIED_MODE, OCCUPIED_REAL) != OCCUPIED_REAL:
            return True
        # Mode « arrivée réelle » : occupé seulement après la première ouverture du séjour ;
        # repli sur le calendrier si le séjour n'a pas de code géré (réservation sans code).
        key = info["current_key"]
        if key is None or self.coordinator.real_arrival(self._property_id, key):
            return True
        status = self.prop.code_status.get(key) if self.prop else None
        return status not in ("active", "pending", "planned")


@dataclass(frozen=True, kw_only=True)
class LockBinaryDescription(BinarySensorEntityDescription):
    value_fn: Callable[[LockState], bool | None]
    available_fn: Callable[[LockState], bool] = lambda s: True


def _door_open(s: LockState) -> bool | None:
    return {"opened": True, "closed": False}.get(s.snapshot.get("door_state", ""))


def _door_paired(s: LockState) -> bool:
    return bool(s.snapshot.get("door_sensor_paired"))


_OPENER_KEYS = ("ring_to_open", "continuous_mode")


def _is_opener(s: LockState) -> bool:
    return bool(s.snapshot.get("is_opener"))


LOCK_BINARY_SENSORS: tuple[LockBinaryDescription, ...] = (
    LockBinaryDescription(key="online", device_class=BinarySensorDeviceClass.CONNECTIVITY,
                          entity_category=EntityCategory.DIAGNOSTIC, value_fn=lambda s: s.snapshot.get("online")),
    LockBinaryDescription(key="battery_critical", device_class=BinarySensorDeviceClass.BATTERY,
                          entity_category=EntityCategory.DIAGNOSTIC, value_fn=lambda s: s.snapshot.get("battery_critical")),
    LockBinaryDescription(key="keypad_battery_critical", translation_key="keypad_battery_critical",
                          device_class=BinarySensorDeviceClass.BATTERY, entity_category=EntityCategory.DIAGNOSTIC,
                          value_fn=lambda s: s.snapshot.get("keypad_battery_critical"),
                          available_fn=lambda s: bool(s.snapshot.get("keypad_paired"))),
    LockBinaryDescription(key="doorsensor_battery_critical", translation_key="doorsensor_battery_critical",
                          device_class=BinarySensorDeviceClass.BATTERY, entity_category=EntityCategory.DIAGNOSTIC,
                          value_fn=lambda s: s.snapshot.get("doorsensor_battery_critical"),
                          available_fn=_door_paired),
    LockBinaryDescription(key="battery_charging", device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
                          entity_category=EntityCategory.DIAGNOSTIC, value_fn=lambda s: s.snapshot.get("battery_charging")),
    LockBinaryDescription(key="door", translation_key="door", device_class=BinarySensorDeviceClass.DOOR,
                          value_fn=_door_open, available_fn=_door_paired),
    LockBinaryDescription(key="door_locked_open", translation_key="door_locked_open",
                          device_class=BinarySensorDeviceClass.PROBLEM, entity_category=EntityCategory.DIAGNOSTIC,
                          value_fn=lambda s: s.snapshot.get("door_state") == "opened" and s.snapshot.get("lock_state") == "locked",
                          available_fn=_door_paired),
    LockBinaryDescription(key="ring_to_open", translation_key="ring_to_open",
                          value_fn=lambda s: s.snapshot.get("ring_to_open"), available_fn=_is_opener),
    LockBinaryDescription(key="continuous_mode", translation_key="continuous_mode",
                          value_fn=lambda s: s.snapshot.get("continuous_mode"), available_fn=_is_opener),
)


class LockBinarySensor(LockEntityBase, BinarySensorEntity):
    entity_description: LockBinaryDescription

    def __init__(self, coordinator: NukiLockCoordinator, lock_id: str, description: LockBinaryDescription) -> None:
        super().__init__(coordinator, lock_id)
        self.entity_description = description
        self._attr_unique_id = f"lock_{lock_id}_{description.key}"

    @property
    def available(self) -> bool:
        st = self.lock_state
        return super().available and st is not None and self.entity_description.available_fn(st)

    @property
    def is_on(self) -> bool | None:
        st = self.lock_state
        return self.entity_description.value_fn(st) if st else None
