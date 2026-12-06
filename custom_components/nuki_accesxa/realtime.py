"""Temps réel par webhooks décentralisés Nuki (option, désactivée par défaut).

- Réception : ``webhook.async_register`` (identifiant aléatoire, POST uniquement, accessible depuis Internet).
- URL publique : cloudhook Nabu Casa si un abonnement est actif, sinon URL externe HTTPS de Home Assistant.
- Enregistrement chez Nuki : ``PUT /api/decentralWebhook`` (scope ``webhook.decentral`` = Nuki Advanced API).
  Avec un simple jeton d'API, Nuki répond 401/403 : statut « non autorisé » + réparation, le sondage continue.
- Mode manuel : si un secret est saisi dans les options, l'enregistrement est supposé fait ailleurs
  (outil OAuth de l'intégrateur) et l'intégration se contente de recevoir et vérifier les messages.
- Chaque message est vérifié (HMAC-SHA256, ``X-Nuki-Signature-SHA256``) avant tout traitement.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from http import HTTPStatus
import logging
import secrets
from typing import TYPE_CHECKING, Any

from aiohttp import web
from homeassistant.components import webhook as ha_webhook
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.network import NoURLAvailableError
from homeassistant.util import dt as dt_util

from .api import NukiApiAuthError, NukiApiError, NukiApiForbiddenError
from .const import CONF_WEBHOOK_ENABLED, CONF_WEBHOOK_SECRET, NAME
from .webhook import (
    DEFAULT_FEATURES, MAX_BODY, SIGNATURE_HEADER, STATUS_ACTIVE, STATUS_DISABLED, STATUS_ERROR, STATUS_MANUAL,
    STATUS_NO_URL, STATUS_NOT_AUTHORIZED, STATUS_REGISTERED, is_healthy, parse_event, verify_signature,
)

if TYPE_CHECKING:
    from .data import NukiConfigEntry

_LOGGER = logging.getLogger(__name__)
ISSUE_NOT_AUTHORIZED = "webhook_not_authorized"


@dataclass
class WebhookState:
    status: str = STATUS_DISABLED
    url_kind: str | None = None  # cloud | external | None (l'URL elle-même n'est jamais exposée)
    registered_at: datetime | None = None
    last_event: datetime | None = None
    last_feature: str | None = None
    received: int = 0
    rejected: int = 0
    error: str | None = None

    def healthy(self, now: datetime) -> bool:
        return is_healthy(self.status, self.last_event, self.registered_at, now)

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status, "url_kind": self.url_kind,
            "registered_at": self.registered_at.isoformat() if self.registered_at else None,
            "last_event": self.last_event.isoformat() if self.last_event else None,
            "last_feature": self.last_feature, "received": self.received, "rejected": self.rejected,
            "error": self.error,
        }


async def _public_url(hass: HomeAssistant, ha_id: str) -> tuple[str | None, str | None]:
    if "cloud" in hass.config.components:
        from homeassistant.components import cloud  # noqa: PLC0415 - dépendance facultative

        if cloud.async_active_subscription(hass):
            try:
                return await cloud.async_get_or_create_cloudhook(hass, ha_id), "cloud"
            except Exception as err:  # noqa: BLE001 - cloud indisponible : repli sur l'URL externe
                _LOGGER.debug("Cloudhook unavailable (%s)", type(err).__name__)
    try:
        url = ha_webhook.async_generate_url(hass, ha_id, allow_internal=False, prefer_external=True)
    except NoURLAvailableError:
        return None, None
    return (url, "external") if url.startswith("https://") else (None, None)


async def async_setup_realtime(hass: HomeAssistant, entry: NukiConfigEntry) -> None:
    main, locks = entry.runtime_data.main, entry.runtime_data.locks
    state = main.webhook = WebhookState()
    stored: dict[str, Any] = main._stored.setdefault("webhook", {})
    if not entry.options.get(CONF_WEBHOOK_ENABLED):
        await _async_forget(hass, main, stored)  # option coupée : on retire l'enregistrement s'il existe
        main.clear_issue(ISSUE_NOT_AUTHORIZED)
        return
    ha_id = stored.get("ha_id") or secrets.token_hex(32)
    stored["ha_id"] = ha_id
    manual = (entry.options.get(CONF_WEBHOOK_SECRET) or "").strip()

    async def _handle(hass: HomeAssistant, webhook_id: str, request: web.Request) -> web.Response:
        if (request.content_length or 0) > MAX_BODY:
            state.rejected += 1
            return web.Response(status=HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        body = await request.read()
        secret = manual or stored.get("secret")
        if not verify_signature(body, secret, request.headers.get(SIGNATURE_HEADER)):
            state.rejected += 1
            return web.Response(status=HTTPStatus.UNAUTHORIZED)
        event = parse_event(body)
        if event is None:
            return web.Response(status=HTTPStatus.BAD_REQUEST)
        state.received += 1
        state.last_event = dt_util.utcnow()
        state.last_feature = event.feature
        state.status = STATUS_MANUAL if manual else STATUS_ACTIVE
        if event.refresh == "locks":
            if not locks.apply_push(event):
                hass.async_create_task(locks.async_request_refresh())
        elif event.refresh in ("auths", "account"):
            hass.async_create_task(main.async_request_refresh())
        locks.update_interval = locks.target_interval()
        main.async_update_listeners()
        return web.Response(status=HTTPStatus.OK)

    ha_webhook.async_register(hass, "nuki_accesxa", NAME, ha_id, _handle, allowed_methods=["POST"])

    @callback
    def _unregister() -> None:
        ha_webhook.async_unregister(hass, ha_id)

    entry.async_on_unload(_unregister)

    if manual:
        state.status = STATUS_MANUAL
        state.registered_at = dt_util.utcnow()
        await main.async_save()
        return
    url, kind = await _public_url(hass, ha_id)
    state.url_kind = kind
    if url is None:
        state.status = STATUS_NO_URL
        await main.async_save()
        return
    if stored.get("nuki_id") and stored.get("url") == url and stored.get("secret"):
        state.status = STATUS_REGISTERED
        state.registered_at = dt_util.parse_datetime(stored.get("registered_at") or "") or dt_util.utcnow()
        return
    try:
        if stored.get("nuki_id"):
            await main.api.async_delete_decentral_webhook(stored["nuki_id"])
        res = await main.api.async_create_decentral_webhook(url, list(DEFAULT_FEATURES))
    except (NukiApiAuthError, NukiApiForbiddenError):
        state.status = STATUS_NOT_AUTHORIZED
        main.raise_issue(ISSUE_NOT_AUTHORIZED, ISSUE_NOT_AUTHORIZED, {})
        return
    except NukiApiError as err:
        state.status, state.error = STATUS_ERROR, f"nuki_{err.status}"
        return
    if not res.get("id") or not res.get("secret"):
        state.status, state.error = STATUS_ERROR, "no_secret"
        return
    now = dt_util.utcnow()
    stored.update({"nuki_id": res["id"], "secret": res["secret"], "url": url, "url_kind": kind, "registered_at": now.isoformat()})
    state.status, state.registered_at = STATUS_REGISTERED, now
    main.clear_issue(ISSUE_NOT_AUTHORIZED)
    await main.async_save()


async def _async_forget(hass: HomeAssistant, main: Any, stored: dict[str, Any]) -> None:
    if not stored:
        return
    if stored.get("nuki_id"):
        try:
            await main.api.async_delete_decentral_webhook(stored["nuki_id"])
        except NukiApiError:
            _LOGGER.debug("Could not remove the Nuki webhook (already removed or not authorized)")
    if stored.get("url_kind") == "cloud" and stored.get("ha_id") and "cloud" in hass.config.components:
        from homeassistant.components import cloud  # noqa: PLC0415

        try:
            await cloud.async_delete_cloudhook(hass, stored["ha_id"])
        except Exception:  # noqa: BLE001
            pass
    stored.clear()
    await main.async_save()


async def async_remove_realtime(hass: HomeAssistant, api: Any, stored: dict[str, Any] | None) -> None:
    """Suppression de l'entrée : retire l'enregistrement Nuki et le cloudhook (au mieux)."""
    stored = dict(stored or {})
    if stored.get("nuki_id"):
        try:
            await api.async_delete_decentral_webhook(stored["nuki_id"])
        except NukiApiError:
            pass
    if stored.get("url_kind") == "cloud" and stored.get("ha_id") and "cloud" in hass.config.components:
        from homeassistant.components import cloud  # noqa: PLC0415

        try:
            await cloud.async_delete_cloudhook(hass, stored["ha_id"])
        except Exception:  # noqa: BLE001
            pass
