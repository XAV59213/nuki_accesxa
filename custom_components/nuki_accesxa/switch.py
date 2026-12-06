"""Un interrupteur par profil d'accès : activer / suspendre (``enabled`` côté Nuki, code conservé)."""

from __future__ import annotations

import time
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_PROP_ID, CONF_PROP_NAME, DOMAIN
from .coordinator import NukiLocationCoordinator
from .data import NukiConfigEntry
from .entity import PropertyEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(hass: HomeAssistant, entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    main = entry.runtime_data.main
    async_add_entities(
        ProfileSwitch(main, p[CONF_PROP_ID], p[CONF_PROP_NAME], prof.id, prof.label)
        for p in main.properties for prof in main.profiles_of(p)
    )
    if main.manage_existing:
        _setup_existing_switches(entry, async_add_entities)


def _setup_existing_switches(entry: NukiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    """Un interrupteur par autorisation **existante** (hors ``NA-``), seulement si l'option est activée.

    Les nouvelles autorisations apparaissent à la synchronisation suivante ; la ligne retirée côté Nuki
    rend l'interrupteur indisponible. Aucun code n'est exposé.
    """
    main = entry.runtime_data.main
    known: set[str] = set()

    @callback
    def _discover() -> None:
        new: list[ExistingAuthSwitch] = []
        for state in (main.data or {}).values():
            for lock_id, summary in state.auth_summaries.items():
                for item in summary["items"]:
                    uid = f"lock_{lock_id}_auth_{item['id']}_enabled"
                    if item["managed"] or uid in known:
                        continue
                    known.add(uid)
                    new.append(ExistingAuthSwitch(main, lock_id, item))
        if new:
            async_add_entities(new)

    _discover()
    entry.async_on_unload(main.async_add_listener(_discover))


class ExistingAuthSwitch(CoordinatorEntity[NukiLocationCoordinator], SwitchEntity):
    """Active / désactive une autorisation existante (compte de l'appli, télécommande, code manuel).

    Garde-fous : option explicite « gérer les autorisations existantes », ``confirm_unmanaged`` imposé par
    le coordinateur, au plus 5 modifications par heure. Désactiver n'efface rien ; suppression : carte ou action.
    """

    _attr_has_entity_name = True
    _attr_translation_key = "existing_auth"
    _unrecorded_attributes = frozenset({"category", "fingerprints"})

    def __init__(self, coordinator: NukiLocationCoordinator, lock_id: str, item: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._lock_id = lock_id
        self._auth_id = str(item["id"])
        self._attr_unique_id = f"lock_{lock_id}_auth_{self._auth_id}_enabled"
        label = item.get("name") or f"{item['type']} …{self._auth_id[-4:]}"
        self._attr_translation_placeholders = {"label": str(label)}
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, f"lock_{lock_id}")})
        self._expected: tuple[bool, float] | None = None

    def _item(self) -> dict[str, Any] | None:
        for state in (self.coordinator.data or {}).values():
            summary = state.auth_summaries.get(self._lock_id)
            if summary:
                for item in summary["items"]:
                    if str(item["id"]) == self._auth_id:
                        return item
        return None

    @property
    def available(self) -> bool:
        return super().available and self._item() is not None

    @property
    def is_on(self) -> bool | None:
        item = self._item()
        if item is None:
            return None
        if self._expected is not None:
            value, until = self._expected
            if time.monotonic() < until and item["enabled"] != value:
                return value
            self._expected = None
        return bool(item["enabled"])

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        item = self._item()
        if item is None:
            return None
        return {"category": item["category"], "type": item["type"], "status": item["status"],
                "last_active": item["last_active"], "fingerprints": item["fingerprints"]}

    async def _set(self, enabled: bool) -> None:
        await self.coordinator.async_set_auth_enabled(self._lock_id, self._auth_id, enabled, confirm_unmanaged=True)
        self._expected = (enabled, time.monotonic() + 90)
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)


class ProfileSwitch(PropertyEntity, SwitchEntity):
    """Actif = code utilisable ; désactivé = suspendu (le même code reprend à la réactivation)."""

    _attr_translation_key = "profile_enabled"

    def __init__(self, coordinator: NukiLocationCoordinator, property_id: str, name: str, profile_id: str, label: str) -> None:
        super().__init__(coordinator, property_id, name)
        self._profile_id = profile_id
        self._attr_unique_id = f"{property_id}_profile_{profile_id}_enabled"
        self._attr_translation_placeholders = {"label": label}

    def _view(self) -> dict[str, Any] | None:
        return next((v for v in (self.prop.profiles if self.prop else []) if v["id"] == self._profile_id), None)

    @property
    def available(self) -> bool:
        return super().available and self._view() is not None

    @property
    def is_on(self) -> bool | None:
        v = self._view()
        return v["enabled"] if v else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_profile_enabled(self._property_id, self._profile_id, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_profile_enabled(self._property_id, self._profile_id, False)
