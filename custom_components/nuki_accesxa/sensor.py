"""Capteurs : logement (occupation, séjours, codes) et serrure (état, batterie, journal…)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass,
)
from homeassistant.const import EntityCategory, PERCENTAGE, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import battery_ha, doorwatch_ha, housekeeping_ha, report_ha, tempcodes_ha
from .children_ha import child_entities, child_view, slug_of
from .const import CONF_LOCKS, CONF_PROP_ID, CONF_PROP_NAME, DOMAIN, NAME, RESIDENCE_PRIMARY, RESIDENCE_RENTAL
from .data import NukiConfigEntry
from .devices import account_model
from .entity import LockEntityBase, PropertyEntity, async_add_lock_entities
from .household_ha import household as household_view
from .lock_coordinator import LockState, NukiLockCoordinator
from .messages import norm_lang
from .nuki_map import DOOR_STATES, LOCK_STATES, MODES, OPENER_STATES, SERVER_STATES
from .stay_state import STAY_STATES
from .summary import lock_sentence
from .webhook import STATUSES as WEBHOOK_STATUSES

PARALLEL_UPDATES = 0

_LOCK_STATE_OPTIONS = sorted(set(LOCK_STATES.values()) | set(OPENER_STATES.values()))
_DOOR_OPTIONS = sorted(set(DOOR_STATES.values()))
_MODE_OPTIONS = sorted(set(MODES.values()) | {"unknown"})
_SERVER_OPTIONS = sorted(set(SERVER_STATES.values()) | {"unknown"})


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    main, locks = entry.runtime_data.main, entry.runtime_data.locks
    entities: list[SensorEntity] = []
    for p in main.properties:
        pid, name = p[CONF_PROP_ID], p[CONF_PROP_NAME]
        if main.residence_type(p) == RESIDENCE_PRIMARY:  # famille et visiteurs : pas de séjours ni d'occupation voyageur
            entities += [
                FamilyPresenceSensor(main, pid, name), LastOpenedBySensor(main, pid, name), LastOpenedAtSensor(main, pid, name),
                TempCodesSensor(main, pid, name), WeeklyReportSensor(main, pid, name), EntriesWeekSensor(main, pid, name),
            ]
        else:
            entities += [
                OccupancySensor(main, pid, name), NextArrivalSensor(main, pid, name),
                ActualArrivalSensor(main, pid, name), CurrentStaySensor(main, pid, name), StayStateSensor(main, pid, name),
            ]
            entities.append(NextCleaningSensor(main, pid, name))
        entities.append(LastDoorOpeningSensor(main, pid, name))
        entities += [KeypadCountSensor(main, pid, name, str(lock)) for lock in p.get(CONF_LOCKS, [])]
    for lock_id in main.lock_ids():  # entités qui lisent les autorisations ou les logements : serrures rattachées seulement
        entities.append(AuthorizationsSensor(locks, main, lock_id))
        entities += [AuthCategorySensor(locks, main, lock_id, d) for d in AUTH_CATEGORY_SENSORS]
        entities.append(AssistSummarySensor(locks, main, lock_id))
        entities.append(DoorOpenedAtSensor(locks, main, lock_id))
        entities += [BatteryDaysSensor(locks, main, lock_id), BatteryReplaceDateSensor(locks, main, lock_id)]
    for p in main.properties:
        entities += [ProfileStatusSensor(main, p[CONF_PROP_ID], p[CONF_PROP_NAME], prof.id, prof.label) for prof in main.profiles_of(p)]
    entities.append(AccountSensor(locks, entry.entry_id))
    entities.append(WebhookStatusSensor(locks, entry.entry_id))
    async_add_entities(entities)
    async_add_lock_entities(  # état, batterie, firmware… de toute serrure du compte (rattachée ou non), ajoutés à chaud
        entry, async_add_entities,
        lambda lock_id, state: [*(LockSensor(locks, lock_id, d) for d in LOCK_SENSORS),
                                *(LockJsonSensor(locks, lock_id, d) for d in LOCK_JSON_SENSORS)])
    _setup_child_sensors(entry, async_add_entities)
    _setup_fob_sensors(entry, locks, async_add_entities)
    _setup_imported_sensors(entry, locks, async_add_entities)


def _setup_child_sensors(entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    """« Dernier retour » par enfant suivi ; les enfants ajoutés plus tard apparaissent au cycle suivant."""
    main = entry.runtime_data.main
    known: set[str] = set()

    @callback
    def _discover() -> None:
        new: list[ChildLastReturnSensor] = []
        for p in main.properties:
            if main.residence_type(p) != RESIDENCE_PRIMARY:
                continue
            for person in child_entities(p):
                uid = f"{p[CONF_PROP_ID]}_child_{slug_of(person)}_last_return"
                if uid not in known:
                    known.add(uid)
                    new.append(ChildLastReturnSensor(main, p[CONF_PROP_ID], p[CONF_PROP_NAME], person))
        if new:
            async_add_entities(new)

    _discover()
    entry.async_on_unload(main.async_add_listener(_discover))


class ChildLastReturnSensor(PropertyEntity, SensorEntity):
    """Heure du dernier retour d'un enfant (conservée d'un jour à l'autre)."""

    _attr_translation_key = "child_last_return"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: Any, property_id: str, name: str, person: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._person = person
        self._attr_unique_id = f"{property_id}_child_{slug_of(person)}_last_return"
        self._attr_translation_placeholders = {"person": coordinator.person_name(person) or person}

    @property
    def native_value(self) -> datetime | None:
        prop = self.coordinator.prop_by_id(self._property_id)
        if prop is None or self._person not in child_entities(prop):
            return None
        when = child_view(self.coordinator, prop, self._person)["last_return"]
        return dt_util.parse_datetime(when) if when else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        prop = self.coordinator.prop_by_id(self._property_id)
        if prop is None or self._person not in child_entities(prop):
            return None
        v = child_view(self.coordinator, prop, self._person)
        return {"method": v["last_method"], "status": v["state"], "expected_return": v["expected"]}


