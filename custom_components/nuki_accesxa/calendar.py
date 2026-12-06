"""Entité calendrier : séjours d'un logement (titre neutre, sans nom voyageur)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .codes import reservation_key
from .const import CONF_PROP_ID, CONF_PROP_NAME
from .messages import tr
from .data import NukiConfigEntry
from .entity import PropertyEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coord = entry.runtime_data.main
    async_add_entities(PropertyCalendar(coord, p[CONF_PROP_ID], p[CONF_PROP_NAME]) for p in coord.properties)


class PropertyCalendar(PropertyEntity, CalendarEntity):
    _attr_translation_key = "reservations"

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_calendar"

    def _event(self, res: Any) -> CalendarEvent:
        return CalendarEvent(
            start=res.start, end=res.end, summary=tr(self.coordinator.lang, "stay"),
            description=tr(self.coordinator.lang, "ref", key=reservation_key(self._property_id, res.uid)),
            uid=reservation_key(self._property_id, res.uid),
        )

    @property
    def event(self) -> CalendarEvent | None:
        info = self.coordinator.current_occupancy(self._property_id)
        res = info["current"] or info["next"]
        return self._event(res) if res else None

    async def async_get_events(self, hass: HomeAssistant, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        if not self.prop:
            return []
        return [self._event(r) for r in self.prop.reservations if r.end > start_date and r.start < end_date]
