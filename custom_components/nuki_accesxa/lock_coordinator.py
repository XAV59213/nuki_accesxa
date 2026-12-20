"""Coordinateur des serrures : état, batterie, journal d'activité, arrivée réelle.

Cadence : 5 min par défaut, 1 min autour de l'heure d'arrivée d'un séjour sans arrivée
réelle ou tant que la porte est ouverte ; backoff exponentiel (×2, plafonné à 30 min) sur 429. Par cycle et par serrure :
``GET /smartlock/{id}`` + ``GET /smartlock/{id}/log`` (+ pages supplémentaires si > 50
nouvelles entrées). Aucun nom, aucun PIN n'est conservé ni publié.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

try:  # HA ≥ 2026.12 : journalisé en info (appareil injoignable) plutôt qu'en erreur
    from homeassistant.helpers.update_coordinator import UpdateFailedUnreachable  # type: ignore[attr-defined,unused-ignore]
except ImportError:  # pragma: no cover - versions antérieures
    UpdateFailedUnreachable = UpdateFailed  # type: ignore[misc,assignment,unused-ignore]
from homeassistant.util import dt as dt_util

from .jsonutil import as_dict
from .activity import (
    ActivityEvent, LogCursor, PollSettings, find_arrivals, is_relevant, near_arrival,
    next_interval, parse_log, select_new,
)
from .api import (
    NukiApi, NukiApiAuthError, NukiApiConnectionError, NukiApiError, NukiApiForbiddenError, NukiApiRateLimitError,
)
from . import battery_ha, entries_ha
from .codes import reservation_key
from .const import (
    CONF_ACTIVITY_INTERVAL, CONF_ARRIVAL_INTERVAL, CONF_PROP_ID, DEFAULT_ACTIVITY_INTERVAL,
    DEFAULT_ARRIVAL_INTERVAL, DOMAIN, EVENT_ACTIVITY, EVENT_RING,
)
from .coordinator import NukiLocationCoordinator
from .lockcfg import ADVANCED_READ_EXCLUDE, CONFIG_READ_EXCLUDE, readable
from .nuki_map import OPENER_TYPE, lock_snapshot
from .rotation import to_nuki_date
from .webhook import WebhookEvent, merge_state, poll_interval

_LOGGER = logging.getLogger(__name__)
RECENT_MAX = 30
ACCOUNT_REFRESH = timedelta(hours=24)
CONFIRM_DELAYS = (3, 4, 6, 8)  # secondes entre relectures après une action
_EXPECTED_OPENER = {"activate_rto": ("ring_to_open", True), "deactivate_rto": ("ring_to_open", False),
                    "activate_cm": ("continuous_mode", True), "deactivate_cm": ("continuous_mode", False)}
_EXPECTED = {"lock": "locked", "unlock": "unlocked", "unlatch": "unlatched", "lock_n_go": "locked", "lock_n_go_unlatch": "locked"}


@dataclass
class LockState:
    snapshot: dict[str, Any] = field(default_factory=dict)
    config: dict[str, Any] = field(default_factory=dict)
    advanced: dict[str, Any] = field(default_factory=dict)
    recent: list[dict[str, Any]] = field(default_factory=list)  # anonymisé, plus récent d'abord
    optimistic: bool = False
    error: str | None = None


class NukiLockCoordinator(DataUpdateCoordinator[dict[str, LockState]]):
    """État temps quasi réel des serrures configurées."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, main: NukiLocationCoordinator) -> None:
        super().__init__(hass, _LOGGER, name=f"{DOMAIN}_locks", config_entry=entry, update_interval=self._base(entry))
        self.entry = entry
        self.main = main
        self.api: NukiApi = main.api
        self._cursors: dict[str, LogCursor] = {}
        self._recent: dict[str, list[ActivityEvent]] = {}
        self._backoff = 0
        self.account: dict[str, Any] = {}
        self._account_at: datetime | None = None
        self.last_sync: datetime | None = None  # fin du dernier cycle réussi (page « Statut »)
        self._raw: dict[str, dict[str, Any]] = {}  # dernière lecture GET /smartlock/{id} (mémoire seule)
        self.bootstrap = True  # premier refresh : instantanés seulement, sans journaux ni compte
        self.unattached: list[str] = []  # serrures du compte Nuki rattachées à aucun logement (créées automatiquement)

    # ---------------------------------------------------------------- cadence
    @staticmethod
    def _base(entry: ConfigEntry) -> timedelta:
        return timedelta(minutes=entry.options.get(CONF_ACTIVITY_INTERVAL, DEFAULT_ACTIVITY_INTERVAL))

    def poll_settings(self) -> PollSettings:
        o = self.entry.options
        return PollSettings(
            base=timedelta(minutes=max(1, o.get(CONF_ACTIVITY_INTERVAL, DEFAULT_ACTIVITY_INTERVAL))),
            arrival=timedelta(minutes=max(1, o.get(CONF_ARRIVAL_INTERVAL, DEFAULT_ARRIVAL_INTERVAL))),
        )

    def target_interval(self) -> timedelta:
        return self._target_interval()

    def _webhook_healthy(self) -> bool:
        wh = getattr(self.main, "webhook", None)
        return bool(wh and wh.healthy(dt_util.utcnow()))

    def _target_interval(self, data: dict[str, LockState] | None = None) -> timedelta:
        p = self.poll_settings()
        now = dt_util.utcnow()
        near = False
        for prop in self.main.properties:
            state = (self.main.data or {}).get(prop[CONF_PROP_ID])
            if state is None:
                continue
            arrived = set(state.real_arrivals)
            if near_arrival(now, state.reservations, arrived, state.property_id, p):
                near = True
                break
        attached = set(self.main.lock_ids())
        for lock_id, st in (data if data is not None else (self.data or {})).items():
            if lock_id not in attached:
                continue  # une serrure non rattachée ne déclenche pas de sondage rapproché
            snap = st.snapshot or {}
            if snap.get("door_sensor_paired") and snap.get("door_state") == "opened":
                near = True
                break
        # Webhooks actifs : sondage de fond allongé (30 min), jamais supprimé (repli si le canal se tait)
        base = poll_interval(p.base, self._webhook_healthy())
        return next_interval(p.arrival if near else base, self._backoff)

    # ---------------------------------------------------------------- mise à jour
    async def _async_update_data(self) -> dict[str, LockState]:
        data: dict[str, LockState] = dict(self.data or {})
        lock_ids = list(self.main.lock_ids())
        try:
            if self.bootstrap:
                coros = [self._snapshot_lock(lock_id, data.get(lock_id)) for lock_id in lock_ids]
            else:
                coros = [self._update_lock(lock_id, data.get(lock_id)) for lock_id in lock_ids]
            results = await asyncio.gather(*coros, return_exceptions=True)
            for lock_id, result in zip(lock_ids, results, strict=True):
                if isinstance(result, BaseException):
                    raise result
                data[lock_id] = result
            await self._discover_unattached(data, set(lock_ids))
            if not self.bootstrap:
                await self._maybe_account()
        except NukiApiAuthError as err:
            raise ConfigEntryAuthFailed(translation_domain=DOMAIN, translation_key="auth_failed") from err
        except NukiApiRateLimitError as err:
            self._backoff = min(self._backoff + 1, 6)
            self.update_interval = self._target_interval()
            raise UpdateFailed(translation_domain=DOMAIN, translation_key="rate_limited",
                               translation_placeholders={"interval": str(self.update_interval)}) from err
        except NukiApiConnectionError as err:
            raise UpdateFailedUnreachable(translation_domain=DOMAIN, translation_key="unreachable") from err
        except NukiApiError as err:
            raise UpdateFailed(translation_domain=DOMAIN, translation_key="api_error",
                               translation_placeholders={"status": str(err.status)}) from err
        self._backoff = 0
        self.update_interval = self._target_interval(data)
        self.last_sync = dt_util.utcnow()
        return data

    async def _discover_unattached(self, data: dict[str, LockState], attached: set[str]) -> None:
        """Serrures et Opener du compte Nuki qui ne sont dans aucun logement : état seul, entités créées automatiquement.

        Un seul ``GET /smartlock`` par cycle (la liste contient déjà l'état de chaque appareil). Une serrure qui
        disparaît du compte est retirée (appareil et entités) ; une liste vide n'est jamais prise pour une suppression.
        """
        listing = [s for s in await self.api.async_get_smartlocks() if isinstance(s, dict) and s.get("smartlockId") is not None]
        current: list[str] = []
        for raw in listing:
            lock_id = str(raw["smartlockId"])
            if lock_id in attached:
                continue
            current.append(lock_id)
            data[lock_id] = self._state_of(lock_id, raw, data.get(lock_id))
        if listing:
            for gone in [x for x in self.unattached if x not in current and x not in attached]:
                data.pop(gone, None)
                self._raw.pop(gone, None)
                self._remove_device(gone)
        self.unattached = current

    def _remove_device(self, lock_id: str) -> None:
        """Serrure retirée du compte Nuki : son appareil et ses entités quittent le registre (``stale-devices``)."""
        registry = dr.async_get(self.hass)
        for dev in dr.async_entries_for_config_entry(registry, self.entry.entry_id):
            if (DOMAIN, f"lock_{lock_id}") in dev.identifiers:
                registry.async_remove_device(dev.id)

    async def _maybe_account(self) -> None:
        now = dt_util.utcnow()
        if self._account_at and now - self._account_at < ACCOUNT_REFRESH:
            return
        try:
            acc = await self.api.async_get_account()
        except (NukiApiAuthError, NukiApiForbiddenError):
            _LOGGER.debug("Optional GET /account unauthorized (missing account scope); leaving account info empty")
            self.account = {}
            self._account_at = now
            return
        terms = as_dict(acc.get("apiTermsOfUse"))
        # e-mail, nom, identifiants : jamais conservés
        self.account = {"type": acc.get("type"), "language": acc.get("language"),
                        "email_verified": acc.get("emailVerified"), "api_terms_state": terms.get("state")}
        self._account_at = now

    async def _snapshot_lock(self, lock_id: str, previous: LockState | None) -> LockState:
        """État et batterie, sans journal (assez pour créer les entités au démarrage)."""
        return self._state_of(lock_id, await self.api.async_get_smartlock(lock_id), previous)

    def _state_of(self, lock_id: str, raw: dict[str, Any], previous: LockState | None) -> LockState:
        self._raw[lock_id] = raw
        st = LockState(
            snapshot=lock_snapshot(raw),
            config=readable(raw.get("config"), CONFIG_READ_EXCLUDE),
            advanced=readable(raw.get("advancedConfig"), ADVANCED_READ_EXCLUDE),
            recent=list(previous.recent) if previous else [],
        )
        if previous and previous.snapshot.get("last_ring"):
            st.snapshot["last_ring"] = previous.snapshot["last_ring"]
        return st

    async def _update_lock(self, lock_id: str, previous: LockState | None) -> LockState:
        st = await self._snapshot_lock(lock_id, previous)
        await self._update_log(lock_id, st)
        await self.main.async_track_door(lock_id, st.snapshot, self._recent.get(lock_id, []))
        await battery_ha.async_note_lock(self.main, lock_id, st.snapshot)
        return st

    async def _update_log(self, lock_id: str, st: LockState) -> None:
        cursor = self._cursors.get(lock_id)
        if cursor is None:
            cursor = self._cursors[lock_id] = LogCursor.from_dict(self.main.get_cursor(lock_id))
        auth_index = [{"id": i, **v} for i, v in self.main.auth_index.get(lock_id, {}).items()]
        bootstrap = lock_id not in self._recent
        # Toujours depuis le curseur (ou les 3 dernières heures s'il est vide), et plusieurs pages :
        # une seule page « la plus récente » laisserait un trou si plus de 50 entrées sont arrivées.
        from_date = cursor.date or to_nuki_date(dt_util.utcnow() - entries_ha.ALERT_MAX_AGE)
        entries = await self.api.async_get_logs_since(lock_id, from_date, max_pages=5)
        display = parse_log(entries, auth_index, self.main.prefix, show_names=self.main.show_auth_names)
        fresh = select_new(entries, cursor)
        events = parse_log(fresh, auth_index, self.main.prefix, show_names=self.main.show_auth_names)
        if bootstrap:
            self._recent[lock_id] = display[-RECENT_MAX:]
        else:
            if not fresh:
                st.recent = [e.as_dict() for e in reversed(self._recent[lock_id])]
                return
            recent = self._recent[lock_id]
            recent.extend(events)
            recent.sort(key=lambda e: (e.date, e.log_id))
            del recent[:-RECENT_MAX]
        st.recent = [e.as_dict() for e in reversed(self._recent[lock_id])]
        if not events:
            await self.main.async_set_cursor(lock_id, cursor.as_dict())
            return
        now = dt_util.utcnow()
        live: list[ActivityEvent] = []
        historical: list[ActivityEvent] = []
        for ev in events:
            # Premier cycle après un (re)démarrage : on n'assourdit pas une entrée encore assez récente pour une photo.
            (live if (not bootstrap or now - ev.date <= entries_ha.PHOTO_MAX_AGE) else historical).append(ev)
        if historical:
            await self._detect_arrivals(lock_id, historical, silent=True)
            for ev in historical:
                await self.main.async_note_profile_pass(lock_id, ev, silent=True)
            await self.main.async_note_imported_log(lock_id, historical)
            await entries_ha.async_note_events(self.main, lock_id, historical, silent=True)
        if live:
            await self._detect_arrivals(lock_id, live, silent=False)
            for ev in live:
                await self.main.async_note_profile_pass(lock_id, ev, silent=False)
            await self.main.async_note_invalid_attempts(lock_id, live)
            await self.main.async_note_door_events(lock_id, live)
            await self.main.async_note_fob_log(lock_id, live)
            await self.main.async_note_imported_log(lock_id, live)
            await entries_ha.async_note_events(self.main, lock_id, live, silent=False)
            props = [p[CONF_PROP_ID] for p in self.main.properties_of_lock(lock_id)]
            for ev in live:
                if is_relevant(ev):
                    self.hass.bus.async_fire(EVENT_ACTIVITY, {**ev.as_dict(), "properties": props})
                if ev.category == "ring":
                    st.snapshot["last_ring"] = ev.date.isoformat()
                    self.hass.bus.async_fire(EVENT_RING, {
                        "smartlock_id": lock_id, "date": ev.date.isoformat(), "suppressed": bool(ev.ring_suppressed),
                        "properties": props,
                    })
        await self.main.async_set_cursor(lock_id, cursor.as_dict())

    async def _detect_arrivals(self, lock_id: str, events: list[ActivityEvent], *, silent: bool) -> None:
        for prop in self.main.properties_of_lock(lock_id):
            state = (self.main.data or {}).get(prop[CONF_PROP_ID])
            if state is None:
                continue
            settings = self.main._settings(prop)
            already = {reservation_key(state.property_id, r.uid) for r in state.reservations
                       if self.main.real_arrival(state.property_id, reservation_key(state.property_id, r.uid))}
            for key, when in find_arrivals(events, state.reservations, settings, already).items():
                await self.main.async_note_arrival(state.property_id, key, when, silent=silent)

    # ---------------------------------------------------------------- actions
    async def async_action(self, lock_id: str, action: str, *, full_lock: bool = False) -> None:
        """Envoie une action, affiche un état optimiste puis confirme par relecture."""
        await self.api.async_lock_action(lock_id, action, full_lock=full_lock)
        expected = _EXPECTED.get(action)
        cur = (self.data or {}).get(lock_id)
        if cur is not None and expected:
            cur.snapshot = {**cur.snapshot, "lock_state": expected}
            cur.optimistic = True
            self.async_update_listeners()
        self.hass.async_create_task(self._confirm(lock_id, expected))

    async def _confirm(self, lock_id: str, expected: str | None) -> None:
        for delay in CONFIRM_DELAYS:
            await asyncio.sleep(delay)
            try:
                raw = await self.api.async_get_smartlock(lock_id)
            except NukiApiError:
                continue
            cur = (self.data or {}).get(lock_id)
            if cur is None:
                return
            cur.snapshot = lock_snapshot(raw)
            cur.optimistic = False
            self.async_update_listeners()
            if expected is None or cur.snapshot["lock_state"] == expected:
                return

    # ---------------------------------------------------------------- Opener
    async def async_opener_action(self, lock_id: str, action: str) -> None:
        """Opener : RTO, mode continu, gâche. État optimiste puis relecture."""
        cur = (self.data or {}).get(lock_id)
        if cur is not None and cur.snapshot.get("type") not in (None, OPENER_TYPE):
            raise ValueError("not_an_opener")
        await self.api.async_opener_action(lock_id, action)
        if cur is not None and action in _EXPECTED_OPENER:
            key, value = _EXPECTED_OPENER[action]
            cur.snapshot = {**cur.snapshot, key: value}
            cur.optimistic = True
            self.async_update_listeners()
        self.hass.async_create_task(self._confirm(lock_id, None))

    # ---------------------------------------------------------------- webhooks
    def apply_push(self, event: WebhookEvent) -> bool:
        """Applique un DEVICE_STATUS reçu par webhook sans appel API ; False = relecture nécessaire."""
        if event.feature != "DEVICE_STATUS" or not event.smartlock_id:
            return False
        lock_id = event.smartlock_id
        cur = (self.data or {}).get(lock_id)
        raw = self._raw.get(lock_id)
        if cur is None or raw is None:
            return False
        self._raw[lock_id] = merge_state(raw, event.state, event.extra.get("serverState"))
        cur.snapshot = {**lock_snapshot(self._raw[lock_id]), **{k: v for k, v in cur.snapshot.items() if k == "last_ring"}}
        cur.optimistic = False
        self.async_set_updated_data(dict(self.data or {}))
        self.hass.async_create_task(self.main.async_track_door(lock_id, cur.snapshot, self._recent.get(lock_id, [])))
        return True