class TempCodesSensor(PropertyEntity, SensorEntity):
    """Nombre de codes temporaires actifs ou à venir (aucun libellé, aucun code dans l'état ni les attributs)."""

    _attr_translation_key = "temp_codes"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_temp_codes"

    def _live(self) -> list[dict[str, Any]]:
        return [v for v in tempcodes_ha.temp_list(self.coordinator, self._property_id) if v["status"] in ("active", "pending")]

    @property
    def native_value(self) -> int:
        return len(self._live())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        live = self._live()
        return {"next_expiry": min((v["valid_until"] for v in live), default=None)}


class WeeklyReportSensor(PropertyEntity, SensorEntity):
    """Dernier bilan de la semaine envoyé (date) ; le contenu est dans les attributs (libellés de profils et compteurs)."""

    _attr_translation_key = "weekly_report"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_weekly_report"
        self._unrecorded_attributes = frozenset({"report"})

    def _rec(self) -> dict[str, Any]:
        result: dict[str, Any] = (self.coordinator._stored.get("report") or {}).get(self._property_id, {})
        return result

    @property
    def native_value(self) -> datetime | None:
        raw = self._rec().get("last_sent")
        return dt_util.parse_datetime(raw) if raw else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        prop = self.coordinator.prop_by_id(self._property_id)
        if prop is None:
            return None
        return {**report_ha.status(self.coordinator, prop), "report": self._rec().get("last")}


class EntriesWeekSensor(PropertyEntity, SensorEntity):
    """Entrées identifiées sur 7 jours glissants (groupes, hors créneau, nuit dans les attributs ; aucun nom)."""

    _attr_translation_key = "entries_week"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_entries_week"

    def _report(self) -> dict[str, Any] | None:
        prop = self.coordinator.prop_by_id(self._property_id)
        return report_ha.build(self.coordinator, prop) if prop is not None else None

    @property
    def native_value(self) -> int | None:
        rep = self._report()
        return rep["total"] if rep else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        rep = self._report()
        if rep is None:
            return None
        return {"groups": rep["groups"], "outside_slot": rep["outside"], "night": rep["night"],
                "care": rep["care_totals"], "temporary_codes": rep["temp"]}


class _BatteryForecastSensor(LockEntityBase, SensorEntity):
    """Base : estimation d'autonomie de la serrure (le Keypad n'a que l'indicateur « critique », pas de pourcentage)."""

    def __init__(self, coordinator: NukiLockCoordinator, main: Any, lock_id: str, key: str) -> None:
        super().__init__(coordinator, lock_id)
        self._main = main
        self._attr_unique_id = f"lock_{lock_id}_{key}"
        self._attr_entity_category = EntityCategory.DIAGNOSTIC

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._main.async_add_listener(self.async_write_ha_state))

    @property
    def available(self) -> bool:
        st = self.lock_state
        return super().available and st is not None and st.snapshot.get("battery_pct") is not None

    def _view(self) -> dict[str, Any]:
        st = self.lock_state
        return battery_ha.lock_view(self._main, self._lock_id, st.snapshot if st else {})

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        v = self._view()
        est = battery_ha.forecast(self._main, self._lock_id)
        return {"reason": v["reason"], "battery_pct": v["pct"], "samples": v["points"], "trend_per_day": est["slope_per_day"],
                "battery_swap_detected": v["swap"], "replace_at_pct": v["threshold"],
                "keypad_battery_critical": v["keypad_critical"]}


