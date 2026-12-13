"""Config flow : jeton API -> logements (serrures, calendriers, horaires) ; options."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

import aiohttp
if TYPE_CHECKING:  # Home Assistant ≥ 2026.9 valide avec probatio (même API) ; « voluptuous » y est un alias
    import probatio as vol
else:
    import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow, OptionsFlowWithReload
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er, selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.util import dt as dt_util

from .jsonutil import as_dict
from .api import NukiApi, NukiApiAuthError, NukiApiError, is_keypad_paired
from .const import (
    CONF_CALENDAR_ENTITIES, CONF_CHECKIN, CONF_CHECKOUT, CONF_CREATE_DAYS, CONF_ICAL_URLS,
    CONF_ACTIVITY_INTERVAL, CONF_ARRIVAL_INTERVAL, CONF_ENABLE_LOCK, CONF_MANAGE_EXISTING, CONF_OCCUPIED_MODE, CONF_SHOW_AUTH_NAMES,
    CONF_SHOW_IMPORTED, CONF_ALLOW_REVEAL, CONF_INVALID_THRESHOLD, CONF_INVALID_WINDOW, DEFAULT_INVALID_THRESHOLD, DEFAULT_INVALID_WINDOW,
    CONF_DOOR_OPEN_MINUTES, DEFAULT_DOOR_OPEN_MINUTES,
    DEFAULT_ACTIVITY_INTERVAL, DEFAULT_ARRIVAL_INTERVAL, OCCUPIED_CALENDAR, OCCUPIED_REAL,
    CONF_LOCKS, CONF_MARGIN_AFTER, CONF_MARGIN_BEFORE, CONF_NOTIFY_SERVICE, CONF_PREFIX,
    CONF_PROP_ID, CONF_PROP_NAME, CONF_PROPERTIES, CONF_SCAN_INTERVAL, CONF_TOKEN,
    CONF_MISSING_SYNCS, DEFAULT_MISSING_SYNCS,
    CONF_FAMILY_MEMBERS, CONF_HOUSEHOLD_NOTIFY, CONF_IGNORE_PATTERNS, HOUSEHOLD_NOTIFY,
    DEFAULT_CHECKIN, DEFAULT_CHECKOUT, DEFAULT_CREATE_DAYS, DEFAULT_MARGIN_AFTER,
    DEFAULT_MARGIN_BEFORE, DEFAULT_PREFIX, DEFAULT_SCAN_INTERVAL, DOMAIN, NUKI_NAME_MAX,
    CONF_ADDRESS, CONF_LOCATION, CONF_PROFILES, CONF_RESIDENCE_TYPE, RESIDENCE_PRIMARY, RESIDENCE_RENTAL,
    CONF_ENABLE_OPENER, CONF_PROFILE_DEVICES, CONF_TURNOVER, CONF_WEBHOOK_ENABLED, CONF_WEBHOOK_SECRET,
    CONF_NOTIFY_TARGETS, CONF_VACATION_KEEP, CONF_NIGHT_END, CONF_NIGHT_START, CONF_PHOTO_CAMERA, CONF_PHOTO_ENABLED,
    CONF_PHOTO_SOURCE, CONF_CLEANER_ENABLED, CONF_WELCOME_TEMPLATE,
)
from . import care_options, photos_ha
from .cleaning import parse_settings as parse_turnover, settings_to_dict as turnover_to_dict
from .hygiene import shared_locks
from .preview import render as render_preview, summarize as summarize_preview
from .reservations import async_fetch_reservations
from .messages import tr
from .nuki_map import OPENER_TYPE
from .vacation_ha import keep_options as vacation_keep_options
from .profiles import DAYS, PROFILE_KINDS, ProfileError, load_profiles, new_profile_id, parse_profile, profile_to_dict


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "logement"


def _property_schema(
    locks: dict[str, str], residence: str, home: tuple[float, float] | None, defaults: dict[str, Any] | None = None,
) -> vol.Schema:
    """Formulaire d'un logement : une résidence principale n'a ni calendrier ni horaires de séjour."""
    d = defaults or {}
    fields: dict[Any, Any] = {
        vol.Required(CONF_PROP_NAME, default=d.get(CONF_PROP_NAME, "")): str,
        vol.Required(CONF_LOCKS, default=d.get(CONF_LOCKS, [])): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[selector.SelectOptionDict(value=k, label=v) for k, v in locks.items()],
                multiple=True,
            )
        ),
    }
    if residence == RESIDENCE_RENTAL:
        fields.update({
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
        })
    else:
        fields[vol.Required(CONF_CREATE_DAYS, default=d.get(CONF_CREATE_DAYS, DEFAULT_CREATE_DAYS))] = vol.All(
            vol.Coerce(int), vol.Range(min=0, max=30))
        # Famille sans code Keypad (enfants…) et alertes facultatives de la maison (aucune par défaut)
        fields[vol.Optional(CONF_FAMILY_MEMBERS, description={"suggested_value": d.get(CONF_FAMILY_MEMBERS) or []})] = (
            selector.EntitySelector(selector.EntitySelectorConfig(domain="person", multiple=True)))
        fields[vol.Optional(CONF_HOUSEHOLD_NOTIFY, description={"suggested_value": d.get(CONF_HOUSEHOLD_NOTIFY) or []})] = (
            selector.SelectSelector(selector.SelectSelectorConfig(
                options=list(HOUSEHOLD_NOTIFY), multiple=True, translation_key="household_notify",
                mode=selector.SelectSelectorMode.LIST)))
    # Emplacement : adresse (pour les messages d'accueil) + coordonnées ; zone.home par défaut pour la résidence principale
    stored = d.get(CONF_LOCATION)
    if stored:
        suggested: dict[str, Any] | None = {"latitude": stored["latitude"], "longitude": stored["longitude"], "radius": 100}
    elif residence == RESIDENCE_PRIMARY and home:
        suggested = {"latitude": home[0], "longitude": home[1], "radius": 100}
    else:
        suggested = None
    fields[vol.Optional(CONF_ADDRESS, description={"suggested_value": d.get(CONF_ADDRESS)})] = str
    fields[vol.Optional(CONF_LOCATION, description={"suggested_value": suggested})] = selector.LocationSelector(
        selector.LocationSelectorConfig(radius=False)
    )
    return vol.Schema(fields)


def _validate_property(user_input: dict[str, Any], residence: str) -> dict[str, str]:
    errors: dict[str, str] = {}
    if not user_input.get(CONF_LOCKS):
        errors[CONF_LOCKS] = "no_lock"
    if residence == RESIDENCE_RENTAL and not user_input.get(CONF_ICAL_URLS) and not user_input.get(CONF_CALENDAR_ENTITIES):
        errors["base"] = "no_source"
    return errors


def _shared_warning(
    flow: Any, properties: list[dict[str, Any]], user_input: dict[str, Any], exclude_id: str | None = None,
) -> bool:
    """Avertit une fois (puis laisse passer à la deuxième validation) quand une serrure est déjà utilisée par un autre logement."""
    shared = shared_locks(properties, user_input.get(CONF_LOCKS, []), exclude_id=exclude_id)
    key = tuple(sorted(shared))
    if shared and key != flow._shared_ack:
        flow._shared_ack = key
        return True
    return False


def _normalize_property(user_input: dict[str, Any], residence: str, previous: dict[str, Any] | None = None) -> dict[str, Any]:
    """Ajoute le type de résidence, nettoie l'emplacement (lat/lon seulement) et conserve les profils."""
    prop = {**user_input, CONF_RESIDENCE_TYPE: residence}
    prev: dict[str, Any] = previous or {}
    loc = prop.get(CONF_LOCATION)
    if loc and "latitude" in loc and "longitude" in loc:
        prop[CONF_LOCATION] = {"latitude": float(loc["latitude"]), "longitude": float(loc["longitude"])}
    else:
        prop.pop(CONF_LOCATION, None)
    if not prop.get(CONF_ADDRESS):
        prop.pop(CONF_ADDRESS, None)
    prop[CONF_PROFILES] = list(prev.get(CONF_PROFILES, []))
    for extra in (CONF_TURNOVER, CONF_PROFILE_DEVICES, *care_options.CARE_KEYS):  # réglages faits dans d'autres étapes
        if extra in prev:
            prop[extra] = prev[extra]
    if residence == RESIDENCE_PRIMARY:  # sources de location conservées (inutilisées) pour pouvoir revenir en arrière
        for extra in (CONF_CALENDAR_ENTITIES, CONF_ICAL_URLS, CONF_CHECKIN, CONF_CHECKOUT, CONF_MARGIN_BEFORE,
                      CONF_MARGIN_AFTER, CONF_IGNORE_PATTERNS):
            if extra in prev and extra not in prop:
                prop[extra] = prev[extra]
    elif residence == RESIDENCE_RENTAL:
        for extra in (CONF_FAMILY_MEMBERS, CONF_HOUSEHOLD_NOTIFY):
            if extra in prev and extra not in prop:
                prop[extra] = prev[extra]
    return prop


