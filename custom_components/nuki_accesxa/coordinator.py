"""Coordinateur Nuki Accès XA : calendriers -> codes Keypad Nuki -> état/événements."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field, replace
from datetime import datetime, time, timedelta
import logging
from collections.abc import Awaitable
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import find_auth, NukiApi, NukiApiAuthError, NukiApiConnectionError, NukiApiCreateUncertainError, NukiApiError, NukiApiForbiddenError, NukiApiRateLimitError, is_keypad_paired
from .activity import code_status
from .alerts import ATTEMPT_KEEP, count_in_window, crossed_threshold, invalid_method, last_method, merge_attempts, new_unmanaged_auths, unmanaged_event_payload
from .authz import AuthzError, UnmanagedAuthError, build_update_payload, is_managed, require_confirmation, summarize_auths, summarize_users
from .cleaning import current_window as turnover_current, parse_settings as parse_turnover, turnover_windows
from .codes import KIND_CODES, generate_code, is_valid_code, managed_name, parse_managed_name, reservation_key
from .imported import (
    auth_id_of, build_imported, drop_protected, imported_id, imported_uses, is_duplicate, normalize_adoption,
    protected_ids,
)
from .door import (
    DOOR_HISTORY_MAX, FOB_HISTORY_MAX, fob_uses, infer_opened_at, is_locked_open,
)
from .const import (
    CONF_CREATE_DAYS,
    CONF_LOCKS, CONF_MARGIN_AFTER,
    CONF_MARGIN_BEFORE, CONF_NOTIFY_SERVICE, CONF_PREFIX, CONF_PROP_ID,
    CONF_PROP_NAME, CONF_PROPERTIES, CONF_SCAN_INTERVAL, CONF_TOKEN,
    DEFAULT_CREATE_DAYS,
    DEFAULT_MARGIN_AFTER, DEFAULT_MARGIN_BEFORE,
    CONF_SHOW_AUTH_NAMES, DEFAULT_PREFIX, DEFAULT_SCAN_INTERVAL, DOMAIN, EVENT_ARRIVAL, EVENT_DEPARTURE,
    EVENT_GUEST_ARRIVED, EVENT_PROFILE_ACCESS, EVENT_CODE_CREATED, EVENT_INVALID_CODE, EVENT_UNMANAGED_AUTH,
    EVENT_FOB_USED, EVENT_DOOR_LOCKED_OPEN,
    CONF_PROFILES, CONF_ADDRESS, CONF_LOCATION,
    CONF_RESIDENCE_TYPE, RESIDENCE_RENTAL, RESIDENCE_PRIMARY, PROFILE_HISTORY_MAX,
    AUTH_PROPAGATION_INTERVAL, AUTH_PROPAGATION_TIMEOUT,
    KEYPAD_CODE_SOFT_LIMIT, PENDING_TTL_SECONDS, STORAGE_VERSION,
    CONF_MISSING_SYNCS, DEFAULT_MISSING_SYNCS, DELETE_FAILS_FOR_ISSUE, DELETE_RETRY_BASE_SECONDS, DELETE_RETRY_MAX_SECONDS,
    ACCOUNT_USERS_REFRESH_MINUTES, CONF_MANAGE_EXISTING, CONF_INVALID_THRESHOLD, CONF_INVALID_WINDOW,
    DEFAULT_INVALID_THRESHOLD, DEFAULT_INVALID_WINDOW, EXISTING_CHANGES_MAX, EXISTING_CHANGES_WINDOW,
    CONF_PROFILE_DEVICES, CONF_TURNOVER, CONF_SHOW_IMPORTED, IMPORTED_HISTORY_MAX, CONF_ALLOW_REVEAL, API_PAUSE,
)
from . import autolock_ha, children_ha, doorwatch_ha, housekeeping_ha, night_ha, photos_ha, report_ha, tempcodes_ha, vacation_ha
from .notify_ha import async_start_actions
from .household_ha import (
    async_check_missed, async_extend_profile, async_start_family_watch, attached_here, household as household_view, note_pass,
)
from .ical import Reservation
from .jsonutil import as_dict, as_list
from .keypad_limits import CodeLimits, limits_for_type
from .location import location_info
from .messages import category_label, norm_lang, short_date, tr
from .profiles import (
    PROFILE_KINDS, Profile, Slot, desired, display_status, expand, load_profiles, new_profile_id, parse_profile, plan_profiles,
    profile_to_dict, title_matches,
)
from .repairs import async_clear_issue, async_raise_issue
from .reservations import async_fetch_reservations, parse_time
from .stay_state import stay_state
from .rotation import (
    Plan, Settings, build_plan, code_windows, hold_missing, keypad_auths, limit_destructive, occupancy, rebalance_creates, to_nuki_date,
    used_keypad_codes,
)

if TYPE_CHECKING:
    from .realtime import WebhookState

_LOGGER = logging.getLogger(__name__)


_UNLOCK_ACTIONS = frozenset({"unlock", "unlatch", "lock_n_go", "lock_n_go_unlatch", "opener_open"})


@dataclass
class PropertyState:
    """État calculé d'un logement (aucune donnée voyageur nominative)."""

    property_id: str
    name: str
    reservations: list[Reservation] = field(default_factory=list)
    keypad_counts: dict[str, int] = field(default_factory=dict)  # par serrure
    pending_guard: int = 0
    last_error: str | None = None
    auth_summaries: dict[str, dict[str, Any]] = field(default_factory=dict)  # par serrure, sans PIN
    code_status: dict[str, str] = field(default_factory=dict)  # clé de réservation -> état du code
    real_arrivals: dict[str, str] = field(default_factory=dict)  # clé -> date ISO (journal Nuki)
    profiles: list[dict[str, Any]] = field(default_factory=list)  # vue des profils (sans code)
    cleaner_blocked: list[str] = field(default_factory=list)  # séjours dont le code ménage n'a pas pu être créé (limite de codes)
    cleaner_deferred: int = 0  # écritures ménage reportées par le garde-fou horaire


_parse_time = parse_time