class BatteryDaysSensor(_BatteryForecastSensor):
    """Jours restants estimés avant le niveau de remplacement (inconnu tant que les relevés sont trop peu nombreux)."""

    _attr_translation_key = "battery_days_left"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator: NukiLockCoordinator, main: Any, lock_id: str) -> None:
        super().__init__(coordinator, main, lock_id, "battery_days_left")

    @property
    def native_value(self) -> float | None:
        result: float | None = self._view()["days"]
        return result


class BatteryReplaceDateSensor(_BatteryForecastSensor):
    """Date estimée de remplacement des piles (horodatage)."""

    _attr_translation_key = "battery_replace_date"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: NukiLockCoordinator, main: Any, lock_id: str) -> None:
        super().__init__(coordinator, main, lock_id, "battery_replace_date")

    @property
    def native_value(self) -> datetime | None:
        raw = self._view()["date"]
        return dt_util.parse_datetime(raw) if raw else None


def _setup_fob_sensors(entry: NukiConfigEntry, locks: NukiLockCoordinator, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    """Un capteur par télécommande déjà connue ; les nouvelles apparaissent au cycle suivant."""
    main = entry.runtime_data.main
    known: set[str] = set()

    @callback
    def _discover() -> None:
        new: list[FobSensor] = []
        for state in (main.data or {}).values():
            for lock_id, summary in state.auth_summaries.items():
                for item in summary.get("items") or []:
                    if item.get("category") != "fob" or not item.get("id"):
                        continue
                    uid = f"lock_{lock_id}_fob_{item['id']}"
                    if uid in known:
                        continue
                    known.add(uid)
                    label = item.get("name") or f"Fob …{str(item['id'])[-4:]}"
                    new.append(FobSensor(locks, main, lock_id, str(item["id"]), str(label)))
        if new:
            async_add_entities(new)

    _discover()
    entry.async_on_unload(main.async_add_listener(_discover))


def _setup_imported_sensors(entry: NukiConfigEntry, locks: NukiLockCoordinator, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    """Un capteur « profil importé » par autorisation existante (hors Fob, déjà couverts) ; les nouvelles suivent au cycle suivant."""
    main = entry.runtime_data.main
    if not main.show_imported:
        return
    known: set[str] = set()

    @callback
    def _discover() -> None:
        new: list[ImportedProfileSensor] = []
        for pid in [p[CONF_PROP_ID] for p in main.properties]:
            for row in main.imported_view(pid):
                if row["category"] == "fob":
                    continue
                uid = f"lock_{row['lock_id']}_imported_{row['auth_id']}"
                if uid in known:
                    continue
                known.add(uid)
                new.append(ImportedProfileSensor(locks, main, row["lock_id"], row["auth_id"], row["label"]))
        if new:
            async_add_entities(new)

    _discover()
    entry.async_on_unload(main.async_add_listener(_discover))


# ------------------------------------------------------------------ logement
class _HouseholdEntity(PropertyEntity, SensorEntity):
    """Base des capteurs de la maison principale : vue calculée par le coordinateur (aucun code)."""

    def _view(self) -> dict[str, Any]:
        prop = self.coordinator.prop_by_id(self._property_id)
        if prop is None:
            return {}
        return household_view(self.coordinator, prop)


class FamilyPresenceSensor(_HouseholdEntity):
    """Personnes à la maison : nombre ; attributs : liste (noms locaux), dernière ouverture, visites du jour."""

    _attr_translation_key = "family_presence"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"members"})

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_family_presence"

    @property
    def native_value(self) -> int | None:
        fam = self._view().get("family") or {}
        return fam["count"] if fam.get("someone_home") is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        view = self._view()
        fam = view.get("family") or {"persons": [], "names": []}
        last = view.get("last_opening") or {}
        groups = {g["id"]: {"present": g["present"], "total": g["total"], "missed": g["missed"]} for g in view.get("groups", [])}
        return {
            "persons_home": fam["names"],
            "members": [{"person": p["entity"], "name": p["name"], "home": p["home"]} for p in fam["persons"]],
            "last_opened_by": last.get("who"), "last_opened_at": last.get("when"),
            "groups": groups, "missed_visits": view.get("missed", 0), "outside_slot_today": view.get("outside_today", 0),
        }


class LastOpenedBySensor(_HouseholdEntity):
    """Dernière ouverture par (profil ou personne) ; jamais un code."""

    _attr_translation_key = "last_opened_by"

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_last_opened_by"

    @property
    def native_value(self) -> str | None:
        return (self._view().get("last_opening") or {}).get("who")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        last = self._view().get("last_opening") or {}
        return {k: last.get(k) for k in ("kind", "group", "method", "when") if last.get(k)}