def _home(hass: HomeAssistant) -> tuple[float, float]:
    """Coordonnées de la zone Home de Home Assistant."""
    return (hass.config.latitude, hass.config.longitude)


def _residence_schema(default: str = RESIDENCE_RENTAL) -> vol.Schema:
    return vol.Schema({vol.Required(CONF_RESIDENCE_TYPE, default=default): selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[RESIDENCE_PRIMARY, RESIDENCE_RENTAL], translation_key="residence_type",
            mode=selector.SelectSelectorMode.LIST))})


def _profile_schema(
    d: dict[str, Any], properties: list[dict[str, Any]] | None = None, *, with_enabled: bool = False,
) -> vol.Schema:
    """Formulaire d'un profil d'accès ; ``properties`` : choix du logement (création)."""
    fields: dict[Any, Any] = {}
    if properties is not None:
        fields[vol.Required("property", default=d.get("property", properties[0][CONF_PROP_ID]))] = selector.SelectSelector(
            selector.SelectSelectorConfig(options=[
                selector.SelectOptionDict(value=p[CONF_PROP_ID], label=p[CONF_PROP_NAME]) for p in properties]))
    fields.update({
        vol.Required("kind", default=d.get("kind", "cleaning")): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(PROFILE_KINDS), translation_key="profile_kind", mode=selector.SelectSelectorMode.DROPDOWN)),
        vol.Required("label", default=d.get("label", "")): str,
        vol.Required("weekdays", default=d.get("weekdays", list(DAYS[:5]))): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(DAYS), multiple=True, translation_key="weekday", mode=selector.SelectSelectorMode.LIST)),
        vol.Required("time_from", default=_t(d.get("time_from", "08:00"))): selector.TimeSelector(),
        vol.Required("time_until", default=_t(d.get("time_until", "18:00"))): selector.TimeSelector(),
        vol.Optional("date_from", description={"suggested_value": d.get("date_from")}): selector.DateSelector(),
        vol.Optional("date_to", description={"suggested_value": d.get("date_to")}): selector.DateSelector(),
        vol.Optional("calendar_entity", description={"suggested_value": d.get("calendar_entity")}): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="calendar")),
        vol.Required("keep_code", default=d.get("keep_code", False)): bool,
        vol.Optional("title_filter", description={"suggested_value": d.get("title_filter") or ""}): selector.TextSelector(),
        vol.Optional("members", description={"suggested_value": d.get("members") or []}): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="person", multiple=True)),
        vol.Required("notify", default=d.get("notify", True)): bool,
        vol.Required("notify_member", default=d.get("notify_member", False)): bool,
    })
    if with_enabled:
        fields[vol.Required("enabled", default=d.get("enabled", True))] = bool
    return vol.Schema(fields)


def _t(value: str) -> str:
    return value if value.count(":") == 2 else f"{value}:00"


def _profile_error(err: ProfileError) -> str:
    text = str(err)
    if "only the Family profile" in text:
        return "members_family_only"
    return "calendar_required" if "a calendar is required" in text else "invalid_profile"


async def _fetch_locks(hass: HomeAssistant, token: str) -> dict[str, str]:
    api = NukiApi(async_get_clientsession(hass), token)
    labels: dict[str, str] = {}
    for s in await api.async_get_smartlocks():
        name = s.get("name", str(s["smartlockId"]))
        config = as_dict(s.get("config"))
        if s.get("type") == OPENER_TYPE:
            name = f"{name} (Opener)"
        if config.get("keypad2Paired"):
            name = f"{name} (Keypad 2)"
        elif config.get("keypadPaired"):
            name = f"{name} (Keypad)"
        elif not is_keypad_paired(s):
            name = f"{name} ({tr(hass.config.language, 'no_keypad')})"
        labels[str(s["smartlockId"])] = name
    return labels


