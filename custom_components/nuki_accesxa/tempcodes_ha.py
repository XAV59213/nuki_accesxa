"""Maison principale : code temporaire en un clic (livreur, artisan, visite).

* Nom côté Nuki ``NA-TMP-<clé>`` : ni libellé ni nom de personne ; le libellé reste local (stockage de l'intégration).
* Fenêtre ``allowedFromDate`` / ``allowedUntilDate`` : le code cesse de fonctionner tout seul à l'échéance, puis il est supprimé.
* Nuki n'a pas de code à usage unique : « usage unique » = fenêtre courte (2 h au plus) + suppression dès le premier
  passage détecté dans le journal (au rythme du sondage du journal, ou presque en temps réel avec les webhooks).
* Plafond souple de 190 codes Keypad respecté ; le code n'est ni un état, ni un attribut, ni un événement, ni un journal.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .api import NukiApiError
from .codes import generate_code, managed_name, new_temp_key, parse_managed
from .const import (
    API_PAUSE, AUTH_PROPAGATION_INTERVAL, AUTH_PROPAGATION_TIMEOUT, CONF_PROP_ID, CONF_PROP_NAME, CONF_TEMP_NOTIFY_USE, DOMAIN,
    EVENT_TEMP_CODE, KEYPAD_CODE_SOFT_LIMIT, RESIDENCE_PRIMARY, TEMP_SYNC_GRACE_S, TEMP_TOMBSTONE_S,
)
from .homewatch import parse_dt as _parse
from .homecare import clean_label, parse_duration, temp_purge_reason, temp_view, temp_window
from .messages import tr
from . import photos_ha
from .notify_ha import notify_home
from .rotation import keypad_auths, to_nuki_date, used_keypad_codes

if TYPE_CHECKING:
    from .coordinator import NukiLocationCoordinator

_LOGGER = logging.getLogger(__name__)


def _error(key: str, **placeholders: str) -> HomeAssistantError:
    return HomeAssistantError(translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders)


def records(main: NukiLocationCoordinator) -> dict[str, dict[str, Any]]:
    return main._stored.setdefault("temp_codes", {})


class _NotVisible(Exception):
    """Le code n'est pas apparu chez Nuki dans le délai : l'écriture n'a pas abouti."""

    def __init__(self, lock: str) -> None:
        super().__init__(lock)
        self.lock = lock


def synced_state(main: NukiLocationCoordinator, key: str, rec: dict[str, Any], now: datetime) -> bool | None:
    """Le code existe-t-il chez Nuki, sur chaque serrure de la maison ? ``True`` / ``False`` / ``None`` (pas encore vérifiable).

    Base : le dernier relevé des autorisations (``_temp_seen``). Un relevé antérieur à la création (ou à son contrôle) ne
    prouve rien ; un ancien code sans contrôle n'est jugé manquant qu'après ``TEMP_SYNC_GRACE_S`` secondes.
    """
    prop = main.prop_by_id(rec.get("property_id", ""))
    if prop is None:
        return None
    name = managed_name(main.prefix, key, "temp")
    reference = _parse(rec.get("verified_at")) or _parse(rec.get("created"))
    verdict: bool | None = True
    for lock in main.profile_devices(prop):
        seen = main._temp_seen.get(lock)
        if seen is None:
            return True if rec.get("verified_at") else None
        taken_at, names = seen
        if name in names:
            continue
        if reference is not None and taken_at < reference:
            verdict = True if rec.get("verified_at") else None  # relevé plus ancien que le contrôle de création
            continue
        if not rec.get("verified_at") and reference is not None and (now - reference).total_seconds() < TEMP_SYNC_GRACE_S:
            verdict = None
            continue
        return False
    return verdict


def temp_list(main: NukiLocationCoordinator, pid: str, now: datetime | None = None) -> list[dict[str, Any]]:
    """Codes temporaires d'une maison (libellé local, fenêtre, état réel chez Nuki) : jamais le code."""
    now = now or dt_util.utcnow()
    return sorted(
        (temp_view(now, k, r, synced_state(main, k, r, now)) for k, r in records(main).items()
         if r.get("property_id") == pid and not r.get("tombstone")),
        key=lambda v: str(v["valid_until"]), reverse=True)


