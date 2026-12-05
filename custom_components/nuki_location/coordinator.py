"""Coordinateur Nuki Gestion d'Accès HA : calendriers -> codes Keypad Nuki -> état/événements."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
import logging
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import NukiApi, NukiApiAuthError, NukiApiError, NukiApiRateLimitError, is_keypad_paired
from .codes import generate_code, parse_managed_name, reservation_key
from .const import (
    CONF_CALENDAR_ENTITIES, CONF_CHECKIN, CONF_CHECKOUT, CONF_CREATE_DAYS,
    CONF_ICAL_URLS, CONF_IGNORE_PATTERNS, CONF_LOCKS, CONF_MARGIN_AFTER,
    CONF_MARGIN_BEFORE, CONF_NOTIFY_SERVICE, CONF_PREFIX, CONF_PROP_ID,
    CONF_PROP_NAME, CONF_PROPERTIES, CONF_SCAN_INTERVAL, CONF_TOKEN,
    DEFAULT_CHECKIN, DEFAULT_CHECKOUT, DEFAULT_CREATE_DAYS,
    DEFAULT_IGNORE_PATTERNS, DEFAULT_MARGIN_AFTER, DEFAULT_MARGIN_BEFORE,
    DEFAULT_PREFIX, DEFAULT_SCAN_INTERVAL, DOMAIN, EVENT_ARRIVAL, EVENT_DEPARTURE,
    AUTH_PROPAGATION_INTERVAL, AUTH_PROPAGATION_TIMEOUT, KEYPAD_CODE_LIMIT,
    KEYPAD_CODE_SOFT_LIMIT, PENDING_TTL_SECONDS, STORAGE_VERSION,
)
from .ical import Reservation, parse_ics
from .rotation import (
    Plan, Settings, build_plan, keypad_auths, limit_destructive, occupancy, to_nuki_date,
    used_keypad_codes,
)

_LOGGER = logging.getLogger(__name__)
API_PAUSE = 0.5  # s entre deux écritures (limite ≈ 4 req/s)


@dataclass
class PropertyState:
    """État calculé d'un logement (aucune donnée voyageur nominative)."""

    property_id: str
    name: str
    reservations: list[Reservation] = field(default_factory=list)
    keypad_counts: dict[str, int] = field(default_factory=dict)  # par serrure
    pending_guard: int = 0
    last_error: str | None = None