class NukiAccesConfigFlow(ConfigFlow, domain=DOMAIN):
    _shared_ack: tuple[str, ...] = ()
    VERSION = 1

    def __init__(self) -> None:
        self._token = ""
        self._locks: dict[str, str] = {}
        self._properties: list[dict[str, Any]] = []
        self._residence = RESIDENCE_RENTAL
        self._attach: dict[str, Any] = {}  # assistant « rattacher un calendrier » : logement, nouvelles sources, aperçu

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
                    return await self.async_step_residence()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))}),
            errors=errors,
        )

    async def async_step_residence(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Type de logement, choisi par logement : résidence principale ou en location."""
        if user_input is not None:
            self._residence = user_input[CONF_RESIDENCE_TYPE]
            return await self.async_step_property()
        return self.async_show_form(step_id="residence", data_schema=_residence_schema())

    async def async_step_property(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_property(user_input, self._residence)
            prop_id = _slug(user_input[CONF_PROP_NAME])
            if not errors and any(p[CONF_PROP_ID] == prop_id for p in self._properties):
                errors[CONF_PROP_NAME] = "already_exists"
            if not errors and _shared_warning(self, self._properties, user_input):
                errors["base"] = "lock_shared"
            if not errors:
                prop = _normalize_property(user_input, self._residence)
                prop[CONF_PROP_ID] = prop_id
                self._properties.append(prop)
                return await self.async_step_more()
        return self.async_show_form(
            step_id="property",
            data_schema=_property_schema(self._locks, self._residence, _home(self.hass), user_input),
            errors=errors,
            description_placeholders={"residence": self._residence},
        )

    async def async_step_more(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="more", menu_options=["residence", "profile", "finish"])

    async def async_step_profile(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Profil d'accès optionnel (ménage, médecin, famille…) rattaché à un logement déjà saisi."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = dict(user_input)
            prop_id = data.pop("property")
            try:
                profile = profile_to_dict(parse_profile(data, profile_id=new_profile_id()))
            except ProfileError as err:
                errors["base"] = _profile_error(err)
            else:
                for p in self._properties:
                    if p[CONF_PROP_ID] == prop_id:
                        p[CONF_PROFILES] = [*p.get(CONF_PROFILES, []), profile]
                return await self.async_step_more()
        return self.async_show_form(
            step_id="profile", data_schema=_profile_schema(user_input or {}, self._properties), errors=errors)

    async def async_step_finish(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_create_entry(
            title="Nuki Accès XA",
            data={CONF_TOKEN: self._token},
            options={CONF_PROPERTIES: self._properties, CONF_PREFIX: DEFAULT_PREFIX,
                     CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL},
        )

    async def _token_step(self, step_id: str, entry: ConfigEntry, user_input: dict[str, Any] | None) -> ConfigFlowResult:
        """Étape commune reauth / reconfigure : valide le jeton puis recharge l'entrée."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                await _fetch_locks(self.hass, user_input[CONF_TOKEN])
            except NukiApiAuthError:
                errors["base"] = "invalid_auth"
            except NukiApiError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_TOKEN: user_input[CONF_TOKEN]})
        return self.async_show_form(
            step_id=step_id,
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))}),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._token_step("reauth_confirm", self._get_reauth_entry(), user_input)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Remplacer le jeton sans supprimer l'intégration."""
        return await self._token_step("reconfigure", self._get_reconfigure_entry(), user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return NukiAccesOptionsFlow()


class NukiAccesOptionsFlow(OptionsFlowWithReload):
    """Logements, profils d'accès (ajout, modification, suspension, suppression) et réglages généraux."""

    _shared_ack: tuple[str, ...] = ()

    def __init__(self) -> None:
        self._locks: dict[str, str] = {}
        self._edit_id: str | None = None
        self._edit_profile: tuple[str, str] | None = None
        self._residence = RESIDENCE_RENTAL

    def _props(self) -> list[dict[str, Any]]:
        return list(self.config_entry.options.get(CONF_PROPERTIES, []))

    def _save(self, **changes: Any) -> Any:
        return self.async_create_entry(data={**self.config_entry.options, **changes})

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> Any:
        return self.async_show_menu(
            step_id="init",
            menu_options=[
                "add_property", "edit_property", "change_type", "attach_calendar", "remove_property",
                "add_profile", "edit_profile", "remove_profile", "turnover", "cleaner_code", "welcome_message", "door_alert",
                "home_features", "settings",
            ],
        )

    # ------------------------------------------------------------------ fonctions de la maison principale
    def _primary_options(self) -> list[selector.SelectOptionDict]:
        return [selector.SelectOptionDict(value=p[CONF_PROP_ID], label=p[CONF_PROP_NAME]) for p in self._props()
                if p.get(CONF_RESIDENCE_TYPE) == RESIDENCE_PRIMARY]

    async def async_step_home_features(self, user_input: dict[str, Any] | None = None) -> Any:
        """Choix de la maison principale dont on règle les fonctions (enfants, verrouillage, codes temporaires, vacances)."""
        options = self._primary_options()
        if not options:
            return self.async_abort(reason="no_primary_home")
        if user_input is not None:
            self._edit_id = user_input["property"]
            return await self.async_step_home_features_menu()
        return self.async_show_form(
            step_id="home_features",
            data_schema=vol.Schema({vol.Required("property", default=options[0]["value"]): selector.SelectSelector(
                selector.SelectSelectorConfig(options=options))}))

    async def async_step_home_features_menu(self, user_input: dict[str, Any] | None = None) -> Any:
        return self.async_show_menu(
            step_id="home_features_menu",
            menu_options=["care_children", "care_autolock", "care_temp", "care_vacation", "care_photo", "care_night", "care_report",
                          "care_battery", "care_notify"],
            description_placeholders={"property": self._edit_prop()[CONF_PROP_NAME]})

    def _save_care(self, keys: tuple[str, ...], values: dict[str, Any]) -> Any:
        props = [care_options.apply(p, keys, values) if p[CONF_PROP_ID] == self._edit_id else p for p in self._props()]
        return self._save(**{CONF_PROPERTIES: props})

    async def async_step_care_children(self, user_input: dict[str, Any] | None = None) -> Any:
        """Retour des enfants : qui, horaires attendus par jour, tolérance, jours sans retour, notifications."""
        current = self._edit_prop()
        if user_input is not None:
            return self._save_care(care_options.CHILDREN_KEYS, care_options.children_to_prop(user_input))
        return self.async_show_form(step_id="care_children", data_schema=care_options.children_schema(current),
                                    description_placeholders={"property": current[CONF_PROP_NAME]})

    async def async_step_care_autolock(self, user_input: dict[str, Any] | None = None) -> Any:
        """Verrouillage quand tout le monde est parti : délai, visiteurs, notification (l'interrupteur est une entité)."""
        current = self._edit_prop()
        if user_input is not None:
            return self._save_care(care_options.AUTOLOCK_KEYS, dict(user_input))
        return self.async_show_form(step_id="care_autolock", data_schema=care_options.autolock_schema(current),
                                    description_placeholders={"property": current[CONF_PROP_NAME]})

    async def async_step_care_temp(self, user_input: dict[str, Any] | None = None) -> Any:
        current = self._edit_prop()
        if user_input is not None:
            return self._save_care(care_options.TEMP_KEYS, dict(user_input))
        return self.async_show_form(step_id="care_temp", data_schema=care_options.temp_schema(current),
                                    description_placeholders={"property": current[CONF_PROP_NAME]})

    async def async_step_care_vacation(self, user_input: dict[str, Any] | None = None) -> Any:
        """Mode vacances : accès à garder, famille incluse ou non, notification (dates et activation : carte ou action)."""
        current = self._edit_prop()
        if user_input is not None:
            values = dict(user_input)
            if not values.get(CONF_VACATION_KEEP):
                values.pop(CONF_VACATION_KEEP, None)
            return self._save_care(care_options.VACATION_KEYS, values)
        main = getattr(getattr(self.config_entry, "runtime_data", None), "main", None)
        keep = vacation_keep_options(main, current) if main else []
        return self.async_show_form(step_id="care_vacation", data_schema=care_options.vacation_schema(current, keep),
                                    description_placeholders={"property": current[CONF_PROP_NAME]})


    def _photo_warning(self, prop: dict[str, Any]) -> str:
        """Texte d'avertissement (caméra manquante, cible notify sans image) ou chaîne vide."""
        main = getattr(getattr(self.config_entry, "runtime_data", None), "main", None)
        warns = photos_ha.photo_warnings(self.hass, main, prop) if main is not None else (
            ["photo_no_camera"] if prop.get(CONF_PHOTO_ENABLED) and not prop.get(CONF_PHOTO_CAMERA) else [])
        lang = getattr(self.hass.config, "language", "fr") or "fr"
        return " ".join(tr(lang, w) for w in warns)
    async def async_step_care_photo(self, user_input: dict[str, Any] | None = None) -> Any:
        """Photo à chaque entrée : caméra (n'importe laquelle), délai, durée de conservation, source, stockage, confidentialité."""
        current = self._edit_prop()
        errors: dict[str, str] = {}
        frigate = [e.entity_id for e in er.async_get(self.hass).entities.values()
                   if e.platform == "frigate" and e.domain == "camera" and not e.disabled_by]
        if user_input is not None:
            values = care_options.photo_to_prop(user_input)
            cam = values.get(CONF_PHOTO_CAMERA)
            if values[CONF_PHOTO_ENABLED] and not cam:
                errors["base"] = "photo_camera_required"
            elif values[CONF_PHOTO_SOURCE] == "frigate" and not photos_ha.frigate_detected(self.hass, cam):
                errors[CONF_PHOTO_SOURCE] = "frigate_not_detected"
            else:
                return self._save_care(care_options.PHOTO_KEYS, values)
            current = {**current, **values}
        return self.async_show_form(
            step_id="care_photo", data_schema=care_options.photo_schema(current), errors=errors,
            description_placeholders={"property": current[CONF_PROP_NAME], "frigate": str(len(frigate)),
                                      "photo_warning": self._photo_warning(current)})

    async def async_step_care_night(self, user_input: dict[str, Any] | None = None) -> Any:
        """Sécurité de nuit : fenêtre horaire, alerte des entrées de la famille, personnes silencieuses, porte ouverte trop longtemps."""
        current = self._edit_prop()
        errors: dict[str, str] = {}
        if user_input is not None:
            values = care_options.night_to_prop(user_input)
            if values[CONF_NIGHT_START] == values[CONF_NIGHT_END]:
                errors["base"] = "night_window_empty"
            else:
                return self._save_care(care_options.NIGHT_KEYS, values)
            current = {**current, **values}
        return self.async_show_form(step_id="care_night", data_schema=care_options.night_schema(current), errors=errors,
                                    description_placeholders={"property": current[CONF_PROP_NAME]})

    async def async_step_care_report(self, user_input: dict[str, Any] | None = None) -> Any:
        """Bilan de la semaine : activé ou non, jour, heure, notification persistante."""
        current = self._edit_prop()
        if user_input is not None:
            return self._save_care(care_options.REPORT_KEYS, care_options.report_to_prop(user_input))
        return self.async_show_form(step_id="care_report", data_schema=care_options.report_schema(current),
                                    description_placeholders={"property": current[CONF_PROP_NAME]})

    async def async_step_care_battery(self, user_input: dict[str, Any] | None = None) -> Any:
        """Batterie anticipée : rappel avant l'échéance et fenêtre de la tendance (la serrure garde le réglage de sa 1re maison)."""
        current = self._edit_prop()
        if user_input is not None:
            return self._save_care(care_options.BATTERY_KEYS, care_options.battery_to_prop(user_input))
        return self.async_show_form(step_id="care_battery", data_schema=care_options.battery_schema(current),
                                    description_placeholders={"property": current[CONF_PROP_NAME]})

    async def async_step_care_notify(self, user_input: dict[str, Any] | None = None) -> Any:
        """Cibles des notifications de la maison (services notify.*) ; vide = service global de l'intégration."""
        current = self._edit_prop()
        if user_input is not None:
            targets = care_options.clean_targets(user_input.get(CONF_NOTIFY_TARGETS))
            return self._save_care(care_options.NOTIFY_KEYS, {CONF_NOTIFY_TARGETS: targets} if targets else {})
        services = [f"notify.{name}" for name in self.hass.services.async_services_for_domain("notify")
                    if name not in ("send_message", "persistent_notification")]
        return self.async_show_form(step_id="care_notify", data_schema=care_options.notify_schema(current, services),
                                    description_placeholders={"property": current[CONF_PROP_NAME],
                                                              "photo_warning": self._photo_warning(current)})

    # ------------------------------------------------------------------ porte restée ouverte, code ménage, message d'accueil
    async def _pick_home(self, step_id: str, user_input: dict[str, Any] | None, nxt: Any, *, rental_only: bool) -> Any:
        """Choix de la maison (toutes, ou les locations seulement) avant le formulaire de la fonction."""
        options = [selector.SelectOptionDict(value=p[CONF_PROP_ID], label=p[CONF_PROP_NAME]) for p in self._props()
                   if not rental_only or p.get(CONF_RESIDENCE_TYPE, RESIDENCE_RENTAL) == RESIDENCE_RENTAL]
        if not options:
            return self.async_abort(reason="no_rental" if rental_only else "no_property")
        if user_input is not None:
            self._edit_id = user_input["property"]
            return await nxt()
        return self.async_show_form(
            step_id=step_id,
            data_schema=vol.Schema({vol.Required("property", default=options[0]["value"]): selector.SelectSelector(
                selector.SelectSelectorConfig(options=options))}))

    async def async_step_door_alert(self, user_input: dict[str, Any] | None = None) -> Any:
        return await self._pick_home("door_alert", user_input, self.async_step_door_alert_form, rental_only=False)

    async def async_step_door_alert_form(self, user_input: dict[str, Any] | None = None) -> Any:
        """Porte restée ouverte (par maison) : délai, rappels, report, alerte renforcée, notification."""
        current = self._edit_prop()
        if user_input is not None:
            return self._save_care(care_options.DOOR_KEYS, care_options.door_to_prop(user_input))
        global_delay = int(self.config_entry.options.get(CONF_DOOR_OPEN_MINUTES, DEFAULT_DOOR_OPEN_MINUTES))
        return self.async_show_form(step_id="door_alert_form", data_schema=care_options.door_schema(current, global_delay),
                                    description_placeholders={"property": current[CONF_PROP_NAME]})

    async def async_step_cleaner_code(self, user_input: dict[str, Any] | None = None) -> Any:
        return await self._pick_home("cleaner_code", user_input, self.async_step_cleaner_code_form, rental_only=True)

    async def async_step_cleaner_code_form(self, user_input: dict[str, Any] | None = None) -> Any:
        """Code ménage par séjour : décalages, durée par défaut, plafond, notification."""
        current = self._edit_prop()
        errors: dict[str, str] = {}
        if user_input is not None:
            values = care_options.cleaner_to_prop(user_input)
            if values[CONF_CLEANER_ENABLED] and parse_turnover(current.get(CONF_TURNOVER)).enabled:
                errors["base"] = "cleaner_turnover_conflict"
            elif values["cleaner_default_hours"] > values["cleaner_max_hours"]:
                errors["cleaner_default_hours"] = "cleaner_hours_invalid"
            else:
                return self._save_care(care_options.CLEANER_KEYS, values)
            current = {**current, **values}
        return self.async_show_form(step_id="cleaner_code_form", data_schema=care_options.cleaner_schema(current), errors=errors,
                                    description_placeholders={"property": current[CONF_PROP_NAME]})

    async def async_step_welcome_message(self, user_input: dict[str, Any] | None = None) -> Any:
        return await self._pick_home("welcome_message", user_input, self.async_step_welcome_message_form, rental_only=True)

    async def async_step_welcome_message_form(self, user_input: dict[str, Any] | None = None) -> Any:
        """Message d'accueil prêt : modèle (français par défaut), instructions, Wi-Fi ; le code n'est jamais enregistré ici."""
        current = self._edit_prop()
        errors: dict[str, str] = {}
        if user_input is not None:
            values = care_options.welcome_to_prop(user_input)
            if care_options.welcome_unknown_fields(values.get(CONF_WELCOME_TEMPLATE, "")):
                errors[CONF_WELCOME_TEMPLATE] = "welcome_unknown_placeholder"
            else:
                return self._save_care(care_options.WELCOME_KEYS, values)
            current = {**current, **values}
        return self.async_show_form(
            step_id="welcome_message_form", data_schema=care_options.welcome_schema(current), errors=errors,
            description_placeholders={"property": current[CONF_PROP_NAME], "fields": care_options.welcome_fields_text()})

    async def _ensure_locks(self) -> None:
        if not self._locks:
            self._locks = await _fetch_locks(self.hass, self.config_entry.data[CONF_TOKEN])

    def _property_options(self) -> list[selector.SelectOptionDict]:
        return [selector.SelectOptionDict(value=p[CONF_PROP_ID], label=p[CONF_PROP_NAME]) for p in self._props()]

    # ------------------------------------------------------------------ logements
    async def async_step_add_property(self, user_input: dict[str, Any] | None = None) -> Any:
        """Choix du type de logement avant le formulaire."""
        if user_input is not None:
            self._residence = user_input[CONF_RESIDENCE_TYPE]
            return await self.async_step_add_property_form()
        return self.async_show_form(step_id="add_property", data_schema=_residence_schema())

    async def async_step_add_property_form(self, user_input: dict[str, Any] | None = None) -> Any:
        await self._ensure_locks()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_property(user_input, self._residence)
            if not errors:
                prop_id = _slug(user_input[CONF_PROP_NAME])
                if any(p[CONF_PROP_ID] == prop_id for p in self._props()):
                    errors[CONF_PROP_NAME] = "already_exists"
                elif _shared_warning(self, self._props(), user_input):
                    errors["base"] = "lock_shared"
                else:
                    prop = _normalize_property(user_input, self._residence)
                    prop[CONF_PROP_ID] = prop_id
                    return self._save(**{CONF_PROPERTIES: [*self._props(), prop]})
        return self.async_show_form(
            step_id="add_property_form",
            data_schema=_property_schema(self._locks, self._residence, _home(self.hass), user_input),
            errors=errors,
        )

    async def async_step_edit_property(self, user_input: dict[str, Any] | None = None) -> Any:
        if user_input is not None:
            self._edit_id = user_input["property"]
            return await self.async_step_edit_property_form()
        return self.async_show_form(
            step_id="edit_property",
            data_schema=vol.Schema({vol.Required("property"): selector.SelectSelector(
                selector.SelectSelectorConfig(options=self._property_options()))}),
        )

    async def async_step_edit_property_form(self, user_input: dict[str, Any] | None = None) -> Any:
        await self._ensure_locks()
        current = next(p for p in self._props() if p[CONF_PROP_ID] == self._edit_id)
        residence = current.get(CONF_RESIDENCE_TYPE, RESIDENCE_RENTAL)
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_property(user_input, residence)
            if not errors and _shared_warning(self, self._props(), user_input, exclude_id=self._edit_id):
                errors["base"] = "lock_shared"
            if not errors:
                prop = _normalize_property(user_input, residence, current)
                prop[CONF_PROP_ID] = current[CONF_PROP_ID]  # l'id reste stable
                props = [prop if p[CONF_PROP_ID] == self._edit_id else p for p in self._props()]
                return self._save(**{CONF_PROPERTIES: props})
        return self.async_show_form(
            step_id="edit_property_form",
            data_schema=_property_schema(self._locks, residence, _home(self.hass), user_input or current),
            errors=errors,
        )

    # ------------------------------------------------------------------ changer le type de logement (migration)
    async def async_step_change_type(self, user_input: dict[str, Any] | None = None) -> Any:
        """Étape 1 : choisir le logement dont on veut changer le type (location ↔ résidence principale)."""
        if not self._props():
            return self.async_abort(reason="no_property")
        if user_input is not None:
            self._edit_id = user_input["property"]
            return await self.async_step_change_type_form()
        return self.async_show_form(
            step_id="change_type",
            data_schema=vol.Schema({vol.Required("property"): selector.SelectSelector(
                selector.SelectSelectorConfig(options=self._property_options()))}),
        )

    def _edit_prop(self) -> dict[str, Any]:
        return next(p for p in self._props() if p[CONF_PROP_ID] == self._edit_id)

    async def async_step_change_type_form(self, user_input: dict[str, Any] | None = None) -> Any:
        """Étape 2 : nouveau type. Le type actuel est présélectionné : valider sans changer ne modifie rien."""
        current = self._edit_prop()
        now_type = current.get(CONF_RESIDENCE_TYPE, RESIDENCE_RENTAL)
        placeholders = {"property": current[CONF_PROP_NAME], "current": tr(self.hass.config.language, f"type_{now_type}")}
        if user_input is not None:
            self._residence = user_input[CONF_RESIDENCE_TYPE]
            if self._residence == now_type:  # simple information (pas une erreur) : rien à faire
                return self.async_abort(reason="same_type", description_placeholders=placeholders)
            return await self.async_step_change_type_confirm()
        return self.async_show_form(
            step_id="change_type_form", data_schema=_residence_schema(now_type), description_placeholders=placeholders)

    async def async_step_change_type_confirm(self, user_input: dict[str, Any] | None = None) -> Any:
        """Étape 3 : ce qui change, puis confirmation ou annulation."""
        current = self._edit_prop()
        lang = self.hass.config.language
        guests = ""
        if self._residence == RESIDENCE_PRIMARY:
            main = getattr(getattr(self.config_entry, "runtime_data", None), "main", None)
            state = ((main.data or {}).get(current[CONF_PROP_ID]) if main else None)
            count = len(state.code_status) if state else 0
            guests = tr(lang, "type_guests", count=count) if count else tr(lang, "type_no_guests")
        effects = tr(lang, f"type_effects_{self._residence}", guests=guests)
        return self.async_show_menu(
            step_id="change_type_confirm", menu_options=["change_type_apply", "init"],
            description_placeholders={
                "property": current[CONF_PROP_NAME], "to": tr(lang, f"type_{self._residence}"), "effects": effects},
        )

    async def async_step_change_type_apply(self, user_input: dict[str, Any] | None = None) -> Any:
        """Étape 4 : enregistre le nouveau type ; le rechargement crée / retire les entités concernées."""
        props = [{**p, CONF_RESIDENCE_TYPE: self._residence} if p[CONF_PROP_ID] == self._edit_id else p for p in self._props()]
        return self._save(**{CONF_PROPERTIES: props})

    # ------------------------------------------------------------------ rattacher un calendrier (import guidé)
    def _rental_options(self) -> list[selector.SelectOptionDict]:
        return [
            selector.SelectOptionDict(value=p[CONF_PROP_ID], label=p[CONF_PROP_NAME])
            for p in self._props() if p.get(CONF_RESIDENCE_TYPE, RESIDENCE_RENTAL) == RESIDENCE_RENTAL
        ]

    async def async_step_attach_calendar(self, user_input: dict[str, Any] | None = None) -> Any:
        """Étape 1 : choisir le logement (location) auquel rattacher un calendrier ou une URL iCal."""
        options = self._rental_options()
        if not options:
            return self.async_abort(reason="no_rental")
        if user_input is not None:
            self._attach = {"id": user_input["property"]}
            return await self.async_step_attach_calendar_source()
        return self.async_show_form(
            step_id="attach_calendar",
            data_schema=vol.Schema({vol.Required("property"): selector.SelectSelector(selector.SelectSelectorConfig(options=options))}),
        )

    async def async_step_attach_calendar_source(self, user_input: dict[str, Any] | None = None) -> Any:
        """Étape 2 : saisir la nouvelle source ; elle est testée (lecture seule) avant toute modification."""
        current = next(p for p in self._props() if p[CONF_PROP_ID] == self._attach["id"])
        errors: dict[str, str] = {}
        if user_input is not None:
            new_cals = [c for c in user_input.get(CONF_CALENDAR_ENTITIES, []) if c not in current.get(CONF_CALENDAR_ENTITIES, [])]
            new_urls = [u for u in user_input.get(CONF_ICAL_URLS, []) if u not in current.get(CONF_ICAL_URLS, [])]
            if not user_input.get(CONF_CALENDAR_ENTITIES) and not user_input.get(CONF_ICAL_URLS):
                errors["base"] = "no_source"
            elif not new_cals and not new_urls:
                errors["base"] = "already_attached"
            else:
                try:
                    found = await async_fetch_reservations(
                        self.hass, {**current, CONF_CALENDAR_ENTITIES: new_cals, CONF_ICAL_URLS: new_urls})
                except (UpdateFailed, HomeAssistantError, aiohttp.ClientError, TimeoutError, ValueError, KeyError):
                    errors["base"] = "calendar_unreachable"
                else:
                    self._attach.update(calendars=new_cals, urls=new_urls,
                                        summary=summarize_preview(found, dt_util.now()))
                    return await self.async_step_attach_calendar_confirm()
        return self.async_show_form(
            step_id="attach_calendar_source",
            data_schema=vol.Schema({
                vol.Optional(CONF_CALENDAR_ENTITIES): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="calendar", multiple=True)),
                vol.Optional(CONF_ICAL_URLS): selector.TextSelector(
                    selector.TextSelectorConfig(multiple=True, type=selector.TextSelectorType.URL)),
            }),
            errors=errors, description_placeholders={"property": current[CONF_PROP_NAME]},
        )

    async def async_step_attach_calendar_confirm(self, user_input: dict[str, Any] | None = None) -> Any:
        """Étape 3 : aperçu (nombre de séjours, dates, nuits ; jamais de noms) puis confirmation ou retour."""
        summary = self._attach["summary"]
        current = next(p for p in self._props() if p[CONF_PROP_ID] == self._attach["id"])
        return self.async_show_menu(
            step_id="attach_calendar_confirm",
            menu_options=["attach_calendar_apply", "attach_calendar_source"],
            description_placeholders={
                "property": current[CONF_PROP_NAME], "total": str(summary["total"]), "upcoming": str(summary["upcoming"]),
                "list": render_preview(summary, self.hass.config.language),
            },
        )

    async def async_step_attach_calendar_apply(self, user_input: dict[str, Any] | None = None) -> Any:
        """Étape 4 : enregistre les nouvelles sources (ajoutées aux existantes, sans doublon)."""
        a = self._attach
        props = [
            {**p, CONF_CALENDAR_ENTITIES: [*p.get(CONF_CALENDAR_ENTITIES, []), *a["calendars"]],
             CONF_ICAL_URLS: [*p.get(CONF_ICAL_URLS, []), *a["urls"]]}
            if p[CONF_PROP_ID] == a["id"] else p
            for p in self._props()
        ]
        return self._save(**{CONF_PROPERTIES: props})

    async def async_step_remove_property(self, user_input: dict[str, Any] | None = None) -> Any:
        if user_input is not None:
            props = [p for p in self._props() if p[CONF_PROP_ID] not in user_input["properties"]]
            return self._save(**{CONF_PROPERTIES: props})
        return self.async_show_form(
            step_id="remove_property",
            data_schema=vol.Schema({vol.Required("properties"): selector.SelectSelector(
                selector.SelectSelectorConfig(options=self._property_options(), multiple=True))}),
        )

    # ------------------------------------------------------------------ profils
    def _profile_options(self) -> list[selector.SelectOptionDict]:
        return [
            selector.SelectOptionDict(value=f"{p[CONF_PROP_ID]}|{prof.id}", label=f"{prof.label} — {p[CONF_PROP_NAME]}")
            for p in self._props() for prof in load_profiles(p.get(CONF_PROFILES))
        ]

    def _with_profiles(self, prop_id: str, profiles: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{**p, CONF_PROFILES: profiles} if p[CONF_PROP_ID] == prop_id else p for p in self._props()]

    async def async_step_add_profile(self, user_input: dict[str, Any] | None = None) -> Any:
        props = self._props()
        if not props:
            return self.async_abort(reason="no_property")
        errors: dict[str, str] = {}
        if user_input is not None:
            data = dict(user_input)
            prop_id = data.pop("property")
            try:
                profile = profile_to_dict(parse_profile(data, profile_id=new_profile_id()))
            except ProfileError as err:
                errors["base"] = _profile_error(err)
            else:
                current = next(p for p in props if p[CONF_PROP_ID] == prop_id)
                return self._save(**{CONF_PROPERTIES: self._with_profiles(prop_id, [*current.get(CONF_PROFILES, []), profile])})
        return self.async_show_form(step_id="add_profile", data_schema=_profile_schema(user_input or {}, props), errors=errors)

    async def async_step_edit_profile(self, user_input: dict[str, Any] | None = None) -> Any:
        options = self._profile_options()
        if not options:
            return self.async_abort(reason="no_profile")
        if user_input is not None:
            prop_id, _, profile_id = user_input["profile"].partition("|")
            self._edit_profile = (prop_id, profile_id)
            return await self.async_step_edit_profile_form()
        return self.async_show_form(
            step_id="edit_profile",
            data_schema=vol.Schema({vol.Required("profile"): selector.SelectSelector(
                selector.SelectSelectorConfig(options=options))}),
        )

    async def async_step_edit_profile_form(self, user_input: dict[str, Any] | None = None) -> Any:
        """Modification d'un profil ; la case « Actif » le suspend (code conservé) ou le réactive."""
        assert self._edit_profile is not None
        prop_id, profile_id = self._edit_profile
        current_prop = next(p for p in self._props() if p[CONF_PROP_ID] == prop_id)
        stored = [dict(x) for x in current_prop.get(CONF_PROFILES, [])]
        current = next(x for x in stored if x.get("id") == profile_id)
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                updated = profile_to_dict(parse_profile(user_input, profile_id=profile_id))
            except ProfileError as err:
                errors["base"] = _profile_error(err)
            else:
                profiles = [updated if x.get("id") == profile_id else x for x in stored]
                return self._save(**{CONF_PROPERTIES: self._with_profiles(prop_id, profiles)})
        return self.async_show_form(
            step_id="edit_profile_form",
            data_schema=_profile_schema(user_input or current, with_enabled=True),
            errors=errors,
        )

    async def async_step_remove_profile(self, user_input: dict[str, Any] | None = None) -> Any:
        options = self._profile_options()
        if not options:
            return self.async_abort(reason="no_profile")
        if user_input is not None:
            props = self._props()
            for ref in user_input["profiles"]:
                prop_id, _, profile_id = ref.partition("|")
                current = next(p for p in props if p[CONF_PROP_ID] == prop_id)
                props = self._with_profiles(prop_id, [x for x in current.get(CONF_PROFILES, []) if x.get("id") != profile_id])
            return self._save(**{CONF_PROPERTIES: props})
        return self.async_show_form(
            step_id="remove_profile",
            data_schema=vol.Schema({vol.Required("profiles"): selector.SelectSelector(
                selector.SelectSelectorConfig(options=options, multiple=True))}),
        )

    # ------------------------------------------------- ménage entre séjours + appareils des profils
    async def async_step_turnover(self, user_input: dict[str, Any] | None = None) -> Any:
        if not self._props():
            return self.async_abort(reason="no_property")
        if user_input is not None:
            self._edit_id = user_input["property"]
            return await self.async_step_turnover_form()
        return self.async_show_form(
            step_id="turnover",
            data_schema=vol.Schema({vol.Required("property"): selector.SelectSelector(
                selector.SelectSelectorConfig(options=self._property_options()))}),
        )

    async def async_step_turnover_form(self, user_input: dict[str, Any] | None = None) -> Any:
        await self._ensure_locks()
        current = next(p for p in self._props() if p[CONF_PROP_ID] == self._edit_id)
        profiles = load_profiles(current.get(CONF_PROFILES))
        errors: dict[str, str] = {}
        if user_input is not None:
            data = dict(user_input)
            devices = [str(x) for x in data.pop(CONF_PROFILE_DEVICES, [])]
            if data.get("enabled") and current.get(CONF_CLEANER_ENABLED):
                errors["base"] = "turnover_cleaner_conflict"
            elif data.get("enabled") and not data.get("profile_id"):
                errors["profile_id"] = "turnover_profile_required"
            else:
                if data.get("latest_end"):
                    data["latest_end"] = str(data["latest_end"])[:5]
                settings = turnover_to_dict(parse_turnover(data))
                props = [{**p, CONF_TURNOVER: settings, CONF_PROFILE_DEVICES: devices} if p[CONF_PROP_ID] == self._edit_id else p
                         for p in self._props()]
                return self._save(**{CONF_PROPERTIES: props})
        t = turnover_to_dict(parse_turnover(current.get(CONF_TURNOVER)))
        locks = [str(x) for x in current.get(CONF_LOCKS, [])]
        schema: dict[Any, Any] = {
            vol.Required("enabled", default=t["enabled"]): bool,
            vol.Optional("profile_id", description={"suggested_value": t["profile_id"]}): selector.SelectSelector(
                selector.SelectSelectorConfig(options=[
                    selector.SelectOptionDict(value=pr.id, label=pr.label) for pr in profiles
                ], mode=selector.SelectSelectorMode.DROPDOWN)),
            vol.Required("delay_min", default=t["delay_min"]): vol.All(vol.Coerce(int), vol.Range(min=0, max=720)),
            vol.Optional("latest_end", description={"suggested_value": t["latest_end"]}): selector.TimeSelector(),
            vol.Required("skip_if_no_next", default=t["skip_if_no_next"]): bool,
            vol.Required("default_hours", default=t["default_hours"]): vol.All(vol.Coerce(int), vol.Range(min=1, max=24)),
            vol.Required("max_hours", default=t["max_hours"]): vol.All(vol.Coerce(int), vol.Range(min=1, max=48)),
            vol.Optional(CONF_PROFILE_DEVICES, default=[str(x) for x in current.get(CONF_PROFILE_DEVICES) or []]): selector.SelectSelector(
                selector.SelectSelectorConfig(options=[
                    selector.SelectOptionDict(value=lid, label=self._locks.get(lid, f"…{lid[-4:]}")) for lid in locks
                ], multiple=True)),
        }
        return self.async_show_form(step_id="turnover_form", data_schema=vol.Schema(schema), errors=errors,
                                    description_placeholders={"property": current[CONF_PROP_NAME]})

    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> Any:
        o = self.config_entry.options
        if user_input is not None:
            if len(user_input[CONF_PREFIX]) > NUKI_NAME_MAX - 8:
                return self.async_show_form(step_id="settings", data_schema=self._settings_schema(user_input), errors={CONF_PREFIX: "prefix_too_long"})
            user_input = {**user_input, CONF_WEBHOOK_SECRET: (user_input.get(CONF_WEBHOOK_SECRET) or "").strip()}
            return self._save(**user_input)
        return self.async_show_form(step_id="settings", data_schema=self._settings_schema(o))

    @staticmethod
    def _settings_schema(o: Mapping[str, Any]) -> vol.Schema:
        return vol.Schema(
            {
                vol.Required(CONF_PREFIX, default=o.get(CONF_PREFIX, DEFAULT_PREFIX)): str,
                vol.Optional(CONF_NOTIFY_SERVICE, description={"suggested_value": o.get(CONF_NOTIFY_SERVICE)}): str,
                vol.Required(CONF_SCAN_INTERVAL, default=o.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)): vol.All(
                    vol.Coerce(int), vol.Range(min=5, max=120)),
                vol.Required(CONF_ACTIVITY_INTERVAL, default=o.get(CONF_ACTIVITY_INTERVAL, DEFAULT_ACTIVITY_INTERVAL)): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=60)),
                vol.Required(CONF_ARRIVAL_INTERVAL, default=o.get(CONF_ARRIVAL_INTERVAL, DEFAULT_ARRIVAL_INTERVAL)): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=30)),
                vol.Required(CONF_OCCUPIED_MODE, default=o.get(CONF_OCCUPIED_MODE, OCCUPIED_REAL)): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[OCCUPIED_REAL, OCCUPIED_CALENDAR], translation_key="occupied_mode",
                        mode=selector.SelectSelectorMode.DROPDOWN)),
                vol.Required(CONF_ENABLE_LOCK, default=o.get(CONF_ENABLE_LOCK, False)): bool,
                vol.Required(CONF_ENABLE_OPENER, default=o.get(CONF_ENABLE_OPENER, False)): bool,
                vol.Required(CONF_WEBHOOK_ENABLED, default=o.get(CONF_WEBHOOK_ENABLED, False)): bool,
                vol.Optional(CONF_WEBHOOK_SECRET, description={"suggested_value": o.get(CONF_WEBHOOK_SECRET) or ""}): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
                vol.Required(CONF_SHOW_AUTH_NAMES, default=o.get(CONF_SHOW_AUTH_NAMES, True)): bool,
                vol.Required(CONF_SHOW_IMPORTED, default=o.get(CONF_SHOW_IMPORTED, True)): bool,
                vol.Required(CONF_ALLOW_REVEAL, default=o.get(CONF_ALLOW_REVEAL, True)): bool,
                vol.Required(CONF_MANAGE_EXISTING, default=o.get(CONF_MANAGE_EXISTING, False)): bool,
                vol.Required(CONF_INVALID_THRESHOLD, default=o.get(CONF_INVALID_THRESHOLD, DEFAULT_INVALID_THRESHOLD)): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=50)),
                vol.Required(CONF_INVALID_WINDOW, default=o.get(CONF_INVALID_WINDOW, DEFAULT_INVALID_WINDOW)): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=60)),
                vol.Required(CONF_DOOR_OPEN_MINUTES, default=o.get(CONF_DOOR_OPEN_MINUTES, DEFAULT_DOOR_OPEN_MINUTES)): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=60)),
                vol.Required(CONF_MISSING_SYNCS, default=o.get(CONF_MISSING_SYNCS, DEFAULT_MISSING_SYNCS)): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=10)),
            }
        )