async def async_check_sync(main: NukiLocationCoordinator, prop: dict[str, Any], auths_by_lock: dict[str, list[dict[str, Any]]]) -> None:
    """Relevé des codes ``NA-TMP-`` vus chez Nuki (lecture seule) ; signale ceux qui n'existent pas (erreur, réparation, notification)."""
    now = dt_util.utcnow()
    for lock, auths in auths_by_lock.items():
        main._temp_seen[lock] = (now, {str(a.get("name")) for a in keypad_auths(auths) if a.get("name")})
    pid = prop[CONF_PROP_ID]
    changed = False
    for key, rec in records(main).items():
        if rec.get("property_id") != pid or rec.get("tombstone"):
            continue
        until = _parse(rec.get("valid_until"))
        if until is not None and now >= until:
            main.clear_issue(f"tempsync_{key}")
            continue
        state = synced_state(main, key, rec, now)
        if state is False and not rec.get("error"):
            rec["error"] = now.isoformat()
            changed = True
            _LOGGER.warning("Temporary code of home %s is missing on Nuki (not created or removed); mark it as an error", pid)
            main.hass.bus.async_fire(EVENT_TEMP_CODE, {
                "type": "missing", "property_id": pid, "property_name": prop[CONF_PROP_NAME], "key": key})
            main.raise_issue(f"tempsync_{key}", "temp_code_not_synced", {"property": prop[CONF_PROP_NAME]})
            notify_home(main, prop, tr(main.lang, "temp_not_synced", name=prop[CONF_PROP_NAME], label=rec.get("label") or "—"))
        elif state is True and rec.get("error"):
            rec.pop("error", None)
            changed = True
            main.clear_issue(f"tempsync_{key}")
    if changed:
        await main.async_save()
        main.async_update_listeners()


async def async_create(
    main: NukiLocationCoordinator, property_id: str, duration: Any, *, label: str = "", single_use: bool = False,
    source: str = "service",
) -> dict[str, Any]:
    """Crée le code sur chaque serrure de la maison. Renvoie la clé, la fenêtre et le code (à l'appelant d'en décider)."""
    prop = main.prop_by_id(property_id)
    if prop is None:
        raise _error("unknown_property")
    if main.residence_type(prop) != RESIDENCE_PRIMARY:
        raise _error("temp_not_primary")
    try:
        minutes = parse_duration(duration)
    except ValueError:
        raise _error("temp_invalid_duration") from None
    devices = main.profile_devices(prop)
    if not devices:  # aucune serrure : rien ne serait créé chez Nuki (le code serait « actif » sans exister)
        _LOGGER.warning("Temporary code refused for home %s: no lock is configured", property_id)
        raise _error("temp_no_lock")
    auths = {lock: await main.api.async_get_auths(lock) for lock in devices}
    for lock, items in auths.items():
        if len(keypad_auths(items)) >= KEYPAD_CODE_SOFT_LIMIT:
            raise _error("temp_limit", count=str(len(keypad_auths(items))), limit=str(KEYPAD_CODE_SOFT_LIMIT))
    used: set[Any] = set()
    for items in auths.values():
        used |= used_keypad_codes(items)
    now = dt_util.utcnow()
    start, until = temp_window(now, minutes, single_use)
    key = new_temp_key()
    while key in records(main):
        key = new_temp_key()
    code = generate_code(used)
    name = managed_name(main.prefix, key, "temp")
    # Persistant AVANT l'appel API : un échec en cours de route laisse une trace nettoyée par le balayage.
    main._stored["codes"][f"{property_id}:{key}"] = code
    records(main)[key] = {
        "property_id": property_id, "label": clean_label(label), "created": now.isoformat(),
        "valid_from": start.isoformat(), "valid_until": until.isoformat(), "single_use": bool(single_use),
        "used_at": None, "source": source,
    }
    await main.async_save()
    lock = devices[0]
    try:
        for lock in devices:
            await main.api.async_create_keypad_code(
                lock, name=name, code=code, allowed_from=to_nuki_date(start), allowed_until=to_nuki_date(until))
            appeared = await main.api.async_wait_for_auth(
                lock, name=name, present=True, timeout=AUTH_PROPAGATION_TIMEOUT, interval=AUTH_PROPAGATION_INTERVAL)
            if appeared is None:
                raise _NotVisible(lock)
            names = main._temp_seen.get(lock, (None, set()))[1]
            main._temp_seen[lock] = (dt_util.utcnow(), names | {name})
            await asyncio.sleep(API_PAUSE)
    except NukiApiError as err:
        _LOGGER.warning("Temporary code creation failed on Nuki lock …%s (HTTP %s); rolled back", str(lock)[-4:], err.status)
        await _rollback(main, key)
        raise
    except _NotVisible as err:
        _LOGGER.warning("Temporary code was not visible on Nuki lock …%s after %s s; rolled back", str(err.lock)[-4:],
                        int(AUTH_PROPAGATION_TIMEOUT))
        await _rollback(main, key)
        main.hass.bus.async_fire(EVENT_TEMP_CODE, {
            "type": "failed", "property_id": property_id, "property_name": prop[CONF_PROP_NAME], "key": key})
        raise _error("temp_not_synced", lock=str(err.lock)[-4:]) from None
    records(main)[key]["verified_at"] = dt_util.utcnow().isoformat()  # contrôle réussi : le code existe chez Nuki
    await main.async_save()
    note_created(main, property_id, now)
    main.hass.bus.async_fire(EVENT_TEMP_CODE, {
        "type": "created", "property_id": property_id, "property_name": prop[CONF_PROP_NAME], "key": key,
        "valid_until": until.isoformat(), "single_use": bool(single_use)})
    if source != "service":  # création depuis une notification ou une automatisation : prévenir sans montrer le code
        notify_home(main, prop, tr(main.lang, "temp_created", name=prop[CONF_PROP_NAME], label=clean_label(label) or "—",
                                   until=f"{dt_util.as_local(until):%H:%M}"))
    main.async_update_listeners()
    return {"key": key, "code": code, "valid_from": start.isoformat(), "valid_until": until.isoformat(),
            "single_use": bool(single_use), "label": clean_label(label)}