class NukiLocationCoordinator(DataUpdateCoordinator[dict[str, PropertyState]]):
    """Un coordinateur par entrée de configuration (compte Nuki Web)."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        minutes = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass, _LOGGER, name=DOMAIN, config_entry=entry,
            update_interval=timedelta(minutes=minutes),
        )
        self.entry = entry
        self.api = NukiApi(async_get_clientsession(hass), entry.data[CONF_TOKEN])
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._stored: dict[str, Any] = {
            "codes": {}, "arrived": [], "departed": [], "pending": {}, "init": False,
            "real_arrivals": {}, "log_cursors": {}, "profile_last": {}, "profile_history": [],
        }
        self.auth_index: dict[str, dict[str, dict[str, Any]]] = {}  # serrure -> id -> {type, name} (mémoire seule)
        self._users_raw: list[dict[str, Any]] = []  # GET /account/user, mémoire seule (jamais écrit sur disque)
        self._users_at: datetime | None = None
        self.users_error: str | None = None
        self._existing_changes: list[datetime] = []
        self._auth_links: dict[str, list[dict[str, Any]]] = {}  # serrure -> [{accountUserId}] (liaisons seulement)
        self._unsub_tick: CALLBACK_TYPE | None = None
        self.locks: Any = None  # NukiLockCoordinator (renseigné par __init__ après sa création)
        self.autolock_rt: dict[str, Any] = {}  # verrouillage auto : état mémoire par maison
        self._only_deletes = False
        self.bootstrap = True  # premier refresh : lectures seulement, sans écritures ni iCal
        self._windows: dict[str, tuple[datetime, datetime] | None] = {}
        self._turnover: dict[str, list[tuple[datetime, datetime]]] = {}  # logement -> créneaux de ménage
        self._cleaner_changes: list[datetime] = []  # écritures Nuki du code ménage (garde-fou horaire)
        self._temp_seen: dict[str, tuple[datetime, set[str]]] = {}  # serrure -> (instant, noms NA-TMP- vus chez Nuki)
        self._cleaner_retry: dict[str, datetime] = {}  # dernier cycle anticipé demandé par maison
        self._res_by_prop: dict[str, list[Reservation]] = {}  # réservations du cycle en cours (serrures partagées)
        self.webhook: WebhookState | None = None  # option webhooks
        self._issues: set[str] = set()  # problèmes (Repairs) actifs
        self._raised: set[str] = set()  # relevés pendant le cycle courant
        self._sticky_issues: set[str] = set()  # alertes ponctuelles (nouvelle autorisation), non auto-effacées
        self.last_sync: datetime | None = None  # fin du dernier cycle réussi (page « Statut »)
        self.lock_types: dict[str, Any] = {}  # serrure -> type Nuki (limite de codes Keypad par appareil)

    # ------------------------------------------------------------ configuration
    @property
    def properties(self) -> list[dict[str, Any]]:
        return list(self.entry.options.get(CONF_PROPERTIES, self.entry.data.get(CONF_PROPERTIES, [])))

    @property
    def prefix(self) -> str:
        result: str = self.entry.options.get(CONF_PREFIX, DEFAULT_PREFIX)
        return result

    @property
    def manage_existing(self) -> bool:
        return bool(self.entry.options.get(CONF_MANAGE_EXISTING, False))

    @property
    def missing_syncs(self) -> int:
        """Synchronisations réussies consécutives sans la réservation avant de supprimer son code (défaut 3)."""
        try:
            return max(1, int(self.entry.options.get(CONF_MISSING_SYNCS, DEFAULT_MISSING_SYNCS)))
        except (TypeError, ValueError):
            return DEFAULT_MISSING_SYNCS

    def code_limits(self, lock_id: str) -> CodeLimits:
        """Limite de codes Keypad de l'appareil (200, ou 100 pour Smart Lock 1.0/2.0 et Opener)."""
        kind = self.lock_types.get(str(lock_id))
        if kind is None and self.locks is not None:
            raw = getattr(self.locks, "_raw", None) or {}
            kind = (raw.get(str(lock_id)) or {}).get("type")
        return limits_for_type(kind)

    @property
    def show_auth_names(self) -> bool:
        return bool(self.entry.options.get(CONF_SHOW_AUTH_NAMES, True))

    @property
    def lang(self) -> str:
        """Langue de Home Assistant (notifications, libellés du calendrier) : fr, de, it ou en (repli)."""
        return norm_lang(self.hass.config.language)

    @property
    def reveal_allowed(self) -> bool:
        """Option « Autoriser l'affichage des codes (administrateurs) » (activée par défaut)."""
        return bool(self.entry.options.get(CONF_ALLOW_REVEAL, True))

    async def async_reveal_code(self, auth_id: str) -> int:
        """Lit le code d'une autorisation Keypad à la demande, directement chez Nuki (jamais conservé, jamais journalisé).

        Les codes créés par l'intégration (séjours, profils) sont aussi retrouvés dans le stockage local en secours.
        """
        if not self.reveal_allowed:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="reveal_disabled")
        auth_id = auth_id_of(str(auth_id))
        meta = self._auth_meta(auth_id)
        if meta is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_auth")
        lock, _info = meta
        auths = await self.api.async_get_auths(lock)
        auth = next((a for a in auths if str(a.get("id")) == auth_id), None)
        if auth is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_auth")
        code = auth.get("code")
        if isinstance(code, list):
            code = code[0] if code else None
        if code is None and auth.get("name"):
            for stored_key, value in self._stored["codes"].items():
                if any(managed_name(self.prefix, stored_key.split(":", 1)[-1], kind) == auth["name"] for kind in KIND_CODES):
                    code = value
                    break
        if code is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="no_code")
        return int(code)

    @property
    def show_imported(self) -> bool:
        return bool(self.entry.options.get(CONF_SHOW_IMPORTED, True))

    def all_lock_ids(self) -> list[str]:
        """Serrures rattachées à un logement, puis celles du compte Nuki qui ne le sont pas encore (créées automatiquement)."""
        ids = self.lock_ids()
        return ids + [x for x in (self.locks.unattached if self.locks is not None else []) if x not in ids]

    def lock_ids(self) -> list[str]:
        """Serrures configurées (uniques, dans l'ordre)."""
        seen: list[str] = []
        for prop in self.properties:
            for lock in prop.get(CONF_LOCKS, []):
                if str(lock) not in seen:
                    seen.append(str(lock))
        return seen

    def properties_of_lock(self, lock_id: str) -> list[dict[str, Any]]:
        return [p for p in self.properties if lock_id in [str(x) for x in p.get(CONF_LOCKS, [])]]

    # ------------------------------------------------------------ profils & emplacement
    def prop_by_id(self, property_id: str) -> dict[str, Any] | None:
        return next((p for p in self.properties if p[CONF_PROP_ID] == property_id), None)

    @staticmethod
    def residence_type(prop: dict[str, Any]) -> str:
        result: str = prop.get(CONF_RESIDENCE_TYPE, RESIDENCE_RENTAL)
        return result

    def profiles_of(self, prop: dict[str, Any], *, effective: bool = True) -> list[Profile]:
        """Profils du logement. ``effective`` superpose le mode vacances (profils suspendus) à la configuration."""
        profiles = load_profiles(prop.get(CONF_PROFILES))
        held = vacation_ha.suspended_profiles(self, prop[CONF_PROP_ID]) if effective else set()
        if held:
            profiles = [replace(p, enabled=False) if p.id in held else p for p in profiles]
        ts = parse_turnover(prop.get(CONF_TURNOVER))
        if ts.enabled and ts.profile_id:
            profiles = [replace(p, turnover=True) if p.id == ts.profile_id else p for p in profiles]
        return profiles

    def profile_devices(self, prop: dict[str, Any]) -> list[str]:
        """Appareils (serrures / Opener) qui reçoivent les codes de profils de ce logement (défaut : tous)."""
        locks = [str(x) for x in prop.get(CONF_LOCKS, [])]
        chosen = [str(x) for x in (prop.get(CONF_PROFILE_DEVICES) or []) if str(x) in locks]
        return chosen or locks

    def reservations_of(self, property_id: str) -> list[Reservation]:
        """Réservations d'un logement : celles du cycle en cours, sinon celles du dernier cycle réussi."""
        if property_id in self._res_by_prop:
            return list(self._res_by_prop[property_id])
        state = (self.data or {}).get(property_id)
        return list(state.reservations) if state else []

    def turnover_slots(self, property_id: str) -> list[tuple[datetime, datetime]]:
        return list(self._turnover.get(property_id, []))

    def slots_of(self, prop: dict[str, Any]) -> list[Slot]:
        return [s for p in self.profiles_of(prop) for s in expand(p)]

    def all_slot_keys(self) -> set[str]:
        return {s.key for prop in self.properties for s in self.slots_of(prop)}

    def location_of(self, prop: dict[str, Any] | None) -> dict[str, Any]:
        """Adresse + coordonnées + liens ; repli sur la zone Home de Home Assistant."""
        prop = prop or {}
        loc = prop.get(CONF_LOCATION) or {}
        lat, lon = loc.get("latitude"), loc.get("longitude")
        if (lat is None or lon is None) and self.residence_type(prop) == RESIDENCE_PRIMARY and not prop.get(CONF_ADDRESS):
            lat, lon = self.hass.config.latitude, self.hass.config.longitude  # défaut : zone.home
        return location_info(prop.get(CONF_ADDRESS), lat, lon)

    def person_name(self, entity_id: str | None) -> str | None:
        """Nom lisible d'une personne HA : usage local uniquement (jamais envoyé à Nuki)."""
        state = self.hass.states.get(entity_id) if entity_id else None
        return state.attributes.get("friendly_name") if state else None

    def mobile_notify_service(self, person: str) -> str | None:
        """``notify.mobile_app_*`` déduit des suivis d'appareil de la personne, si le service existe."""
        state = self.hass.states.get(person)
        for tracker in (state.attributes.get("device_trackers") or []) if state else []:
            name = f"mobile_app_{str(tracker).split('.', 1)[-1]}"
            if self.hass.services.has_service("notify", name):
                return f"notify.{name}"
        return None

    def _settings(self, prop: dict[str, Any]) -> Settings:
        return Settings(
            property_id=prop[CONF_PROP_ID],
            prefix=self.prefix,
            margin_before=timedelta(minutes=prop.get(CONF_MARGIN_BEFORE, DEFAULT_MARGIN_BEFORE)),
            margin_after=timedelta(minutes=prop.get(CONF_MARGIN_AFTER, DEFAULT_MARGIN_AFTER)),
            create_days_before=prop.get(CONF_CREATE_DAYS, DEFAULT_CREATE_DAYS),
            soft_limit=KEYPAD_CODE_SOFT_LIMIT,
        )

    # ------------------------------------------------------------ cycle de vie
    async def async_setup(self) -> None:
        loaded = await self._store.async_load()
        if loaded:
            self._stored.update(loaded)
        unsub = async_track_time_interval(self.hass, self._async_tick, timedelta(minutes=1))
        self._unsub_tick = unsub
        self.entry.async_on_unload(unsub)
        async_start_family_watch(self)
        children_ha.async_start_children_watch(self)
        async_start_actions(self)

    async def _save(self) -> None:
        await self._store.async_save(self._stored)

    async def async_save(self) -> None:
        await self._save()

    def raise_issue(self, issue_id: str, key: str, placeholders: dict[str, str]) -> None:
        """Problème persistant (non effacé automatiquement en fin de cycle)."""
        self._sticky_issues.add(issue_id)
        self._issues.add(issue_id)
        async_raise_issue(self.hass, self.entry, issue_id, key, placeholders)

    def clear_issue(self, issue_id: str) -> None:
        self._sticky_issues.discard(issue_id)
        async_clear_issue(self.hass, self.entry, issue_id)
        self._issues.discard(issue_id)

    # ------------------------------------------------------------ sources
    async def _fetch_reservations(self, prop: dict[str, Any]) -> list[Reservation]:
        if self.residence_type(prop) == RESIDENCE_PRIMARY:
            return []  # une résidence principale n'a pas de séjours (les sources éventuelles restent inutilisées)
        return await async_fetch_reservations(self.hass, prop)

    # ------------------------------------------------------------ mise à jour
    async def _fetch_auths(self, locks: list[str]) -> dict[str, list[dict[str, Any]]]:
        """GET /smartlock/{id}/auth en parallèle (lectures seules)."""
        if not locks:
            return {}
        results = await asyncio.gather(*[self.api.async_get_auths(lock) for lock in locks], return_exceptions=True)
        out: dict[str, list[dict[str, Any]]] = {}
        errors: list[BaseException] = []
        for lock, res in zip(locks, results, strict=True):
            if isinstance(res, NukiApiAuthError):
                raise res
            if isinstance(res, BaseException):
                errors.append(res)
                continue
            out[lock] = res
        if errors and not out:
            raise errors[0]
        return out

    async def _async_update_data(self) -> dict[str, PropertyState]:
        now = dt_util.utcnow()
        data: dict[str, PropertyState] = {}
        self._raised = set()
        apply = not self.bootstrap
        if apply:
            fetched = await asyncio.gather(
                *[self._fetch_reservations(prop) for prop in self.properties], return_exceptions=True)
        else:
            fetched = [[] for _ in self.properties]
        self._res_by_prop = {prop[CONF_PROP_ID]: list(r) for prop, r in zip(self.properties, fetched, strict=True) if isinstance(r, list)}
        for prop, result in zip(self.properties, fetched, strict=True):
            state = PropertyState(prop[CONF_PROP_ID], prop[CONF_PROP_NAME])
            data[state.property_id] = state
            if isinstance(result, (UpdateFailed, HomeAssistantError)):
                # Flux KO : on NE touche PAS aux codes (un flux vide supprimerait tout)
                state.last_error = str(result)
                self._raise_issue(
                    f"calendar_{state.property_id}", "calendar_unreachable", {"property": state.name},
                    {"entry_id": self.entry.entry_id, "property_id": state.property_id})
                if self.data and state.property_id in self.data:
                    state.reservations = self.data[state.property_id].reservations
                self._reraise_persistent(prop, state)
                continue
            if isinstance(result, BaseException):
                raise result
            state.reservations = result
            try:
                await self._sync_property(now, prop, state, apply=apply)
            except NukiApiAuthError as err:
                raise ConfigEntryAuthFailed(translation_domain=DOMAIN, translation_key="auth_failed") from err
            except NukiApiConnectionError as err:
                if not self.data:
                    raise UpdateFailed(translation_domain=DOMAIN, translation_key="unreachable") from err
                state.last_error = "unreachable"
                _LOGGER.warning("Nuki Web unreachable for %s", state.name)
            except NukiApiRateLimitError:
                state.last_error = "rate_limited"
                _LOGGER.warning("Nuki rate limit reached, retrying on the next cycle")
            except NukiApiError as err:
                state.last_error = f"nuki_{err.status}"
                _LOGGER.warning("Nuki API error (%s) for %s", err.status, state.name)
        if apply:
            await self._refresh_users(now, data)
            self._refresh_invalid_issues(now)
            self._prune_fired(data)
            self._prune_arrivals(now)
            self._clear_stale_issues()
            await self._save()
        for st in data.values():
            st.real_arrivals = self._arrivals_of(st.property_id)
        self.last_sync = dt_util.utcnow()
        return data

    def users_view(self) -> list[dict[str, Any]]:
        """Utilisateurs du compte Nuki Web : nom (local, selon l'option), e-mail masqué, accès liés."""
        links = [x for lst in self._auth_links.values() for x in lst]
        return summarize_users(self._users_raw, links, show_names=self.show_auth_names)

    async def _refresh_users(self, now: datetime, data: dict[str, PropertyState]) -> None:
        """Utilisateurs du compte Nuki Web (au plus 1 appel/h) ; absence de portée = liste vide, sans erreur."""
        if self._users_at and now - self._users_at < timedelta(minutes=ACCOUNT_USERS_REFRESH_MINUTES):
            return
        error: str | None = None
        try:
            users = await self.api.async_get_account_users()
        except NukiApiForbiddenError:
            error = "forbidden"  # jeton sans la portée « compte » : liste vide, signalée (et non effacée juste après)
            users = []
        except NukiApiAuthError:
            raise
        except NukiApiError as err:
            self.users_error = f"nuki_{err.status}"
            return
        self._users_at = now
        self.users_error = error
        self._users_raw = users

    def _arrivals_of(self, property_id: str) -> dict[str, str]:
        prefix = f"{property_id}:"
        return {k[len(prefix):]: v for k, v in self._stored.get("real_arrivals", {}).items() if k.startswith(prefix)}

    def _prune_arrivals(self, now: datetime) -> None:
        cutoff = (now - timedelta(days=120)).isoformat()
        arrivals = self._stored.setdefault("real_arrivals", {})
        for k in [k for k, v in arrivals.items() if v < cutoff]:
            arrivals.pop(k, None)

    async def async_note_arrival(self, property_id: str, key: str, when: datetime, *, silent: bool = False) -> None:
        """Enregistre l'arrivée réelle d'un séjour (première ouverture par le code du séjour)."""
        store_key = f"{property_id}:{key}"
        arrivals = self._stored.setdefault("real_arrivals", {})
        if store_key in arrivals:
            return
        arrivals[store_key] = when.isoformat()
        await self._save()
        state = (self.data or {}).get(property_id)
        if state is not None:
            state.real_arrivals[key] = when.isoformat()
            if not silent:
                res = next((r for r in state.reservations if reservation_key(property_id, r.uid) == key), None)
                self.hass.bus.async_fire(EVENT_GUEST_ARRIVED, {
                    "property_id": property_id, "property_name": state.name, "reservation_key": key,
                    "arrived": when.isoformat(),
                    "start": res.start.isoformat() if res else None, "end": res.end.isoformat() if res else None,
                    "location": self.location_of(self.prop_by_id(property_id)),
                })
                self._notify(tr(self.lang, "real_arrival", name=state.name))
            self.async_update_listeners()

    def real_arrival(self, property_id: str, key: str) -> str | None:
        result: str | None = self._stored.get("real_arrivals", {}).get(f"{property_id}:{key}")
        return result

    def checked_out_of(self, property_id: str) -> dict[str, str]:
        """Départs anticipés d'un logement : clé de réservation -> date ISO (mémorisés, survivent au redémarrage)."""
        prefix = f"{property_id}:"
        return {k[len(prefix):]: str(v.get("at")) for k, v in self._stored.get("checked_out", {}).items()
                if k.startswith(prefix) and isinstance(v, dict)}

    def stay_state_of(self, property_id: str) -> dict[str, Any]:
        """État du séjour (capteur) : aucun nom, aucun e-mail, aucun code."""
        prop = self.prop_by_id(property_id)
        state = (self.data or {}).get(property_id)
        reservations = state.reservations if state else []
        windows = code_windows(reservations, self._settings(prop)) if prop else {}
        return stay_state(dt_util.utcnow(), reservations, property_id, windows=windows,
                          arrivals=self._arrivals_of(property_id), checked_out=self.checked_out_of(property_id))

    def get_cursor(self, lock_id: str) -> dict[str, Any] | None:
        result: dict[str, Any] | None = self._stored.setdefault("log_cursors", {}).get(lock_id)
        return result

    async def async_set_cursor(self, lock_id: str, cursor: dict[str, Any]) -> None:
        self._stored.setdefault("log_cursors", {})[lock_id] = cursor
        await self._save()

    def _pending_key(self, lock: str, name: str) -> str:
        return f"{lock}:{name}"

    async def async_create_or_pending(self, lock: str, name: str, create: Awaitable[None]) -> bool:
        """Envoie une création de code ; ``False`` si son issue est inconnue (jamais rejouée à l'aveugle).

        Après une erreur ambiguë (délai, réseau, 5xx) introuvable à la relecture, le code est marqué « en attente »
        (``pending``, 10 min) : les cycles suivants ne le recréent pas tant qu'il peut encore apparaître chez Nuki ;
        s'il apparaît, il est retrouvé par son nom ; sinon il est recréé une fois le délai passé.
        """
        try:
            await create
        except NukiApiCreateUncertainError as err:
            self._stored.setdefault("pending", {})[self._pending_key(lock, name)] = dt_util.utcnow().timestamp()
            await self._save()
            _LOGGER.warning("Keypad code creation on lock …%s: outcome unknown (%s); not sent again, checked at the next sync",
                            str(lock)[-4:], err.status or "timeout")
            return False
        return True

    def _prune_pending(self, now: datetime) -> None:
        pending = self._stored.setdefault("pending", {})
        cutoff = now.timestamp() - PENDING_TTL_SECONDS
        stale = [k for k, ts in pending.items() if not isinstance(ts, (int, float)) or ts < cutoff]
        for k in stale:
            pending.pop(k, None)

    async def _sync_property(
        self, now: datetime, prop: dict[str, Any], state: PropertyState, *, apply: bool = True,
    ) -> None:
        settings = self._settings(prop)
        locks = [str(x) for x in prop.get(CONF_LOCKS, [])]
        self._prune_pending(now)
        if apply:
            self._windows.update(await self._profile_windows(now, prop, state.reservations))
        auths_by_lock = await self._fetch_auths(locks)
        used = set()
        for auths in auths_by_lock.values():
            used |= used_keypad_codes(auths)
        await tempcodes_ha.async_check_sync(self, prop, auths_by_lock)  # codes temporaires fantômes (lecture seule)
        missing_protected: list[str] = []
        for lock, auths in auths_by_lock.items():
            self._reconcile_delete_failures(lock, auths, state)
            if not apply:
                state.keypad_counts[lock] = len(keypad_auths(auths))
                continue
            try:
                lock_info = await self.api.async_get_smartlock(lock)
            except NukiApiError:
                lock_info = {}
            if lock_info and lock_info.get("type") is not None:
                self.lock_types[lock] = lock_info.get("type")
            if lock_info and not is_keypad_paired(lock_info):
                self._raise_issue(f"nokeypad_{lock}", "no_keypad", {"property": state.name, "lock": lock[-4:]})
            lim = self.code_limits(lock)
            plan = build_plan(now, state.reservations, auths, replace(settings, soft_limit=lim.soft),
                              checked_out=set(self.checked_out_of(state.property_id)))
            plan.deletes = drop_protected(plan.deletes, protected_ids(self.adoptions))  # une autorisation adoptée n'est jamais supprimée
            # Réservation disparue du flux : suppression seulement après N synchronisations réussies consécutives,
            # jamais pendant un séjour en cours ou imminent (problème dans Réparations à la place).
            counters = self._stored.setdefault("missing", {}).setdefault(f"{state.property_id}|{lock}", {})
            hold = hold_missing(plan, auths, now, counters, threshold=self.missing_syncs, force=self._only_deletes)
            if hold.held:
                _LOGGER.info(
                    "%s reservation(s) missing from the feed of %s: codes kept until %s consecutive syncs confirm it",
                    len(hold.held), state.name, self.missing_syncs)
            missing_protected += [str((find_auth(auths, auth_id=d.auth_id) or {}).get("name") or "") for d in hold.protected]
            rebalance_creates(plan, len(hold.held) + len(hold.protected), lim.soft)
            # Évite un doublon si un PUT 204 n'est pas encore visible (~16 s observés)
            pending = self._stored.setdefault("pending", {})
            plan.creates = [c for c in plan.creates if self._pending_key(lock, c.name) not in pending]
            managed_total = sum(1 for a in keypad_auths(auths) if parse_managed_name(settings.prefix, a.get("name")))
            if limit_destructive(plan, managed_total):
                self._raise_issue(f"guard_{state.property_id}", "mass_delete_blocked", {"property": state.name})
            if self._only_deletes:
                plan.creates.clear()
                plan.updates.clear()
            state.pending_guard += len(plan.blocked_by_guard)
            if len(keypad_auths(auths)) >= lim.warn:
                self._raise_issue(
                    f"nearlimit_{lock}", "code_limit_near",
                    {"property": state.name, "lock": lock[-4:], "count": str(len(keypad_auths(auths))), "limit": str(lim.limit)},
                )
            if plan.blocked_by_guard:
                self._raise_issue(
                    f"limit_{lock}", "code_limit",
                    {"property": state.name, "lock": lock[-4:], "count": str(len(keypad_auths(auths))), "limit": str(lim.limit)},
                )
            await self._execute(lock, settings, state, plan, used, auths)
            state.keypad_counts[lock] = plan.keypad_count_after
            if plan.creates or plan.updates or plan.deletes:
                await asyncio.sleep(API_PAUSE)
                auths_by_lock[lock] = await self.api.async_get_auths(lock)  # état après écritures
        if apply:
            protected_store = self._stored.setdefault("missing_protected", {})
            if missing_protected:
                protected_store[state.property_id] = sorted({n for n in missing_protected if n})
            else:
                protected_store.pop(state.property_id, None)
            self._raise_missing_protected(prop, state)
            await tempcodes_ha.async_sweep_orphans(self, prop, auths_by_lock)
            await self._sync_profiles(now, prop, state, auths_by_lock, used)
            await housekeeping_ha.async_sync(self, now, prop, state, auths_by_lock, used)
        else:
            devices = set(self.profile_devices(prop))
            state.profiles = self._profile_view(now, prop, {k: v for k, v in auths_by_lock.items() if k in devices})
        self._index_auths(state, settings, auths_by_lock, now)

    def _index_auths(self, state: PropertyState, settings: Settings, auths_by_lock: dict[str, list[dict[str, Any]]], now: datetime) -> None:
        """Résumés sans PIN, index des types et état du code de chaque séjour."""
        pending = self._stored.setdefault("pending", {})
        for lock, auths in auths_by_lock.items():
            for listed in {str(a.get("name")) for a in auths if a.get("name")}:
                pending.pop(self._pending_key(lock, listed), None)  # création en attente désormais visible chez Nuki
            state.auth_summaries[lock] = summarize_auths(auths, settings.prefix, show_names=self.show_auth_names, now=now)
            self.auth_index[lock] = {
                str(a["id"]): {"type": a.get("type"), "name": a.get("name"),
                               "lastActiveDate": a.get("lastActiveDate"), "lockCount": a.get("lockCount"),
                               "enabled": a.get("enabled")}
                for a in auths if a.get("id")
            }
            self._auth_links[lock] = [{"accountUserId": a["accountUserId"]} for a in auths if a.get("accountUserId") is not None]
            self._track_unmanaged(lock, auths)
            self._track_fobs(lock, auths)
            self._track_imported(lock, auths)
        windows = code_windows(state.reservations, settings)
        checked = self.checked_out_of(settings.property_id)
        for res in state.reservations:
            key = reservation_key(settings.property_id, res.uid)
            if key in checked:  # départ anticipé : le code est supprimé, jamais recréé
                state.code_status[key] = "deleted"
                continue
            name = managed_name(settings.prefix, key)
            found = []
            for lock, auths in auths_by_lock.items():
                present = {str(a.get("name")) for a in keypad_auths(auths)}
                pend = {k.split(":", 1)[1] for k in pending if k.startswith(f"{lock}:")}
                found.append(code_status(now, res, settings, present, pend, name, windows.get(key)))
            for wanted in ("pending", "active", "planned", "deleted"):
                if wanted in found:
                    state.code_status[key] = wanted
                    break

    async def _execute(
        self, lock: str, s: Settings, state: PropertyState, plan: Plan, used: set[int | str], auths: list[dict[str, Any]] | None = None,
    ) -> None:
        for d in plan.deletes:
            if not await self.async_delete_verified(lock, d.auth_id):
                continue  # suppression pas (encore) effective chez Nuki : nouvel essai plus tard (backoff)
            for counters in self._stored.get("missing", {}).values():
                counters.pop(d.auth_id, None)
            self._stored["codes"].pop(f"{s.property_id}:{d.key}", None)
            self._stored.setdefault("pending", {}).pop(self._pending_key(lock, managed_name(s.prefix, d.key) if d.key else ""), None)
            await asyncio.sleep(API_PAUSE)
        for u in plan.updates:
            await self.api.async_update_auth_dates(
                lock, u.auth_id, allowed_from=to_nuki_date(u.allowed_from), allowed_until=to_nuki_date(u.allowed_until),
                current=find_auth(auths or [], auth_id=u.auth_id),
            )
            await asyncio.sleep(API_PAUSE)
        for c in plan.creates:
            skey = f"{s.property_id}:{c.key}"
            code = self._stored["codes"].get(skey)
            if code is None:
                code = generate_code(used)
                self._stored["codes"][skey] = code  # persistant AVANT l'appel API
                await self._save()
            used.add(code)
            if not await self.async_create_or_pending(lock, c.name, self.api.async_create_keypad_code(
                lock, name=c.name, code=code,
                allowed_from=to_nuki_date(c.allowed_from), allowed_until=to_nuki_date(c.allowed_until),
            )):
                continue
            appeared = await self.api.async_wait_for_auth(
                lock, name=c.name, present=True,
                timeout=AUTH_PROPAGATION_TIMEOUT, interval=AUTH_PROPAGATION_INTERVAL,
            )
            if appeared is None:
                # PUT 204 reçu mais pas encore listé : ne pas recréer au cycle suivant
                self._stored.setdefault("pending", {})[self._pending_key(lock, c.name)] = dt_util.utcnow().timestamp()
                _LOGGER.warning("Creation accepted (204) but not yet visible after %s s", AUTH_PROPAGATION_TIMEOUT)
            else:
                self._stored.setdefault("pending", {}).pop(self._pending_key(lock, c.name), None)
            self.hass.bus.async_fire(EVENT_CODE_CREATED, {
                "property_id": s.property_id, "property_name": state.name, "kind": "guest", "key": c.key,
                "reservation_key": c.key, "valid_from": c.allowed_from.isoformat(), "valid_until": c.allowed_until.isoformat(),
                "location": self.location_of(self.prop_by_id(s.property_id)),
            })
            self._notify(tr(self.lang, "code_created", name=state.name, date=short_date(self.lang, c.allowed_from)))
            await asyncio.sleep(API_PAUSE)

    # ------------------------------------------------------------ profils d'accès
    async def _profile_windows(
        self, now: datetime, prop: dict[str, Any], reservations: list[Reservation] | None = None,
    ) -> dict[str, tuple[datetime, datetime] | None]:
        """Fenêtre (en cours ou prochaine) des profils pilotés par un calendrier ou par le ménage entre séjours."""
        out: dict[str, tuple[datetime, datetime] | None] = {}
        tz = dt_util.get_default_time_zone()
        ts = parse_turnover(prop.get(CONF_TURNOVER))
        self._turnover[prop[CONF_PROP_ID]] = turnover_windows(reservations or [], ts, tz) if ts.enabled and ts.profile_id else []
        for p in self.profiles_of(prop):
            if p.turnover:
                out[p.id] = turnover_current(reservations or [], ts, tz, now)
                continue
            if not p.calendar_entity:
                continue
            try:
                resp = await self.hass.services.async_call(
                    "calendar", "get_events",
                    {"entity_id": p.calendar_entity, "start_date_time": now - timedelta(days=1),
                     "end_date_time": now + timedelta(days=60)},
                    blocking=True, return_response=True,
                )
            except HomeAssistantError:
                # Calendrier injoignable : on garde la dernière fenêtre connue (un code fixe n'est jamais désactivé « au cas où »).
                if not p.keeps_code:
                    out[p.id] = None
                continue
            best: tuple[datetime, datetime] | None = None
            for ev in as_list(as_dict(as_dict(resp).get(p.calendar_entity)).get("events")):
                if not title_matches(p.title_filter, ev.get("summary")):
                    continue  # un autre profil (ou personne) : l'événement ne concerne pas ce profil
                s_raw, e_raw = str(ev["start"]), str(ev["end"])
                s_dt = dt_util.parse_datetime(s_raw)
                e_dt = dt_util.parse_datetime(e_raw)
                if s_dt is None or e_dt is None:  # jour entier : toute la journée, fin exclusive
                    d1, d2 = dt_util.parse_date(s_raw), dt_util.parse_date(e_raw)
                    if d1 is None or d2 is None:
                        continue
                    s_dt = datetime.combine(d1, time(0, 0), tz)
                    e_dt = datetime.combine(d2 - timedelta(days=1), time(23, 59), tz)
                if e_dt > now and (best is None or s_dt < best[0]):
                    best = (s_dt, e_dt)
            out[p.id] = best
        return out

    async def _sync_profiles(
        self, now: datetime, prop: dict[str, Any], state: PropertyState,
        auths_by_lock: dict[str, list[dict[str, Any]]], used: set[Any],
    ) -> None:
        settings = self._settings(prop)
        tz = dt_util.get_default_time_zone()
        slots = self.slots_of(prop)
        known = self.all_slot_keys()
        own = {sl.key for sl in slots}
        devices = set(self.profile_devices(prop))
        for lock, auths in list(auths_by_lock.items()):
            # Appareil exclu pour les profils de ce logement : ses codes de profils y sont retirés
            included = lock in devices
            plan = plan_profiles(
                now, slots if included else [], auths, prefix=settings.prefix, tz=tz, soft_limit=self.code_limits(lock).soft,
                known_keys=known if included else known - own, create_days=settings.create_days_before, windows=self._windows,
            )
            plan.deletes = drop_protected(plan.deletes, protected_ids(self.adoptions))  # une autorisation adoptée n'est jamais supprimée
            pending = self._stored.setdefault("pending", {})
            plan.creates = [c for c in plan.creates if self._pending_key(lock, c.want.name) not in pending]
            if self._only_deletes:
                plan.creates.clear()
                plan.updates.clear()
            if plan.blocked:
                self._raise_issue(
                    f"limit_{lock}", "code_limit",
                    {"property": state.name, "lock": lock[-4:], "count": str(len(keypad_auths(auths))), "limit": str(self.code_limits(lock).limit)},
                )
            if not (plan.creates or plan.updates or plan.deletes):
                continue
            await self._execute_profiles(lock, prop, state, plan, used, auths_by_lock)
            await asyncio.sleep(API_PAUSE)
            auths_by_lock[lock] = await self.api.async_get_auths(lock)
            state.keypad_counts[lock] = len(keypad_auths(auths_by_lock[lock]))
        state.profiles = self._profile_view(now, prop, {k: v for k, v in auths_by_lock.items() if k in devices})

    @staticmethod
    def _codes_of_others(auths_by_lock: dict[str, list[dict[str, Any]]], name: str) -> set[Any]:
        """Codes Keypad portés par d'autres autorisations que ``name`` (sur toutes les serrures connues)."""
        taken: set[Any] = set()
        for auths in auths_by_lock.values():
            taken |= used_keypad_codes([a for a in keypad_auths(auths) if a.get("name") != name])
        return taken

    async def _put_profile_code(self, lock: str, c: Any, code: int) -> bool:
        w = c.want
        return await self.async_create_or_pending(lock, w.name, self.api.async_create_keypad_code(
            lock, name=w.name, code=code,
            allowed_from=to_nuki_date(w.frm) if w.frm else None,
            allowed_until=to_nuki_date(w.until) if w.until else None,
            allowed_weekdays=w.weekdays, allowed_from_time=w.time_from, allowed_until_time=w.time_until,
        ))

    async def _execute_profiles(
        self, lock: str, prop: dict[str, Any], state: PropertyState, plan: Any, used: set[Any],
        auths_by_lock: dict[str, list[dict[str, Any]]] | None = None,
    ) -> None:
        pid = state.property_id
        not_deleted: set[str] = set()
        for d in plan.deletes:
            if not await self.async_delete_verified(lock, d.auth_id):
                not_deleted.add(d.key)  # toujours chez Nuki : pas de recréation sous le même nom (doublon)
                continue
            if d.reason != "rebuild":  # « rebuild » garde le même code
                self._stored["codes"].pop(f"{pid}:{d.key}", None)
            await asyncio.sleep(API_PAUSE)
        current_auths = (auths_by_lock or {}).get(lock) or []
        for u in plan.updates:
            await self.api.async_update_auth(lock, u.auth_id, u.payload, current=find_auth(current_auths, auth_id=u.auth_id))
            await asyncio.sleep(API_PAUSE)
        for c in plan.creates:
            if c.key in not_deleted:
                continue
            skey = f"{pid}:{c.key}"
            code = self._stored["codes"].get(skey)
            w = c.want
            reused = code is not None
            if reused:
                # Code gardé (profil à code fixe, ou reconstruction) : on le réutilise s'il est encore valable et libre chez Nuki.
                taken = self._codes_of_others(auths_by_lock, w.name) if auths_by_lock is not None else set()
                if not is_valid_code(code) or str(code) in {str(x) for x in taken}:
                    _LOGGER.warning(
                        "Profile %s: the kept Keypad code cannot be reused (invalid or already used by another authorization); "
                        "a new code is generated", c.profile_id or c.key)
                    code, reused = None, False
            if code is None:
                code = generate_code(used)
                self._stored["codes"][skey] = code  # persistant AVANT l'appel API
                await self._save()
            used.add(code)
            try:
                sent = await self._put_profile_code(lock, c, code)
            except NukiApiError as err:
                if not reused or err.status not in (400, 409, 422):
                    raise
                _LOGGER.warning(
                    "Profile %s: Nuki refused the kept Keypad code (HTTP %s); a new code is generated", c.profile_id or c.key, err.status)
                code = generate_code(used)
                self._stored["codes"][skey] = code
                await self._save()
                used.add(code)
                sent = await self._put_profile_code(lock, c, code)
            else:
                if reused and sent:
                    _LOGGER.info("Profile %s: Keypad code created with its kept code (same code as before)", c.profile_id or c.key)
            if not sent:
                continue  # issue inconnue : en attente, vérifiée au prochain cycle (jamais renvoyée à l'aveugle)
            appeared = await self.api.async_wait_for_auth(
                lock, name=w.name, present=True, timeout=AUTH_PROPAGATION_TIMEOUT, interval=AUTH_PROPAGATION_INTERVAL)
            pending = self._stored.setdefault("pending", {})
            if appeared is None:
                pending[self._pending_key(lock, w.name)] = dt_util.utcnow().timestamp()
            else:
                pending.pop(self._pending_key(lock, w.name), None)
            self.hass.bus.async_fire(EVENT_CODE_CREATED, {
                "property_id": pid, "property_name": state.name, "kind": c.kind, "key": c.key,
                "profile_id": c.profile_id, "member": c.person, "member_name": self.person_name(c.person),
                "turnover": bool(getattr(c, "profile_id", None) and any(
                    p.turnover and p.id == c.profile_id for p in self.profiles_of(prop))),
                "valid_from": w.frm.isoformat() if w.frm else None, "valid_until": w.until.isoformat() if w.until else None,
                "location": self.location_of(prop),
            })
            await asyncio.sleep(API_PAUSE)

    def _profile_view(self, now: datetime, prop: dict[str, Any], auths_by_lock: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
        """Vue exposable des profils : statut agrégé, dernier passage, membres (aucun code, aucun nom Nuki)."""
        tz = dt_util.get_default_time_zone()
        settings = self._settings(prop)
        pid = prop[CONF_PROP_ID]
        pending = self._stored.get("pending", {})
        last = self._stored.get("profile_last", {})
        out: list[dict[str, Any]] = []
        raw_enabled = {p.id: p.enabled for p in self.profiles_of(prop, effective=False)}
        held = vacation_ha.suspended_profiles(self, pid)
        for p in self.profiles_of(prop):
            window = self._windows.get(p.id) if p.calendar_driven else None
            members: list[dict[str, Any]] = []
            statuses: list[str] = []
            for slot in expand(p):
                name = desired(p, settings.prefix, tz, window, slot.key).name
                per_lock = []
                for lock, auths in auths_by_lock.items():
                    found = next((a for a in keypad_auths(auths) if a.get("name") == name), None)
                    present = found is not None or f"{lock}:{name}" in pending
                    disabled = found is not None and not bool(found.get("enabled", True))
                    per_lock.append(display_status(
                        now, p, tz, present=present, disabled=disabled, window=window, create_days=settings.create_days_before))
                st = "pending" if "pending" in per_lock else (per_lock[0] if per_lock else "scheduled")
                statuses.append(st)
                members.append({
                    "key": slot.key, "entity": slot.person, "name": self.person_name(slot.person) if slot.person else None,
                    "status": st, "last_pass": last.get(f"{pid}:{slot.key}"),
                })
            agg = "pending" if "pending" in statuses else (statuses[0] if statuses else "scheduled")
            passes = [m["last_pass"] for m in members if m["last_pass"]]
            out.append({
                "id": p.id, "kind": p.kind, "label": p.label, "enabled": raw_enabled.get(p.id, p.enabled), "status": agg,
                "vacation": p.id in held,
                "weekdays": list(p.weekdays), "time_from": profile_to_dict(p)["time_from"], "time_until": profile_to_dict(p)["time_until"],
                "date_from": p.date_from.isoformat() if p.date_from else None, "date_to": p.date_to.isoformat() if p.date_to else None,
                "calendar_entity": p.calendar_entity, "notify": p.notify, "notify_member": p.notify_member,
                "turnover": p.turnover, "keep_code": p.keeps_code, "title_filter": p.title_filter,
                "window": [window[0].isoformat(), window[1].isoformat()] if window else None,
                "members": members if p.members else [], "last_pass": max(passes) if passes else None,
            })
        return out

    async def async_note_profile_pass(self, lock_id: str, ev: Any, *, silent: bool) -> None:
        """Enregistre un passage d'un code de profil (dernier passage, historique, événement, notifications)."""
        if not (ev.profile_key and ev.category in ("lock", "opener") and ev.success and ev.trigger == "keypad" and ev.action in _UNLOCK_ACTIONS):
            return
        if ev.profile_key in tempcodes_ha.records(self):  # code temporaire : premier passage (jamais un profil)
            await tempcodes_ha.async_note_use(self, ev.profile_key, ev.date)
            return
        for prop in self.properties_of_lock(lock_id):
            slot = next((s for s in self.slots_of(prop) if s.key == ev.profile_key), None)
            if slot is None:
                continue
            pid = prop[CONF_PROP_ID]
            skey = f"{pid}:{slot.key}"
            when = ev.date.isoformat()
            last = self._stored.setdefault("profile_last", {})
            if last.get(skey) and last[skey] >= when:
                return
            last[skey] = when
            if self.residence_type(prop) == RESIDENCE_PRIMARY:
                await children_ha.async_pass(self, prop, slot.person, ev.date, "fingerprint" if ev.source == "fingerprint" else "keypad_code")
            hist = self._stored.setdefault("profile_history", [])
            outside = note_pass(self, prop, slot.profile, ev.date, self.person_name(slot.person) or slot.profile.label) \
                if self.residence_type(prop) == RESIDENCE_PRIMARY and not silent else False
            hist.append({
                "date": when, "property_id": pid, "profile_id": slot.profile.id, "key": slot.key, "outside": outside,
                "kind": slot.profile.kind, "member": slot.person, "action": ev.action,
                "method": "fingerprint" if ev.source == "fingerprint" else "keypad_code",
                "source": ev.source, "actor_type": ev.actor_type, "turnover": slot.profile.turnover,
            })
            del hist[:-PROFILE_HISTORY_MAX]
            await self._save()
            state = (self.data or {}).get(pid)
            if state is not None:
                for view in state.profiles:
                    if view["id"] == slot.profile.id:
                        view["last_pass"] = when
                        for m in view["members"]:
                            if m["key"] == slot.key:
                                m["last_pass"] = when
            self.async_update_listeners()
            if silent:
                return
            who = self.person_name(slot.person) or slot.profile.label  # local uniquement
            self.hass.bus.async_fire(EVENT_PROFILE_ACCESS, {
                "property_id": pid, "property_name": prop[CONF_PROP_NAME], "profile_id": slot.profile.id,
                "kind": slot.profile.kind, "label": slot.profile.label, "member": slot.person, "member_name": self.person_name(slot.person),
                "date": when, "action": ev.action, "method": "fingerprint" if ev.source == "fingerprint" else "keypad_code",
                "source": ev.source, "location": self.location_of(prop), "turnover": slot.profile.turnover,
                "outside_slot": outside,
            })
            if slot.profile.notify:
                self._notify(tr(self.lang, "profile_pass", who=who, time=f"{dt_util.as_local(ev.date):%H:%M}", name=prop[CONF_PROP_NAME]))
            if slot.profile.notify_member and slot.person and (svc := self.mobile_notify_service(slot.person)):
                self._notify_service(svc, tr(self.lang, "profile_pass_member", name=prop[CONF_PROP_NAME], time=f"{dt_util.as_local(ev.date):%H:%M}"))
            return

    def profile_history(self, property_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        """Historique local (plus récent d'abord) avec libellés résolus localement."""
        out = []
        for h in reversed(self._stored.get("profile_history", [])):
            if property_id and h["property_id"] != property_id:
                continue
            prop = self.prop_by_id(h["property_id"])
            prof = next((p for p in self.profiles_of(prop) if p.id == h["profile_id"]), None) if prop else None
            out.append({**h, "label": prof.label if prof else None, "member_name": self.person_name(h.get("member")), "property_name": prop[CONF_PROP_NAME] if prop else None})
            if len(out) >= limit:
                break
        return out


    # ------------------------------------------------------------ profils importés (autorisations existantes)
    @property
    def adoptions(self) -> dict[str, Any]:
        """Adoptions locales : id d'autorisation -> {kind, person, property_id}. Jamais envoyées à Nuki."""
        result: dict[str, Any] = self._stored.setdefault("adoptions", {})
        return result

    def _imported_stats(self) -> dict[str, dict[str, Any]]:
        stats: dict[str, dict[str, Any]] = {}
        for aid, last in (self._stored.get("imported_last") or {}).items():
            stats[aid] = {"last_pass": last}
        counts: dict[str, int] = {}
        for h in self._stored.get("imported_history", []):
            counts[h["auth_id"]] = counts.get(h["auth_id"], 0) + 1
        for aid, n in counts.items():
            stats.setdefault(aid, {})["passes"] = n
        return stats

    def imported_view(self, property_id: str, *, lock_id: str | None = None) -> list[dict[str, Any]]:
        """Autorisations existantes d'un logement, présentées comme des profils (noms : option « afficher les noms »)."""
        if not self.show_imported:
            return []
        state = (self.data or {}).get(property_id)
        if state is None:
            return []
        items = {lk: s.get("items") or [] for lk, s in state.auth_summaries.items() if lock_id in (None, lk)}
        rows = build_imported(items, self.adoptions, stats=self._imported_stats())
        for r in rows:
            r["person_name"] = self.person_name(r["person"])
            r["name_hidden"] = not r["named"] and bool(self.auth_index.get(r["lock_id"], {}).get(r["auth_id"], {}).get("name"))
        return rows

    def _auth_meta(self, auth_id: str) -> tuple[str, dict[str, Any]] | None:
        for lock, idx in self.auth_index.items():
            if auth_id in idx:
                return lock, idx[auth_id]
        return None

    async def async_adopt(self, auth_id: str, kind: str | None, person: str | None, property_id: str | None = None) -> None:
        """Rattache (ou libère) une autorisation existante à un type de profil / une personne HA, en local seulement."""
        auth_id = auth_id_of(str(auth_id))
        meta = self._auth_meta(auth_id)
        if meta is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_auth")
        if parse_managed_name(self.prefix, meta[1].get("name")) is not None and meta[1].get("type") == 13:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="invalid_input",
                                     translation_placeholders={"reason": "managed code"})
        if property_id and self.prop_by_id(property_id) is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
        if person and self.hass.states.get(person) is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="invalid_input",
                                     translation_placeholders={"reason": "unknown person"})
        try:
            rec = normalize_adoption(kind, person, property_id, PROFILE_KINDS)
        except AuthzError as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="invalid_input",
                                     translation_placeholders={"reason": str(err)}) from err
        if rec is None:
            self.adoptions.pop(auth_id, None)
        else:
            self.adoptions[auth_id] = rec
        await self._save()
        self.async_update_listeners()

    def _track_imported(self, lock_id: str, auths: list[dict[str, Any]]) -> None:
        """Passages des autorisations existantes (code Keypad/empreinte, appli, badge) via ``lastActiveDate``."""
        store = self._stored.setdefault("imported_seen", {})
        previous = dict(store.get(lock_id) or {})
        uses, current, first = imported_uses(previous, auths, lambda a: is_managed(self.prefix, a))
        store[lock_id] = current
        for aid, last in current.items():
            if first:
                self._stored.setdefault("imported_last", {}).setdefault(aid, last)
        for a in uses:
            self._record_imported(lock_id, str(a["id"]), a.get("lastActiveDate"), "unlock",
                                  {13: "keypad_code", 0: "app", 5: "badge"}.get(a.get("type", -1), "unknown"))

    def _record_imported(self, lock_id: str, auth_id: str, when: str | None, action: str, method: str) -> None:
        if not when:
            return
        hist = self._stored.setdefault("imported_history", [])
        if is_duplicate(hist, auth_id, when):
            return
        hist.append({"date": when, "lock_id": lock_id, "auth_id": auth_id, "action": action, "method": method})
        del hist[:-IMPORTED_HISTORY_MAX]
        last = self._stored.setdefault("imported_last", {})
        if not last.get(auth_id) or last[auth_id] < when:
            last[auth_id] = when

    async def async_note_imported_log(self, lock_id: str, events: list[Any]) -> None:
        """Rattache les lignes du journal Nuki portant un ``authId`` d'autorisation existante (heure exacte)."""
        index = self.auth_index.get(lock_id) or {}
        changed = False
        for ev in events:
            if not (ev.success and ev.category in ("lock", "opener") and ev.action in _UNLOCK_ACTIONS and ev.auth_id):
                continue
            meta = index.get(ev.auth_id)
            if meta is None or ev.actor_type == "fob" or ev.profile_key or ev.reservation_key:
                continue
            if meta.get("type") == 13 and parse_managed_name(self.prefix, meta.get("name")) is not None:
                continue
            method = "fingerprint" if ev.source == "fingerprint" else {13: "keypad_code", 0: "app", 5: "badge"}.get(meta.get("type", -1), "unknown")
            before = len(self._stored.get("imported_history", []))
            self._record_imported(lock_id, ev.auth_id, ev.date.isoformat(), ev.action, method)
            await self._child_pass_of_adopted(lock_id, ev.auth_id, ev.date, method)
            changed = changed or len(self._stored.get("imported_history", [])) != before
        if changed:
            await self._save()

    async def _child_pass_of_adopted(self, lock_id: str, auth_id: str, when: datetime, method: str) -> None:
        """Passage d'un accès adopté (appli, empreinte, télécommande, badge) rattaché à une personne : retour d'un enfant ?"""
        rec = self.adoptions.get(str(auth_id)) or {}
        person = rec.get("person")
        if not person:
            return
        for prop in self.properties_of_lock(lock_id):
            if self.residence_type(prop) == RESIDENCE_PRIMARY and attached_here(self, prop, rec.get("property_id"), lock_id):
                await children_ha.async_pass(self, prop, person, when, method)

    def _imported_journal(self, property_id: str | None, profile_id: str | None) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for h in reversed(self._stored.get("imported_history", [])):
            props = [p[CONF_PROP_ID] for p in self.properties_of_lock(h["lock_id"])]
            if property_id and property_id not in props:
                continue
            pid = imported_id(h["auth_id"])
            if profile_id and profile_id != pid:
                continue
            meta = (self.auth_index.get(h["lock_id"]) or {}).get(h["auth_id"]) or {}
            adopt = self.adoptions.get(h["auth_id"]) or {}
            label = str(meta["name"])[:64] if self.show_auth_names and meta.get("name") else None
            out.append({
                "date": h["date"], "smartlock_id": h["lock_id"], "property_ids": props, "auth_id": h["auth_id"],
                "channel": "imported", "profile_id": pid, "label": label, "kind": adopt.get("kind"),
                "member": adopt.get("person"), "member_name": self.person_name(adopt.get("person")),
                "action": h.get("action"), "method": h.get("method"),
            })
        return out

    def door_opened_at(self, lock_id: str) -> str | None:
        rec = (self._stored.get("door") or {}).get(str(lock_id)) or {}
        return rec.get("opened_at")

    def fob_link(self, auth_id: str) -> dict[str, Any] | None:
        """Liaison locale d'une télécommande à un profil (jamais envoyée à Nuki)."""
        raw = (self._stored.get("fob_links") or {}).get(str(auth_id))
        if not raw:
            return None
        prop = self.prop_by_id(raw.get("property_id"))
        prof = next((p for p in self.profiles_of(prop) if p.id == raw.get("profile_id")), None) if prop else None
        return {**raw, "label": prof.label if prof else None}

    async def async_link_fob(self, auth_id: str, property_id: str, profile_id: str | None) -> None:
        """Associe (ou détache) une télécommande à un profil, en mémoire locale seulement."""
        auth_id = str(auth_id)
        typ = None
        for idx in self.auth_index.values():
            if auth_id in idx:
                typ = idx[auth_id].get("type")
                break
        if typ is not None and typ != 2:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="invalid_input",
                                     translation_placeholders={"reason": "not a fob"})
        links = self._stored.setdefault("fob_links", {})
        if not profile_id:
            links.pop(auth_id, None)
        else:
            prop = self.prop_by_id(property_id)
            if prop is None:
                raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
            if not any(p.id == profile_id for p in self.profiles_of(prop)):
                raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_profile")
            links[auth_id] = {"property_id": property_id, "profile_id": profile_id}
        await self._save()
        self.async_update_listeners()

    async def async_track_door(self, lock_id: str, snapshot: dict[str, Any], recent: list[Any]) -> None:
        """Suit l'ouverture de la porte : alerte « restée ouverte » et « ouverte alors que verrouillée »."""
        if not snapshot.get("door_sensor_paired"):
            return
        now = dt_util.utcnow()
        store = self._stored.setdefault("door", {})
        rec = dict(store.get(lock_id) or {})
        opened_at = infer_opened_at(snapshot.get("door_state"), now, recent, rec.get("opened_at"))
        if snapshot.get("door_state") != "opened":
            if rec.get("opened_at") or rec.get("left_open_alerted") or rec.get("locked_open_alerted"):
                store[lock_id] = {"opened_at": None, "left_open_alerted": False, "locked_open_alerted": False}
                self._clear_issue_now(f"dooropen_{lock_id}")
                self._clear_issue_now(f"doorlock_{lock_id}")
                await self._save()
                self.async_update_listeners()
            return
        rec["opened_at"] = opened_at.isoformat() if opened_at else now.isoformat()
        props = [p[CONF_PROP_ID] for p in self.properties_of_lock(lock_id)]
        # L'alerte « porte restée ouverte » (délai par maison, rappels, renforcée) est gérée par doorwatch_ha (tick d'une minute).
        if is_locked_open(snapshot.get("lock_state"), snapshot.get("door_state")):
            if not rec.get("locked_open_alerted"):
                rec["locked_open_alerted"] = True
                self.hass.bus.async_fire(EVENT_DOOR_LOCKED_OPEN, {
                    "smartlock_id": lock_id, "properties": props,
                    "lock_state": snapshot.get("lock_state"), "door_state": snapshot.get("door_state"),
                    "opened_at": rec["opened_at"],
                })
                self._raise_issue(
                    f"doorlock_{lock_id}", "door_locked_open",
                    {"lock": lock_id[-4:]},
                )
                self._notify(tr(self.lang, "door_locked_open", lock=lock_id[-4:]))
        else:
            rec["locked_open_alerted"] = False
            self._clear_issue_now(f"doorlock_{lock_id}")
        store[lock_id] = rec
        await self._save()
        self.async_update_listeners()

    async def async_note_door_events(self, lock_id: str, events: list[Any]) -> None:
        """Ajoute les événements de porte du journal Nuki à l'historique local (après le premier cycle)."""
        hist = self._stored.setdefault("door_history", [])
        props = [p[CONF_PROP_ID] for p in self.properties_of_lock(lock_id)]
        changed = False
        for ev in events:
            cat = getattr(ev, "category", None)
            if cat not in ("door", "ring"):
                continue
            item = {
                "date": ev.date.isoformat(), "smartlock_id": lock_id, "property_ids": props,
                "action": ev.action, "channel": cat, "method": cat,
                "actor_type": ev.actor_type, "label": ev.action,
            }
            if cat == "ring":  # Opener : sonnerie (suppression de sonnerie éventuelle)
                item["suppressed"] = bool(getattr(ev, "ring_suppressed", False))
            hist.append(item)
            changed = True
        if not changed:
            return
        del hist[:-DOOR_HISTORY_MAX]
        await self._save()

    def _track_fobs(self, lock_id: str, auths: list[dict[str, Any]]) -> None:
        """Détecte un appui Fob via l'avancement de lastActiveDate (le journal n'a souvent pas d'authId)."""
        store = self._stored.setdefault("fob_last", {})
        previous = dict(store.get(lock_id) or {})
        uses, current, first = fob_uses(previous, auths)
        store[lock_id] = current
        if first or not uses:
            return
        self._emit_fob_uses(lock_id, uses)

    async def async_note_fob_log(self, lock_id: str, events: list[Any]) -> None:
        """Si le journal porte un authId de télécommande, enregistre le passage (rare)."""
        index = self.auth_index.get(lock_id) or {}
        uses: list[dict[str, Any]] = []
        seen: set[str] = set()
        for ev in events:
            if ev.actor_type != "fob" or not ev.success or not ev.auth_id or ev.auth_id in seen:
                continue
            seen.add(ev.auth_id)
            await self._child_pass_of_adopted(lock_id, ev.auth_id, ev.date, "fob")
            meta = index.get(ev.auth_id) or {}
            uses.append({
                "id": ev.auth_id, "type": 2, "name": meta.get("name"),
                "lastActiveDate": ev.date.isoformat(), "lockCount": meta.get("lockCount"),
                "enabled": meta.get("enabled"),
            })
        if uses:
            self._emit_fob_uses(lock_id, uses)
            await self._save()

    def _emit_fob_uses(self, lock_id: str, uses: list[dict[str, Any]]) -> None:
        props = [p[CONF_PROP_ID] for p in self.properties_of_lock(lock_id)]
        hist = self._stored.setdefault("fob_history", [])
        fired = self._stored.setdefault("fob_fired", {})
        for a in uses:
            aid = str(a.get("id"))
            last = a.get("lastActiveDate")
            if last and fired.get(aid) == last:
                continue
            if last:
                fired[aid] = last
            link = self.fob_link(aid)
            payload = {
                "smartlock_id": lock_id, "auth_id": aid, "properties": props,
                "last_active": a.get("lastActiveDate"), "lock_count": a.get("lockCount"),
                "enabled": a.get("enabled"),
                "profile_id": (link or {}).get("profile_id"),
                "property_id": (link or {}).get("property_id"),
            }
            if self.show_auth_names and a.get("name"):
                payload["name"] = str(a["name"])[:64]
            self.hass.bus.async_fire(EVENT_FOB_USED, payload)
            entry = {
                "date": a.get("lastActiveDate") or dt_util.utcnow().isoformat(),
                "smartlock_id": lock_id, "property_ids": props, "property_id": (link or {}).get("property_id"),
                "auth_id": aid, "channel": "fob", "method": "fob", "actor_type": "fob",
                "profile_id": (link or {}).get("profile_id"), "label": (link or {}).get("label"),
                "action": "fob_used",
            }
            if self.show_auth_names and a.get("name"):
                entry["member_name"] = str(a["name"])[:64]
            hist.append(entry)
        del hist[:-FOB_HISTORY_MAX]

    def activity_journal(
        self, property_id: str | None = None, profile_id: str | None = None, limit: int = 50,
        *, include_door: bool = True, include_fob: bool = True, include_imported: bool = False,
    ) -> list[dict[str, Any]]:
        """Historique local fusionné : passages des profils, porte, télécommandes et autorisations importées."""
        items: list[dict[str, Any]] = []
        if include_imported and self.show_imported:
            items += self._imported_journal(property_id, profile_id)
        for h in self.profile_history(property_id, limit=PROFILE_HISTORY_MAX):
            if profile_id and h.get("profile_id") != profile_id:
                continue
            items.append({**h, "channel": h.get("channel") or "profile"})
        if include_door and not profile_id:
            for h in reversed(self._stored.get("door_history", [])):
                ids = h.get("property_ids") or []
                if property_id and property_id not in ids:
                    continue
                items.append(h)
        if include_fob:
            for h in reversed(self._stored.get("fob_history", [])):
                ids = h.get("property_ids") or []
                if property_id and property_id not in ids and h.get("property_id") != property_id:
                    continue
                if profile_id and h.get("profile_id") != profile_id:
                    continue
                items.append(h)
        items.sort(key=lambda e: e.get("date") or "", reverse=True)
        return items[:limit]

    # --- CRUD (options de l'entrée ; rechargement seulement si des entités doivent changer) ---

    async def _write_profiles(self, property_id: str, profiles: list[Profile], *, reload: bool = True) -> None:
        props = []
        for p in self.properties:
            if p[CONF_PROP_ID] == property_id:
                p = {**p, CONF_PROFILES: [profile_to_dict(x) for x in profiles]}
            props.append(p)
        changed = self.hass.config_entries.async_update_entry(
            self.entry, options={**self.entry.options, "properties": props})
        if changed and reload:
            # Pas d'écouteur de mise à jour : le rechargement (nouvelles entités) est demandé explicitement.
            self.hass.config_entries.async_schedule_reload(self.entry.entry_id)
        else:
            await self.async_request_refresh()

    async def async_upsert_profile(self, property_id: str, data: dict[str, Any], profile_id: str | None = None) -> str:
        prop = self.prop_by_id(property_id)
        if prop is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
        profiles = self.profiles_of(prop, effective=False)  # la configuration, sans la suspension du mode vacances
        existing = next((p for p in profiles if p.id == profile_id), None) if profile_id else None
        if profile_id and existing is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="profile_not_found")
        merged = {**(profile_to_dict(existing) if existing else {}), **{k: v for k, v in data.items() if v is not None}}
        new = parse_profile(merged, profile_id=profile_id or new_profile_id())
        reload = existing is None or existing.label != new.label or existing.members != new.members
        await self._write_profiles(
            property_id, [new if p.id == new.id else p for p in profiles] if existing else [*profiles, new], reload=reload)
        return new.id

    async def async_delete_profile(self, property_id: str, profile_id: str) -> None:
        prop = self.prop_by_id(property_id)
        profiles = self.profiles_of(prop, effective=False) if prop else []
        if not any(p.id == profile_id for p in profiles):
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="profile_not_found")
        await self._write_profiles(property_id, [p for p in profiles if p.id != profile_id])

    async def async_set_profile_enabled(self, property_id: str, profile_id: str, enabled: bool) -> None:
        await self.async_upsert_profile(property_id, {"enabled": enabled}, profile_id)

    async def async_extend_profile(self, property_id: str, profile_id: str, days: int) -> str:
        """Prolonge un profil de ``days`` jours (nouvelle date de fin, ISO)."""
        return await async_extend_profile(self, property_id, profile_id, days)

    def household(self, property_id: str) -> dict[str, Any]:
        """Vue « maison principale » : famille, visiteurs par groupe, dernière ouverture (aucun code)."""
        prop = self.prop_by_id(property_id)
        if prop is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
        return household_view(self, prop)

    def access_info(self, property_id: str, *, key: str | None = None, profile_id: str | None = None, person: str | None = None) -> dict[str, Any]:
        """Code (si présent) + adresse + liens pour un message d'accueil. Réservé aux administrateurs."""
        prop = self.prop_by_id(property_id)
        if prop is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
        slot_key, kind = key, "guest"
        if profile_id:
            profile = next((p for p in self.profiles_of(prop) if p.id == profile_id), None)
            if profile is None:
                raise HomeAssistantError(translation_domain=DOMAIN, translation_key="profile_not_found")
            slots = expand(profile)
            slot = next((s for s in slots if s.person == person), slots[0]) if person else slots[0]
            slot_key, kind = slot.key, profile.kind
        info: dict[str, Any] = {
            "property_id": property_id, "property_name": prop[CONF_PROP_NAME], "kind": kind,
            "code": self._stored["codes"].get(f"{property_id}:{slot_key}") if slot_key else None,
            "location": self.location_of(prop),
        }
        state = (self.data or {}).get(property_id)
        res = next((r for r in (state.reservations if state else []) if key and reservation_key(property_id, r.uid) == key), None)
        if res:
            info.update(arrival=res.start.isoformat(), departure=res.end.isoformat())
        return info

    # ------------------------------------------------------------ événements
    def _prune_fired(self, data: dict[str, PropertyState]) -> None:
        keys = {f"{p.property_id}:{reservation_key(p.property_id, r.uid)}" for p in data.values() for r in p.reservations}
        for k in ("arrived", "departed"):
            self._stored[k] = [x for x in self._stored[k] if x in keys]
        cutoff = dt_util.utcnow() - timedelta(days=2)
        checked = self._stored.setdefault("checked_out", {})
        for k in [k for k, v in checked.items() if k not in keys and _ended_before(v, cutoff)]:
            checked.pop(k, None)  # séjour terminé et sorti du calendrier : plus rien à empêcher

    async def _async_tick(self, _now: datetime | None = None) -> None:
        if not self.data:
            return
        now = dt_util.utcnow()
        await async_check_missed(self, now)
        for step in (children_ha.async_check_children, autolock_ha.async_check_autolock, tempcodes_ha.async_sweep,
                     vacation_ha.async_vacation_tick, night_ha.async_night_tick, report_ha.async_report_tick,
                     photos_ha.async_sweep, doorwatch_ha.async_door_tick, housekeeping_ha.async_cleaner_tick):
            try:
                await step(self, now)
            except HomeAssistantError:
                _LOGGER.warning("Home feature step %s failed", step.__name__)
            except NukiApiError:
                _LOGGER.warning("Home feature step %s: Nuki error", step.__name__)
            except Exception:  # noqa: BLE001 : une étape ne doit jamais empêcher les suivantes ni le reste de la minute
                _LOGGER.warning("Home feature step %s failed unexpectedly", step.__name__, exc_info=_LOGGER.isEnabledFor(logging.DEBUG))
        first = not self._stored.get("init")
        changed = first
        for state in self.data.values():
            for res in state.reservations:
                key = f"{state.property_id}:{reservation_key(state.property_id, res.uid)}"
                if key in self._stored.get("checked_out", {}):  # départ anticipé : déjà annoncé, une seule fois
                    continue
                payload = self._stay_payload(state, res)
                if res.start <= now < res.end and key not in self._stored["arrived"]:
                    self._stored["arrived"].append(key)
                    changed = True
                    if not first:  # au 1er démarrage, on n'annonce pas les séjours en cours
                        self.hass.bus.async_fire(EVENT_ARRIVAL, payload)
                        self._notify(tr(self.lang, "arrival", name=state.name))
                if now >= res.end and key in self._stored["arrived"] and key not in self._stored["departed"]:
                    self._stored["departed"].append(key)
                    changed = True
                    self.hass.bus.async_fire(EVENT_DEPARTURE, payload)
                    self._notify(tr(self.lang, "departure", name=state.name))
        self._stored["init"] = True
        if changed:
            await self._save()
            self.async_update_listeners()

    def _stay_payload(self, state: PropertyState, res: Reservation) -> dict[str, Any]:
        """Données des événements d'arrivée / de départ : clé, dates, lieu ; jamais de nom ni de code."""
        return {
            "property_id": state.property_id, "property_name": state.name,
            "reservation_key": reservation_key(state.property_id, res.uid),
            "start": res.start.isoformat(), "end": res.end.isoformat(),
            "nights": max(1, (res.end.date() - res.start.date()).days),
            "location": self.location_of(self.prop_by_id(state.property_id)),
        }

    async def async_early_checkout(self, property_id: str, key: str | None = None) -> dict[str, Any]:
        """Départ anticipé : le code du séjour s'arrête maintenant et le séjour est marqué parti.

        Le départ est mémorisé AVANT les appels à Nuki : le code n'est jamais recréé (même après un redémarrage
        ou une nouvelle lecture du calendrier) et, si la suppression échoue ou n'est pas appliquée, la
        synchronisation suivante la reprend (suppression vérifiée, backoff, réparation). L'événement
        ``nuki_accesxa_departure`` part une seule fois (``early_checkout: true``).
        """
        prop = self.prop_by_id(property_id)
        if prop is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
        if self.residence_type(prop) != RESIDENCE_RENTAL:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="checkout_not_rental")
        state = (self.data or {}).get(property_id)
        now = dt_util.utcnow()
        stays = {reservation_key(property_id, r.uid): r for r in (state.reservations if state else [])}
        checked = self._stored.setdefault("checked_out", {})
        if key is None:
            key = next((k for k, r in sorted(stays.items(), key=lambda kv: kv[1].start)
                        if r.start <= now < r.end and f"{property_id}:{k}" not in checked), None)
        res = stays.get(key) if key else None
        if state is None or key is None or res is None or not res.start <= now < res.end:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="checkout_no_stay")
        skey = f"{property_id}:{key}"
        if skey in checked:  # déjà parti : rien de plus (idempotent)
            return {"reservation_key": key, "checked_out_at": checked[skey].get("at"), "codes_deleted": 0, "codes_pending": 0,
                    "already": True}
        checked[skey] = {"at": now.isoformat(), "end": res.end.isoformat()}
        for lst in ("arrived", "departed"):  # l'arrivée et le départ ne seront plus annoncés par la minuterie
            if skey not in self._stored[lst]:
                self._stored[lst].append(skey)
        await self._save()
        name = managed_name(self.prefix, key)
        deleted = pending = 0
        for lock in [str(x) for x in prop.get(CONF_LOCKS, [])]:
            self._stored.setdefault("pending", {}).pop(self._pending_key(lock, name), None)
            try:
                for a in keypad_auths(await self.api.async_get_auths(lock)):
                    if a.get("name") != name or not a.get("id"):
                        continue
                    if await self.async_delete_verified(lock, str(a["id"])):
                        deleted += 1
                    else:
                        pending += 1
            except NukiApiError as err:
                pending += 1  # repris à la prochaine synchronisation (le code n'est plus attendu)
                _LOGGER.warning("Early checkout on lock …%s: Nuki error %s; the code is removed at the next sync", lock[-4:], err.status)
        self._stored["codes"].pop(skey, None)
        await self._save()
        state.code_status[key] = "deleted"
        self.hass.bus.async_fire(EVENT_DEPARTURE, {**self._stay_payload(state, res), "early_checkout": True,
                                                   "checked_out": now.isoformat()})
        self._notify(tr(self.lang, "departure", name=state.name))
        self.async_update_listeners()
        return {"reservation_key": key, "checked_out_at": now.isoformat(), "codes_deleted": deleted, "codes_pending": pending,
                "already": False}

    # ------------------------------------------------------------ services
    async def async_cleanup_orphans(self) -> None:
        self._only_deletes = True
        try:
            await self.async_refresh()
        finally:
            self._only_deletes = False

    def get_code(self, property_id: str, key: str) -> int | None:
        result: int | None = self._stored["codes"].get(f"{property_id}:{key}")
        return result

    async def async_regenerate(self, property_id: str, key: str) -> None:
        """Supprime le code d'une réservation ; il sera recréé (nouveau code) au refresh."""
        prop = next((p for p in self.properties if p[CONF_PROP_ID] == property_id), None)
        if prop is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_property")
        name = managed_name(self.prefix, key)
        for lock in prop.get(CONF_LOCKS, []):
            for a in keypad_auths(await self.api.async_get_auths(lock)):
                if a.get("name") == name:
                    await self.api.async_delete_auth(lock, str(a["id"]))
                    await self.api.async_wait_for_auth(
                        lock, auth_id=str(a["id"]), present=False,
                        timeout=AUTH_PROPAGATION_TIMEOUT, interval=AUTH_PROPAGATION_INTERVAL,
                    )
            self._stored.setdefault("pending", {}).pop(self._pending_key(str(lock), name), None)
        self._stored["codes"].pop(f"{property_id}:{key}", None)
        await self._save()
        await self.async_refresh()

    async def async_set_auth_enabled(self, lock_id: str, auth_id: str, enabled: bool, *, confirm_unmanaged: bool = False) -> None:
        """Active / désactive une autorisation, avec le garde-fou « non géré ».

        Une autorisation qui n'est pas ``NA-`` exige ``confirm_unmanaged`` **et** l'option
        « gérer les autorisations existantes » ; au plus ``EXISTING_CHANGES_MAX`` modifications par heure.
        """
        auth = await self.api.async_find_auth(lock_id, auth_id=auth_id)
        if auth is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="auth_not_found")
        if not is_managed(self.prefix, auth):
            if not self.manage_existing:
                raise HomeAssistantError(translation_domain=DOMAIN, translation_key="existing_auth_disabled")
            try:
                require_confirmation(self.prefix, auth, confirm_unmanaged)
            except UnmanagedAuthError as err:
                raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unmanaged_auth") from err
            now = dt_util.utcnow()
            self._existing_changes = [t for t in self._existing_changes if (now - t).total_seconds() < EXISTING_CHANGES_WINDOW]
            if len(self._existing_changes) >= EXISTING_CHANGES_MAX:
                raise HomeAssistantError(translation_domain=DOMAIN, translation_key="too_many_changes",
                                         translation_placeholders={"max": str(EXISTING_CHANGES_MAX)})
            self._existing_changes.append(now)
        await self.api.async_update_auth(lock_id, auth_id, build_update_payload({"enabled": enabled}), current=auth)
        self.hass.async_create_task(self._refresh_later())

    async def _refresh_later(self) -> None:
        await asyncio.sleep(20)  # propagation Nuki ≈ 11–16 s
        await self.async_request_refresh()

    def _track_unmanaged(self, lock_id: str, auths: list[dict[str, Any]]) -> None:
        """Signale une autorisation créée hors de l'intégration (sauf au premier cycle)."""
        store = self._stored.setdefault("known_auth_ids", {})
        known = store.get(lock_id)  # None = jamais vu cette serrure
        fresh, current, first = new_unmanaged_auths(known, auths, self.prefix)
        store[lock_id] = current
        if first:
            return
        for auth in fresh:
            payload = {"smartlock_id": lock_id, **unmanaged_event_payload(auth, show_name=self.show_auth_names)}
            self.hass.bus.async_fire(EVENT_UNMANAGED_AUTH, payload)
            category = payload["category"]
            self._raise_issue(
                f"newauth_{lock_id[-4:]}_{str(auth.get('id', ''))[-6:]}", "unmanaged_auth_created",
                {"lock": lock_id[-4:], "category": category, "type": payload["type"]},
            )
            self._sticky_issues.add(f"newauth_{lock_id[-4:]}_{str(auth.get('id', ''))[-6:]}")
            self._notify(tr(self.lang, "unmanaged", category=category_label(self.lang, category), lock=lock_id[-4:]))
            self.hass.async_create_task(self.hass.services.async_call(
                "persistent_notification", "create",
                {"title": "Nuki Accès XA",
                 "message": tr(self.lang, "unmanaged_persistent", category=category_label(self.lang, category), lock=lock_id[-4:]),
                 "notification_id": f"{DOMAIN}_unmanaged_{lock_id[-4:]}_{str(auth.get('id', ''))[-6:]}"},
            ))

    async def async_note_invalid_attempts(self, lock_id: str, events: list[Any]) -> None:
        """Enregistre les refus Keypad et émet un événement au franchissement du seuil (aucun code)."""
        events = [e for e in events if invalid_method(e)]
        if not events:
            return
        now = dt_util.utcnow()
        window = timedelta(minutes=max(1, self.entry.options.get(CONF_INVALID_WINDOW, DEFAULT_INVALID_WINDOW)))
        threshold = max(1, int(self.entry.options.get(CONF_INVALID_THRESHOLD, DEFAULT_INVALID_THRESHOLD)))
        store = self._stored.setdefault("invalid_attempts", {})
        previous = merge_attempts(store.get(lock_id, []), [], now, keep=max(window, ATTEMPT_KEEP))
        prev_count, _ = count_in_window(previous, now, window)
        merged = merge_attempts(previous, events, now, keep=max(window, ATTEMPT_KEEP))
        store[lock_id] = merged
        count, methods = count_in_window(merged, now, window)
        if count < threshold:
            self._clear_issue_now(f"invalid_{lock_id}")
        await self._save()
        last = last_method(events)
        payload = {
            "smartlock_id": lock_id, "properties": [p[CONF_PROP_ID] for p in self.properties_of_lock(lock_id)],
            "count": count, "threshold": threshold, "window_minutes": int(window.total_seconds() // 60),
            "method": last, "methods": methods, "recent": list(merged),
        }
        self.hass.bus.async_fire(EVENT_INVALID_CODE, payload)
        if crossed_threshold(prev_count, count, threshold):
            self._raise_issue(
                f"invalid_{lock_id}", "invalid_code",
                {"lock": lock_id[-4:], "count": str(count), "window": str(int(window.total_seconds() // 60))},
            )
            self._notify(tr(self.lang, "invalid_attempts", count=count, lock=lock_id[-4:], minutes=int(window.total_seconds() // 60)))

    def _refresh_invalid_issues(self, now: datetime) -> None:
        window = timedelta(minutes=max(1, self.entry.options.get(CONF_INVALID_WINDOW, DEFAULT_INVALID_WINDOW)))
        threshold = max(1, int(self.entry.options.get(CONF_INVALID_THRESHOLD, DEFAULT_INVALID_THRESHOLD)))
        for lock_id, attempts in self._stored.get("invalid_attempts", {}).items():
            count, _ = count_in_window(attempts, now, window)
            if count >= threshold:
                self._raise_issue(
                    f"invalid_{lock_id}", "invalid_code",
                    {"lock": lock_id[-4:], "count": str(count), "window": str(int(window.total_seconds() // 60))},
                )

    def _clear_issue_now(self, issue_id: str) -> None:
        if issue_id in self._issues:
            async_clear_issue(self.hass, self.entry, issue_id)
            self._issues.discard(issue_id)

    # ------------------------------------------------------------ notifications
    def _notify(self, message: str) -> None:

        self._notify_service(self.entry.options.get(CONF_NOTIFY_SERVICE), message)

    def _notify_service(self, service: str | None, message: str) -> None:
        if not service or "." not in service:
            return
        domain, _, name = service.partition(".")
        self.hass.async_create_task(
            self.hass.services.async_call(domain, name, {"title": "Nuki Accès XA", "message": message})
        )

    # ------------------------------------------------------------ suppressions vérifiées
    async def async_delete_verified(self, lock: str, auth_id: str) -> bool:
        """``DELETE`` puis vérification ; vrai si l'autorisation a bien disparu chez Nuki.

        Nuki répond 204 puis applique la suppression en asynchrone ; un bug serveur signalé fin 2026 laisse
        parfois l'autorisation en place. Dans ce cas : compteur d'échecs, nouvel essai avec backoff
        exponentiel (15 min, 30 min, 1 h… plafond 24 h), problème dans Réparations à partir de
        ``DELETE_FAILS_FOR_ISSUE`` échecs ; la vérification reprend à chaque synchronisation
        (``_reconcile_delete_failures``). Aucun code ni nom n'est journalisé.
        """
        lock, auth_id = str(lock), str(auth_id)
        fails = self._stored.setdefault("delete_failures", {})
        key = f"{lock}:{auth_id}"
        rec = fails.get(key) or {}
        now = dt_util.utcnow().timestamp()
        if rec and now < float(rec.get("next", 0)):
            return False  # backoff en cours : aucun appel
        await self.api.async_delete_auth(lock, auth_id)
        leftover = await self.api.async_wait_for_auth(
            lock, auth_id=auth_id, present=False, timeout=AUTH_PROPAGATION_TIMEOUT, interval=AUTH_PROPAGATION_INTERVAL)
        if leftover is None:
            fails.pop(key, None)
            return True
        count = int(rec.get("count", 0)) + 1
        delay = min(DELETE_RETRY_BASE_SECONDS * 2 ** (count - 1), DELETE_RETRY_MAX_SECONDS)
        fails[key] = {"count": count, "next": now + delay, "first": rec.get("first", now)}
        _LOGGER.warning(
            "Deletion accepted by Nuki but the authorization is still listed on lock …%s (attempt %s, next try in %s min; id hidden)",
            lock[-4:], count, int(delay // 60))
        await self._save()
        return False

    def delete_failures_of(self, lock: str) -> list[dict[str, Any]]:
        prefix = f"{lock}:"
        return [v for k, v in self._stored.get("delete_failures", {}).items() if k.startswith(prefix)]

    def _reconcile_delete_failures(self, lock: str, auths: list[dict[str, Any]], state: PropertyState) -> None:
        """Vérifie au cycle suivant : une autorisation qui a disparu sort du compteur ; problème tant qu'il en reste."""
        fails = self._stored.setdefault("delete_failures", {})
        present = {str(a.get("id")) for a in auths}
        prefix = f"{lock}:"
        for key in [k for k in fails if k.startswith(prefix) and k[len(prefix):] not in present]:
            fails.pop(key, None)
            _LOGGER.info("Deletion now confirmed on lock …%s (id hidden)", lock[-4:])
        self._raise_delete_stuck(lock, state.name)

    def _raise_delete_stuck(self, lock: str, property_name: str) -> None:
        stuck = [v for v in self.delete_failures_of(lock) if int(v.get("count", 0)) >= DELETE_FAILS_FOR_ISSUE]
        if stuck:
            self._raise_issue(
                f"delete_stuck_{lock}", "delete_not_applied",
                {"property": property_name, "lock": lock[-4:], "count": str(len(stuck)),
                 "attempts": str(max(int(v.get("count", 0)) for v in stuck))},
            )

    def _raise_missing_protected(self, prop: dict[str, Any], state: PropertyState) -> None:
        names = self._stored.get("missing_protected", {}).get(state.property_id) or []
        if names:
            self._raise_issue(
                f"stay_missing_{state.property_id}", "reservation_missing_active",
                {"property": state.name, "codes": ", ".join(names), "count": str(len(names))},
            )

    def _reraise_persistent(self, prop: dict[str, Any], state: PropertyState) -> None:
        """Calendrier injoignable pendant ce cycle : les problèmes en cours restent affichés."""
        self._raise_missing_protected(prop, state)
        for lock in [str(x) for x in prop.get(CONF_LOCKS, [])]:
            self._raise_delete_stuck(lock, state.name)

    def _raise_issue(
        self, issue_id: str, key: str, placeholders: dict[str, str], fix_data: dict[str, str] | None = None,
    ) -> None:
        """Signale un problème actionnable dans Réparations (idempotent, relevé à chaque cycle)."""
        self._raised.add(issue_id)
        self._issues.add(issue_id)
        async_raise_issue(self.hass, self.entry, issue_id, key, placeholders, fix_data=fix_data)

    def _clear_stale_issues(self) -> None:
        """Retire les problèmes qui ne se sont pas reproduits pendant ce cycle."""
        sticky = self._sticky_issues
        for issue_id in self._issues - self._raised - sticky:
            async_clear_issue(self.hass, self.entry, issue_id)
        self._issues &= (self._raised | sticky)

    def pending_count(self) -> int:
        """Codes en cours de propagation chez Nuki (créés mais pas encore visibles)."""
        return len(self._stored.get("pending", {}))

    def current_occupancy(self, property_id: str) -> dict[str, Any]:
        state = (self.data or {}).get(property_id)
        checked = self.checked_out_of(property_id)
        info = occupancy(dt_util.utcnow(), [r for r in (state.reservations if state else [])
                                            if reservation_key(property_id, r.uid) not in checked])
        cur = info["current"]
        info["current_key"] = reservation_key(property_id, cur.uid) if cur else None
        info["next_key"] = reservation_key(property_id, info["next"].uid) if info["next"] else None
        return info


def _ended_before(entry: Any, cutoff: datetime) -> bool:
    """Départ anticipé mémorisé dont le séjour s'est terminé avant ``cutoff`` (entrée illisible : oubliée)."""
    try:
        end = datetime.fromisoformat(str((entry or {}).get("end")))
    except (AttributeError, ValueError):
        return True
    return end < cutoff
