"""Capteurs : occupation, prochain voyageur (sans nom), codes Keypad par serrure."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass

from .codes import reservation_key
from .const import CONF_LOCKS, CONF_PROP_ID, CONF_PROP_NAME, KEYPAD_CODE_LIMIT
from .entity import NukiLocationEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coord = entry.runtime_data
    entities = []
    for p in coord.properties:
        pid, name = p[CONF_PROP_ID], p[CONF_PROP_NAME]
        entities.append(OccupancySensor(coord, pid, name))
        entities.append(NextArrivalSensor(coord, pid, name))
        entities.extend(KeypadCountSensor(coord, pid, name, str(lock)) for lock in p.get(CONF_LOCKS, []))
    async_add_entities(entities)


class OccupancySensor(NukiLocationEntity, SensorEntity):
    """État : vacant / occupied / arrival_today / departure_today."""

    _attr_translation_key = "occupancy"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["vacant", "occupied", "arrival_today", "departure_today"]

    def __init__(self, coordinator, property_id, name) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_occupancy"

    @property
    def native_value(self) -> str:
        from homeassistant.util import dt as dt_util
        info = self.coordinator.current_occupancy(self._property_id)
        today = dt_util.now().date()
        cur, nxt = info["current"], info["next"]
        if cur is not None:
            return "departure_today" if cur.end.astimezone(dt_util.get_default_time_zone()).date() == today else "occupied"
        if nxt is not None and nxt.start.astimezone(dt_util.get_default_time_zone()).date() == today:
            return "arrival_today"
        return "vacant"


class NextArrivalSensor(NukiLocationEntity, SensorEntity):
    """Prochaine arrivée. Aucun nom de voyageur, aucun code dans les attributs."""

    _attr_translation_key = "next_arrival"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator, property_id, name) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_next_arrival"

    @property
    def native_value(self):
        nxt = self.coordinator.current_occupancy(self._property_id)["next"]
        return nxt.start if nxt else None

    @property
    def extra_state_attributes(self) -> dict:
        nxt = self.coordinator.current_occupancy(self._property_id)["next"]
        if nxt is None:
            return {}
        return {
            "departure": nxt.end.isoformat(),
            "nights": max(1, (nxt.end.date() - nxt.start.date()).days),
            "reservation_key": reservation_key(self._property_id, nxt.uid),
            "code_stored": self.coordinator.get_code(self._property_id, reservation_key(self._property_id, nxt.uid)) is not None,
        }


class KeypadCountSensor(NukiLocationEntity, SensorEntity):
    """Nombre de codes Keypad utilisés sur une serrure (garde-fou 200)."""

    _attr_translation_key = "keypad_codes"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_registry_enabled_default = True

    def __init__(self, coordinator, property_id, name, lock_id) -> None:
        super().__init__(coordinator, property_id, name)
        self._lock_id = lock_id
        self._attr_unique_id = f"{property_id}_{lock_id}_keypad_codes"
        self._attr_translation_placeholders = {"lock": lock_id}

    @property
    def native_value(self) -> int | None:
        return self.prop.keypad_counts.get(self._lock_id) if self.prop else None

    @property
    def extra_state_attributes(self) -> dict:
        return {"limit": KEYPAD_CODE_LIMIT}
