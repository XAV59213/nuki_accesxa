"""Webhooks décentralisés Nuki Web : signature, décodage, cadence (module pur, sans Home Assistant).

Constat (Swagger + guide « Web API Webhooks » de Nuki) : ``PUT/GET/DELETE /api/decentralWebhook`` exigent un
jeton OAuth portant le scope ``webhook.decentral``, obtenu par le flux OAuth2 *code* d'une intégration
**Nuki Advanced API** validée par Nuki. Un jeton d'API simple (web.nuki.io → API → Jetons) ne l'a pas :
``GET /api/decentralWebhook`` répond 401. Chaque POST porte ``X-Nuki-Signature-SHA256`` = HMAC-SHA256
(RFC 2104) du corps JSON brut, avec le ``secret`` renvoyé à l'enregistrement.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import hashlib
import hmac
import json
from typing import Any

SIGNATURE_HEADER = "X-Nuki-Signature-SHA256"
FEATURES = ("DEVICE_STATUS", "DEVICE_MASTERDATA", "DEVICE_CONFIG", "DEVICE_LOGS", "DEVICE_AUTHS", "ACCOUNT_USER")
DEFAULT_FEATURES = ("DEVICE_STATUS", "DEVICE_CONFIG", "DEVICE_LOGS", "DEVICE_AUTHS")
MAX_BODY = 256 * 1024
# Nuki synchronise chaque appareil au moins toutes les 24 h : sans aucun webhook depuis 26 h,
# on considère le canal muet et on revient au sondage normal.
HEALTHY_SILENCE = timedelta(hours=26)
WEBHOOK_POLL = timedelta(minutes=30)

STATUS_DISABLED = "disabled"
STATUS_NOT_AUTHORIZED = "not_authorized"  # 401/403 : jeton sans webhook.decentral (Advanced API requise)
STATUS_NO_URL = "no_url"  # pas d'URL HTTPS externe ni de Nabu Casa
STATUS_REGISTERED = "registered"  # enregistré chez Nuki, en attente du premier message
STATUS_ACTIVE = "active"  # messages signés reçus récemment
STATUS_MANUAL = "manual"  # secret fourni par l'utilisateur (enregistrement fait hors de l'intégration)
STATUS_ERROR = "error"
STATUSES = (STATUS_DISABLED, STATUS_NOT_AUTHORIZED, STATUS_NO_URL, STATUS_REGISTERED, STATUS_ACTIVE, STATUS_MANUAL, STATUS_ERROR)


def sign(body: bytes, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def verify_signature(body: bytes, secret: str | None, header: str | None) -> bool:
    """Compare en temps constant ; refuse tout message sans secret, sans en-tête ou trop gros."""
    if not secret or not header or not isinstance(body, (bytes, bytearray)) or len(body) > MAX_BODY:
        return False
    return hmac.compare_digest(sign(bytes(body), secret), header.strip().lower())


@dataclass(frozen=True, slots=True)
class WebhookEvent:
    feature: str
    smartlock_id: str | None
    refresh: str  # locks | auths | account | none
    state: dict[str, Any] | None = None
    log: dict[str, Any] | None = None
    deleted: bool = False
    extra: dict[str, Any] = field(default_factory=dict)


def parse_event(body: bytes) -> WebhookEvent | None:
    """Décode un message Nuki ; None si illisible ou fonction inconnue. Aucun champ sensible n'est conservé."""
    try:
        data = json.loads(body)
    except (ValueError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    feature = data.get("feature")
    if feature not in FEATURES:
        return None
    sid = data.get("smartlockId")
    if feature == "DEVICE_LOGS":
        log = data.get("smartlockLog") if isinstance(data.get("smartlockLog"), dict) else {}
        sid = log.get("smartlockId", sid)
        return WebhookEvent(feature, str(sid) if sid is not None else None, "locks", log=log)
    if feature == "DEVICE_AUTHS":
        auth = data.get("smartlockAuth") if isinstance(data.get("smartlockAuth"), dict) else {}
        sid = auth.get("smartlockId", sid)
        return WebhookEvent(feature, str(sid) if sid is not None else None, "auths", deleted=bool(data.get("deleted")),
                            extra={"type": auth.get("type")})
    if feature == "ACCOUNT_USER":
        return WebhookEvent(feature, None, "account", deleted=bool(data.get("deleted")))
    if feature == "DEVICE_STATUS":
        state = data.get("state") if isinstance(data.get("state"), dict) else None
        return WebhookEvent(feature, str(sid) if sid is not None else None, "locks", state=state,
                            extra={"serverState": data.get("serverState")})
    return WebhookEvent(feature, str(sid) if sid is not None else None, "locks", deleted=bool(data.get("deleted")))


def merge_state(raw_lock: dict[str, Any], state: dict[str, Any] | None, server_state: Any = None) -> dict[str, Any]:
    """Applique un ``DEVICE_STATUS`` à la dernière lecture ``GET /smartlock/{id}`` (copie)."""
    out = dict(raw_lock or {})
    if state:
        out["state"] = {**(out.get("state") or {}), **state}
    if server_state is not None:
        out["serverState"] = server_state
    return out


def is_healthy(status: str, last_event: datetime | None, registered_at: datetime | None, now: datetime) -> bool:
    """Canal fiable : enregistré (ou manuel) et un message reçu (ou un enregistrement) depuis moins de 26 h."""
    if status not in (STATUS_REGISTERED, STATUS_ACTIVE, STATUS_MANUAL):
        return False
    ref = last_event or registered_at
    return ref is not None and now - ref < HEALTHY_SILENCE


def poll_interval(base: timedelta, healthy: bool) -> timedelta:
    """Sondage allongé tant que les webhooks fonctionnent, jamais supprimé (repli)."""
    return max(base, WEBHOOK_POLL) if healthy else base
