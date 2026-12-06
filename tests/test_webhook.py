"""Webhooks décentralisés : signature HMAC-SHA256, décodage, cadence, appels API (faux serveur)."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json

import aiohttp
import pytest
from aiohttp import web

from custom_components.nuki_accesxa.api import NukiApi, NukiApiAuthError, NukiApiError
from custom_components.nuki_accesxa.nuki_map import lock_snapshot
from custom_components.nuki_accesxa.webhook import (
    DEFAULT_FEATURES, HEALTHY_SILENCE, MAX_BODY, STATUS_ACTIVE, STATUS_NOT_AUTHORIZED, STATUS_REGISTERED,
    WEBHOOK_POLL, is_healthy, merge_state, parse_event, poll_interval, sign, verify_signature,
)

SECRET = "fake-webhook-secret-0123456789abcdef"  # valeur factice
TOKEN = "SECRET-TOKEN-123"
NOW = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)


def signed(payload: dict, secret: str = SECRET) -> tuple[bytes, str]:
    body = json.dumps(payload, separators=(",", ":")).encode()
    return body, hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def test_signature_valid_and_tampered():
    body, sig = signed({"feature": "DEVICE_STATUS", "smartlockId": 11, "state": {"state": 1}})
    assert sign(body, SECRET) == sig
    assert verify_signature(body, SECRET, sig)
    assert verify_signature(body, SECRET, sig.upper())  # hex insensible à la casse
    assert not verify_signature(body + b" ", SECRET, sig)  # corps modifié
    assert not verify_signature(body, "autre-secret", sig)


def test_signature_missing_or_oversized():
    body, sig = signed({"feature": "DEVICE_LOGS"})
    assert not verify_signature(body, SECRET, None)
    assert not verify_signature(body, SECRET, "")
    assert not verify_signature(body, None, sig)
    assert not verify_signature(body, "", sig)
    big = b"x" * (MAX_BODY + 1)
    assert not verify_signature(big, SECRET, sign(big, SECRET))


def test_parse_device_status_and_merge():
    body, _ = signed({"feature": "DEVICE_STATUS", "smartlockId": 11, "serverState": 0,
                      "state": {"state": 3, "doorState": 3, "batteryCharge": 55}})
    ev = parse_event(body)
    assert ev.feature == "DEVICE_STATUS" and ev.smartlock_id == "11" and ev.refresh == "locks"
    raw = {"smartlockId": 11, "type": 5, "state": {"state": 1, "batteryCharge": 60, "doorState": 2}}
    merged = merge_state(raw, ev.state, ev.extra["serverState"])
    assert merged["state"]["batteryCharge"] == 55 and raw["state"]["batteryCharge"] == 60  # copie
    snap = lock_snapshot(merged)
    assert snap["lock_state"] == "unlocked" and snap["door_state"] == "opened"


def test_parse_logs_auths_account_and_invalid():
    logs = parse_event(json.dumps({"feature": "DEVICE_LOGS", "smartlockLog": {"smartlockId": 22, "action": 224}}).encode())
    assert logs.smartlock_id == "22" and logs.refresh == "locks" and logs.log["action"] == 224
    auths = parse_event(json.dumps({"feature": "DEVICE_AUTHS", "deleted": True,
                                    "smartlockAuth": {"smartlockId": 22, "type": 13, "name": "x"}}).encode())
    assert auths.refresh == "auths" and auths.deleted and "name" not in auths.extra
    assert parse_event(b'{"feature":"ACCOUNT_USER","deleted":false}').refresh == "account"
    assert parse_event(b'{"feature":"DEVICE_CONFIG","smartlockId":5}').refresh == "locks"
    assert parse_event(b"pas du json") is None
    assert parse_event(b"[]") is None
    assert parse_event(b'{"feature":"UNKNOWN"}') is None


def test_health_and_poll_interval():
    base = timedelta(minutes=5)
    assert not is_healthy(STATUS_NOT_AUTHORIZED, NOW, NOW, NOW)
    assert is_healthy(STATUS_REGISTERED, None, NOW - timedelta(hours=1), NOW)
    assert is_healthy(STATUS_ACTIVE, NOW - timedelta(hours=2), None, NOW)
    assert not is_healthy(STATUS_ACTIVE, NOW - HEALTHY_SILENCE - timedelta(minutes=1), None, NOW)
    assert poll_interval(base, True) == WEBHOOK_POLL
    assert poll_interval(base, False) == base
    assert poll_interval(timedelta(minutes=45), True) == timedelta(minutes=45)


@pytest.fixture
async def server():
    seen = []

    async def handler(request: web.Request):
        seen.append((request.method, request.path_qs, await request.read(), request.headers.get("Authorization")))
        if request.path == "/api/decentralWebhook" and request.method == "GET":
            return web.json_response([{"id": 1, "webhookUrl": "https://exemple.invalid/hook", "webhookFeatures": ["DEVICE_LOGS"]}])
        if request.path == "/api/decentralWebhook" and request.method == "PUT":
            return web.json_response({"id": 99, "secret": SECRET, "webhookUrl": "https://exemple.invalid/hook"})
        return web.Response(status=204)

    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}", seen
    await runner.cleanup()


async def test_decentral_webhook_api(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        hooks = await api.async_get_decentral_webhooks()
        created = await api.async_create_decentral_webhook("https://exemple.invalid/hook", list(DEFAULT_FEATURES))
        await api.async_delete_decentral_webhook(99)
        with pytest.raises(NukiApiError):
            await api.async_create_decentral_webhook("http://non-https.invalid/hook", ["DEVICE_LOGS"])
    assert hooks[0]["id"] == 1 and created["secret"] == SECRET
    assert [(m, p) for m, p, _, _ in seen] == [
        ("GET", "/api/decentralWebhook"), ("PUT", "/api/decentralWebhook"), ("DELETE", "/api/decentralWebhook/99")]
    assert json.loads(seen[1][2]) == {"webhookUrl": "https://exemple.invalid/hook", "webhookFeatures": list(DEFAULT_FEATURES)}


async def test_decentral_webhook_not_authorized():
    async def handler(request):
        return web.Response(status=401)

    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    try:
        async with aiohttp.ClientSession() as s:
            with pytest.raises(NukiApiAuthError):
                await NukiApi(s, TOKEN, f"http://127.0.0.1:{port}").async_get_decentral_webhooks()
    finally:
        await runner.cleanup()


async def test_opener_action_payloads(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        for action in ("activate_rto", "deactivate_rto", "electric_strike", "activate_cm", "deactivate_cm"):
            await api.async_opener_action(8, action)
        with pytest.raises(NukiApiError):
            await api.async_opener_action(8, "unlock")
    assert [json.loads(b)["action"] for _, _, b, _ in seen] == [1, 2, 3, 6, 7]
    assert all(p == "/smartlock/8/action" for _, p, _, _ in seen)
