"""Appels d'écriture et de lecture ajoutés en 0.2/0.3, contre un faux serveur Nuki (aucun appel réel)."""

import json

import aiohttp
import pytest
from aiohttp import web

from custom_components.nuki_accesxa.api import NukiApi, NukiApiError

TOKEN = "SECRET-TOKEN-123"
# Autorisation fictive « ménage le mardi et le jeudi, 9 h – 12 h, en décembre » (aucun vrai code)
AUTH_ABC = {
    "id": "abc", "type": 13, "name": "NA-MEN-1a2b3c4d", "enabled": True, "remoteAllowed": False, "code": 135791,
    "allowedFromDate": "2026-12-01T00:00:00.000Z", "allowedUntilDate": "2026-12-31T23:00:00.000Z",
    "allowedWeekDays": 40, "allowedFromTime": 540, "allowedUntilTime": 720,
}
FULL_ABC = {k: v for k, v in AUTH_ABC.items() if k not in ("id", "type", "code")}


@pytest.fixture
async def server():
    seen = []

    async def handler(request: web.Request):
        seen.append((request.method, request.path_qs, await request.read()))
        if request.method == "GET" and request.path == "/smartlock/7/auth":
            return web.json_response([AUTH_ABC])
        if request.path.endswith("/log"):
            if "id=p1" in request.path_qs:
                return web.json_response([{"id": "p2-0"}] * 3)
            return web.json_response([{"id": f"p1-{i}"} for i in range(49)] + [{"id": "p1"}])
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


async def test_lock_action_payloads(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_lock_action(7, "unlock")
        await api.async_lock_action(7, "lock", full_lock=True)
        await api.async_lock_action(7, "unlatch", force=True)
        with pytest.raises(NukiApiError):
            await api.async_lock_action(7, "explode")
    assert [m for m, _, _ in seen] == ["POST", "POST", "POST"]
    assert seen[0][1] == "/smartlock/7/action" and json.loads(seen[0][2]) == {"action": 1}
    assert json.loads(seen[1][2]) == {"action": 2, "option": 4}
    assert json.loads(seen[2][2]) == {"action": 3, "option": 2}


async def test_update_auth_always_sends_full_restrictions(server):
    """Suspendre un profil (``enabled`` seul) renvoie aussi les 5 champs allowed* lus chez Nuki (point 2 de l'audit)."""
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_update_auth(7, "abc", {"enabled": False})
    assert [(m, p) for m, p, _ in seen] == [("GET", "/smartlock/7/auth"), ("POST", "/smartlock/7/auth/abc")]
    body = json.loads(seen[1][2])
    assert body == {**FULL_ABC, "enabled": False}
    assert "code" not in body  # le PIN n'est jamais renvoyé


async def test_update_auth_with_current_skips_the_read(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_update_auth(7, "abc", {"name": "NA-MEN-new"}, current=AUTH_ABC)
    assert [m for m, _, _ in seen] == ["POST"]
    assert json.loads(seen[0][2]) == {**FULL_ABC, "name": "NA-MEN-new"}


async def test_update_dates_keeps_weekdays_and_hours(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_update_auth_dates(
            7, "abc", allowed_from="2026-12-02T00:00:00.000Z", allowed_until="2026-12-30T00:00:00.000Z", current=AUTH_ABC)
    body = json.loads(seen[0][2])
    assert body["allowedFromDate"] == "2026-12-02T00:00:00.000Z" and body["allowedUntilDate"] == "2026-12-30T00:00:00.000Z"
    assert (body["allowedWeekDays"], body["allowedFromTime"], body["allowedUntilTime"]) == (40, 540, 720)
    assert body["enabled"] is True and body["name"] == "NA-MEN-1a2b3c4d"


async def test_update_unknown_auth_is_refused_without_write(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        with pytest.raises(NukiApiError) as err:
            await api.async_update_auth(7, "zzz", {"enabled": True})
    assert err.value.status == 404
    assert [m for m, _, _ in seen] == ["GET"]  # aucune écriture


async def test_profile_code_creation_payload(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_create_keypad_code(
            7, name="NA-MEN-1a2b3c4d", code=135791, allowed_from=None, allowed_until=None,
            allowed_weekdays=72, allowed_from_time=540, allowed_until_time=720)
    payload = json.loads(seen[0][2])
    assert payload["name"] == "NA-MEN-1a2b3c4d" and payload["allowedWeekDays"] == 72
    assert payload["allowedFromTime"] == 540 and payload["allowedUntilTime"] == 720
    assert "allowedFromDate" not in payload and "enabled" not in payload  # pas de champ enabled à la création


async def test_log_pagination_follows_cursor(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        out = await api.async_get_logs_since(7, "2026-12-01T00:00:00.000Z")
    assert len(out) == 53
    assert "id=p1" in seen[1][1]


async def test_sync_and_config(server):
    base, seen = server
    async with aiohttp.ClientSession() as s:
        api = NukiApi(s, TOKEN, base)
        await api.async_sync(7)
        await api.async_update_config(7, {"ledEnabled": True})
    assert seen[0][:2] == ("POST", "/smartlock/7/sync")
    assert seen[1][0] == "POST" and seen[1][1].startswith("/smartlock/7/config")
