"""Client async minimal de l'API Nuki Web (https://api.nuki.io).

Authentification : en-tête ``Authorization: Bearer <token>``.
Le jeton n'est JAMAIS journalisé (ni dans les messages d'erreur).
Les écritures sur /smartlock/.../auth répondent 204 et sont appliquées de façon
asynchrone par Nuki : il faut relire la liste pour confirmer.
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any

import aiohttp

from .apistats import ApiStats
from .authz import full_update_payload
from .const import API_BASE_URL, AUTH_TYPE_KEYPAD_CODE
from .nuki_map import ACTION_CODES, OPENER_ACTION_CODES

_LOGGER = logging.getLogger(__name__)
REQUEST_TIMEOUT = 30
RETRY_STATUSES = frozenset({500, 502, 503, 504})
MAX_RETRIES = 2


class NukiApiError(Exception):
    """Erreur générique de l'API Nuki Web."""

    def __init__(self, status: int | None = None, message: str = "") -> None:
        super().__init__(f"Nuki API error {status}: {message}" if status else message)
        self.status = status


class NukiApiConnectionError(NukiApiError):
    """Réseau / délai dépassé."""


class NukiApiCreateUncertainError(NukiApiError):
    """Création (``PUT``) sans réponse claire (5xx ou délai) et code introuvable à la relecture : issue inconnue.

    Nuki applique les créations en asynchrone (≈ 11 à 17 s) : le code peut encore apparaître. L'appelant ne doit
    pas recréer à l'aveugle (doublon) ; il marque la création « en attente » et vérifie au cycle suivant.
    """


class NukiApiAuthError(NukiApiError):
    """401 : jeton invalide ou expiré."""


class NukiApiForbiddenError(NukiApiError):
    """403 : portée (scope) du jeton insuffisante."""


class NukiApiRateLimitError(NukiApiError):
    """429 : limites atteintes (≈4/s, 100/min, 1000/h d'après le support Nuki)."""

    def __init__(self, retry_after: int | None = None) -> None:
        super().__init__(429, "rate limited")
        self.retry_after = retry_after


class NukiApiUpgradeRequiredError(NukiApiError):
    """402 / 426 : compte Nuki Web à mettre à niveau (fonction non incluse)."""


class NukiApiLockedError(NukiApiError):
    """423 : autorisation verrouillée par une opération en cours."""



def _ambiguous(err: NukiApiError) -> bool:
    """Délai, réseau ou 5xx : le serveur a pu appliquer l'écriture sans le dire."""
    return isinstance(err, NukiApiConnectionError) or (type(err) is NukiApiError and err.status in RETRY_STATUSES)


def _safe_error_detail(body: bytes) -> str:
    """Extrait un message d'erreur générique, sans code PIN ni jeton."""
    if not body:
        return ""
    try:
        data = json.loads(body)
    except ValueError:
        return ""
    if not isinstance(data, dict):
        return ""
    for key in ("error", "description", "message"):
        val = data.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()[:200]
    return ""


def is_keypad_paired(smartlock: dict[str, Any]) -> bool:
    """True si un Keypad (v1) ou Keypad 2 est appairé à la serrure.

    Observé sur une Pro 5 + Keypad 2 NFC : ``config.keypadPaired`` est false
    et ``config.keypad2Paired`` est true. Il faut donc tester les deux.
    """
    config = smartlock.get("config")
    if not isinstance(config, dict):
        config = {}
    return bool(config.get("keypad2Paired") or config.get("keypadPaired"))


def find_auth(
    auths: list[dict[str, Any]],
    *,
    name: str | None = None,
    auth_id: str | None = None,
) -> dict[str, Any] | None:
    """Trouve une autorisation par nom ou par ``id`` (chaîne), pas par ``authId`` (entier)."""
    for auth in auths:
        if name is not None and auth.get("name") == name:
            return auth
        if auth_id is not None and str(auth.get("id")) == str(auth_id):
            return auth
    return None


