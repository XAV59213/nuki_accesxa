"""Entité calendrier : séjours d'un logement (titre neutre, sans nom voyageur)."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.util import dt as dt_util

from .codes import reservation_key
from .const import CONF_PROP_ID, CONF_PROP_NAME
from .entity import NukiLocationEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coord = entry.runtime_data
    async_add_entities(PropertyCalendar(coord, p[CONF_PROP_ID], p[CONF_PROP_NAME]) for p in coord.properties)


class PropertyCalendar(NukiLocationEntity, CalendarEntity):
    _attr_translation_key = "reservations"

    def __init__(self, coordinator, property_id, name) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_calendar"

    def _event(self, res) -> CalendarEvent:
        return CalendarEvent(
            start=res.start, end=res.end, summary="Séjour",
            description=f"Réf. {reservation_key(self._property_id, res.uid)}",
            uid=reservation_key(self._property_id, res.uid),
        )

    @property
    def event(self) -> CalendarEvent | None:
        info = self.coordinator.current_occupancy(self._property_id)
        res = info["current"] or info["next"]
        return self._event(res) if res else None

    async def async_get_events(self, hass, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        if not self.prop:
            return []
        return [self._event(r) for r in self.prop.reservations if r.end > start_date and r.start < end_date]
