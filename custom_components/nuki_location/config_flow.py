"""Config flow : jeton API -> logements (serrures, calendriers, horaires) ; options."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import NukiApi, NukiApiAuthError, NukiApiError, is_keypad_paired
from .const import (
    CONF_CALENDAR_ENTITIES, CONF_CHECKIN, CONF_CHECKOUT, CONF_CREATE_DAYS, CONF_ICAL_URLS,
    CONF_LOCKS, CONF_MARGIN_AFTER, CONF_MARGIN_BEFORE, CONF_NOTIFY_SERVICE, CONF_PREFIX,
    CONF_PROP_ID, CONF_PROP_NAME, CONF_PROPERTIES, CONF_SCAN_INTERVAL, CONF_TOKEN,
    DEFAULT_CHECKIN, DEFAULT_CHECKOUT, DEFAULT_CREATE_DAYS, DEFAULT_MARGIN_AFTER,
    DEFAULT_MARGIN_BEFORE, DEFAULT_PREFIX, DEFAULT_SCAN_INTERVAL, DOMAIN, NUKI_NAME_MAX,
)


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "logement"


def _property_schema(locks: dict[str, str], defaults: dict[str, Any] | None = None) -> vol.Schema:
    d = defaults or {}
    return vol.Schema(
        {
            vol.Required(CONF_PROP_NAME, default=d.get(CONF_PROP_NAME, "")): str,
            vol.Required(CONF_LOCKS, default=d.get(CONF_LOCKS, [])): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[selector.SelectOptionDict(value=k, label=v) for k, v in locks.items()],
                    multiple=True,
                )
            ),
            vol.Optional(CONF_CALENDAR_ENTITIES, default=d.get(CONF_CALENDAR_ENTITIES, [])): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="calendar", multiple=True)
            ),
            vol.Optional(CONF_ICAL_URLS, default=d.get(CONF_ICAL_URLS, [])): selector.TextSelector(
                selector.TextSelectorConfig(multiple=True, type=selector.TextSelectorType.URL)
            ),
            vol.Required(CONF_CHECKIN, default=d.get(CONF_CHECKIN, DEFAULT_CHECKIN)): selector.TimeSelector(),
            vol.Required(CONF_CHECKOUT, default=d.get(CONF_CHECKOUT, DEFAULT_CHECKOUT)): selector.TimeSelector(),
            vol.Required(CONF_MARGIN_BEFORE, default=d.get(CONF_MARGIN_BEFORE, DEFAULT_MARGIN_BEFORE)): vol.All(
                vol.Coerce(int), vol.Range(min=0, max=720)
            ),
            vol.Required(CONF_MARGIN_AFTER, default=d.get(CONF_MARGIN_AFTER, DEFAULT_MARGIN_AFTER)): vol.All(
                vol.Coerce(int), vol.Range(min=0, max=720)
            ),
            vol.Required(CONF_CREATE_DAYS, default=d.get(CONF_CREATE_DAYS, DEFAULT_CREATE_DAYS)): vol.All(
                vol.Coerce(int), vol.Range(min=0, max=30)
            ),
        }
    )


async def _fetch_locks(hass, token: str) -> dict[str, str]:
    api = NukiApi(async_get_clientsession(hass), token)
    labels: dict[str, str] = {}
    for s in await api.async_get_smartlocks():
        name = s.get("name", str(s["smartlockId"]))
        config = s.get("config") if isinstance(s.get("config"), dict) else {}
        if config.get("keypad2Paired"):
            name = f"{name} (Keypad 2)"
        elif config.get("keypadPaired"):
            name = f"{name} (Keypad)"
        elif not is_keypad_paired(s):
            name = f"{name} (pas de Keypad)"
        labels[str(s["smartlockId"])] = name
    return labels


def _validate_property(user_input: dict[str, Any]) -> dict[str, str]:
    errors: dict[str, str] = {}
    if not user_input.get(CONF_LOCKS):
        errors[CONF_LOCKS] = "no_lock"
    if not user_input.get(CONF_ICAL_URLS) and not user_input.get(CONF_CALENDAR_ENTITIES):
        errors["base"] = "no_source"
    return errors


class NukiLocationConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._token = ""
        self._locks: dict[str, str] = {}
        self._properties: list[dict[str, Any]] = []

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                self._locks = await _fetch_locks(self.hass, user_input[CONF_TOKEN])
            except NukiApiAuthError:
                errors["base"] = "invalid_auth"
            except NukiApiError:
                errors["base"] = "cannot_connect"
            else:
                if not self._locks:
                    errors["base"] = "no_locks"
                else:
                    self._token = user_input[CONF_TOKEN]
                    return await self.async_step_property()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))}),
            errors=errors,
        )

    async def async_step_property(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_property(user_input)
            if not errors:
                user_input[CONF_PROP_ID] = _slug(user_input[CONF_PROP_NAME])
                self._properties.append(user_input)
                return await self.async_step_more()
        return self.async_show_form(step_id="property", data_schema=_property_schema(self._locks, user_input), errors=errors)

    async def async_step_more(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="more", menu_options=["property", "finish"])

    async def async_step_finish(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_create_entry(
            title="Nuki Gestion d'Accès HA",
            data={CONF_TOKEN: self._token},
            options={CONF_PROPERTIES: self._properties, CONF_PREFIX: DEFAULT_PREFIX,
                     CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL},
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                await _fetch_locks(self.hass, user_input[CONF_TOKEN])
            except NukiApiAuthError:
                errors["base"] = "invalid_auth"
            except NukiApiError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    self._get_reauth_entry(), data_updates={CONF_TOKEN: user_input[CONF_TOKEN]}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return NukiLocationOptionsFlow()


class NukiLocationOptionsFlow(OptionsFlow):
    """Ajouter / modifier / supprimer un logement ; réglages généraux."""

    def __init__(self) -> None:
        self._locks: dict[str, str] = {}
        self._edit_id: str | None = None

    def _props(self) -> list[dict[str, Any]]:
        return list(self.config_entry.options.get(CONF_PROPERTIES, []))

    def _save(self, **changes: Any) -> Any:
        return self.async_create_entry(data={**self.config_entry.options, **changes})

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> Any:
        return self.async_show_menu(
            step_id="init", menu_options=["add_property", "edit_property", "remove_property", "settings"]
        )

    async def _ensure_locks(self) -> None:
        if not self._locks:
            self._locks = await _fetch_locks(self.hass, self.config_entry.data[CONF_TOKEN])

    async def async_step_add_property(self, user_input: dict[str, Any] | None = None) -> Any:
        await self._ensure_locks()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_property(user_input)
            if not errors:
                user_input[CONF_PROP_ID] = _slug(user_input[CONF_PROP_NAME])
                if any(p[CONF_PROP_ID] == user_input[CONF_PROP_ID] for p in self._props()):
                    errors[CONF_PROP_NAME] = "already_exists"
                else:
                    return self._save(**{CONF_PROPERTIES: [*self._props(), user_input]})
        return self.async_show_form(step_id="add_property", data_schema=_property_schema(self._locks, user_input), errors=errors)

    async def async_step_edit_property(self, user_input: dict[str, Any] | None = None) -> Any:
        if user_input is not None:
            self._edit_id = user_input["property"]
            return await self.async_step_edit_property_form()
        options = [selector.SelectOptionDict(value=p[CONF_PROP_ID], label=p[CONF_PROP_NAME]) for p in self._props()]
        return self.async_show_form(
            step_id="edit_property",
            data_schema=vol.Schema({vol.Required("property"): selector.SelectSelector(selector.SelectSelectorConfig(options=options))}),
        )

    async def async_step_edit_property_form(self, user_input: dict[str, Any] | None = None) -> Any:
        await self._ensure_locks()
        current = next(p for p in self._props() if p[CONF_PROP_ID] == self._edit_id)
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_property(user_input)
            if not errors:
                user_input[CONF_PROP_ID] = current[CONF_PROP_ID]  # l'id reste stable
                props = [user_input if p[CONF_PROP_ID] == self._edit_id else p for p in self._props()]
                return self._save(**{CONF_PROPERTIES: props})
        return self.async_show_form(step_id="edit_property_form", data_schema=_property_schema(self._locks, user_input or current), errors=errors)

    async def async_step_remove_property(self, user_input: dict[str, Any] | None = None) -> Any:
        if user_input is not None:
            props = [p for p in self._props() if p[CONF_PROP_ID] not in user_input["properties"]]
            return self._save(**{CONF_PROPERTIES: props})
        options = [selector.SelectOptionDict(value=p[CONF_PROP_ID], label=p[CONF_PROP_NAME]) for p in self._props()]
        return self.async_show_form(
            step_id="remove_property",
            data_schema=vol.Schema({vol.Required("properties"): selector.SelectSelector(
                selector.SelectSelectorConfig(options=options, multiple=True))}),
        )

    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> Any:
        o = self.config_entry.options
        if user_input is not None:
            if len(user_input[CONF_PREFIX]) > NUKI_NAME_MAX - 8:
                return self.async_show_form(step_id="settings", data_schema=self._settings_schema(user_input), errors={CONF_PREFIX: "prefix_too_long"})
            return self._save(**user_input)
        return self.async_show_form(step_id="settings", data_schema=self._settings_schema(o))

    @staticmethod
    def _settings_schema(o: dict[str, Any]) -> vol.Schema:
        return vol.Schema(
            {
                vol.Required(CONF_PREFIX, default=o.get(CONF_PREFIX, DEFAULT_PREFIX)): str,
                vol.Optional(CONF_NOTIFY_SERVICE, description={"suggested_value": o.get(CONF_NOTIFY_SERVICE)}): str,
                vol.Required(CONF_SCAN_INTERVAL, default=o.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)): vol.All(
                    vol.Coerce(int), vol.Range(min=5, max=120)),
            }
        )