class LastOpenedAtSensor(_HouseholdEntity):
    """Heure de la dernière ouverture par code, empreinte ou télécommande."""

    _attr_translation_key = "last_opened_at"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_last_opened_at"

    @property
    def native_value(self) -> datetime | None:
        when = (self._view().get("last_opening") or {}).get("when")
        return dt_util.parse_datetime(when) if when else None


class OccupancySensor(PropertyEntity, SensorEntity):
    _attr_translation_key = "occupancy"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["vacant", "occupied", "arrival_today", "departure_today"]

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_occupancy"

    @property
    def native_value(self) -> str:
        info = self.coordinator.current_occupancy(self._property_id)
        tz = dt_util.get_default_time_zone()
        today = dt_util.now().date()
        cur, nxt = info["current"], info["next"]
        if cur is not None:
            return "departure_today" if cur.end.astimezone(tz).date() == today else "occupied"
        if nxt is not None and nxt.start.astimezone(tz).date() == today:
            return "arrival_today"
        return "vacant"


class StayStateSensor(PropertyEntity, SensorEntity):
    """État du séjour (sans réservation, en attente d'arrivée, arrivé, parti). Ni nom, ni e-mail, ni code."""

    _attr_translation_key = "stay_state"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STAY_STATES

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_stay_state"

    @property
    def native_value(self) -> str:
        return str(self.coordinator.stay_state_of(self._property_id)["state"])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        view = self.coordinator.stay_state_of(self._property_id)
        return {k: view[k] for k in ("source", "reservation_key", "arrival", "departure", "checked_in_at", "checked_out_at")}


class NextArrivalSensor(PropertyEntity, SensorEntity):
    """Prochaine arrivée. Ni nom de voyageur ni code dans les attributs."""

    _attr_translation_key = "next_arrival"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_next_arrival"

    @property
    def native_value(self) -> datetime | None:
        nxt = self.coordinator.current_occupancy(self._property_id)["next"]
        return nxt.start if nxt else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        info = self.coordinator.current_occupancy(self._property_id)
        nxt, key = info["next"], info["next_key"]
        if nxt is None or key is None:
            return {}
        return {
            "departure": nxt.end.isoformat(),
            "nights": max(1, (nxt.end.date() - nxt.start.date()).days),
            "reservation_key": key,
            "code_status": (self.prop.code_status.get(key) if self.prop else None),
        }


class ActualArrivalSensor(PropertyEntity, SensorEntity):
    """Arrivée réelle du séjour en cours (première ouverture par le code du séjour)."""

    _attr_translation_key = "actual_arrival"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_actual_arrival"

    @property
    def native_value(self) -> datetime | None:
        key = self.coordinator.current_occupancy(self._property_id)["current_key"]
        raw = self.coordinator.real_arrival(self._property_id, key) if key else None
        return dt_util.parse_datetime(raw) if raw else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        info = self.coordinator.current_occupancy(self._property_id)
        cur = info["current"]
        if cur is None:
            return {}
        return {"scheduled_arrival": cur.start.isoformat(), "reservation_key": info["current_key"]}


class CurrentStaySensor(PropertyEntity, SensorEntity):
    """Séjour en cours : état = départ prévu."""

    _attr_translation_key = "current_stay"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_current_stay"

    @property
    def native_value(self) -> datetime | None:
        cur = self.coordinator.current_occupancy(self._property_id)["current"]
        return cur.end if cur else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        info = self.coordinator.current_occupancy(self._property_id)
        cur, key = info["current"], info["current_key"]
        if cur is None or key is None:
            return {}
        return {
            "arrival": cur.start.isoformat(), "reservation_key": key,
            "nights": max(1, (cur.end.date() - cur.start.date()).days),
            "code_status": (self.prop.code_status.get(key) if self.prop else None),
            "actual_arrival": self.coordinator.real_arrival(self._property_id, key),
        }