def _parse_time(value: str, default: str) -> time:
    try:
        return time.fromisoformat(value)
    except (TypeError, ValueError):
        return time.fromisoformat(default)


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
        self._stored: dict[str, Any] = {"codes": {}, "arrived": [], "departed": [], "pending": {}, "init": False}
        self._unsub_tick = None
        self._only_deletes = False

    # ------------------------------------------------------------ configuration
    @property
    def properties(self) -> list[dict[str, Any]]:
        return list(self.entry.options.get(CONF_PROPERTIES, self.entry.data.get(CONF_PROPERTIES, [])))

    @property
    def prefix(self) -> str:
        return self.entry.options.get(CONF_PREFIX, DEFAULT_PREFIX)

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
        self._unsub_tick = async_track_time_interval(
            self.hass, self._async_tick, timedelta(minutes=1)
        )
        self.entry.async_on_unload(self._unsub_tick)

    async def _save(self) -> None:
        await self._store.async_save(self._stored)

    # ------------------------------------------------------------ sources
    async def _fetch_reservations(self, prop: dict[str, Any]) -> list[Reservation]:
        tz = dt_util.get_default_time_zone()
        checkin = _parse_time(prop.get(CONF_CHECKIN), DEFAULT_CHECKIN)
        checkout = _parse_time(prop.get(CONF_CHECKOUT), DEFAULT_CHECKOUT)
        patterns = tuple(prop.get(CONF_IGNORE_PATTERNS) or DEFAULT_IGNORE_PATTERNS)
        session = async_get_clientsession(self.hass)
        out: dict[str, Reservation] = {}
        for url in prop.get(CONF_ICAL_URLS, []):
            try:
                async with asyncio.timeout(30):
                    async with session.get(url) as resp:
                        resp.raise_for_status()
                        text = await resp.text()
            except (aiohttp.ClientError, TimeoutError) as err:
                # L'URL iCal est un secret (contient un jeton) : jamais dans les logs
                raise UpdateFailed(f"Flux iCal inaccessible ({type(err).__name__})") from err
            for res in parse_ics(
                text, default_tz=tz, checkin=checkin, checkout=checkout, ignore_patterns=patterns
            ):
                out.setdefault(res.uid, res)
        for entity_id in prop.get(CONF_CALENDAR_ENTITIES, []):
            start = dt_util.now() - timedelta(days=1)
            resp = await self.hass.services.async_call(
                "calendar", "get_events",
                {"entity_id": entity_id, "start_date_time": start, "end_date_time": start + timedelta(days=400)},
                blocking=True, return_response=True,
            )
            for ev in (resp or {}).get(entity_id, {}).get("events", []):
                s = dt_util.parse_datetime(str(ev["start"])) or datetime.combine(
                    dt_util.parse_date(str(ev["start"])), checkin, tzinfo=tz)
                e = dt_util.parse_datetime(str(ev["end"])) or datetime.combine(
                    dt_util.parse_date(str(ev["end"])), checkout, tzinfo=tz)
                uid = f"cal:{entity_id}:{s.isoformat()}:{e.isoformat()}"
                out.setdefault(uid, Reservation(uid, s, e, ev.get("summary", ""), ev.get("description", "") or ""))
        return sorted(out.values(), key=lambda r: (r.start, r.uid))

    # ------------------------------------------------------------ mise à jour
    async def _async_update_data(self) -> dict[str, PropertyState]:
        now = dt_util.utcnow()
        data: dict[str, PropertyState] = {}
        for prop in self.properties:
            state = PropertyState(prop[CONF_PROP_ID], prop[CONF_PROP_NAME])
            data[state.property_id] = state
            try:
                state.reservations = await self._fetch_reservations(prop)
            except (UpdateFailed, HomeAssistantError) as err:
                # Flux KO : on NE touche PAS aux codes (un flux vide supprimerait tout)
                state.last_error = str(err)
                if self.data and state.property_id in self.data:
                    state.reservations = self.data[state.property_id].reservations
                continue
            try:
                await self._sync_property(now, prop, state)
            except NukiApiAuthError as err:
                raise ConfigEntryAuthFailed("Jeton Nuki Web invalide") from err
            except NukiApiRateLimitError:
                state.last_error = "rate_limited"
                _LOGGER.warning("Limite de requêtes Nuki atteinte, nouvelle tentative au prochain cycle")
            except NukiApiError as err:
                state.last_error = f"nuki_{err.status}"
                _LOGGER.warning("Erreur API Nuki (%s) pour %s", err.status, state.name)
        self._prune_fired(data)
        await self._save()
        return data

    def _pending_key(self, lock: str, name: str) -> str:
        return f"{lock}:{name}"

    def _prune_pending(self, now: datetime) -> None:
        pending = self._stored.setdefault("pending", {})
        cutoff = now.timestamp() - PENDING_TTL_SECONDS
        stale = [k for k, ts in pending.items() if not isinstance(ts, (int, float)) or ts < cutoff]
        for k in stale:
            pending.pop(k, None)

    async def _sync_property(self, now: datetime, prop: dict[str, Any], state: PropertyState) -> None:
        settings = self._settings(prop)
        locks = [str(x) for x in prop.get(CONF_LOCKS, [])]
        self._prune_pending(now)
        auths_by_lock = {lock: await self.api.async_get_auths(lock) for lock in locks}
        used = set()
        for auths in auths_by_lock.values():
            used |= used_keypad_codes(auths)
        for lock, auths in auths_by_lock.items():
            try:
                lock_info = await self.api.async_get_smartlock(lock)
            except NukiApiError:
                lock_info = {}
            if lock_info and not is_keypad_paired(lock_info):
                self._notify_persistent(
                    f"nokeypad_{lock}",
                    f"{state.name} : aucun Keypad appairé à la serrure (keypadPaired / keypad2Paired). "
                    "Les codes ne pourront pas être utilisés sur un clavier.",
                )
            plan = build_plan(now, state.reservations, auths, settings)
            # Évite un doublon si un PUT 204 n'est pas encore visible (~16 s observés)
            pending = self._stored.setdefault("pending", {})
            plan.creates = [c for c in plan.creates if self._pending_key(lock, c.name) not in pending]
            managed_total = sum(1 for a in keypad_auths(auths) if parse_managed_name(settings.prefix, a.get("name")))
            if limit_destructive(plan, managed_total):
                self._notify_persistent(
                    f"guard_{state.property_id}",
                    f"{state.name} : suppression massive de codes bloquée (flux calendrier suspect).",
                )
            if self._only_deletes:
                plan.creates.clear()
                plan.updates.clear()
            state.pending_guard += len(plan.blocked_by_guard)
            if plan.blocked_by_guard:
                self._notify_persistent(
                    f"limit_{lock}",
                    f"{state.name} : {len(keypad_auths(auths))}/{KEYPAD_CODE_LIMIT} codes Keypad sur la serrure, "
                    "créations différées. Nettoyez les codes inutilisés.",
                )
            await self._execute(lock, settings, state, plan, used)
            state.keypad_counts[lock] = plan.keypad_count_after

    async def _execute(self, lock: str, s: Settings, state: PropertyState, plan: Plan, used: set) -> None:
        for d in plan.deletes:
            await self.api.async_delete_auth(lock, d.auth_id)
            leftover = await self.api.async_wait_for_auth(
                lock, auth_id=d.auth_id, present=False,
                timeout=AUTH_PROPAGATION_TIMEOUT, interval=AUTH_PROPAGATION_INTERVAL,
            )
            if leftover is not None:
                _LOGGER.warning("Suppression pas encore visible sur la serrure (id masqué)")
            self._stored["codes"].pop(f"{s.property_id}:{d.key}", None)
            self._stored.setdefault("pending", {}).pop(self._pending_key(lock, f"{s.prefix}{d.key}" if d.key else ""), None)
            await asyncio.sleep(API_PAUSE)
        for u in plan.updates:
            await self.api.async_update_auth_dates(
                lock, u.auth_id, allowed_from=to_nuki_date(u.allowed_from), allowed_until=to_nuki_date(u.allowed_until)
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
            await self.api.async_create_keypad_code(
                lock, name=c.name, code=code,
                allowed_from=to_nuki_date(c.allowed_from), allowed_until=to_nuki_date(c.allowed_until),
            )
            appeared = await self.api.async_wait_for_auth(
                lock, name=c.name, present=True,
                timeout=AUTH_PROPAGATION_TIMEOUT, interval=AUTH_PROPAGATION_INTERVAL,
            )
            if appeared is None:
                # PUT 204 reçu mais pas encore listé : ne pas recréer au cycle suivant
                self._stored.setdefault("pending", {})[self._pending_key(lock, c.name)] = dt_util.utcnow().timestamp()
                _LOGGER.warning("Création acceptée (204) mais pas encore visible après %s s", AUTH_PROPAGATION_TIMEOUT)
            else:
                self._stored.setdefault("pending", {}).pop(self._pending_key(lock, c.name), None)
            self._notify(f"Code Keypad créé pour {state.name} (séjour du {c.allowed_from:%d/%m}).")
            await asyncio.sleep(API_PAUSE)

    # ------------------------------------------------------------ événements
    def _prune_fired(self, data: dict[str, PropertyState]) -> None:
        keys = {f"{p.property_id}:{reservation_key(p.property_id, r.uid)}" for p in data.values() for r in p.reservations}
        for k in ("arrived", "departed"):
            self._stored[k] = [x for x in self._stored[k] if x in keys]

    async def _async_tick(self, _now: datetime | None = None) -> None:
        if not self.data:
            return
        now = dt_util.utcnow()
        first = not self._stored.get("init")
        changed = first
        for state in self.data.values():
            for res in state.reservations:
                key = f"{state.property_id}:{reservation_key(state.property_id, res.uid)}"
                payload = {
                    "property_id": state.property_id, "property_name": state.name,
                    "reservation_key": key.split(":")[1],
                    "start": res.start.isoformat(), "end": res.end.isoformat(),
                    "nights": max(1, (res.end.date() - res.start.date()).days),
                }
                if res.start <= now < res.end and key not in self._stored["arrived"]:
                    self._stored["arrived"].append(key)
                    changed = True
                    if not first:  # au 1er démarrage, on n'annonce pas les séjours en cours
                        self.hass.bus.async_fire(EVENT_ARRIVAL, payload)
                        self._notify(f"Arrivée au logement {state.name}.")
                if now >= res.end and key in self._stored["arrived"] and key not in self._stored["departed"]:
                    self._stored["departed"].append(key)
                    changed = True
                    self.hass.bus.async_fire(EVENT_DEPARTURE, payload)
                    self._notify(f"Départ du logement {state.name}.")
        self._stored["init"] = True
        if changed:
            await self._save()
            self.async_update_listeners()

    # ------------------------------------------------------------ services
    async def async_cleanup_orphans(self) -> None:
        self._only_deletes = True
        try:
            await self.async_refresh()
        finally:
            self._only_deletes = False

    def get_code(self, property_id: str, key: str) -> int | None:
        return self._stored["codes"].get(f"{property_id}:{key}")

    async def async_regenerate(self, property_id: str, key: str) -> None:
        """Supprime le code d'une réservation ; il sera recréé (nouveau code) au refresh."""
        prop = next((p for p in self.properties if p[CONF_PROP_ID] == property_id), None)
        if prop is None:
            raise HomeAssistantError("Logement inconnu")
        name = f"{self.prefix}{key}"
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

    # ------------------------------------------------------------ notifications
    def _notify(self, message: str) -> None:
        service = self.entry.options.get(CONF_NOTIFY_SERVICE)
        if not service or "." not in service:
            return
        domain, _, name = service.partition(".")
        self.hass.async_create_task(
            self.hass.services.async_call(domain, name, {"title": "Nuki Gestion d'Accès HA", "message": message})
        )

    def _notify_persistent(self, notif_id: str, message: str) -> None:
        self.hass.async_create_task(
            self.hass.services.async_call(
                "persistent_notification", "create",
                {"title": "Nuki Gestion d'Accès HA", "message": message, "notification_id": f"{DOMAIN}_{notif_id}"},
            )
        )

    def current_occupancy(self, property_id: str) -> dict[str, Any]:
        state = (self.data or {}).get(property_id)
        return occupancy(dt_util.utcnow(), state.reservations if state else [])
