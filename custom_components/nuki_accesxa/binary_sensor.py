"""Binary sensors : logement occupé ; serrure en ligne, batteries, charge, porte."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass, BinarySensorEntity, BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_OCCUPIED_MODE, CONF_PROP_ID, CONF_PROP_NAME, OCCUPIED_REAL, RESIDENCE_PRIMARY
from .coordinator import NukiLocationCoordinator
from .data import NukiConfigEntry
from .entity import LockEntityBase, PropertyEntity, async_add_lock_entities
from . import doorwatch_ha, housekeeping_ha
from .children_ha import child_entities, child_view, slug_of
from .household_ha import family_entities, family_view
from .lock_coordinator import LockState, NukiLockCoordinator

PARALLEL_UPDATES = 0


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    main, locks = entry.runtime_data.main, entry.runtime_data.locks
    entities: list[BinarySensorEntity] = []
    for p in main.properties:
        if main.residence_type(p) == RESIDENCE_PRIMARY:
            entities.append(SomeoneHomeBinarySensor(main, p[CONF_PROP_ID], p[CONF_PROP_NAME]))
        else:
            entities.append(OccupiedBinarySensor(main, p[CONF_PROP_ID], p[CONF_PROP_NAME]))
            entities.append(CleaningCodeActiveBinarySensor(main, p[CONF_PROP_ID], p[CONF_PROP_NAME]))
        entities.append(DoorLeftOpenBinarySensor(main, p[CONF_PROP_ID], p[CONF_PROP_NAME]))
    async_add_entities(entities)
    async_add_lock_entities(
        entry, async_add_entities,
        lambda lock_id, state: [LockBinarySensor(locks, lock_id, d) for d in LOCK_BINARY_SENSORS
                                if state.snapshot.get("is_opener") or d.key not in _OPENER_KEYS],
    )
    _setup_member_sensors(entry, async_add_entities)


def _setup_member_sensors(entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    """Une présence par personne de la famille ; les personnes rattachées plus tard apparaissent au cycle suivant."""
    main = entry.runtime_data.main
    known: set[str] = set()

    @callback
    def _discover() -> None:
        new: list[MemberPresenceBinarySensor] = []
        for p in main.properties:
            if main.residence_type(p) != RESIDENCE_PRIMARY:
                continue
            for person in family_entities(main, p):
                uid = f"{p[CONF_PROP_ID]}_member_{person.split('.', 1)[-1]}"
                if uid in known:
                    continue
                known.add(uid)
                new.append(MemberPresenceBinarySensor(main, p[CONF_PROP_ID], p[CONF_PROP_NAME], person))
        if new:
            async_add_entities(new)

    _discover()
    entry.async_on_unload(main.async_add_listener(_discover))
    _setup_child_sensors(entry, async_add_entities)


def _setup_child_sensors(entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    """« Rentré aujourd'hui » par enfant suivi (option « Retour des enfants » de la maison principale)."""
    main = entry.runtime_data.main
    known: set[str] = set()

    @callback
    def _discover() -> None:
        new: list[ChildHomeTodayBinarySensor] = []
        for p in main.properties:
            if main.residence_type(p) != RESIDENCE_PRIMARY:
                continue
            for person in child_entities(p):
                uid = f"{p[CONF_PROP_ID]}_child_{slug_of(person)}_home_today"
                if uid not in known:
                    known.add(uid)
                    new.append(ChildHomeTodayBinarySensor(main, p[CONF_PROP_ID], p[CONF_PROP_NAME], person))
        if new:
            async_add_entities(new)

    _discover()
    entry.async_on_unload(main.async_add_listener(_discover))


