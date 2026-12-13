"""Boutons : Opener « Ouvrir (gâche électrique) » (option), porte restée ouverte (acquitter / reporter), message d'accueil prêt."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import doorwatch_ha, welcome_ha
from .api import NukiApiError
from .const import CONF_ENABLE_OPENER, CONF_PROP_ID, CONF_PROP_NAME, DOMAIN, RESIDENCE_RENTAL
from .coordinator import NukiLocationCoordinator
from .data import NukiConfigEntry
from .entity import LockEntityBase, PropertyEntity, async_add_lock_entities
from .lock_coordinator import NukiLockCoordinator

PARALLEL_UPDATES = 1


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    main = entry.runtime_data.main
    entities: list[ButtonEntity] = []
    for p in main.properties:
        pid, name = p[CONF_PROP_ID], p[CONF_PROP_NAME]
        entities += [AcknowledgeDoorButton(main, pid, name), SnoozeDoorButton(main, pid, name)]
        if main.residence_type(p) == RESIDENCE_RENTAL:
            entities.append(WelcomeMessageButton(main, pid, name))
    if entry.options.get(CONF_ENABLE_OPENER, False):
        locks = entry.runtime_data.locks
        async_add_lock_entities(
            entry, async_add_entities,
            lambda lock_id, state: [OpenerStrikeButton(locks, lock_id)] if state.snapshot.get("is_opener") else [],
        )
    async_add_entities(entities)


class _DoorButton(PropertyEntity, ButtonEntity):
    """Acquitter ou reporter l'alerte « porte restée ouverte » : aucune action sur la serrure."""

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)

    @property
    def available(self) -> bool:
        prop = self.coordinator.prop_by_id(self._property_id)
        return super().available and bool(prop and doorwatch_ha.status(self.coordinator, prop)["open"])


class AcknowledgeDoorButton(_DoorButton):
    _attr_translation_key = "acknowledge_door_open"

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_door_ack"

    async def async_press(self) -> None:
        await doorwatch_ha.async_acknowledge(self.coordinator, self._property_id)


class SnoozeDoorButton(_DoorButton):
    _attr_translation_key = "snooze_door_open"

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_door_snooze"

    async def async_press(self) -> None:
        prop = self.coordinator.prop_by_id(self._property_id)
        minutes = doorwatch_ha.settings_of(self.coordinator, prop).snooze_min if prop else 30
        await doorwatch_ha.async_acknowledge(self.coordinator, self._property_id, snooze_minutes=minutes)


class WelcomeMessageButton(PropertyEntity, ButtonEntity):
    """Prépare le message d'accueil du séjour en cours ou du prochain (notification persistante, **sans le code**).

    Réservé aux administrateurs : un utilisateur non administrateur qui appuie ne déclenche rien. Rien n'est envoyé au voyageur.
    """

    _attr_translation_key = "prepare_welcome_message"

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._attr_unique_id = f"{property_id}_welcome_message"

    @property
    def available(self) -> bool:
        prop = self.coordinator.prop_by_id(self._property_id)
        return super().available and bool(prop and welcome_ha.status(self.coordinator, prop)["has_stay"])

    async def async_press(self) -> None:
        user_id = self._context.user_id if self._context else None
        user = await self.hass.auth.async_get_user(user_id) if user_id else None
        if user is not None and not user.is_admin:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="admin_required")
        await welcome_ha.async_render(self.coordinator, self._property_id, notify=True, caller_admin=True)


class OpenerStrikeButton(LockEntityBase, ButtonEntity):
    _attr_translation_key = "opener_electric_strike"

    def __init__(self, coordinator: NukiLockCoordinator, lock_id: str) -> None:
        super().__init__(coordinator, lock_id)
        self._attr_unique_id = f"lock_{lock_id}_opener_electric_strike"

    async def async_press(self) -> None:
        try:
            await self.coordinator.async_opener_action(self._lock_id, "electric_strike")
        except NukiApiError as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="api_error",
                                     translation_placeholders={"status": str(err.status)}) from err
