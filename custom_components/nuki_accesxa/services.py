"""Actions (services) de l'intégration, enregistrées une fois dans ``async_setup``.

Toutes sont réservées aux administrateurs. Les erreurs sont traduites
(``HomeAssistantError`` avec ``translation_key``). Aucun PIN n'est journalisé ; seuls
``get_code`` et ``create_keypad_code`` renvoient un code, au seul appelant admin.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Coroutine
from datetime import datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # Home Assistant ≥ 2026.9 valide avec probatio (même API) ; « voluptuous » y est un alias
    import probatio as vol
else:
    import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.util import dt as dt_util

from .activity import parse_log
from .api import (
    NukiApiAuthError, NukiApiError, NukiApiForbiddenError, NukiApiLockedError,
    NukiApiRateLimitError, NukiApiUpgradeRequiredError,
)
from .authz import (
    AuthzError, UnmanagedAuthError, build_update_payload, require_confirmation,
    summarize_auths, validate_new_keypad_code, weekdays_mask,
)
from .codes import generate_code
from .const import (
    AUTH_PROPAGATION_INTERVAL, AUTH_PROPAGATION_TIMEOUT, DOMAIN, RESIDENCE_PRIMARY,
    SERVICE_CLEANUP, SERVICE_CREATE_CODE, SERVICE_DELETE_AUTH, SERVICE_GET_CODE, SERVICE_GET_LOG,
    SERVICE_EARLY_CHECKOUT, SERVICE_LIST_AUTHS, SERVICE_LOCK_ACTION, SERVICE_REFRESH, SERVICE_REGENERATE, SERVICE_SET_CONFIG,
    SERVICE_SYNC, SERVICE_UPDATE_AUTH, SERVICE_ACCESS_INFO, SERVICE_CREATE_PROFILE, SERVICE_UPDATE_PROFILE,
    SERVICE_DELETE_PROFILE, SERVICE_EXTEND_PROFILE, SERVICE_SET_PROFILE_ENABLED, SERVICE_LIST_PROFILES, SERVICE_PROFILE_HISTORY,
    SERVICE_LINK_FOB, SERVICE_OPENER_ACTION, SERVICE_REVEAL_CODE, CONF_ENABLE_OPENER, SERVICE_ADOPT_AUTH,
    SERVICE_TEMP_CREATE, SERVICE_TEMP_DELETE, SERVICE_TEMP_RETRY, SERVICE_VACATION, SERVICE_MARK_CHILD, SERVICE_SEND_REPORT, SERVICE_DELETE_PHOTOS, TEMP_DURATIONS,
    SERVICE_ACK_DOOR, SERVICE_CLEANER_REGEN, SERVICE_CLEANER_SKIP, SERVICE_WELCOME,
)
from . import children_ha, doorwatch_ha, housekeeping_ha, photos_ha, report_ha, tempcodes_ha, vacation_ha, welcome_ha
from .data import NukiConfigEntry
from .imported import auth_id_of
from .lockcfg import ADVANCED_FIELDS, CONFIG_FIELDS, ConfigValidationError, validate
from .nuki_map import ACTION_CODES, OPENER_ACTION_CODES
from .profiles import PROFILE_KINDS, ProfileError
from .rotation import keypad_auths, to_nuki_date, used_keypad_codes

LOCK_ID = vol.All(vol.Coerce(str), vol.Match(r"^\d{1,20}$"))
AUTH_ID = vol.All(cv.string, vol.Match(r"^[0-9a-fA-F]{24}$"))
WEEKDAYS = vol.All(cv.ensure_list, [vol.In(["mon", "tue", "wed", "thu", "fri", "sat", "sun"])])

SCHEMA_RES = vol.Schema({vol.Required("property_id"): cv.string, vol.Required("reservation_key"): cv.string})
SCHEMA_CHECKOUT = vol.Schema({vol.Required("property_id"): cv.string, vol.Optional("reservation_key"): cv.string})
SCHEMA_ACTION = vol.Schema({
    vol.Required("smartlock_id"): LOCK_ID,
    vol.Required("action"): vol.In(sorted(ACTION_CODES)),
    vol.Optional("full_lock", default=False): cv.boolean,
})
SCHEMA_OPENER = vol.Schema({
    vol.Required("smartlock_id"): LOCK_ID,
    vol.Required("action"): vol.In(sorted(OPENER_ACTION_CODES)),
})
SCHEMA_LOG = vol.Schema({
    vol.Required("smartlock_id"): LOCK_ID,
    vol.Optional("limit", default=50): vol.All(vol.Coerce(int), vol.Range(min=1, max=50)),
    vol.Optional("from_date"): cv.datetime,
})
SCHEMA_LOCK = vol.Schema({vol.Required("smartlock_id"): LOCK_ID})
SCHEMA_LINK_FOB = vol.Schema({
    vol.Required("auth_id"): AUTH_ID,
    vol.Required("property_id"): cv.string,
    vol.Optional("profile_id"): cv.string,
    vol.Optional("smartlock_id"): LOCK_ID,
})
SCHEMA_ADOPT = vol.Schema({
    vol.Required("auth_id"): AUTH_ID,
    vol.Optional("kind"): vol.Any(None, "", vol.In(PROFILE_KINDS)),
    vol.Optional("person"): vol.Any(None, "", cv.entity_id),
    vol.Optional("property_id"): cv.string,
    vol.Optional("smartlock_id"): LOCK_ID,
})
SCHEMA_CREATE = vol.Schema({
    vol.Required("smartlock_id"): LOCK_ID,
    vol.Required("name"): cv.string,
    vol.Optional("code"): vol.All(vol.Coerce(int)),
    vol.Optional("allowed_from"): cv.datetime,
    vol.Optional("allowed_until"): cv.datetime,
    vol.Optional("weekdays"): WEEKDAYS,
    vol.Optional("from_time"): vol.All(vol.Coerce(int), vol.Range(min=0, max=1439)),
    vol.Optional("until_time"): vol.All(vol.Coerce(int), vol.Range(min=0, max=1439)),
})
SCHEMA_UPDATE = vol.Schema({
    vol.Required("smartlock_id"): LOCK_ID,
    vol.Required("auth_id"): AUTH_ID,
    vol.Optional("name"): cv.string,
    vol.Optional("enabled"): cv.boolean,
    vol.Optional("remote_allowed"): cv.boolean,
    vol.Optional("allowed_from"): cv.datetime,
    vol.Optional("allowed_until"): cv.datetime,
    vol.Optional("weekdays"): WEEKDAYS,
    vol.Optional("from_time"): vol.All(vol.Coerce(int), vol.Range(min=0, max=1439)),
    vol.Optional("until_time"): vol.All(vol.Coerce(int), vol.Range(min=0, max=1439)),
    vol.Optional("confirm_unmanaged", default=False): cv.boolean,
})
SCHEMA_DELETE = vol.Schema({
    vol.Required("smartlock_id"): LOCK_ID,
    vol.Required("auth_id"): AUTH_ID,
    vol.Optional("confirm_unmanaged", default=False): cv.boolean,
})
SCHEMA_CONFIG = vol.Schema({
    vol.Required("smartlock_id"): LOCK_ID,
    vol.Optional("config"): dict,
    vol.Optional("advanced_config"): dict,
})


_PROFILE_OPTIONAL = {
    vol.Optional("weekdays"): WEEKDAYS,
    vol.Optional("time_from"): cv.string,
    vol.Optional("time_until"): cv.string,
    vol.Optional("date_from"): vol.Any(None, cv.date),
    vol.Optional("date_to"): vol.Any(None, cv.date),
    vol.Optional("enabled"): cv.boolean,
    vol.Optional("notify"): cv.boolean,
    vol.Optional("calendar_entity"): vol.Any(None, cv.entity_id),
    vol.Optional("keep_code"): cv.boolean,
    vol.Optional("title_filter"): cv.string,
    vol.Optional("members"): vol.All(cv.ensure_list, [cv.entity_id]),
    vol.Optional("notify_member"): cv.boolean,
}
SCHEMA_CREATE_PROFILE = vol.Schema({
    vol.Required("property_id"): cv.string, vol.Required("kind"): vol.In(PROFILE_KINDS),
    vol.Required("label"): cv.string, **_PROFILE_OPTIONAL,
})
SCHEMA_UPDATE_PROFILE = vol.Schema({
    vol.Required("property_id"): cv.string, vol.Required("profile_id"): cv.string,
    vol.Optional("kind"): vol.In(PROFILE_KINDS), vol.Optional("label"): cv.string, **_PROFILE_OPTIONAL,
})
SCHEMA_PROFILE_REF = vol.Schema({vol.Required("property_id"): cv.string, vol.Required("profile_id"): cv.string})
SCHEMA_PROFILE_ENABLED = vol.Schema({
    vol.Required("property_id"): cv.string, vol.Required("profile_id"): cv.string, vol.Required("enabled"): cv.boolean,
})
SCHEMA_EXTEND_PROFILE = vol.Schema({
    vol.Required("property_id"): cv.string, vol.Required("profile_id"): cv.string,
    vol.Required("days"): vol.All(vol.Coerce(int), vol.Range(min=1, max=90)),
})
SCHEMA_PROFILE_HISTORY = vol.Schema({
    vol.Optional("property_id"): cv.string,
    vol.Optional("limit", default=50): vol.All(vol.Coerce(int), vol.Range(min=1, max=200)),
})
SCHEMA_ACCESS_INFO = vol.Schema({
    vol.Required("property_id"): cv.string, vol.Optional("reservation_key"): cv.string,
    vol.Optional("profile_id"): cv.string, vol.Optional("person"): cv.entity_id,
})


SCHEMA_TEMP_CREATE = vol.Schema({
    vol.Required("property_id"): cv.string,
    vol.Optional("duration", default="2h"): vol.Any(vol.In(sorted(TEMP_DURATIONS)), vol.All(vol.Coerce(int), vol.Range(min=5, max=1440))),
    vol.Optional("label", default=""): cv.string,
    vol.Optional("single_use", default=False): cv.boolean,
})
SCHEMA_TEMP_DELETE = vol.Schema({vol.Required("property_id"): cv.string, vol.Required("key"): vol.Match(r"^[0-9a-f]{8}$")})
SCHEMA_VACATION = vol.Schema({
    vol.Required("property_id"): cv.string,
    vol.Required("enabled"): cv.boolean,
    vol.Optional("start"): vol.Any(None, cv.date),
    vol.Optional("end"): vol.Any(None, cv.date),
    vol.Optional("include_family"): cv.boolean,
    vol.Optional("keep"): vol.All(cv.ensure_list, [cv.string]),
    vol.Optional("dry_run", default=False): cv.boolean,
})
SCHEMA_MARK_CHILD = vol.Schema({vol.Required("property_id"): cv.string, vol.Required("person"): cv.entity_id})
SCHEMA_PROPERTY_OPT = vol.Schema({vol.Optional("property_id"): cv.string})
SCHEMA_ACK_DOOR = vol.Schema({
    vol.Required("property_id"): cv.string,
    vol.Optional("snooze_minutes"): vol.All(vol.Coerce(int), vol.Range(min=0, max=720)),
})
SCHEMA_CLEANER_REGEN = vol.Schema({vol.Required("property_id"): cv.string, vol.Required("reservation_key"): cv.string})
SCHEMA_CLEANER_SKIP = vol.Schema({
    vol.Required("property_id"): cv.string, vol.Required("reservation_key"): cv.string,
    vol.Optional("skip", default=True): cv.boolean,
})
SCHEMA_WELCOME = vol.Schema({
    vol.Required("property_id"): cv.string,
    vol.Optional("reservation_key"): cv.string,
    vol.Optional("include_code", default=False): cv.boolean,
    vol.Optional("guest_name"): vol.All(cv.string, vol.Length(max=40)),
    vol.Optional("language"): vol.In(["fr", "en", "de", "it", "nl"]),
    vol.Optional("notify", default=True): cv.boolean,
})


def _error(key: str, **placeholders: str) -> HomeAssistantError:
    return HomeAssistantError(translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders)


def _entries(hass: HomeAssistant) -> list[NukiConfigEntry]:
    entries = [e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED]
    if not entries:
        raise _error("no_entry")
    return entries


def _entry_for_property(hass: HomeAssistant, property_id: str) -> NukiConfigEntry:
    for entry in _entries(hass):
        if any(p["id"] == property_id for p in entry.runtime_data.main.properties):
            return entry
    raise _error("unknown_property")


def _entry_for_lock(hass: HomeAssistant, lock_id: str) -> NukiConfigEntry:
    for entry in _entries(hass):
        if lock_id in entry.runtime_data.main.all_lock_ids():
            return entry
    raise _error("unknown_lock")


async def _guard[T](hass: HomeAssistant, entry: NukiConfigEntry, call: Awaitable[T]) -> T:
    """Exécute un appel API et traduit les erreurs Nuki en erreurs HA lisibles."""
    try:
        return await call
    except NukiApiAuthError as err:
        entry.async_start_reauth(hass)
        raise _error("auth_failed") from err
    except NukiApiForbiddenError as err:
        raise _error("forbidden") from err
    except NukiApiRateLimitError as err:
        raise _error("rate_limited_service") from err
    except NukiApiUpgradeRequiredError as err:
        raise _error("upgrade_required") from err
    except NukiApiLockedError as err:
        raise _error("lock_busy") from err
    except NukiApiError as err:
        raise _error("api_error", status=str(err.status)) from err
    except (AuthzError, ConfigValidationError, ProfileError) as err:
        raise _error("invalid_input", reason=str(err)) from err


async def _guard_sync[T](hass: HomeAssistant, entry: NukiConfigEntry, func: Callable[[], T]) -> T:
    async def _run() -> T:
        return func()
    return await _guard(hass, entry, _run())


def _nuki_dt(value: datetime) -> str:
    return to_nuki_date(dt_util.as_utc(value if value.tzinfo else value.replace(tzinfo=dt_util.get_default_time_zone())))


async def _find_auth(hass: HomeAssistant, entry: NukiConfigEntry, lock_id: str, auth_id: str) -> dict[str, Any]:
    auths = await _guard(hass, entry, entry.runtime_data.main.api.async_get_auths(lock_id))
    auth = next((a for a in auths if str(a.get("id")) == auth_id), None)
    if auth is None:
        raise _error("auth_not_found")
    return auth


def _confirm(entry: NukiConfigEntry, auth: dict[str, Any], confirm: bool) -> None:
    try:
        require_confirmation(entry.runtime_data.main.prefix, auth, confirm)
    except UnmanagedAuthError as err:
        raise _error("unmanaged_auth") from err


def async_setup_services(hass: HomeAssistant) -> None:
    """Enregistre les actions (appelé une seule fois depuis ``async_setup``)."""

    async def refresh(call: ServiceCall) -> None:
        for entry in _entries(hass):
            await entry.runtime_data.main.async_refresh()
            await entry.runtime_data.locks.async_refresh()

    async def cleanup(call: ServiceCall) -> None:
        for entry in _entries(hass):
            await _guard(hass, entry, entry.runtime_data.main.async_cleanup_orphans())

    async def regenerate(call: ServiceCall) -> None:
        entry = _entry_for_property(hass, call.data["property_id"])
        await _guard(hass, entry, entry.runtime_data.main.async_regenerate(call.data["property_id"], call.data["reservation_key"]))

    async def early_checkout(call: ServiceCall) -> dict[str, Any]:
        entry = _entry_for_property(hass, call.data["property_id"])
        result: dict[str, Any] = await _guard(hass, entry, entry.runtime_data.main.async_early_checkout(
            call.data["property_id"], call.data.get("reservation_key")))
        return result

    async def get_code(call: ServiceCall) -> dict[str, Any]:
        entry = _entry_for_property(hass, call.data["property_id"])
        if not entry.runtime_data.main.reveal_allowed:
            raise _error("reveal_disabled")
        code = entry.runtime_data.main.get_code(call.data["property_id"], call.data["reservation_key"])
        if code is None:
            raise _error("no_code")
        return {"code": code, "location": entry.runtime_data.main.location_of(entry.runtime_data.main.prop_by_id(call.data["property_id"]))}

    async def reveal_code(call: ServiceCall) -> dict[str, Any]:
        """Code d'une autorisation Keypad, à la demande. Réservé à un utilisateur administrateur connecté.

        Un appel sans utilisateur (automatisation, script) est refusé : le code resterait dans les traces.
        Le code n'est ni un état, ni un attribut, ni un événement, ni une ligne de journal.
        """
        user = await hass.auth.async_get_user(call.context.user_id) if call.context.user_id else None
        if user is None or not user.is_admin:
            raise _error("admin_required")
        auth_id = str(call.data["auth_id"])
        for entry in _entries(hass):
            main = entry.runtime_data.main
            if main._auth_meta(auth_id_of(auth_id)) is not None:
                return {"code": await _guard(hass, entry, main.async_reveal_code(auth_id))}
        raise _error("unknown_auth")

    async def lock_action(call: ServiceCall) -> None:
        lock_id = call.data["smartlock_id"]
        entry = _entry_for_lock(hass, lock_id)
        st = (entry.runtime_data.locks.data or {}).get(lock_id)
        if st is not None and st.snapshot.get("is_opener"):
            raise _error("not_a_lock")  # les codes d'action d'un Opener ont un autre sens
        await _guard(hass, entry, entry.runtime_data.locks.async_action(
            lock_id, call.data["action"], full_lock=call.data["full_lock"]))

    async def opener_action(call: ServiceCall) -> None:
        lock_id = call.data["smartlock_id"]
        entry = _entry_for_lock(hass, lock_id)
        if not entry.options.get(CONF_ENABLE_OPENER):
            raise _error("opener_disabled")
        snap = ((entry.runtime_data.locks.data or {}).get(lock_id) or None)
        if snap is not None and not snap.snapshot.get("is_opener"):
            raise _error("not_an_opener")
        await _guard(hass, entry, entry.runtime_data.locks.async_opener_action(lock_id, call.data["action"]))

    async def get_log(call: ServiceCall) -> dict[str, Any]:
        lock_id = call.data["smartlock_id"]
        entry = _entry_for_lock(hass, lock_id)
        main = entry.runtime_data.main
        filters: dict[str, Any] = {}
        if (start := call.data.get("from_date")) is not None:
            filters["fromDate"] = _nuki_dt(start)
        entries = await _guard(hass, entry, main.api.async_get_logs(lock_id, call.data["limit"], **filters))
        auth_index = [{"id": i, **v} for i, v in main.auth_index.get(lock_id, {}).items()]
        events = parse_log(entries, auth_index, main.prefix, show_names=main.show_auth_names)
        return {"events": [e.as_dict() for e in reversed(events)]}

    async def list_auths(call: ServiceCall) -> dict[str, Any]:
        lock_id = call.data["smartlock_id"]
        entry = _entry_for_lock(hass, lock_id)
        main = entry.runtime_data.main
        auths = await _guard(hass, entry, main.api.async_get_auths(lock_id))
        return summarize_auths(auths, main.prefix, show_names=main.show_auth_names)

    async def create_code(call: ServiceCall) -> dict[str, Any]:
        d = call.data
        lock_id = d["smartlock_id"]
        entry = _entry_for_lock(hass, lock_id)
        main = entry.runtime_data.main
        if d["name"].startswith(main.prefix):
            raise _error("reserved_prefix", prefix=main.prefix)
        try:
            validate_new_keypad_code(d["name"], d.get("code"))
            mask = weekdays_mask(d.get("weekdays"))
        except AuthzError as err:
            raise _error("invalid_input", reason=str(err)) from err
        auths = await _guard(hass, entry, main.api.async_get_auths(lock_id))
        limit = main.code_limits(str(lock_id)).limit
        if len(keypad_auths(auths)) >= limit:
            raise _error("code_limit_reached", limit=str(limit))
        used = used_keypad_codes(auths)
        code = d.get("code")
        if code is not None and str(code) in {str(c) for c in used}:
            raise _error("code_in_use")
        code = code if code is not None else generate_code(used)
        await _guard(hass, entry, main.api.async_create_keypad_code(
            lock_id, name=d["name"], code=code,
            allowed_from=_nuki_dt(d["allowed_from"]) if d.get("allowed_from") else None,
            allowed_until=_nuki_dt(d["allowed_until"]) if d.get("allowed_until") else None,
            allowed_weekdays=mask, allowed_from_time=d.get("from_time"), allowed_until_time=d.get("until_time"),
        ))
        found = await _guard(hass, entry, main.api.async_wait_for_auth(
            lock_id, name=d["name"], timeout=AUTH_PROPAGATION_TIMEOUT, interval=AUTH_PROPAGATION_INTERVAL))
        await main.async_request_refresh()
        return {"name": d["name"], "visible_on_lock": found is not None, "code": code}

    async def update_auth(call: ServiceCall) -> None:
        d = call.data
        lock_id = d["smartlock_id"]
        entry = _entry_for_lock(hass, lock_id)
        auth = await _find_auth(hass, entry, lock_id, d["auth_id"])
        _confirm(entry, auth, d["confirm_unmanaged"])
        changes: dict[str, Any] = {
            "name": d.get("name"), "enabled": d.get("enabled"), "remoteAllowed": d.get("remote_allowed"),
            "allowedFromDate": _nuki_dt(d["allowed_from"]) if d.get("allowed_from") else None,
            "allowedUntilDate": _nuki_dt(d["allowed_until"]) if d.get("allowed_until") else None,
            "allowedWeekDays": weekdays_mask(d["weekdays"]) if d.get("weekdays") else None,
            "allowedFromTime": d.get("from_time"), "allowedUntilTime": d.get("until_time"),
        }
        try:
            payload = build_update_payload(changes)
        except AuthzError as err:
            raise _error("invalid_input", reason=str(err)) from err
        await _guard(hass, entry, entry.runtime_data.main.api.async_update_auth(lock_id, d["auth_id"], payload))
        await entry.runtime_data.main.async_request_refresh()

    async def delete_auth(call: ServiceCall) -> None:
        d = call.data
        lock_id = d["smartlock_id"]
        entry = _entry_for_lock(hass, lock_id)
        auth = await _find_auth(hass, entry, lock_id, d["auth_id"])
        _confirm(entry, auth, d["confirm_unmanaged"])
        api = entry.runtime_data.main.api
        await _guard(hass, entry, api.async_delete_auth(lock_id, d["auth_id"]))
        await _guard(hass, entry, api.async_wait_for_auth(
            lock_id, auth_id=d["auth_id"], present=False, timeout=AUTH_PROPAGATION_TIMEOUT, interval=AUTH_PROPAGATION_INTERVAL))
        await entry.runtime_data.main.async_request_refresh()

    async def set_config(call: ServiceCall) -> None:
        d = call.data
        lock_id = d["smartlock_id"]
        entry = _entry_for_lock(hass, lock_id)
        try:
            cfg = validate(d["config"], CONFIG_FIELDS) if d.get("config") else {}
            adv = validate(d["advanced_config"], ADVANCED_FIELDS) if d.get("advanced_config") else {}
        except ConfigValidationError as err:
            raise _error("invalid_input", reason=str(err)) from err
        if not cfg and not adv:
            raise _error("invalid_input", reason="nothing to change")
        api = entry.runtime_data.main.api
        if cfg:
            await _guard(hass, entry, api.async_update_config(lock_id, cfg))
        if adv:
            await _guard(hass, entry, api.async_update_advanced_config(lock_id, adv))
        await entry.runtime_data.locks.async_request_refresh()

    async def sync_lock(call: ServiceCall) -> None:
        lock_id = call.data["smartlock_id"]
        entry = _entry_for_lock(hass, lock_id)
        await _guard(hass, entry, entry.runtime_data.main.api.async_sync(lock_id))

    async def access_info(call: ServiceCall) -> dict[str, Any]:
        entry = _entry_for_property(hass, call.data["property_id"])
        return await _guard_sync(hass, entry, lambda: entry.runtime_data.main.access_info(
            call.data["property_id"], key=call.data.get("reservation_key"),
            profile_id=call.data.get("profile_id"), person=call.data.get("person")))

    async def create_profile(call: ServiceCall) -> dict[str, Any]:
        d = dict(call.data)
        entry = _entry_for_property(hass, d.pop("property_id"))
        pid = await _guard(hass, entry, entry.runtime_data.main.async_upsert_profile(call.data["property_id"], d))
        return {"profile_id": pid}

    async def update_profile(call: ServiceCall) -> None:
        d = dict(call.data)
        prop_id, profile_id = d.pop("property_id"), d.pop("profile_id")
        entry = _entry_for_property(hass, prop_id)
        await _guard(hass, entry, entry.runtime_data.main.async_upsert_profile(prop_id, d, profile_id))

    async def delete_profile(call: ServiceCall) -> None:
        entry = _entry_for_property(hass, call.data["property_id"])
        await _guard(hass, entry, entry.runtime_data.main.async_delete_profile(call.data["property_id"], call.data["profile_id"]))

    async def set_profile_enabled(call: ServiceCall) -> None:
        entry = _entry_for_property(hass, call.data["property_id"])
        await _guard(hass, entry, entry.runtime_data.main.async_set_profile_enabled(
            call.data["property_id"], call.data["profile_id"], call.data["enabled"]))

    async def extend_profile(call: ServiceCall) -> dict[str, Any]:
        entry = _entry_for_property(hass, call.data["property_id"])
        new_end = await _guard(hass, entry, entry.runtime_data.main.async_extend_profile(
            call.data["property_id"], call.data["profile_id"], call.data["days"]))
        return {"date_to": new_end}

    async def _is_admin_call(call: ServiceCall) -> bool:
        user = await hass.auth.async_get_user(call.context.user_id) if call.context.user_id else None
        return bool(user and user.is_admin)

    async def temp_create(call: ServiceCall) -> dict[str, Any]:
        """Code temporaire. Le code n'est renvoyé qu'à un administrateur connecté (jamais à une automatisation, sans trace)."""
        entry = _entry_for_property(hass, call.data["property_id"])
        main = entry.runtime_data.main
        source = "service" if call.context.user_id else "automation"
        created = await _guard(hass, entry, tempcodes_ha.async_create(
            main, call.data["property_id"], call.data["duration"], label=call.data["label"],
            single_use=call.data["single_use"], source=source))
        reveal = main.reveal_allowed and await _is_admin_call(call)
        return {
            "key": created["key"], "valid_from": created["valid_from"], "valid_until": created["valid_until"],
            "single_use": created["single_use"], "label": created["label"],
            "code": created["code"] if reveal else None, "revealed": bool(reveal),
        }

    async def temp_delete(call: ServiceCall) -> None:
        entry = _entry_for_property(hass, call.data["property_id"])
        await _guard(hass, entry, tempcodes_ha.async_delete(entry.runtime_data.main, call.data["key"], forget=True))

    async def temp_retry(call: ServiceCall) -> dict[str, Any]:
        """Recrée un code temporaire absent de Nuki ; le code n'est renvoyé qu'à un administrateur connecté."""
        entry = _entry_for_property(hass, call.data["property_id"])
        main = entry.runtime_data.main
        source = "service" if call.context.user_id else "automation"
        created = await _guard(hass, entry, tempcodes_ha.async_retry(main, call.data["key"], source=source))
        reveal = main.reveal_allowed and await _is_admin_call(call)
        return {
            "key": created["key"], "valid_from": created["valid_from"], "valid_until": created["valid_until"],
            "single_use": created["single_use"], "label": created["label"],
            "code": created["code"] if reveal else None, "revealed": bool(reveal),
        }

    async def vacation(call: ServiceCall) -> dict[str, Any]:
        entry = _entry_for_property(hass, call.data["property_id"])
        return await _guard(hass, entry, vacation_ha.async_set(
            entry.runtime_data.main, call.data["property_id"], call.data["enabled"], start=call.data.get("start"),
            end=call.data.get("end"), include_family=call.data.get("include_family"), keep=call.data.get("keep"),
            dry_run=call.data["dry_run"]))

    async def mark_child(call: ServiceCall) -> None:
        entry = _entry_for_property(hass, call.data["property_id"])
        await _guard(hass, entry, children_ha.async_mark_home(entry.runtime_data.main, call.data["property_id"], call.data["person"]))

    async def send_report(call: ServiceCall) -> dict[str, Any]:
        if call.data.get("property_id"):
            entry = _entry_for_property(hass, call.data["property_id"])
            targets = [(entry.runtime_data.main, call.data["property_id"])]
        else:
            targets = [(e.runtime_data.main, p["id"]) for e in _entries(hass) for p in e.runtime_data.main.properties
                       if e.runtime_data.main.residence_type(p) == RESIDENCE_PRIMARY]
        if not targets:
            raise _error("no_primary_home")
        reports = [await report_ha.async_send(main, pid, manual=True) for main, pid in targets]
        return {"reports": [{"property_id": r["property_id"], "title": r["title"], "message": r["message"], "report": r["report"]}
                            for r in reports]}

    async def delete_photos(call: ServiceCall) -> dict[str, Any]:
        mains = [_entry_for_property(hass, call.data["property_id"]).runtime_data.main] if call.data.get("property_id") \
            else [e.runtime_data.main for e in _entries(hass)]
        removed = 0
        for main in mains:
            removed += await photos_ha.async_purge_all(main, call.data.get("property_id"))
        return {"deleted": removed}

    async def ack_door(call: ServiceCall) -> dict[str, Any]:
        entry = _entry_for_property(hass, call.data["property_id"])
        snooze = call.data.get("snooze_minutes")
        return await _guard(hass, entry, doorwatch_ha.async_acknowledge(
            entry.runtime_data.main, call.data["property_id"], snooze_minutes=snooze or None))

    async def cleaner_regenerate(call: ServiceCall) -> dict[str, Any]:
        entry = _entry_for_property(hass, call.data["property_id"])
        return await _guard(hass, entry, housekeeping_ha.async_regenerate(
            entry.runtime_data.main, call.data["property_id"], call.data["reservation_key"]))

    async def cleaner_skip(call: ServiceCall) -> dict[str, Any]:
        entry = _entry_for_property(hass, call.data["property_id"])
        return await _guard(hass, entry, housekeeping_ha.async_skip(
            entry.runtime_data.main, call.data["property_id"], call.data["reservation_key"], call.data["skip"]))

    async def welcome(call: ServiceCall) -> dict[str, Any]:
        """Message d'accueil prêt à copier (réponse de service). Le code n'est inclus que pour un administrateur connecté qui le demande."""
        entry = _entry_for_property(hass, call.data["property_id"])
        admin = await _is_admin_call(call)
        return await _guard(hass, entry, welcome_ha.async_render(
            entry.runtime_data.main, call.data["property_id"], call.data.get("reservation_key"),
            include_code=call.data["include_code"], guest_name=call.data.get("guest_name"),
            language=call.data.get("language"), notify=call.data["notify"], caller_admin=admin))

    async def list_profiles(call: ServiceCall) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for entry in _entries(hass):
            for pid, st in (entry.runtime_data.main.data or {}).items():
                out[pid] = st.profiles
        return {"profiles": out}

    async def link_fob(call: ServiceCall) -> None:
        entry = _entry_for_property(hass, call.data["property_id"])
        await _guard(hass, entry, entry.runtime_data.main.async_link_fob(
            call.data["auth_id"], call.data["property_id"], call.data.get("profile_id") or None))

    async def adopt_auth(call: ServiceCall) -> None:
        auth_id = str(call.data["auth_id"])
        entry = next((e for e in _entries(hass) if e.runtime_data.main._auth_meta(auth_id)), None)
        if entry is None:
            raise _error("unknown_auth")
        await entry.runtime_data.main.async_adopt(
            auth_id, call.data.get("kind") or None, call.data.get("person") or None, call.data.get("property_id") or None)

    async def profile_history(call: ServiceCall) -> dict[str, Any]:
        entries = _entries(hass)
        events: list[dict[str, Any]] = []
        for entry in entries:
            events += entry.runtime_data.main.profile_history(call.data.get("property_id"), call.data["limit"])
        events.sort(key=lambda e: e["date"], reverse=True)
        return {"events": events[: call.data["limit"]]}

    def reg(
        name: str, func: Callable[[ServiceCall], Coroutine[Any, Any, Any]],
        schema: vol.Schema | None = None, response: SupportsResponse = SupportsResponse.NONE,
    ) -> None:
        async_register_admin_service(
            hass, DOMAIN, name, func, schema or vol.Schema({}), supports_response=response,
        )

    reg(SERVICE_REFRESH, refresh)
    reg(SERVICE_CLEANUP, cleanup)
    reg(SERVICE_REGENERATE, regenerate, SCHEMA_RES)
    reg(SERVICE_EARLY_CHECKOUT, early_checkout, SCHEMA_CHECKOUT, SupportsResponse.OPTIONAL)
    reg(SERVICE_GET_CODE, get_code, SCHEMA_RES, SupportsResponse.ONLY)
    hass.services.async_register(
        DOMAIN, SERVICE_REVEAL_CODE, reveal_code, vol.Schema({vol.Required("auth_id"): cv.string}),
        supports_response=SupportsResponse.ONLY)
    reg(SERVICE_LOCK_ACTION, lock_action, SCHEMA_ACTION)
    reg(SERVICE_GET_LOG, get_log, SCHEMA_LOG, SupportsResponse.ONLY)
    reg(SERVICE_LIST_AUTHS, list_auths, SCHEMA_LOCK, SupportsResponse.ONLY)
    reg(SERVICE_CREATE_CODE, create_code, SCHEMA_CREATE, SupportsResponse.OPTIONAL)
    reg(SERVICE_UPDATE_AUTH, update_auth, SCHEMA_UPDATE)
    reg(SERVICE_DELETE_AUTH, delete_auth, SCHEMA_DELETE)
    reg(SERVICE_SET_CONFIG, set_config, SCHEMA_CONFIG)
    reg(SERVICE_SYNC, sync_lock, SCHEMA_LOCK)
    reg(SERVICE_ACCESS_INFO, access_info, SCHEMA_ACCESS_INFO, SupportsResponse.ONLY)
    reg(SERVICE_CREATE_PROFILE, create_profile, SCHEMA_CREATE_PROFILE, SupportsResponse.OPTIONAL)
    reg(SERVICE_UPDATE_PROFILE, update_profile, SCHEMA_UPDATE_PROFILE)
    reg(SERVICE_DELETE_PROFILE, delete_profile, SCHEMA_PROFILE_REF)
    reg(SERVICE_SET_PROFILE_ENABLED, set_profile_enabled, SCHEMA_PROFILE_ENABLED)
    reg(SERVICE_EXTEND_PROFILE, extend_profile, SCHEMA_EXTEND_PROFILE, SupportsResponse.OPTIONAL)
    reg(SERVICE_LIST_PROFILES, list_profiles, None, SupportsResponse.ONLY)
    reg(SERVICE_PROFILE_HISTORY, profile_history, SCHEMA_PROFILE_HISTORY, SupportsResponse.ONLY)
    reg(SERVICE_LINK_FOB, link_fob, SCHEMA_LINK_FOB)
    reg(SERVICE_ADOPT_AUTH, adopt_auth, SCHEMA_ADOPT)
    reg(SERVICE_OPENER_ACTION, opener_action, SCHEMA_OPENER)
    reg(SERVICE_TEMP_CREATE, temp_create, SCHEMA_TEMP_CREATE, SupportsResponse.OPTIONAL)
    reg(SERVICE_TEMP_DELETE, temp_delete, SCHEMA_TEMP_DELETE)
    reg(SERVICE_TEMP_RETRY, temp_retry, SCHEMA_TEMP_DELETE, SupportsResponse.OPTIONAL)
    reg(SERVICE_VACATION, vacation, SCHEMA_VACATION, SupportsResponse.OPTIONAL)
    reg(SERVICE_MARK_CHILD, mark_child, SCHEMA_MARK_CHILD)
    reg(SERVICE_SEND_REPORT, send_report, SCHEMA_PROPERTY_OPT, SupportsResponse.OPTIONAL)
    reg(SERVICE_DELETE_PHOTOS, delete_photos, SCHEMA_PROPERTY_OPT, SupportsResponse.OPTIONAL)
    reg(SERVICE_ACK_DOOR, ack_door, SCHEMA_ACK_DOOR, SupportsResponse.OPTIONAL)
    reg(SERVICE_CLEANER_REGEN, cleaner_regenerate, SCHEMA_CLEANER_REGEN, SupportsResponse.OPTIONAL)
    reg(SERVICE_CLEANER_SKIP, cleaner_skip, SCHEMA_CLEANER_SKIP, SupportsResponse.OPTIONAL)
    reg(SERVICE_WELCOME, welcome, SCHEMA_WELCOME, SupportsResponse.OPTIONAL)
