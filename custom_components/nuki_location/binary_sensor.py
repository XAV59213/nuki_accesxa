"""Binary sensor : logement occupé."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from .const import CONF_PROP_ID, CONF_PROP_NAME
from .entity import NukiLocationEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coord = entry.runtime_data
    async_add_entities(OccupiedBinarySensor(coord, p[CONF_PROP_ID], p[CONF_PROP_NAME]) for p in coord.properties)


class OccupiedBinarySensor(NukiLocationEntity, BinarySensorEntity):
    _attr_translation_key = "occupied"
    _attr_device_class = BinarySensorDeviceClass.OCCUPANCY

    def __init__(self, coordinator, property_id, name) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_occupied"

    @property
    def is_on(self) -> bool:
        return self.coordinator.current_occupancy(self._property_id)["occupied"]