class KeypadCountSensor(PropertyEntity, SensorEntity):
    """Codes Keypad d'une serrure (limite 200, ou 100 sur Smart Lock 1.0/2.0 et Opener) ; attributs : répartition par type."""

    _attr_translation_key = "keypad_codes"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _unrecorded_attributes = frozenset({"items"})

    def __init__(self, coordinator: Any, property_id: str, name: str, lock_id: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._lock_id = lock_id
        self._attr_unique_id = f"{property_id}_{lock_id}_keypad_codes"
        self._attr_translation_placeholders = {"lock": lock_id[-4:]}

    @property
    def native_value(self) -> int | None:
        summary = self.prop.auth_summaries.get(self._lock_id) if self.prop else None
        return summary["keypad_codes"] if summary else (self.prop.keypad_counts.get(self._lock_id) if self.prop else None)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        summary = self.prop.auth_summaries.get(self._lock_id) if self.prop else None
        limit = self.coordinator.code_limits(self._lock_id).limit
        if not summary:
            return {"limit": limit}
        return {
            "limit": limit, "managed": summary["managed"], "total_authorizations": summary["total"],
            "by_type": summary["by_type"], "items": summary["items"],
        }


# -------------------------------------------------------------------- serrure
@dataclass(frozen=True, kw_only=True)
class LockSensorDescription(SensorEntityDescription):
    value_fn: Callable[[LockState], Any]
    attrs_fn: Callable[[LockState], dict[str, Any]] | None = None
    unrecorded: frozenset[str] = frozenset()


LOCK_SENSORS: tuple[LockSensorDescription, ...] = (
    LockSensorDescription(key="lock_state", translation_key="lock_state", device_class=SensorDeviceClass.ENUM,
                          options=_LOCK_STATE_OPTIONS, value_fn=lambda s: s.snapshot.get("lock_state")),
    LockSensorDescription(key="door_state", translation_key="door_state", device_class=SensorDeviceClass.ENUM,
                          options=_DOOR_OPTIONS, entity_category=EntityCategory.DIAGNOSTIC,
                          value_fn=lambda s: s.snapshot.get("door_state") if s.snapshot.get("door_sensor_paired") else None),
    LockSensorDescription(key="battery", device_class=SensorDeviceClass.BATTERY, native_unit_of_measurement=PERCENTAGE,
                          state_class=SensorStateClass.MEASUREMENT, value_fn=lambda s: s.snapshot.get("battery_pct")),
    LockSensorDescription(key="mode", translation_key="mode", device_class=SensorDeviceClass.ENUM, options=_MODE_OPTIONS,
                          entity_category=EntityCategory.DIAGNOSTIC, value_fn=lambda s: s.snapshot.get("mode")),
    LockSensorDescription(key="server_state", translation_key="server_state", device_class=SensorDeviceClass.ENUM,
                          options=_SERVER_OPTIONS, entity_category=EntityCategory.DIAGNOSTIC,
                          value_fn=lambda s: s.snapshot.get("server_state")),
    LockSensorDescription(key="firmware", translation_key="firmware", entity_category=EntityCategory.DIAGNOSTIC,
                          value_fn=lambda s: s.snapshot.get("firmware")),
    LockSensorDescription(key="hardware", translation_key="hardware", entity_category=EntityCategory.DIAGNOSTIC,
                          entity_registry_enabled_default=False, value_fn=lambda s: s.snapshot.get("hardware")),
    LockSensorDescription(
        key="last_activity", translation_key="last_activity", device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda s: dt_util.parse_datetime(s.recent[0]["date"]) if s.recent else None,
        attrs_fn=lambda s: {"last": s.recent[0] if s.recent else None, "recent": s.recent[:20]},
        unrecorded=frozenset({"recent"}),
    ),
)

LOCK_JSON_SENSORS: tuple[LockSensorDescription, ...] = (
    LockSensorDescription(
        key="configuration", translation_key="configuration", entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda s: len(s.config) + len(s.advanced),
        attrs_fn=lambda s: {"config": s.config, "advanced_config": s.advanced,
                            "keypad_paired": s.snapshot.get("keypad_paired"), "type": s.snapshot.get("type_name")},
        unrecorded=frozenset({"config", "advanced_config"}),
    ),
)


class LockSensor(LockEntityBase, SensorEntity):
    entity_description: LockSensorDescription

    def __init__(self, coordinator: NukiLockCoordinator, lock_id: str, description: LockSensorDescription) -> None:
        super().__init__(coordinator, lock_id)
        self.entity_description = description
        self._attr_unique_id = f"lock_{lock_id}_{description.key}"
        self._unrecorded_attributes = description.unrecorded

    @property
    def native_value(self) -> Any:
        st = self.lock_state
        return self.entity_description.value_fn(st) if st else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        st, fn = self.lock_state, self.entity_description.attrs_fn
        return fn(st) if st and fn else None


class LockJsonSensor(LockSensor):
    """Capteur dont l'état est un compteur et dont les attributs portent les réglages."""


class _AuthSummaryEntity(LockEntityBase, SensorEntity):
    """Base : résumé des autorisations d'une serrure, calculé par le coordinateur principal (sans PIN)."""

    def __init__(self, coordinator: NukiLockCoordinator, main: Any, lock_id: str) -> None:
        super().__init__(coordinator, lock_id)
        self._main = main

    def _summary(self) -> dict[str, Any] | None:
        for state in (self._main.data or {}).values():
            if self._lock_id in state.auth_summaries:
                result: dict[str, Any] | None = state.auth_summaries[self._lock_id]
                return result
        return None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # Les résumés viennent du coordinateur principal : on suit aussi ses mises à jour.
        self.async_on_remove(self._main.async_add_listener(self.async_write_ha_state))


class AuthorizationsSensor(_AuthSummaryEntity):
    """Autorisations de la serrure : état = total ; attributs = répartition par type/catégorie et liste.

    Les noms des autorisations existantes (comptes de l'appli, empreintes, codes manuels) sont des
    données locales à Home Assistant (option « afficher les noms »). Les codes ne sont jamais exposés.
    """

    _attr_translation_key = "authorizations"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _unrecorded_attributes = frozenset({"items"})

    def __init__(self, coordinator: NukiLockCoordinator, main: Any, lock_id: str) -> None:
        super().__init__(coordinator, main, lock_id)
        self._attr_unique_id = f"lock_{lock_id}_authorizations"

    @property
    def native_value(self) -> int | None:
        s = self._summary()
        return s["total"] if s else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        s = self._summary()
        if not s:
            return None
        return {"by_type": s["by_type"], "by_category": s["by_category"], "managed": s["managed"],
                "existing": s["existing"], "items": s["items"]}


@dataclass(frozen=True, kw_only=True)
class AuthCategoryDescription(SensorEntityDescription):
    category: str


AUTH_CATEGORY_SENSORS: tuple[AuthCategoryDescription, ...] = (
    AuthCategoryDescription(key="auth_app", translation_key="auth_app", category="app", icon="mdi:cellphone-key"),
    AuthCategoryDescription(key="auth_keypad_codes", translation_key="auth_keypad_codes", category="keypad_code", icon="mdi:dialpad"),
    AuthCategoryDescription(key="auth_fingerprints", translation_key="auth_fingerprints", category="fingerprint", icon="mdi:fingerprint"),
    AuthCategoryDescription(key="auth_fobs", translation_key="auth_fobs", category="fob", icon="mdi:remote"),
    AuthCategoryDescription(key="auth_badges", translation_key="auth_badges", category="badge", icon="mdi:nfc-variant"),
)


class AuthCategorySensor(_AuthSummaryEntity):
    """Nombre d'autorisations d'une catégorie ; attributs : liste (nom local, état, dernier usage), sans code."""

    entity_description: AuthCategoryDescription
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _unrecorded_attributes = frozenset({"items"})

    def __init__(self, coordinator: NukiLockCoordinator, main: Any, lock_id: str, description: AuthCategoryDescription) -> None:
        super().__init__(coordinator, main, lock_id)
        self.entity_description = description
        self._attr_unique_id = f"lock_{lock_id}_{description.key}"

    @property
    def native_value(self) -> int | None:
        s = self._summary()
        return s["by_category"].get(self.entity_description.category, 0) if s else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        s = self._summary()
        if not s:
            return None
        cat = self.entity_description.category
        keep = ("type", "origin", "status", "enabled", "last_active", "name", "fingerprints", "fingerprint_names")
        if cat == "fingerprint":
            rows = [{k: i[k] for k in keep if k in i} for i in s["items"] if i["fingerprints"]]
        else:
            rows = [{k: i[k] for k in keep if k in i} for i in s["items"] if i["category"] == cat]
        return {"items": rows, "existing": sum(1 for r in rows if r["origin"] == "existing")}


class AssistSummarySensor(_AuthSummaryEntity):
    """Phrase prête à lire pour Assist (« Serrure verrouillée, batterie 82 %… »), sans code ni nom."""

    _attr_translation_key = "assist_summary"

    def __init__(self, coordinator: NukiLockCoordinator, main: Any, lock_id: str) -> None:
        super().__init__(coordinator, main, lock_id)
        self._attr_unique_id = f"lock_{lock_id}_assist_summary"

    @property
    def native_value(self) -> str | None:
        st = self.lock_state
        if st is None:
            return None
        occupancy = None
        for p in self._main.properties_of_lock(self._lock_id):
            if self._main.residence_type(p) == RESIDENCE_RENTAL:
                info = self._main.current_occupancy(p[CONF_PROP_ID])
                occupancy = "occupied" if info["current"] is not None else "vacant"
                break
        s = self._summary()
        return lock_sentence(norm_lang(self.hass.config.language), st.snapshot, occupancy, s["by_category"] if s else None)


class AccountSensor(CoordinatorEntity[NukiLockCoordinator], SensorEntity):
    """Compte Nuki Web : langue, type, conditions d'utilisation API (aucune donnée personnelle)."""

    _attr_has_entity_name = True
    _attr_translation_key = "account"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: NukiLockCoordinator, entry_id: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_account"
        model, model_id = account_model(coordinator.hass.config.language)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"account_{entry_id}")}, name=NAME, manufacturer="Nuki Home Solutions", model=model, model_id=model_id,
        )

    @property
    def native_value(self) -> str | None:
        return self.coordinator.account.get("api_terms_state") or ("ok" if self.coordinator.account else None)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return dict(self.coordinator.account)