class ChildHomeTodayBinarySensor(PropertyEntity, BinarySensorEntity):
    """Un enfant est rentré aujourd'hui (passage de code, d'empreinte, de télécommande ou d'appli, ou présence).

    Remis à zéro à minuit. Attributs : heure prévue, état du jour (``waiting`` / ``late`` / ``returned`` / ``skipped`` / ``none``).
    """

    _attr_translation_key = "child_home_today"

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str, person: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._person = person
        self._attr_unique_id = f"{property_id}_child_{slug_of(person)}_home_today"
        self._attr_translation_placeholders = {"person": coordinator.person_name(person) or person}

    def _view(self) -> dict[str, Any] | None:
        prop = self.coordinator.prop_by_id(self._property_id)
        return child_view(self.coordinator, prop, self._person) if prop and self._person in child_entities(prop) else None

    @property
    def is_on(self) -> bool | None:
        v = self._view()
        return v["returned_today"] if v else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        v = self._view()
        return {"status": v["state"], "expected_return": v["expected"], "returned_at": v["returned_at"], "method": v["method"]} if v else None


class SomeoneHomeBinarySensor(PropertyEntity, BinarySensorEntity):
    """Quelqu'un à la maison : au moins une personne de la famille est à la maison (état des entités ``person``)."""

    _attr_translation_key = "someone_home"
    _attr_device_class = BinarySensorDeviceClass.OCCUPANCY

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_someone_home"

    @property
    def is_on(self) -> bool | None:
        prop = self.coordinator.prop_by_id(self._property_id)
        return family_view(self.coordinator, prop)["someone_home"] if prop else None


class MemberPresenceBinarySensor(PropertyEntity, BinarySensorEntity):
    """Présence d'un membre de la famille (reflète son entité ``person``)."""

    _attr_translation_key = "member_presence"
    _attr_device_class = BinarySensorDeviceClass.PRESENCE

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str, person: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._person = person
        self._attr_unique_id = f"{property_id}_member_{person.split('.', 1)[-1]}"
        self._attr_translation_placeholders = {"person": coordinator.person_name(person) or person}

    @property
    def is_on(self) -> bool | None:
        state = self.coordinator.hass.states.get(self._person)
        if state is None or state.state in ("unknown", "unavailable"):
            return None
        return state.state == "home"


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


class DoorLeftOpenBinarySensor(PropertyEntity, BinarySensorEntity):
    """Porte restée ouverte : allumé quand la porte est ouverte depuis plus que le délai de la maison (location comme maison principale)."""

    _attr_translation_key = "door_left_open"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_door_left_open"

    def _view(self) -> dict[str, Any] | None:
        prop = self.coordinator.prop_by_id(self._property_id)
        return doorwatch_ha.status(self.coordinator, prop) if prop else None

    @property
    def available(self) -> bool:
        view = self._view()
        return super().available and bool(view and view["watched"])

    @property
    def is_on(self) -> bool | None:
        view = self._view()
        return bool(view["left_open"]) if view else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        view = self._view()
        if not view:
            return None
        return {k: view[k] for k in (
            "opened_at", "open_minutes", "delay_minutes", "threshold_minutes", "level", "strong", "reasons", "acknowledged",
            "snoozed", "snooze_until", "reminders", "last_opening")}


class CleaningCodeActiveBinarySensor(PropertyEntity, BinarySensorEntity):
    """Code ménage valable en ce moment (créneau du séjour précédent en cours) : jamais le code lui-même."""

    _attr_translation_key = "cleaning_code_active"

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_cleaning_code_active"

    def _view(self) -> dict[str, Any] | None:
        prop = self.coordinator.prop_by_id(self._property_id)
        return housekeeping_ha.status(self.coordinator, prop) if prop else None

    @property
    def available(self) -> bool:
        view = self._view()
        return super().available and bool(view and view["enabled"])

    @property
    def is_on(self) -> bool | None:
        view = self._view()
        return bool(view["active"]) if view else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        view = self._view()
        return {"counts": view["counts"], "guard_used": view["guard"]["used"], "guard_limit": view["guard"]["limit"]} if view else None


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