async def _rollback(main: NukiLocationCoordinator, key: str) -> None:
    """Annule une création ratée : supprime chez Nuki ce qui a pu être créé et retire toute trace locale."""
    try:
        await async_delete(main, key, quiet=True)
    except (NukiApiError, HomeAssistantError):
        _LOGGER.warning("Temporary code rollback postponed: the orphan sweep removes it at the next sync")
    rec = records(main).pop(key, None)
    if rec is not None:
        main._stored["codes"].pop(f"{rec.get('property_id')}:{key}", None)
        await main.async_save()
    main.clear_issue(f"tempsync_{key}")
    main.async_update_listeners()


async def async_retry(main: NukiLocationCoordinator, key: str, *, source: str = "service") -> dict[str, Any]:
    """Recrée un code temporaire en erreur (absent de Nuki) : même libellé, durée restante, nouveau code."""
    rec = records(main).get(key)
    if rec is None:
        raise _error("temp_unknown")
    until = _parse(rec.get("valid_until"))
    minutes = int(((until - dt_util.utcnow()).total_seconds()) // 60) if until else 0
    if minutes < 5:
        raise _error("temp_retry_expired")
    pid, label, single = rec["property_id"], rec.get("label") or "", bool(rec.get("single_use"))
    await async_delete(main, key, quiet=True, forget=True)
    main.clear_issue(f"tempsync_{key}")
    return await async_create(main, pid, minutes, label=label, single_use=single, source=source)


async def _purge_on_locks(main: NukiLocationCoordinator, prop: dict[str, Any] | None, key: str) -> bool:
    """Supprime le code ``NA-TMP-<clé>`` sur chaque serrure de la maison. Vrai si plus rien ne reste."""
    rec = records(main).get(key) or {}
    prop = prop or main.prop_by_id(rec.get("property_id", ""))
    if prop is None:
        return True
    name = managed_name(main.prefix, key, "temp")
    clean = True
    for lock in main.profile_devices(prop):
        for auth in await main.api.async_get_auths(lock):
            if auth.get("name") == name:
                await main.api.async_delete_auth(lock, str(auth["id"]))
                await main.api.async_wait_for_auth(
                    lock, auth_id=str(auth["id"]), present=False, timeout=AUTH_PROPAGATION_TIMEOUT,
                    interval=AUTH_PROPAGATION_INTERVAL)
                await asyncio.sleep(API_PAUSE)
        main._stored.setdefault("pending", {}).pop(main._pending_key(lock, name), None)
    return clean


def _forget(main: NukiLocationCoordinator, key: str, rec: dict[str, Any]) -> None:
    """Retire définitivement une trace locale (plus de pierre tombale)."""
    records(main).pop(key, None)
    main._stored.get("codes", {}).pop(f"{rec.get('property_id')}:{key}", None)


def retire(main: NukiLocationCoordinator, key: str, rec: dict[str, Any], now: datetime) -> None:
    """Garde une pierre tombale (libellé, dates) assez longtemps pour attribuer une entrée tardive du journal."""
    rec["tombstone"] = True
    rec["keep_until"] = (now + timedelta(seconds=TEMP_TOMBSTONE_S)).isoformat()


async def async_delete(main: NukiLocationCoordinator, key: str, *, quiet: bool = False, forget: bool = False) -> None:
    """Supprime un code temporaire chez Nuki ; localement, le conserve en pierre tombale (sauf ``forget``)."""
    rec = records(main).get(key)
    if rec is None:
        raise _error("temp_unknown")
    if not rec.get("tombstone"):
        await _purge_on_locks(main, None, key)
    now = dt_util.utcnow()
    if forget:
        _forget(main, key, rec)
    else:
        retire(main, key, rec, now)
    await main.async_save()
    if not quiet:
        prop = main.prop_by_id(rec.get("property_id", "")) or {}
        main.hass.bus.async_fire(EVENT_TEMP_CODE, {
            "type": "deleted", "property_id": rec.get("property_id"), "property_name": prop.get(CONF_PROP_NAME), "key": key})
    main.async_update_listeners()


async def async_sweep(main: NukiLocationCoordinator, now: datetime | None = None) -> None:
    """Chaque minute : retire chez Nuki les codes échus ou à usage unique consommé, et garde une pierre tombale."""
    now = now or dt_util.utcnow()
    changed = False
    for key, rec in list(records(main).items()):
        if rec.get("tombstone"):
            keep = _parse(rec.get("keep_until"))
            if keep is not None and now >= keep:
                _forget(main, key, rec)
                changed = True
            continue
        reason = temp_purge_reason(now, rec)
        if reason is None:
            continue
        try:
            await _purge_on_locks(main, None, key)
        except NukiApiError:
            _LOGGER.warning("Temporary code purge postponed (Nuki error)")
            continue
        retire(main, key, rec, now)
        changed = True
        prop = main.prop_by_id(rec.get("property_id", "")) or {}
        main.hass.bus.async_fire(EVENT_TEMP_CODE, {
            "type": "expired" if reason == "expired" else "used_deleted", "property_id": rec.get("property_id"),
            "property_name": prop.get(CONF_PROP_NAME), "key": key})
    if changed:
        await main.async_save()
        main.async_update_listeners()


async def async_sweep_orphans(main: NukiLocationCoordinator, prop: dict[str, Any], auths_by_lock: dict[str, list[dict[str, Any]]]) -> None:
    """Un code ``NA-TMP-`` inconnu du stockage (restauration, ancien essai) est supprimé : il n'a plus de propriétaire."""
    known = set(records(main))
    for lock, auths in auths_by_lock.items():
        for auth in list(auths):
            parsed = parse_managed(main.prefix, auth.get("name"))
            if parsed and parsed[0] == "temp" and parsed[1] not in known and auth.get("id"):
                await main.api.async_delete_auth(lock, str(auth["id"]))
                auths.remove(auth)
                await asyncio.sleep(API_PAUSE)


async def async_note_use(main: NukiLocationCoordinator, key: str, when: datetime) -> bool:
    """Premier passage avec un code temporaire : événement et notification (sans le code). Vrai si c'est le premier."""
    rec = records(main).get(key)
    if rec is None or rec.get("used_at"):
        return False
    rec["used_at"] = when.isoformat()
    await main.async_save()
    prop = main.prop_by_id(rec.get("property_id", ""))
    if prop is not None:
        main.hass.bus.async_fire(EVENT_TEMP_CODE, {
            "type": "used", "property_id": prop[CONF_PROP_ID], "property_name": prop[CONF_PROP_NAME], "key": key,
            "date": when.isoformat(), "single_use": bool(rec.get("single_use"))})
        # Si une photo d'entrée est prévue, le suivi (entries_ha) envoie une seule notification, avec le cliché.
        if (not photos_ha.enabled(prop)) and prop.get(CONF_TEMP_NOTIFY_USE, True) and dt_util.utcnow() - when < timedelta(hours=3):
            msg = "temp_used_single" if rec.get("single_use") else "temp_used"
            notify_home(main, prop, tr(main.lang, msg, label=rec.get("label") or "—", time=f"{dt_util.as_local(when):%H:%M}",
                                       name=prop[CONF_PROP_NAME]))
    main.async_update_listeners()
    return True


def note_created(main: NukiLocationCoordinator, pid: str, when: datetime) -> None:
    """Trace (sans libellé) d'un code temporaire créé, pour le bilan de la semaine."""
    log = main._stored.setdefault("watch_log", {}).setdefault("temp_created", [])
    log.append([pid, when.isoformat()])
    cutoff = when - timedelta(days=100)
    log[:] = [x for x in log if (_parse(x[1]) or when) >= cutoff][-500:]


def created_count(main: NukiLocationCoordinator, pid: str, since: datetime) -> int:
    return sum(1 for p, t in (main._stored.get("watch_log") or {}).get("temp_created", [])
               if p == pid and (_parse(t) or since) >= since)