class NukiApi:
    """Client Nuki Web."""

    def __init__(
        self, session: aiohttp.ClientSession, token: str, base_url: str = API_BASE_URL
    ) -> None:
        self._session = session
        self._token = token
        self._base_url = base_url.rstrip("/")
        self.stats = ApiStats()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        payload: Any | None = None,
        retry: bool | None = None,
    ) -> Any:
        """Appel brut. Les 5xx sont rejoués (2 fois) sauf pour ``PUT`` (création non idempotente : jamais rejouée)."""
        headers = {"Authorization": f"Bearer {self._token}", "Accept": "application/json"}
        retries = MAX_RETRIES if (method != "PUT" if retry is None else retry) else 0
        for attempt in range(retries + 1):
            try:
                async with asyncio.timeout(REQUEST_TIMEOUT):
                    async with self._session.request(
                        method, f"{self._base_url}{path}",
                        headers=headers, params=params, json=payload,
                    ) as resp:
                        body = await resp.read()
                        status = resp.status
                        retry_after = resp.headers.get("Retry-After")
            except (aiohttp.ClientError, TimeoutError) as err:
                # ne pas utiliser repr(err) : peut contenir les en-têtes (jeton)
                self.stats.record(datetime.now(timezone.utc), None, error=type(err).__name__)
                raise NukiApiConnectionError(None, f"{method} {path}: {type(err).__name__}") from err

            if status in RETRY_STATUSES and attempt < retries:
                await asyncio.sleep(2 * (attempt + 1))
                continue
            break

        self.stats.record(datetime.now(timezone.utc), status)
        _LOGGER.debug("%s %s -> %s", method, path, status)
        detail = _safe_error_detail(body)
        if status == 401:
            raise NukiApiAuthError(401, detail or "token rejected")
        if status == 403:
            raise NukiApiForbiddenError(403, detail or "missing token scope")
        if status == 429:
            raise NukiApiRateLimitError(int(retry_after) if retry_after and retry_after.isdigit() else None)
        if status in (402, 426):
            raise NukiApiUpgradeRequiredError(status, detail or "account upgrade required")
        if status == 423:
            raise NukiApiLockedError(423, detail or "authorization locked")
        if status >= 400:
            raise NukiApiError(status, detail or "request failed")
        if not body:
            return None
        try:
            return json.loads(body)
        except ValueError as err:
            raise NukiApiError(status, "invalid JSON") from err

    async def async_get_smartlocks(self) -> list[dict[str, Any]]:
        """GET /smartlock."""
        return await self._request("GET", "/smartlock") or []

    async def async_get_smartlock(self, smartlock_id: int | str) -> dict[str, Any]:
        """GET /smartlock/{id} (config.keypadPaired / keypad2Paired, état, etc.)."""
        return await self._request("GET", f"/smartlock/{smartlock_id}") or {}

    async def async_get_auths(self, smartlock_id: int | str) -> list[dict[str, Any]]:
        """GET /smartlock/{id}/auth (tous types ; filtrer sur type == 13)."""
        return await self._request("GET", f"/smartlock/{smartlock_id}/auth") or []

    async def async_create_keypad_code(
        self,
        smartlock_id: int | str,
        *,
        name: str,
        code: int,
        allowed_from: str | None,
        allowed_until: str | None,
        allowed_weekdays: int = 127,
        allowed_from_time: int | None = None,
        allowed_until_time: int | None = None,
    ) -> None:
        """PUT /smartlock/auth, type 13 (appliqué en asynchrone, réponse 204).

        Jamais rejoué automatiquement : après un délai, une erreur réseau ou un 5xx, la liste est relue ; si le code
        (même nom ``NA-…``) y figure, la création est considérée faite, sinon ``NukiApiCreateUncertainError``.
        """
        payload: dict[str, Any] = {
            "name": name,
            "type": AUTH_TYPE_KEYPAD_CODE,
            "code": code,
            "smartlockIds": [int(smartlock_id)],
            "allowedWeekDays": allowed_weekdays,
            "remoteAllowed": False,  # champ du modèle SmartlocksAuthCreate ; sans effet pour un code Keypad
        }
        if allowed_from:
            payload["allowedFromDate"] = allowed_from
        if allowed_until:
            payload["allowedUntilDate"] = allowed_until
        if allowed_from_time is not None:
            payload["allowedFromTime"] = allowed_from_time
        if allowed_until_time is not None:
            payload["allowedUntilTime"] = allowed_until_time
        try:
            await self._request("PUT", "/smartlock/auth", payload=payload, retry=False)
        except NukiApiError as err:
            if not _ambiguous(err):
                raise
            # Erreur ambiguë : la création a peut-être été appliquée. On relit avant toute nouvelle tentative.
            try:
                found = await self.async_find_auth(smartlock_id, name=name)
            except NukiApiError:
                found = None
            if found is None:
                raise NukiApiCreateUncertainError(err.status, "creation outcome unknown") from err
            _LOGGER.info("Keypad code creation answered %s but the code is listed: not created again", err.status or "timeout")

    async def async_update_auth_dates(
        self, smartlock_id: int | str, auth_id: str, *, allowed_from: str, allowed_until: str,
        current: dict[str, Any] | None = None,
    ) -> None:
        """POST /smartlock/{id}/auth/{authId} (mise à jour asynchrone) : nouvelles dates, autres champs conservés."""
        await self.async_update_auth(
            smartlock_id, auth_id, {"allowedFromDate": allowed_from, "allowedUntilDate": allowed_until}, current=current)

    async def async_delete_auth(self, smartlock_id: int | str, auth_id: str) -> None:
        """DELETE /smartlock/{id}/auth/{id} — ``id`` est la chaîne 24 hex, pas l'entier authId."""
        await self._request("DELETE", f"/smartlock/{smartlock_id}/auth/{auth_id}")

    async def async_get_logs(
        self, smartlock_id: int | str, limit: int = 50, **filters: Any
    ) -> list[dict[str, Any]]:
        """GET /smartlock/{id}/log (50 entrées max par appel)."""
        params = {"limit": max(1, min(limit, 50)), **filters}
        return await self._request("GET", f"/smartlock/{smartlock_id}/log", params=params) or []

    async def async_find_auth(
        self,
        smartlock_id: int | str,
        *,
        name: str | None = None,
        auth_id: str | None = None,
    ) -> dict[str, Any] | None:
        """GET /smartlock/{id}/auth puis filtre par nom ou par id (chaîne)."""
        return find_auth(await self.async_get_auths(smartlock_id), name=name, auth_id=auth_id)

    async def async_wait_for_auth(
        self,
        smartlock_id: int | str,
        *,
        name: str | None = None,
        auth_id: str | None = None,
        present: bool = True,
        timeout: float = 60.0,
        interval: float = 5.0,
    ) -> dict[str, Any] | None:
        """Attend qu'une autorisation apparaisse ou disparaisse.

        ``PUT`` et ``DELETE`` répondent 204 sans corps : l'écriture est asynchrone.
        Observation réelle (Pro 5, 05/12/2026) : un code créé n'était pas dans
        la liste à 11,4 s et l'était à 16,5 s ; après DELETE 204, il avait déjà
        disparu au premier contrôle (~2 s). Utiliser l'``id`` chaîne (24 hex),
        jamais l'entier ``authId``.

        Retourne l'autorisation si ``present`` et trouvée, sinon None.
        En cas d'attente de disparition, None signifie « bien disparue » ;
        un dict restant après le délai indique que la suppression n'est pas
        encore visible.
        """
        deadline = asyncio.get_running_loop().time() + timeout
        leftover: dict[str, Any] | None = None
        while True:
            leftover = await self.async_find_auth(smartlock_id, name=name, auth_id=auth_id)
            if present and leftover is not None:
                return leftover
            if not present and leftover is None:
                return None
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                return leftover if present else leftover
            await asyncio.sleep(min(interval, remaining))

    # ------------------------------------------------------------------ compte
    async def async_get_account(self) -> dict[str, Any]:
        """GET /account (e-mail et nom : ne jamais les exposer)."""
        return await self._request("GET", "/account") or {}

    async def async_get_account_users(self) -> list[dict[str, Any]]:
        """GET /account/user : comptes rattachés (nom, e-mail : à masquer avant tout affichage)."""
        data = await self._request("GET", "/account/user")
        return data if isinstance(data, list) else []

    # ----------------------------------------------------------- autorisations
    async def async_get_auths_paged(self, page: int = 0, size: int = 50, types: str | None = None) -> dict[str, Any]:
        """GET /smartlock/auth/paged (toutes serrures, pagination ``page`` à partir de 0)."""
        params: dict[str, Any] = {"page": page, "size": size}
        if types:
            params["types"] = types
        return await self._request("GET", "/smartlock/auth/paged", params=params) or {}

    async def async_update_auth(
        self, smartlock_id: int | str, auth_id: str, payload: dict[str, Any], *, current: dict[str, Any] | None = None,
    ) -> None:
        """POST /smartlock/{id}/auth/{id} avec un ``SmartlockAuthUpdate`` validé (204 asynchrone).

        Le corps envoyé est toujours **complet** (``full_update_payload``) : les cinq champs ``allowed*``
        et les champs existants accompagnent le changement, car une mise à jour partielle peut effacer
        les restrictions horaires chez Nuki. ``current`` (autorisation telle que lue chez Nuki) évite une
        relecture ; sans lui, l'autorisation est relue (``GET /smartlock/{id}/auth``) avant l'écriture.
        """
        if current is None or str(current.get("id", auth_id)) != str(auth_id):
            current = await self.async_find_auth(smartlock_id, auth_id=auth_id)
            if current is None:
                raise NukiApiError(404, "authorization not found")
        body = full_update_payload(current, payload)
        await self._request("POST", f"/smartlock/{smartlock_id}/auth/{auth_id}", payload=body)

    # ------------------------------------------------------------------ journal
    async def async_get_logs_since(
        self, smartlock_id: int | str, from_date: str | None = None, max_pages: int = 5
    ) -> list[dict[str, Any]]:
        """Journal depuis ``from_date`` (inclusif), paginé par ``id`` (plus anciens).

        Les pages sont triées du plus récent au plus ancien, 50 entrées maximum ; la page
        suivante utilise l'``id`` de la dernière entrée. Vérifié en réel (lecture seule).
        """
        out: list[dict[str, Any]] = []
        cursor: str | None = None
        for _ in range(max_pages):
            params: dict[str, Any] = {"limit": 50}
            if from_date:
                params["fromDate"] = from_date
            if cursor:
                params["id"] = cursor
            page = await self._request("GET", f"/smartlock/{smartlock_id}/log", params=params) or []
            out.extend(page)
            if len(page) < 50:
                break
            cursor = page[-1].get("id")
            if not cursor:
                break
        return out

    # ------------------------------------------------------------------ actions
    async def async_lock_action(
        self, smartlock_id: int | str, action: str, *, full_lock: bool = False, force: bool = False
    ) -> None:
        """POST /smartlock/{id}/action (204) : unlock | lock | unlatch | lock_n_go | lock_n_go_unlatch."""
        if action not in ACTION_CODES:
            raise NukiApiError(None, f"unknown action: {action}")
        option = (4 if full_lock and action == "lock" else 0) | (2 if force else 0)
        payload: dict[str, Any] = {"action": ACTION_CODES[action]}
        if option:
            payload["option"] = option
        await self._request("POST", f"/smartlock/{smartlock_id}/action", payload=payload)

    async def async_opener_action(self, smartlock_id: int | str, action: str) -> None:
        """POST /smartlock/{id}/action pour un Opener : activate_rto | deactivate_rto | electric_strike | activate_cm | deactivate_cm."""
        if action not in OPENER_ACTION_CODES:
            raise NukiApiError(None, f"unknown opener action: {action}")
        await self._request("POST", f"/smartlock/{smartlock_id}/action", payload={"action": OPENER_ACTION_CODES[action]})

    async def async_sync(self, smartlock_id: int | str) -> None:
        """POST /smartlock/{id}/sync : demande une synchronisation serrure -> Nuki Web."""
        await self._request("POST", f"/smartlock/{smartlock_id}/sync")

    # -------------------------------------------------------------- configuration
    async def async_update_config(self, smartlock_id: int | str, payload: dict[str, Any]) -> None:
        """POST /smartlock/{id}/config (champs validés par ``lockcfg``)."""
        await self._request("POST", f"/smartlock/{smartlock_id}/config", payload=payload)

    async def async_update_advanced_config(self, smartlock_id: int | str, payload: dict[str, Any]) -> None:
        """POST /smartlock/{id}/advanced/config (champs validés par ``lockcfg``)."""
        await self._request("POST", f"/smartlock/{smartlock_id}/advanced/config", payload=payload)

    # ------------------------------------------------------ notifications (option)
    async def async_get_notifications(self) -> list[dict[str, Any]]:
        """GET /notification (push et webhooks de l'API ; ``secret`` jamais exposé)."""
        return await self._request("GET", "/notification") or []

    async def async_create_webhook(
        self, url: str, secret: str, trigger_events: list[str] | None = None, smartlock_id: int | None = None
    ) -> dict[str, Any]:
        """PUT /notification avec ``os`` = 2 (webhook). Prérequis : Advanced API Nuki Web + URL HTTPS publique."""
        setting: dict[str, Any] = {"triggerEvents": trigger_events or ["lock", "unlock", "unlatch", "lockngo", "warnings"]}
        if smartlock_id is not None:
            setting["smartlockId"] = int(smartlock_id)
        body = {"os": 2, "pushId": url, "secret": secret, "settings": [setting]}
        return await self._request("PUT", "/notification", payload=body) or {}

    async def async_delete_notification(self, notification_id: str) -> None:
        """DELETE /notification/{notificationId}."""
        await self._request("DELETE", f"/notification/{notification_id}")

    # ------------------------------------------------- webhooks décentralisés (option)
    async def async_get_decentral_webhooks(self) -> list[dict[str, Any]]:
        """GET /api/decentralWebhook — exige le scope OAuth ``webhook.decentral`` (Nuki Advanced API)."""
        return await self._request("GET", "/api/decentralWebhook") or []

    async def async_create_decentral_webhook(self, url: str, features: list[str]) -> dict[str, Any]:
        """PUT /api/decentralWebhook ; la réponse contient ``id`` et ``secret`` (jamais journalisés)."""
        if not url.startswith("https://"):
            raise NukiApiError(None, "webhook URL must be https")
        return await self._request("PUT", "/api/decentralWebhook", payload={"webhookUrl": url, "webhookFeatures": list(features)}) or {}

    async def async_delete_decentral_webhook(self, webhook_id: int | str) -> None:
        """DELETE /api/decentralWebhook/{id}."""
        await self._request("DELETE", f"/api/decentralWebhook/{webhook_id}")
