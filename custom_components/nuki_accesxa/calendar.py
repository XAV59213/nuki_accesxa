"""Entité calendrier : séjours d'un logement (titre neutre, sans nom voyageur)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .codes import reservation_key
from .const import CONF_PROP_ID, CONF_PROP_NAME, RESIDENCE_PRIMARY
from .messages import tr
from .data import NukiConfigEntry
from .entity import PropertyEntity
from .household_ha import access_plan

PARALLEL_UPDATES = 0


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coord = entry.runtime_data.main
    async_add_entities(
        AccessPlanCalendar(coord, p[CONF_PROP_ID], p[CONF_PROP_NAME]) if coord.residence_type(p) == RESIDENCE_PRIMARY
        else PropertyCalendar(coord, p[CONF_PROP_ID], p[CONF_PROP_NAME])  # une résidence principale n'a pas de séjours
        for p in coord.properties)


class AccessPlanCalendar(PropertyEntity, CalendarEntity):
    """Planning des accès d'une maison principale : créneaux récurrents des profils rattachés (aucun séjour, aucun code)."""

    _attr_translation_key = "access_plan"

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_access_plan"

    def _events(self, start: datetime, end: datetime) -> list[CalendarEvent]:
        prop = self.coordinator.prop_by_id(self._property_id)
        if prop is None:
            return []
        tz = dt_util.get_default_time_zone()
        out = []
        for s in access_plan(self.coordinator, prop, start, end)["slots"]:
            day = datetime.fromisoformat(s["date"]).date()
            out.append(CalendarEvent(
                start=datetime.combine(day, datetime.strptime(s["from"], "%H:%M").time(), tz),
                end=datetime.combine(day, datetime.strptime(s["until"], "%H:%M").time(), tz),
                summary=s["label"], uid=f"{self._property_id}:{s['entry_id']}:{s['date']}"))
        return out

    @property
    def event(self) -> CalendarEvent | None:
        now = dt_util.now()
        upcoming = [e for e in self._events(now - timedelta(days=1), now + timedelta(days=8)) if e.end > now]
        return min(upcoming, key=lambda e: e.start, default=None)

    async def async_get_events(self, hass: HomeAssistant, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        return self._events(start_date, end_date)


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