class WebhookStatusSensor(CoordinatorEntity[NukiLockCoordinator], SensorEntity):
    """Webhooks Nuki : statut du canal temps réel et dernier message reçu (ni URL, ni secret)."""

    _attr_has_entity_name = True
    _attr_translation_key = "webhook_status"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(WEBHOOK_STATUSES)

    def __init__(self, coordinator: NukiLockCoordinator, entry_id: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_webhook_status"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, f"account_{entry_id}")})

    @property
    def native_value(self) -> str:
        wh = self.coordinator.main.webhook
        return wh.status if wh else "disabled"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        wh = self.coordinator.main.webhook
        if not wh:
            return {}
        data = wh.as_dict()
        data.pop("status", None)
        data["polling_interval_min"] = int(self.coordinator.update_interval.total_seconds() // 60) if self.coordinator.update_interval else None
        return data


PROFILE_STATUSES = ["active", "pending", "scheduled", "waiting", "between", "suspended", "expired"]


class ProfileStatusSensor(PropertyEntity, SensorEntity):
    """Statut d'un profil d'accès (intervenant) : dernier passage, horaires, membres liés (sans code)."""

    _attr_translation_key = "profile_status"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = PROFILE_STATUSES

    def __init__(self, coordinator: Any, property_id: str, name: str, profile_id: str, label: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._profile_id = profile_id
        self._attr_unique_id = f"{property_id}_profile_{profile_id}_status"
        self._attr_translation_placeholders = {"label": label}

    def _view(self) -> dict[str, Any] | None:
        return next((v for v in (self.prop.profiles if self.prop else []) if v["id"] == self._profile_id), None)

    @property
    def available(self) -> bool:
        return super().available and self._view() is not None

    @property
    def native_value(self) -> str | None:
        v = self._view()
        return v["status"] if v else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        v = self._view()
        if not v:
            return None
        return {
            "kind": v["kind"], "label": v["label"], "enabled": v["enabled"], "weekdays": v["weekdays"],
            "time_from": v["time_from"], "time_until": v["time_until"], "date_from": v["date_from"],
            "date_to": v["date_to"], "last_pass": v["last_pass"], "profile_id": v["id"],
            "keep_code": v.get("keep_code", False), "title_filter": v.get("title_filter", ""),
            "next_window": v.get("window"),
            "members": [{"entity": m["entity"], "name": m["name"], "status": m["status"], "last_pass": m["last_pass"]} for m in v["members"]],
        }


class LastDoorOpeningSensor(PropertyEntity, SensorEntity):
    """Dernière ouverture de la porte de la maison (détecteur de porte) : horodatage seulement, aucune personne."""

    _attr_translation_key = "last_door_opening"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_door_last_opening"

    @property
    def available(self) -> bool:
        prop = self.coordinator.prop_by_id(self._property_id)
        return super().available and bool(prop and doorwatch_ha.watched_locks(self.coordinator, prop))

    @property
    def native_value(self) -> datetime | None:
        prop = self.coordinator.prop_by_id(self._property_id)
        return doorwatch_ha.last_opening(self.coordinator, prop) if prop else None


class NextCleaningSensor(PropertyEntity, SensorEntity):
    """Début du prochain (ou du courant) créneau du code ménage ; état et fin en attributs, jamais le code."""

    _attr_translation_key = "next_cleaning"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: Any, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_next_cleaning"

    def _next(self) -> dict[str, Any] | None:
        prop = self.coordinator.prop_by_id(self._property_id)
        return (housekeeping_ha.status(self.coordinator, prop) or {}).get("next") if prop else None

    @property
    def available(self) -> bool:
        prop = self.coordinator.prop_by_id(self._property_id)
        return super().available and bool(prop and housekeeping_ha.settings_of(prop).enabled)

    @property
    def native_value(self) -> datetime | None:
        nxt = self._next()
        return dt_util.parse_datetime(nxt["from"]) if nxt and nxt.get("from") else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        nxt = self._next()
        return {"state": nxt["state"], "until": nxt["until"], "stay_key": nxt["stay_key"], "has_next_booking": nxt["has_next"]} if nxt else None


class DoorOpenedAtSensor(LockEntityBase, SensorEntity):
    """Début de l'ouverture courante de la porte (détecteur appairé)."""

    _attr_translation_key = "door_opened_at"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: NukiLockCoordinator, main: Any, lock_id: str) -> None:
        super().__init__(coordinator, lock_id)
        self._main = main
        self._attr_unique_id = f"lock_{lock_id}_door_opened_at"

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._main.async_add_listener(self.async_write_ha_state))

    @property
    def available(self) -> bool:
        st = self.lock_state
        return super().available and st is not None and bool(st.snapshot.get("door_sensor_paired"))

    @property
    def native_value(self) -> datetime | None:
        raw = self._main.door_opened_at(self._lock_id)
        return dt_util.parse_datetime(raw) if raw else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        raw = self._main.door_opened_at(self._lock_id)
        if not raw:
            return None
        start = dt_util.parse_datetime(raw)
        now = dt_util.utcnow()
        if start is None:
            return None
        minutes = max(0, int((now - start).total_seconds() // 60))
        return {"open_minutes": minutes}


class ImportedProfileSensor(_AuthSummaryEntity):
    """Profil « importé » : une autorisation déjà présente chez Nuki (code Keypad + empreintes, appli, badge NFC).

    Lecture seule : rien n'est créé, renommé ni supprimé chez Nuki, et la rotation n'y touche jamais.
    L'état est celui de l'accès (actif, désactivé, planifié, expiré) ; le dernier passage, les empreintes et
    l'adoption locale (type de profil, personne) sont en attributs. Le code n'est jamais exposé.
    """

    _attr_translation_key = "imported_profile"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["active", "disabled", "scheduled", "expired"]
    _unrecorded_attributes = frozenset({"auth_id", "fingerprint_names"})

    def __init__(self, coordinator: NukiLockCoordinator, main: Any, lock_id: str, auth_id: str, label: str) -> None:
        super().__init__(coordinator, main, lock_id)
        self._auth_id = auth_id
        self._attr_unique_id = f"lock_{lock_id}_imported_{auth_id}"
        self._attr_translation_placeholders = {"label": label}

    def _row(self) -> dict[str, Any] | None:
        for state in (self._main.data or {}).values():
            for row in self._main.imported_view(state.property_id, lock_id=self._lock_id):
                if row["auth_id"] == self._auth_id:
                    result: dict[str, Any] | None = row
                    return result
        return None

    @property
    def available(self) -> bool:
        return super().available and self._row() is not None

    @property
    def native_value(self) -> str | None:
        row = self._row()
        return row["status"] if row else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        row = self._row()
        if not row:
            return None
        return {
            "origin": "existing", "category": row["category"], "label": row["label"],
            "kind": row["kind"], "person": row["person"], "person_name": row["person_name"], "adopted": row["adopted"],
            "enabled": row["enabled"], "fingerprints": row["fingerprints"], "fingerprint_names": row["fingerprint_names"],
            "weekdays": row["weekdays"], "time_from": row["time_from"], "time_until": row["time_until"],
            "date_from": row["date_from"], "date_to": row["date_to"], "last_pass": row["last_pass"],
            "passes": row["passes"], "lock_count": row["lock_count"], "auth_id": self._auth_id,
        }


class FobSensor(_AuthSummaryEntity):
    """Une télécommande Nuki Fob : dernier usage, activation, liaisons (pas de batterie dans l'API)."""

    _attr_translation_key = "fob"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _unrecorded_attributes = frozenset({"auth_id"})

    def __init__(self, coordinator: NukiLockCoordinator, main: Any, lock_id: str, auth_id: str, label: str) -> None:
        super().__init__(coordinator, main, lock_id)
        self._auth_id = auth_id
        self._attr_unique_id = f"lock_{lock_id}_fob_{auth_id}"
        self._attr_translation_placeholders = {"label": label}

    def _item(self) -> dict[str, Any] | None:
        s = self._summary()
        if not s:
            return None
        return next((i for i in s["items"] if str(i.get("id")) == self._auth_id), None)

    @property
    def available(self) -> bool:
        return super().available and self._item() is not None

    @property
    def native_value(self) -> datetime | None:
        item = self._item()
        raw = item.get("last_active") if item else None
        return dt_util.parse_datetime(raw) if raw else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        item = self._item()
        if not item:
            return None
        link = self._main.fob_link(self._auth_id)
        return {
            "enabled": item.get("enabled"), "status": item.get("status"),
            "lock_count": item.get("lock_count"), "origin": item.get("origin"),
            "profile_id": (link or {}).get("profile_id"),
            "property_id": (link or {}).get("property_id"),
            "profile_label": (link or {}).get("label"),
            "kind": (self._main.adoptions.get(self._auth_id) or {}).get("kind"),
            "person": (self._main.adoptions.get(self._auth_id) or {}).get("person"),
        }
